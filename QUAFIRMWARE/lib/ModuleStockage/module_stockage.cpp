#include "module_stockage.h"
#include "pinout.h"
#include "system_state.h"
#include <SD.h>
#include <SPI.h>

static bool sdReady = false;
static unsigned long lastLogTime = 0;
static const unsigned long LOG_INTERVAL_MS = 120000; // Journalisation toutes les 2 minutes

// Chemin d'accès et nom du fichier CSV à la racine de la carte SD
static const char* LOG_FILENAME = "/journal.csv"; 

static uint64_t sdTotalBytes = 0;

void stockageInit() {

  // 1. Configurer la broche CS en sortie et la désactiver par défaut (HIGH)
  pinMode(PIN_SD_CS, OUTPUT);
  digitalWrite(PIN_SD_CS, HIGH);
  
  // Initialisation du bus SD avec le pin CS dédié
  if (!SD.begin(PIN_SD_CS)) {
    Serial.println("[Stockage] Carte SD absente ou illisible.");
    sdReady = false;
    return;
  }

  sdReady = true;
  sdTotalBytes = SD.cardSize();

  Serial.printf("[Stockage] Carte SD detectee : %llu Mo.\n",
                sdTotalBytes / (1024ULL * 1024ULL));

  // Création de l'en-tête CSV si le fichier n'existe pas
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
    sdReady = false; // Carte déconnectée ou défaillante
    return;
  }

  // Inscription des 5 valeurs de capteurs (colonne événement laissée vide)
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
}

void stockageLogEvent(const char* eventLabel) {
  if (!sdReady) return;

  File file = SD.open(LOG_FILENAME, FILE_APPEND);
  if (!file) return;

  // Enregistrement d'un événement système (les colonnes capteurs restent vides)
  file.printf("%lu,,,,,,%s\n", millis(), eventLabel);
  file.close();
}

bool stockageIsReady() {
  return sdReady;
}

uint32_t stockageGetTotalMB() {
  return sdReady ? static_cast<uint32_t>(sdTotalBytes / (1024ULL * 1024ULL)) : 0;
}

uint32_t stockageGetUsedMB() {
  return sdReady ? static_cast<uint32_t>(SD.usedBytes() / (1024ULL * 1024ULL)) : 0;
}