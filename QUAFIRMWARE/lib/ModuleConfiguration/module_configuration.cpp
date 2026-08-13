#include "module_configuration.h"
#include "pinout.h"
#include <Wire.h>

// ---------------------------------------------------------
// Wi-Fi — À REMPLACER par vos identifiants réels avant tout
// test de communication réseau (module_communication)
// ---------------------------------------------------------
static const char* WIFI_SSID     = "TODO_SSID";
static const char* WIFI_PASSWORD = "TODO_PASSWORD";

// ---------------------------------------------------------
// Seuils critiques — valeurs de départ, à ajuster avec
// l'équipe selon les besoins réels du silure africain
// ---------------------------------------------------------
static const float TEMP_MIN = 24.0;
static const float TEMP_MAX = 30.0;
static const float PH_MIN   = 6.5;
static const float PH_MAX   = 8.5;
static const float WATER_LEVEL_MIN_CM = 10.0; 
static const float TURBIDITY_MAX = 70.0; // TODO : à valider avec l'équipe / valeur empirique
// seuil bas critique
// Valeur provisoire : elle devra être remplacée par la hauteur réelle
// reçue du backend lors de l'association de la station.
static const float BASIN_HEIGHT_CM = 100.0;

// ---------------------------------------------------------
// Horaires de nourrissage — exemple : 3 repas/jour
// ---------------------------------------------------------
static const int FEEDING_COUNT = 3;
static const int FEEDING_HOURS[FEEDING_COUNT]   = {8, 13, 18};
static const int FEEDING_MINUTES[FEEDING_COUNT] = {0, 0, 0};

void configurationInit() {
  Wire.begin(PIN_RTC_SDA, PIN_RTC_SCL);
  Wire.beginTransmission(0x68);
  if (Wire.endTransmission() != 0) {
    Serial.println("[Configuration] RTC absent.");
  }

  Serial.println("[Configuration] Initialisation terminee.");
}

void configurationUpdate() {
  // Rien à faire en continu pour l'instant : configuration statique.
  // Ce point d'entrée existe pour une évolution future
  // (ex. reconfiguration à distance depuis le Dashboard).
}

const char* getWifiSSID()     { return WIFI_SSID; }
const char* getWifiPassword() { return WIFI_PASSWORD; }

float getTempMin()          { return TEMP_MIN; }
float getTempMax()          { return TEMP_MAX; }
float getPhMin()            { return PH_MIN; }
float getPhMax ()            { return PH_MAX; }
float getWaterLevelMinCm()  { return WATER_LEVEL_MIN_CM; }
float getBasinHeightCm()    { return BASIN_HEIGHT_CM; }
float getTurbidityMax()     { return TURBIDITY_MAX; }

int getFeedingTimesCount()          { return FEEDING_COUNT; }
int getFeedingHour(int index)       { return FEEDING_HOURS[index]; }
int getFeedingMinute(int index)     { return FEEDING_MINUTES[index]; }
