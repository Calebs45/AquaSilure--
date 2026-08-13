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
static const unsigned long TEMP_CONVERSION_DELAY_MS = 750; // temps requis par le DS18B20

// ---------------------------------------------------------
// JSN-SR04T (niveau d'eau)
// ---------------------------------------------------------
static unsigned long lastUltrasonicReadTime = 0;
static const unsigned long ULTRASONIC_INTERVAL_MS = 500;

// ---------------------------------------------------------
// pH (lecture ADC directe, pas de délai particulier)
// ---------------------------------------------------------
static unsigned long lastPhReadTime = 0;
static const unsigned long PH_INTERVAL_MS = 1000;
static const float PH_NEUTRAL_VOLTAGE = 2.5f;
static const float PH_VOLTS_PER_UNIT = 0.18f;
static uint8_t phSuspectCount = 0;
static const uint8_t PH_DEBOUNCE_THRESHOLD = 5;

// ---------------------------------------------------------
// Turbidité et niveau de nourriture (HX711)
// ---------------------------------------------------------
static unsigned long lastTurbidityReadTime = 0;
static const unsigned long TURBIDITY_INTERVAL_MS = 500;
static uint8_t turbiditySuspectCount = 0;
static const uint8_t TURBIDITY_DEBOUNCE_THRESHOLD = 5;

static unsigned long lastHx711ReadTime = 0;
static const unsigned long HX711_INTERVAL_MS = 100;
// À ajuster après tare et calibration de la cellule de charge.
static const float HX711_COUNTS_PER_GRAM = 1.0f;// A ajuster lors de la configuration physique de la cellule de charge pour obtenir un poids en grammes correct.

void acquisitionInit() {
  // --- DS18B20 ---
  tempSensor.begin();

  // --- JSN-SR04T ---
  pinMode(PIN_TRIG, OUTPUT);
  pinMode(PIN_ECHO, INPUT);
  digitalWrite(PIN_TRIG, LOW);

  // --- pH ---
  // ADC ESP32 : pas d'init particulière requise pour analogRead()

  // --- Turbidité / HX711 ---
  pinMode(PIN_TURBIDITY_ADC, INPUT);
  pinMode(PIN_HX711_DT, INPUT);
  pinMode(PIN_HX711_SCK, OUTPUT);
  digitalWrite(PIN_HX711_SCK, LOW);

  Serial.println("[Acquisition] Initialisation terminee.");
}

// -----------------------------------------------------------------
// Lecture température — pattern non-bloquant en 2 temps :
// 1) déclencher la conversion  2) récupérer le résultat 750ms après
// -----------------------------------------------------------------
static void updateTemperature() {
  unsigned long now = millis();

  if (!tempConversionInProgress) {
    // Déclenche une nouvelle conversion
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

    tempConversionInProgress = false; // prêt pour un nouveau cycle
  }
}

// -----------------------------------------------------------------
// Lecture niveau d'eau (JSN-SR04T) — non-bloquant via millis()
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

  // pulseIn a un timeout interne (30ms par défaut) : acceptable ici,
  // ce n'est pas un delay() qui bloque indéfiniment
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

  const float voltage = raw * (3.3f / 4095.0f);
  float computedPh = 7.0f + (PH_NEUTRAL_VOLTAGE - voltage) / PH_VOLTS_PER_UNIT;

  if (phSuspectCount >= PH_DEBOUNCE_THRESHOLD) {
    g_readings.phConnected = false;
  } else {
    g_readings.phValue = computedPh;
    g_readings.phConnected = true;
  }
}

// -----------------------------------------------------------------
// Lecture turbidité (ADC)
// -----------------------------------------------------------------
static void updateTurbidity() {
  unsigned long now = millis();
  if (now - lastTurbidityReadTime < TURBIDITY_INTERVAL_MS) return;
  lastTurbidityReadTime = now;

  const int raw = analogRead(PIN_TURBIDITY_ADC);

  bool suspect = (raw <= 5) || (raw >= 4090);

  if (suspect) {
    if (turbiditySuspectCount < 255) turbiditySuspectCount++;
  } else {
    turbiditySuspectCount = 0;
  }

  if (turbiditySuspectCount >= TURBIDITY_DEBOUNCE_THRESHOLD) {
    g_readings.turbidityConnected = false;
  } else {
    g_readings.turbidity = (4095 - raw) * (100.0f / 4095.0f);
    g_readings.turbidityConnected = true;
  }
}

// -----------------------------------------------------------------
// Lecture HX711 : aucune attente, l'échantillon est lu seulement si prêt.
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

  // 25e impulsion : gain 128 pour la prochaine conversion.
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
