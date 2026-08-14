#ifndef MODULE_CONFIGURATION_H
#define MODULE_CONFIGURATION_H

#include <Arduino.h>

// ---------- Cycle de vie du module ----------
void configurationInit();
void configurationUpdate();

// ---------- Accesseurs Wi-Fi ----------
const char* getWifiSSID();
const char* getWifiPassword();

// ---------- Accesseurs seuils critiques ----------
float getTempMin();
float getTempMax();
float getPhMin();
float getPhMax();
float getWaterLevelMinCm();
float getBasinHeightCm();
float getTurbidityMax();

// ---------- Accesseurs horaires de nourrissage ----------
// Nombre d'horaires programmés
int getFeedingTimesCount();
// Retourne l'heure programmée à l'index donné (format 24h, ex. 8 = 8h00)
int getFeedingHour(int index);
int getFeedingMinute(int index);


// ---------- RTC DS1307 ----------
// Indique si le RTC a été détecté sur le bus I2C au démarrage.
bool isRtcAvailable();
 
// Lit l'heure courante depuis le RTC (heures/minutes/secondes, 24h).
// Ne fait rien si le RTC est absent (valeurs laissées inchangées par l'appelant).
void getCurrentTime(uint8_t &hour, uint8_t &minute, uint8_t &second);

#endif
