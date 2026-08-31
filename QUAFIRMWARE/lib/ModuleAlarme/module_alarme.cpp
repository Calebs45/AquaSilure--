#include "module_alarme.h"
#include "module_configuration.h"
#include "pinout.h"
#include "system_state.h"
#include "esp_system.h"

AlarmState g_alarmState;

enum LedState { LED_OFF, LED_ON, LED_BLINK };

// ---------------------------------------------------------
// Phase de démarrage (chenillard + buzzer + LEDgreen)
// ---------------------------------------------------------
static unsigned long bootTime = 0;
static bool startupComplete = false;
static const unsigned long STARTUP_DURATION_MS = 6000;

// Chenillard : ordre vert -> bleu -> jaune -> orange -> rouge
static const unsigned long CHENILLARD_STEP_MS = 2400;

// Buzzer de démarrage : 3 bips en ~1.8s (largement sous les 4s autorisées)
static const uint8_t STARTUP_BEEP_COUNT = 3;
static const unsigned long STARTUP_BEEP_ON_MS  = 300;
static const unsigned long STARTUP_BEEP_OFF_MS = 1000;

// ---------------------------------------------------------
// Surveillance tension VIN — méthode combinée BOD + ADC calibré
// ---------------------------------------------------------
static const float VIN_DIVIDER_RATIO = 127.0f / 27.0f; // pont 100k/27k
static const uint32_t VIN_MIN_MV = 4500;  // seuil critique bas  (4.50 V)
static const uint32_t VIN_MAX_MV = 6000;  // seuil critique haut (6.00 V, surtension)
// Correction : les valeurs précédentes (550 / 1000) étaient exprimées en centaines
// de mV au lieu de mV, ce qui déclenchait une fausse alerte de surtension en continu,
// dès la mise sous tension, quelle que soit la tension réelle d'alimentation.

static bool powerAnomalyDetected = false;     // vrai au boot : BOD OU ADC hors plage
static bool voltageOutOfRangeNow = false;     // vrai en continu, pendant le fonctionnement

static unsigned long lastVinSampleTime = 0;
static const unsigned long VIN_SAMPLE_INTERVAL_MS = 200;

// Moyenne glissante simple pour lisser le bruit du GPIO36 (pas de pull interne)
static const uint8_t VIN_SMOOTH_SAMPLES = 8;
static uint32_t vinSampleBuffer[VIN_SMOOTH_SAMPLES] = {0};
static uint8_t vinSampleIndex = 0;
static bool vinBufferFilled = false;

// Détection BOD (Brownout Detector) — vérifiée une seule fois, au boot précédent
static bool detectBrownoutAtBoot() {
  return esp_reset_reason() == ESP_RST_BROWNOUT;
}


// Lecture ADC unique, calibrée en mV, ramenée à VIN via le ratio du pont
static uint32_t readVinMillivolts() {
  uint32_t adcMv = analogReadMilliVolts(PIN_VIN_ADC);
  return static_cast<uint32_t>(adcMv * VIN_DIVIDER_RATIO);
}


// ---------------------------------------------------------
// Clignotement (phase partagée par toutes les LEDs en LED_BLINK)
// ---------------------------------------------------------
static const unsigned long BLINK_INTERVAL_MS = 300;
static unsigned long lastBlinkToggle = 0;
static bool blinkPhase = false;

// ---------------------------------------------------------
// Buzzer d'alerte (fonctionnement normal, hors démarrage)
// ---------------------------------------------------------
static bool buzzerShouldSound = false;
static unsigned long lastBuzzerCycleStart = 0;
static const unsigned long BUZZER_ALERT_INTERVAL_MS = 5000; // bips toutes les 5s (spec eau/turbidité)
static const unsigned long BUZZER_ALERT_BEEP_MS = 1500;

// ---------------------------------------------------------
// Période de grâce à la reconnexion — Température & pH uniquement
// (spec section 3B : "dès que les capteurs s'activent... les LEDs
// s'allument pendant 6 secondes" avant de repasser en logique normale)
// ---------------------------------------------------------
static const unsigned long SENSOR_ACTIVATION_HOLD_MS = 6000;

static bool tempWasConnected = false;
static unsigned long tempActivationHoldUntil = 0;

static bool phWasConnected = false;
static unsigned long phActivationHoldUntil = 0;

void alarmeInit() {
  pinMode(PIN_LEDgreen,  OUTPUT);
  pinMode(PIN_LEDbleu,   OUTPUT);
  pinMode(PIN_LEDyellow, OUTPUT);
  pinMode(PIN_LEDorange, OUTPUT);
  pinMode(PIN_LEDred,    OUTPUT);
  pinMode(PIN_BUZZER,    OUTPUT);

  digitalWrite(PIN_LEDgreen,  LOW);
  digitalWrite(PIN_LEDbleu,   LOW);
  digitalWrite(PIN_LEDyellow, LOW);
  digitalWrite(PIN_LEDorange, LOW);
  digitalWrite(PIN_LEDred,    LOW);
  digitalWrite(PIN_BUZZER,    LOW);

  analogSetPinAttenuation(PIN_VIN_ADC, ADC_11db); // plage ~0-3.3V en entrée 
  // --- Diagnostic combiné au démarrage ---
  bool brownoutAtBoot = detectBrownoutAtBoot();
  uint32_t vinNowMv = readVinMillivolts();
  bool adcOutOfRangeAtBoot = (vinNowMv < VIN_MIN_MV) || (vinNowMv > VIN_MAX_MV);

  powerAnomalyDetected = brownoutAtBoot || adcOutOfRangeAtBoot;

  if (brownoutAtBoot) {
    Serial.println("[Alarme] Anomalie detectee : reset par brownout (BOD).");
  }
  if (adcOutOfRangeAtBoot) {
    Serial.printf("[Alarme] Anomalie detectee : VIN hors plage au boot (%u mV).\n", vinNowMv);
  }
bootTime = millis();
  startupComplete = false;
  g_alarmState.startupComplete = false;

  Serial.println("[Alarme] Initialisation terminee - sequence de demarrage en cours.");
}

static void applyLedState(uint8_t pin, LedState state) {
  switch (state) {
    case LED_OFF:   digitalWrite(pin, LOW); break;
    case LED_ON:    digitalWrite(pin, HIGH); break;
    case LED_BLINK: digitalWrite(pin, blinkPhase ? HIGH : LOW); break;
  }
}

static void updateBlinkPhase() {
  unsigned long now = millis();
  if (now - lastBlinkToggle >= BLINK_INTERVAL_MS) {
    lastBlinkToggle = now;
    blinkPhase = !blinkPhase;
  }
}

/* -----------------------------------------------------------------*/
// Échantillonnage continu de VIN, non-bloquant, avec moyenne glissante.
// Met à jour g_readings.inputVoltageV et voltageOutOfRangeNow.
/*-----------------------------------------------------------------*/
static void updateVinMonitoring() {
  unsigned long now = millis();
  if (now - lastVinSampleTime < VIN_SAMPLE_INTERVAL_MS) return;
  lastVinSampleTime = now;

  vinSampleBuffer[vinSampleIndex] = readVinMillivolts();
  vinSampleIndex = (vinSampleIndex + 1) % VIN_SMOOTH_SAMPLES;
  if (vinSampleIndex == 0) vinBufferFilled = true;

  uint8_t count = vinBufferFilled ? VIN_SMOOTH_SAMPLES : vinSampleIndex;
  if (count == 0) return;

  uint32_t sum = 0;
  for (uint8_t i = 0; i < count; ++i) sum += vinSampleBuffer[i];
  uint32_t avgMv = sum / count;

  g_readings.inputVoltageV = avgMv / 1000.0f;
  voltageOutOfRangeNow = (avgMv < VIN_MIN_MV) || (avgMv > VIN_MAX_MV);
  g_alarmState.voltageAlert = voltageOutOfRangeNow;
}


/*---------------------------------------------------------------------*/
// Séquence de démarrage : LEDgreen + chenillard + 3 bips buzzer,
// entièrement non-bloquante, pilotée par le temps écoulé depuis boot.
/*---------------------------------------------------------------------*/
static void updateStartupSequence(unsigned long elapsed) {
  // --- LEDgreen : allumage immédiat, clignote 6s si anomalie détectée ---
  if (powerAnomalyDetected) {
    updateBlinkPhase();
    applyLedState(PIN_LEDgreen, LED_BLINK);
  } else {
    applyLedState(PIN_LEDgreen, LED_ON);
  }

  // --- Chenillard : chaque LED de supervision s'allume à son tour et
  //     reste allumée jusqu'à la fin de la phase de démarrage ---
  digitalWrite(PIN_LEDbleu,   elapsed >= 1 * CHENILLARD_STEP_MS ? HIGH : LOW);
  digitalWrite(PIN_LEDyellow, elapsed >= 2 * CHENILLARD_STEP_MS ? HIGH : LOW);
  digitalWrite(PIN_LEDorange, elapsed >= 3 * CHENILLARD_STEP_MS ? HIGH : LOW);
  digitalWrite(PIN_LEDred,    elapsed >= 3 * CHENILLARD_STEP_MS ? HIGH : LOW);

  // --- Buzzer : 3 bips espacés, non-bloquant ---
  unsigned long cycleLength = STARTUP_BEEP_ON_MS + STARTUP_BEEP_OFF_MS;
  unsigned long totalBeepWindow = STARTUP_BEEP_COUNT * cycleLength;

  if (elapsed < totalBeepWindow) {
    unsigned long posInCycle = elapsed % cycleLength;
    digitalWrite(PIN_BUZZER, posInCycle < STARTUP_BEEP_ON_MS ? HIGH : LOW);
  } else {
    digitalWrite(PIN_BUZZER, LOW);
  }
}
/*---------------------------------------------------------------------*/
// Supervision en fonctionnement normal (après la phase de démarrage)
// -----------------------------------------------------------------
static void updateNormalSupervision() {
  unsigned long now = millis();

  // --- Niveau d'eau (LEDbleu) — pas de période de grâce, spec 3A ---
  bool waterActive = g_readings.ultrasonicOk;
  bool waterCritical = waterActive && (g_readings.waterLevelCm < getWaterLevelMinCm());
  g_alarmState.waterLevelAlert = waterCritical;

  if (!waterActive)      applyLedState(PIN_LEDbleu, LED_OFF);
  else if (waterCritical) applyLedState(PIN_LEDbleu, LED_BLINK);
  else                     applyLedState(PIN_LEDbleu, LED_ON);

  // --- Turbidité (LEDyellow) — pas de période de grâce, spec 3A ---
  bool turbidityActive = g_readings.turbidityConnected;
  bool turbidityCritical = turbidityActive && (g_readings.turbidity > getTurbidityMax());
  g_alarmState.turbidityAlert = turbidityCritical;

  if (!turbidityActive)      applyLedState(PIN_LEDyellow, LED_OFF);
  else if (turbidityCritical) applyLedState(PIN_LEDyellow, LED_BLINK);
  else                         applyLedState(PIN_LEDyellow, LED_ON);

  // --- Température (LEDorange) — spec 3B : 6s de grâce à la reconnexion ---
  bool tempActive = g_readings.tempConnected;

  // Détection du front déconnecté -> connecté : démarre la période de grâce.
  if (tempActive && !tempWasConnected) {
    tempActivationHoldUntil = now + SENSOR_ACTIVATION_HOLD_MS;
  }
  tempWasConnected = tempActive;

  bool tempInHold = tempActive && (now < tempActivationHoldUntil);
  bool tempCritical = tempActive && !tempInHold &&
                       (g_readings.temperature < getTempMin() ||
                        g_readings.temperature > getTempMax());
  g_alarmState.tempAlert = tempCritical; // suspendu pendant la période de grâce

  if (!tempActive)       applyLedState(PIN_LEDorange, LED_OFF);
  else if (tempInHold)   applyLedState(PIN_LEDorange, LED_ON);   // grâce : fixe, pas de clignotement
  else if (tempCritical) applyLedState(PIN_LEDorange, LED_BLINK);
  else                    applyLedState(PIN_LEDorange, LED_ON);

  // --- pH (LEDred) — spec 3B : 6s de grâce à la reconnexion ---
  bool phActive = g_readings.phConnected;

  if (phActive && !phWasConnected) {
    phActivationHoldUntil = now + SENSOR_ACTIVATION_HOLD_MS;
  }
  phWasConnected = phActive;

  bool phInHold = phActive && (now < phActivationHoldUntil);
  bool phCritical = phActive && !phInHold &&
                     (g_readings.phValue < getPhMin() ||
                      g_readings.phValue > getPhMax());
  g_alarmState.phAlert = phCritical; // suspendu pendant la période de grâce

  if (!phActive)       applyLedState(PIN_LEDred, LED_OFF);
  else if (phInHold)   applyLedState(PIN_LEDred, LED_ON);   // grâce : fixe, pas de clignotement
  else if (phCritical) applyLedState(PIN_LEDred, LED_BLINK);
  else                  applyLedState(PIN_LEDred, LED_ON);

  // --- LEDgreen : reprend son rôle de supervision alimentation
  //     pendant le fonctionnement normal, pas seulement au boot ---
  applyLedState(PIN_LEDgreen, voltageOutOfRangeNow ? LED_BLINK : LED_ON);

  // --- Buzzer d'alerte : actif si au moins une anomalie critique
  //     (les capteurs en période de grâce ne déclenchent pas le buzzer) ---
  buzzerShouldSound = tempCritical || phCritical || turbidityCritical || waterCritical || voltageOutOfRangeNow;
}

/* -----------------------------------------------------------------*/
// Buzzer non-bloquant en fonctionnement normal : un bip court
// toutes les 5 secondes tant qu'une alerte critique est active.
/* -----------------------------------------------------------------*/
static void updateBuzzer() {
  if (!buzzerShouldSound) {
    digitalWrite(PIN_BUZZER, LOW);
    return;
  }

  unsigned long now = millis();
  unsigned long posInCycle = (now - lastBuzzerCycleStart) % BUZZER_ALERT_INTERVAL_MS;

  if (posInCycle < BUZZER_ALERT_BEEP_MS) {
    digitalWrite(PIN_BUZZER, HIGH);
  } else {
    digitalWrite(PIN_BUZZER, LOW);
  }
}

void alarmeUpdate() {
  unsigned long elapsed = millis() - bootTime;

  updateVinMonitoring(); /* tourne en continu, même pendant le démarrage*/

  if (!startupComplete) {
    updateStartupSequence(elapsed);

    if (elapsed >= STARTUP_DURATION_MS) {
      startupComplete = true;
      g_alarmState.startupComplete = true;

      // Fin du chenillard : on éteint les LEDs de supervision,
      // la logique normale (updateNormalSupervision) prend le relais
      // dès le prochain appel et décidera de leur état réel.
      digitalWrite(PIN_LEDbleu,   LOW);
      digitalWrite(PIN_LEDyellow, LOW);
      digitalWrite(PIN_LEDorange, LOW);
      digitalWrite(PIN_LEDred,    LOW);
      digitalWrite(PIN_BUZZER,    LOW);

      Serial.println("[Alarme] Sequence de demarrage terminee - supervision active.");
    }
    return; // pendant le démarrage, on n'exécute pas la logique normale
  }

  updateBlinkPhase();
  updateNormalSupervision();
  updateBuzzer();
}
