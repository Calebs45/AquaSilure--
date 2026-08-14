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
// Valeur provisoire : elle devra être remplacée automatiquement par la hauteur réelle
// reçue du backend lors de l'association de la station.
static const float BASIN_HEIGHT_CM = 100.0;

// ---------------------------------------------------------
// Horaires de nourrissage — exemple : 3 repas/jour
// ---------------------------------------------------------
static const int FEEDING_COUNT = 3;
static const int FEEDING_HOURS[FEEDING_COUNT]   = {8, 13, 18};
static const int FEEDING_MINUTES[FEEDING_COUNT] = {0, 0, 0};


// ---------------------------------------------------------
// RTC DS1307 — accès direct par registres I2C (pas de lib externe)
// ---------------------------------------------------------
static const uint8_t DS1307_ADDR = 0x68;
static bool rtcPresent = false;
 
static uint8_t bcdToDec(uint8_t bcd) { return static_cast<uint8_t>((bcd / 16) * 10 + (bcd % 16)); }
static uint8_t decToBcd(uint8_t dec) { return static_cast<uint8_t>((dec / 10) * 16 + (dec % 10)); }
 
// Écrit l'heure (24h) dans les registres 0x00-0x02 du DS1307.
// Le bit 7 du registre secondes (CH, Clock Halt) est mis à 0 pour démarrer l'oscillateur.
static void rtcSetTime(uint8_t hour, uint8_t minute, uint8_t second) {
  Wire.beginTransmission(DS1307_ADDR);
  Wire.write(0x00);
  Wire.write(decToBcd(second) & 0x7F); // bit CH = 0 -> oscillateur actif
  Wire.write(decToBcd(minute));
  Wire.write(decToBcd(hour));          // bit 6 = 0 -> mode 24h
  Wire.endTransmission();
}
 
// Règle le RTC sur l'heure de compilation du firmware (__TIME__ = "HH:MM:SS").
// Utilisé uniquement en secours si le RTC n'a jamais été initialisé.
static void rtcApplyCompileTimeFallback() {
  int hh = (__TIME__[0] - '0') * 10 + (__TIME__[1] - '0');
  int mm = (__TIME__[3] - '0') * 10 + (__TIME__[4] - '0');
  int ss = (__TIME__[6] - '0') * 10 + (__TIME__[7] - '0');
  rtcSetTime(static_cast<uint8_t>(hh), static_cast<uint8_t>(mm), static_cast<uint8_t>(ss));
  Serial.printf("[Configuration] RTC regle sur l'heure de compilation : %02d:%02d:%02d\n", hh, mm, ss);
}


void configurationInit() {
  Wire.begin(PIN_RTC_SDA, PIN_RTC_SCL);
 
  Wire.beginTransmission(DS1307_ADDR);
  rtcPresent = (Wire.endTransmission() == 0);
 
  if (!rtcPresent) {
    Serial.println("[Configuration] RTC absent.");
  } else {
    // Lecture du registre secondes pour vérifier le bit CH (Clock Halt).
    // CH=1 signifie que l'oscillateur n'a jamais tourné (RTC neuf ou pile morte) :
    // l'heure stockée n'a aucune signification, il faut l'initialiser.
    Wire.beginTransmission(DS1307_ADDR);
    Wire.write(0x00);
    Wire.endTransmission();
    Wire.requestFrom(DS1307_ADDR, static_cast<uint8_t>(1));
    uint8_t secReg = Wire.read();
    bool clockHalted = secReg & 0x80;
 
    if (clockHalted) {
      Serial.println("[Configuration] RTC jamais initialise (oscillateur arrete).");
      rtcApplyCompileTimeFallback();
    } else {
      Serial.println("[Configuration] RTC detecte et deja en fonctionnement.");
    }
  }
 
  Serial.println("[Configuration] Initialisation terminee.");
}
 
void configurationUpdate() {
  // Rien à faire en continu pour l'instant : configuration statique.
  // Ce point d'entrée existe pour une évolution future
  // (ex. reconfiguration à distance depuis le Dashboard).
}
 
bool isRtcAvailable() { return rtcPresent; }
 
void getCurrentTime(uint8_t &hour, uint8_t &minute, uint8_t &second) {
  if (!rtcPresent) return; // laisse les valeurs de l'appelant inchangées
 
  Wire.beginTransmission(DS1307_ADDR);
  Wire.write(0x00);
  Wire.endTransmission();
  Wire.requestFrom(DS1307_ADDR, static_cast<uint8_t>(3));
 
  if (Wire.available() < 3) return;
 
  uint8_t secReg  = Wire.read();
  uint8_t minReg  = Wire.read();
  uint8_t hourReg = Wire.read();
 
  second = bcdToDec(secReg & 0x7F);
  minute = bcdToDec(minReg & 0x7F);
  hour   = bcdToDec(hourReg & 0x3F); // masque le bit de mode 12h/24h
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
