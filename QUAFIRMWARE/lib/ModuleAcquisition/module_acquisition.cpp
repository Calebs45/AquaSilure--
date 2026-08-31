#include "module_acquisition.h"
#include "module_configuration.h"
#include "pinout.h"
#include "system_state.h"
#include <OneWire.h>
#include <DallasTemperature.h>

// ---------------------------------------------------------
// DS18B20 (température)
// ---------------------------------------------------------
static OneWire oneWire(PIN_DS18B20);
static DallasTemperature tempSensor(&oneWire);

static unsigned long lastTempRequestTime = 0;
static bool tempConversionInProgress = false;
static const unsigned long TEMP_CONVERSION_DELAY_MS = 750; 


// ---------------------------------------------------------
// JSN-SR04T (niveau d'eau)
// ---------------------------------------------------------
static unsigned long lastUltrasonicReadTime = 0;
static const unsigned long ULTRASONIC_INTERVAL_MS = 500;

// ---------------------------------------------------------
// pH (lecture ADC directe)
// ---------------------------------------------------------
static unsigned long lastPhReadTime = 0;
static const unsigned long PH_INTERVAL_MS = 1000;
static const float PH_NEUTRAL_VOLTAGE = 2.5f;
static const float PH_VOLTS_PER_UNIT = 0.18f;
static uint8_t phSuspectCount = 0;
static const uint8_t PH_DEBOUNCE_THRESHOLD = 5;

// ---------------------------------------------------------
// Turbidité (Filtrée et Calibrée)
// ---------------------------------------------------------
static unsigned long lastTurbidityReadTime = 0;
static const unsigned long TURBIDITY_INTERVAL_MS = 200; 
static uint8_t turbiditySuspectCount = 0;
static const uint8_t TURBIDITY_DEBOUNCE_THRESHOLD = 5;

// Ajustement des bornes ADC brutes :
// Eau claire = valeur ADC brute élevée | Eau très boueuse = valeur ADC brute basse
static const int TURBIDITY_RAW_CLEAR = 2200; // Valeur ADC pour Eau Claire (0%)
static const int TURBIDITY_RAW_DIRTY = 550;  // Valeur ADC pour Eau Opaque (100%)

// Moyenne glissante
static const uint8_t TURBIDITY_FILTER_SIZE = 10;
static int turbiditySamples[TURBIDITY_FILTER_SIZE];
static uint8_t turbiditySampleIndex = 0;
static long turbiditySampleSum = 0;


// ---------------------------------------------------------
// Niveau de nourriture (HX711)
// ---------------------------------------------------------
static unsigned long lastHx711ReadTime = 0;
static const unsigned long HX711_INTERVAL_MS = 100;
static const float HX711_COUNTS_PER_GRAM = 1.0f;

void acquisitionInit() {
  // --- DS18B20 ---
  tempSensor.begin();
  tempSensor.setWaitForConversion(false);

  // --- JSN-SR04T ---
  pinMode(PIN_TRIG, OUTPUT);
  pinMode(PIN_ECHO, INPUT);
  digitalWrite(PIN_TRIG, LOW);

  // --- Turbidité / HX711 ---
  pinMode(PIN_TURBIDITY_ADC, INPUT);
  pinMode(PIN_HX711_DT, INPUT);
  pinMode(PIN_HX711_SCK, OUTPUT);
  digitalWrite(PIN_HX711_SCK, LOW);


  // Initialisation du filtre de turbidité
  int initialRaw = analogRead(PIN_TURBIDITY_ADC);
  for (uint8_t i = 0; i < TURBIDITY_FILTER_SIZE; i++) {
    turbiditySamples[i] = initialRaw;
  }
  turbiditySampleSum = (long)initialRaw * TURBIDITY_FILTER_SIZE;

  Serial.println("[Acquisition] Initialisation terminee.");
}

// -----------------------------------------------------------------
// Lecture température
// -----------------------------------------------------------------
static void updateTemperature() {
  unsigned long now = millis();

  if (!tempConversionInProgress) {
    tempSensor.requestTemperatures();
    lastTempRequestTime = now;
    tempConversionInProgress = true;
    return;
  }

  if (now - lastTempRequestTime >= TEMP_CONVERSION_DELAY_MS) {
    float temp = tempSensor.getTempCByIndex(0);

    if (temp == DEVICE_DISCONNECTED_C) {
      g_readings.tempConnected = false;
    } else {
      g_readings.temperature = temp;
      g_readings.tempConnected = true;
    }

    tempConversionInProgress = false; 
  }
}

// -----------------------------------------------------------------
// Lecture niveau d'eau (JSN-SR04T)
// -----------------------------------------------------------------
static void updateUltrasonic() {
  unsigned long now = millis();
  if (now - lastUltrasonicReadTime < ULTRASONIC_INTERVAL_MS) return;
  lastUltrasonicReadTime = now;

  digitalWrite(PIN_TRIG, LOW);
  delayMicroseconds(2);
  digitalWrite(PIN_TRIG, HIGH);
  delayMicroseconds(10);
  digitalWrite(PIN_TRIG, LOW);

  unsigned long duration = pulseIn(PIN_ECHO, HIGH, 30000);

  if (duration == 0) {
    g_readings.ultrasonicOk = false;
  } else {
    g_readings.waterSurfaceDistanceCm = duration * 0.034f / 2.0f;
    g_readings.waterLevelCm = getBasinHeightCm() - g_readings.waterSurfaceDistanceCm;
    if (g_readings.waterLevelCm < 0.0f) g_readings.waterLevelCm = 0.0f;
    g_readings.ultrasonicOk = true;
  }
}

// -----------------------------------------------------------------
// Lecture pH
// -----------------------------------------------------------------
static void updatePh() {
  unsigned long now = millis();
  if (now - lastPhReadTime < PH_INTERVAL_MS) return;
  lastPhReadTime = now;

  int raw = analogRead(PIN_PH_ADC);

  bool suspect = (raw <= 5) || (raw >= 4090);

  if (suspect) {
    if (phSuspectCount < 255) phSuspectCount++;
  } else {
    phSuspectCount = 0;
  }

  // Le statut connecté/déconnecté reste basé sur le comptage (anti-rebond) :
  // il faut PH_DEBOUNCE_THRESHOLD lectures suspectes CONSÉCUTIVES pour
  // déclarer une vraie déconnexion.
  g_readings.phConnected = (phSuspectCount < PH_DEBOUNCE_THRESHOLD);

  // CORRECTION : on ne recalcule/écrit g_readings.phValue QUE sur une lecture
  // saine (non suspecte). Avant cette correction, une seule lecture parasite
  // (broche flottante touchant brièvement 0 ou 4095) était immédiatement
  // convertie et écrite dans phValue - donnant un flash de pH à 14 (ou 0) à
  // l'écran, même si la déconnexion n'était pas encore confirmée par le
  // compteur. En ignorant les lectures suspectes ici, la dernière valeur
  // affichée reste la dernière mesure fiable, jamais un pic de bruit.
  if (!suspect) {
    const float voltage = raw * (3.3f / 4095.0f);
    float computedPh = 7.0f + (PH_NEUTRAL_VOLTAGE - voltage) / PH_VOLTS_PER_UNIT;

    // Écrêtage de sécurité, conservé au cas où une lecture non suspecte
    // (donc pas proche des rails) donnerait quand même un résultat hors 0-14
    // à cause d'une surtension partielle (cf. diviseur résistif à câbler).
    if (computedPh < 0.0f) computedPh = 0.0f;
    else if (computedPh > 14.0f) computedPh = 14.0f;

    g_readings.phValue = computedPh;
  }
}

// -----------------------------------------------------------------
// Lecture turbidité (Moyenne glissante, Calibration & Debug)
// -----------------------------------------------------------------
static void updateTurbidity() {
  unsigned long now = millis();
  if (now - lastTurbidityReadTime < TURBIDITY_INTERVAL_MS) return;
  lastTurbidityReadTime = now;

  const int raw = analogRead(PIN_TURBIDITY_ADC);

  // Détection de déconnexion
  bool suspect = (raw <= 5) || (raw >= 4090);

  if (suspect) {
    if (turbiditySuspectCount < 255) turbiditySuspectCount++;
  } else {
    turbiditySuspectCount = 0;
  }

  // Filtrage — la moyenne glissante continue d'intégrer toutes les lectures,
  // y compris les suspectes, pour ne pas fausser le lissage. C'est uniquement
  // la VALEUR AFFICHÉE (g_readings.turbidity) qui est protégée ci-dessous.
  turbiditySampleSum -= turbiditySamples[turbiditySampleIndex];
  turbiditySamples[turbiditySampleIndex] = raw;
  turbiditySampleSum += raw;
  turbiditySampleIndex = (turbiditySampleIndex + 1) % TURBIDITY_FILTER_SIZE;

  int filteredRaw = turbiditySampleSum / TURBIDITY_FILTER_SIZE;

  g_readings.turbidityConnected = (turbiditySuspectCount < TURBIDITY_DEBOUNCE_THRESHOLD);

  // CORRECTION : même principe que pour le pH — on n'écrit la turbidité
  // affichée que si la lecture BRUTE actuelle n'est pas suspecte. Avant,
  // une seule lecture parasite proche de 0 pouvait faire grimper le calcul
  // à 100% et l'écrire immédiatement, avant confirmation de déconnexion.
  if (!suspect) {
    float percentage = (float)(TURBIDITY_RAW_CLEAR - filteredRaw) * 100.0f / (TURBIDITY_RAW_CLEAR - TURBIDITY_RAW_DIRTY);

    if (percentage < 0.0f) percentage = 0.0f;
    if (percentage > 100.0f) percentage = 100.0f;

    g_readings.turbidity = percentage;

    Serial.printf("[DEBUG TURBIDITE] ADC Brut: %d | Filtre: %d | Turbidite: %.1f%%\n", raw, filteredRaw, percentage);
  }
}

// -----------------------------------------------------------------
// Lecture HX711
// -----------------------------------------------------------------
static void updateFeedWeight() {
  unsigned long now = millis();
  if (now - lastHx711ReadTime < HX711_INTERVAL_MS) return;
  lastHx711ReadTime = now;

  if (digitalRead(PIN_HX711_DT) != LOW) {
    g_readings.hx711Connected = false;
    return;
  }

  uint32_t raw = 0;
  for (uint8_t bit = 0; bit < 24; ++bit) {
    digitalWrite(PIN_HX711_SCK, HIGH);
    raw = (raw << 1) | (digitalRead(PIN_HX711_DT) == HIGH);
    digitalWrite(PIN_HX711_SCK, LOW);
  }

  digitalWrite(PIN_HX711_SCK, HIGH);
  digitalWrite(PIN_HX711_SCK, LOW);

  const int32_t signedRaw = (raw & 0x800000UL)
                              ? static_cast<int32_t>(raw | 0xFF000000UL)
                              : static_cast<int32_t>(raw);
  g_readings.feedWeightG = signedRaw / HX711_COUNTS_PER_GRAM;
  g_readings.hx711Connected = true;
}

void acquisitionUpdate() {
  updateTemperature();
  updateUltrasonic();
  updatePh();
  updateTurbidity();
  updateFeedWeight();
}