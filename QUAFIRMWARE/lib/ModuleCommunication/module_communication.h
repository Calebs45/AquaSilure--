#ifndef MODULE_COMMUNICATION_H
#define MODULE_COMMUNICATION_H

#include <stdint.h>

// -------------------------------------------------------
// États de connexion Wi-Fi
// -------------------------------------------------------
enum WiFiConnectionState {
  WIFI_DISCONNECTED,
  WIFI_CONNECTING,
  WIFI_CONNECTED,
  WIFI_ERROR
};

// -------------------------------------------------------
// Initialisation et mise à jour du module communication
// -------------------------------------------------------
void communicationInit();
void communicationUpdate();

// -------------------------------------------------------
// Gestion Wi-Fi
// -------------------------------------------------------
WiFiConnectionState communicationGetWiFiState();
const char* communicationGetWiFiSSID();
bool communicationIsConnected();

// -------------------------------------------------------
// Envoi de données vers le backend
// -------------------------------------------------------
void communicationSendSensorData();
void communicationSendAlarmNotification(const char* alarmType, const char* message);

// -------------------------------------------------------
// Gestion des commandes reçues du serveur
// (à appeler depuis le loop principal)
// -------------------------------------------------------
void communicationProcessIncomingCommands();

// -------------------------------------------------------
// Configuration distante
// -------------------------------------------------------
bool communicationSetThreshold(const char* paramName, float value);
bool communicationSetFeedingTime(uint8_t hour, uint8_t minute);
bool communicationTriggerManualFeed();
bool communicationSyncTime();

#endif
