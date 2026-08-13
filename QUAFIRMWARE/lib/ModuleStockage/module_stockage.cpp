#include "module_stockage.h"
#include "pinout.h"
#include "system_state.h"
#include <SD.h>
#include <SPI.h>

static bool sdReady = false;
static unsigned long lastLogTime = 0;
static const unsigned long LOG_INTERVAL_MS = 5000; // journalisation toutes les 5s

static const char* LOG_FILENAME = "/journal.csv";

void stockageInit() {
  // Le bus SPI (MOSI/MISO/SCK) est déjà partagé avec le TFT.
  // SD.begin() utilise ici uniquement la ligne CS dédiée à la carte.
  if (!SD.begin(PIN_SD_CS)) {
    Serial.println("[Stockage] Carte SD absente ou illisible.");
    sdReady = false;
    return;
  }

  sdReady = true;

  // Si le fichier n'existe pas encore, on écrit l'en-tête CSV une seule fois.
  if (!SD.exists(LOG_FILENAME)) {
    File file = SD.open(LOG_FILENAME, FILE_WRITE);
    if (file) {
      file.println("timestamp_ms,temperature,ph,turbidite,niveau_eau_cm,poids_aliment_g,evenement");
      file.close();
    }
  }

  Serial.println("[Stockage] Initialisation terminee.");
}

// -----------------------------------------------------------------
// Écrit une ligne CSV avec les mesures courantes de g_readings.
// -----------------------------------------------------------------
static void writeReadingsLine() {
  if (!sdReady) return;

  File file = SD.open(LOG_FILENAME, FILE_APPEND);
  if (!file) {
    Serial.println("[Stockage] Echec ouverture fichier journal.");
    sdReady = false; // on suppose la carte défaillante, sera retentée plus tard
    return;
  }

  file.printf("%lu,%.2f,%.2f,%.2f,%.2f,%.2f,\n",
              millis(),
              g_readings.temperature,
              g_readings.phValue,
              g_readings.turbidity,
              g_readings.waterLevelCm,
              g_readings.feedWeightG);

  file.close();
}

void stockageUpdate() {
  unsigned long now = millis();
  if (now - lastLogTime < LOG_INTERVAL_MS) return;
  lastLogTime = now;

  writeReadingsLine();

  // TODO (à activer une fois ModuleCommunication prêt) :
  // si le réseau est indisponible, marquer cette ligne comme "à synchroniser"
  // plutôt que de simplement journaliser localement.
}

void stockageLogEvent(const char* eventLabel) {
  if (!sdReady) return;

  File file = SD.open(LOG_FILENAME, FILE_APPEND);
  if (!file) return;

  file.printf("%lu,,,,,,%s\n", millis(), eventLabel);
  file.close();
}

bool stockageIsReady() {
  return sdReady;
}