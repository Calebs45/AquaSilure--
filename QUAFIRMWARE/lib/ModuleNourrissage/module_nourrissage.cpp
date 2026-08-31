#include "module_nourrissage.h"
#include "module_configuration.h"
#include "module_stockage.h"
#include "pinout.h"
#include <ESP32Servo.h>

static Servo feederServo;

// ---------------------------------------------------------
// Angles de la trappe
// ---------------------------------------------------------
static const int ANGLE_CLOSED = 0;
static const int ANGLE_OPEN   = 90;

// ---------------------------------------------------------
// Bouton poussoir manuel (GPIO39/VN, pull-down externe)
// ---------------------------------------------------------
static const unsigned long BUTTON_DEBOUNCE_MS = 50;
static bool lastButtonRawState = false;
static bool buttonStableState = false;/* Constante de déclaration de l'état stable du botton*/
static unsigned long lastButtonChangeTime = 0;

static bool manualTriggerRequested = false;

// ---------------------------------------------------------
// Soft-start : on ne saute jamais directement d'un angle à
// l'autre. On avance par petits pas, espacés dans le temps,
// pour limiter l'appel de courant instantané du servo.
// ---------------------------------------------------------
static const int SOFT_STEP_DEGREES = 2;
static const unsigned long SOFT_STEP_INTERVAL_MS = 20; // ~900ms pour 0->90°

// ---------------------------------------------------------
// Machine à états de la séquence de distribution
// ---------------------------------------------------------
enum FeedingState { FEED_IDLE, FEED_OPENING, FEED_HOLD_OPEN, FEED_CLOSING };

static FeedingState state = FEED_IDLE;
static int currentAngle = ANGLE_CLOSED;
static unsigned long lastStepTime = 0;
static unsigned long holdStartTime = 0;
static const unsigned long HOLD_OPEN_DURATION_MS = 3000; // trappe ouverte 3s

// ---------------------------------------------------------
// Anti-répétition : mémorise la dernière minute déclenchée
// pour ne tirer qu'une seule fois par créneau programmé,
// même si loop() repasse plusieurs fois dans la même minute.
// ---------------------------------------------------------
static int lastTriggeredHour = -1;
static int lastTriggeredMinute = -1;

/* Implémentation locale : utilisée par le bouton et par d'autres modules*/
static void nourrissageRequestManualFeedLocal() {
  manualTriggerRequested = true;
}

// Implémentation publique : disponible pour les autres modules
void nourrissageRequestManualFeed() {
  nourrissageRequestManualFeedLocal();
}

void nourrissageInit() {
  pinMode(PIN_MANUAL_FEED_BUTTON, INPUT); // pas de pull interne sur GPIO34-39

  feederServo.setPeriodHertz(50);
  feederServo.attach(PIN_SERVO, 500, 2400);
  feederServo.write(ANGLE_CLOSED);
  currentAngle = ANGLE_CLOSED;
  state = FEED_IDLE;

  Serial.println("[Nourrissage] Initialisation terminee - trappe fermee.");
}

// -----------------------------------------------------------------
// Lecture du bouton avec anti-rebond logiciel. Déclenche une
// distribution manuelle sur le front montant (appui), jamais en
// continu tant que le bouton reste maintenu.
// -----------------------------------------------------------------
static void updateManualButton() {
  bool raw = digitalRead(PIN_MANUAL_FEED_BUTTON) == HIGH;
  unsigned long now = millis();

  if (raw != lastButtonRawState) {
    lastButtonChangeTime = now;
    lastButtonRawState = raw;
  }

  if ((now - lastButtonChangeTime) >= BUTTON_DEBOUNCE_MS && raw != buttonStableState) {
    buttonStableState = raw;
    if (buttonStableState) {
      nourrissageRequestManualFeedLocal();
      Serial.println("[Nourrissage] Bouton manuel presse.");
    }
  }
}

// -----------------------------------------------------------------
// Déplace progressivement le servo vers targetAngle, un pas à la
// fois. Retourne true quand la cible est atteinte.
// -----------------------------------------------------------------
static bool softMoveTo(int targetAngle) {
  unsigned long now = millis();
  if (now - lastStepTime < SOFT_STEP_INTERVAL_MS) return false;
  lastStepTime = now;

  if (currentAngle == targetAngle) return true;

  if (currentAngle < targetAngle) {
    currentAngle = min(currentAngle + SOFT_STEP_DEGREES, targetAngle);
  } else {
    currentAngle = max(currentAngle - SOFT_STEP_DEGREES, targetAngle);
  }

  feederServo.write(currentAngle);
  return (currentAngle == targetAngle);
}

// -----------------------------------------------------------------
// Vérifie si l'heure courante correspond à un horaire programmé,
// et démarre la séquence de distribution si c'est le cas.
// -----------------------------------------------------------------
static void checkSchedule() {
  if (state != FEED_IDLE) return; // une distribution est déjà en cours

  if (manualTriggerRequested) {
    manualTriggerRequested = false;
    state = FEED_OPENING;
    Serial.println("[Nourrissage] Declenchement MANUEL (bouton).");
    stockageLogEvent("Distribution manuelle (bouton)");
    return;
  }

  if (!isRtcAvailable()) return;       // pas d'heure fiable -> pas de déclenchement

  uint8_t h, m, s;
  getCurrentTime(h, m, s);

  int count = getFeedingTimesCount();
  for (int i = 0; i < count; ++i) {
    if (h == getFeedingHour(i) && m == getFeedingMinute(i)) {
      // Évite de re-déclencher plusieurs fois dans la même minute
      if (lastTriggeredHour == h && lastTriggeredMinute == m) return;

      lastTriggeredHour = h;
      lastTriggeredMinute = m;
      state = FEED_OPENING;

      Serial.printf("[Nourrissage] Declenchement programme a %02u:%02u.\n", h, m);
      stockageLogEvent("Distribution nourriture demarree");
      return;
    }
  }
}

void nourrissageUpdate() {
  updateManualButton();
  checkSchedule();

  switch (state) {
    case FEED_IDLE:
      // rien à faire, en attente du prochain créneau
      break;

    case FEED_OPENING:
      if (softMoveTo(ANGLE_OPEN)) {
        state = FEED_HOLD_OPEN;
        holdStartTime = millis();
      }
      break;

    case FEED_HOLD_OPEN:
      if (millis() - holdStartTime >= HOLD_OPEN_DURATION_MS) {
        state = FEED_CLOSING;
      }
      break;

    case FEED_CLOSING:
      // Fermeture immédiate — contrairement à l'ouverture, pas de soft-start ici.
      feederServo.write(ANGLE_CLOSED);
      currentAngle = ANGLE_CLOSED;
      state = FEED_IDLE;
      Serial.println("[Nourrissage] Distribution terminee - trappe fermee (immediat).");
      stockageLogEvent("Distribution nourriture terminee");
      break;
  }
}