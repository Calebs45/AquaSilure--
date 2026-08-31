#include "module_communication.h"
#include "module_configuration.h"
#include "module_nourrissage.h"
#include "system_state.h"
#include <WiFi.h>
#include <time.h>

// -------------------------------------------------------
// État interne du module
// -------------------------------------------------------
static WiFiConnectionState wifiState = WIFI_DISCONNECTED;
static unsigned long lastDataSendTime = 0;
static const unsigned long DATA_SEND_INTERVAL_MS = 10000; // Envoyer données toutes les 10s

static const char* BACKEND_SERVER = "192.168.1.100";  // TODO: mettre l'adresse IP réelle du serveur
static const uint16_t BACKEND_PORT = 8080;             // TODO: mettre le port réel
static const char* API_KEY = "TODO_API_KEY";           // TODO: clé API réelle

// -------------------------------------------------------
// Initialisation du module communication
// -------------------------------------------------------
void communicationInit() {
  Serial.println("[Communication] Initialisation...");

  // Désactiver les modes d'économie d'énergie Wi-Fi pour la stabilité
  WiFi.setAutoConnect(true);
  WiFi.setAutoReconnect(true);
  WiFi.mode(WIFI_STA);

  // Connexion Wi-Fi
  const char* ssid = getWifiSSID();
  const char* password = getWifiPassword();

  if (ssid == NULL || strlen(ssid) == 0 || strcmp(ssid, "TODO_SSID") == 0) {
    Serial.println("[Communication] ERREUR : Wi-Fi SSID non configuré !");
    wifiState = WIFI_ERROR;
    return;
  }

  Serial.printf("[Communication] Connexion Wi-Fi à '%s'...\n", ssid);
  WiFi.begin(ssid, password); // non-bloquant : la connexion se fait en arrière-plan
  wifiState = WIFI_CONNECTING;

  // La détection de la connexion effective se fait de façon non-bloquante
  // dans communicationUpdate() (déjà appelé à chaque tour de loop()).
  // Retirer le blocage while/delay() précédent évite de figer tout le setup()
  // jusqu'à 10 secondes, ce qui retardait entre autres la séquence de démarrage
  // du buzzer/LEDs gérée par ModuleAlarme.
}

// -------------------------------------------------------
// Mise à jour du module communication
// -------------------------------------------------------
void communicationUpdate() {
  // Vérifier la connexion Wi-Fi
  if (WiFi.status() == WL_CONNECTED) {
    if (wifiState != WIFI_CONNECTED) {
      wifiState = WIFI_CONNECTED;
      Serial.printf("[Communication] Wi-Fi connecté ! IP : %s\n", WiFi.localIP().toString().c_str());
      communicationSyncTime(); // déclenché une seule fois, au moment réel de la connexion
    }
  } else {
    if (wifiState == WIFI_CONNECTED) {
      wifiState = WIFI_DISCONNECTED;
      Serial.println("[Communication] Wi-Fi déconnecté");
    }
  }

  // Envoyer les données capteur périodiquement
  unsigned long now = millis();
  if (now - lastDataSendTime >= DATA_SEND_INTERVAL_MS && wifiState == WIFI_CONNECTED) {
    lastDataSendTime = now;
    communicationSendSensorData();
  }

  // Traiter les commandes reçues du serveur
  communicationProcessIncomingCommands();
}

// -------------------------------------------------------
// Récupérer l'état de la connexion Wi-Fi
// -------------------------------------------------------
WiFiConnectionState communicationGetWiFiState() {
  return wifiState;
}

// -------------------------------------------------------
// Récupérer le SSID connecté
// -------------------------------------------------------
const char* communicationGetWiFiSSID() {
  // Le buffer statique évite un pointeur pendant : WiFi.SSID() retourne un
  // String temporaire ; appeler .c_str() dessus renverrait un pointeur vers
  // une mémoire déjà libérée dès la fin de cette fonction.
  static char ssidBuffer[33]; // 32 caractères max pour un SSID + terminateur

  if (wifiState == WIFI_CONNECTED) {
    WiFi.SSID().toCharArray(ssidBuffer, sizeof(ssidBuffer));
    return ssidBuffer;
  }
  return "N/A";
}

// -------------------------------------------------------
// Vérifier si l'appareil est connecté au backend
// -------------------------------------------------------
bool communicationIsConnected() {
  return wifiState == WIFI_CONNECTED;
}

// -------------------------------------------------------
// Envoyer les données capteurs au serveur backend
// -------------------------------------------------------
void communicationSendSensorData() {
  if (wifiState != WIFI_CONNECTED) {
    Serial.println("[Communication] Impossible d'envoyer : Wi-Fi non connecté");
    return;
  }

  // TODO: Implémenter la sérialisation JSON et l'envoi HTTP POST
  // Format suggéré :
  // {
  //   "api_key": "...",
  //   "timestamp": 1692086400,
  //   "temperature": 24.5,
  //   "temp_ok": true,
  //   "ph": 7.2,
  //   "ph_ok": true,
  //   "turbidity": 45.3,
  //   "turbidity_ok": true,
  //   "water_level_cm": 80.5,
  //   "water_level_ok": true,
  //   "feed_weight_g": 2450.0,
  //   "feed_weight_ok": true,
  //   "voltage_v": 24.8,
  //   "alarms": {
  //     "temp": false,
  //     "ph": false,
  //     "turbidity": false,
  //     "water_level": false,
  //     "voltage": false
  //   }
  // }

  Serial.println("[Communication] Envoi des données capteurs (TODO: implémenter HTTP POST)");
}

// -------------------------------------------------------
// Envoyer une notification d'alarme
// -------------------------------------------------------
void communicationSendAlarmNotification(const char* alarmType, const char* message) {
  if (wifiState != WIFI_CONNECTED) {
    Serial.println("[Communication] Impossible d'envoyer alerte : Wi-Fi non connecté");
    return;
  }  

  // TODO: Implémenter l'envoi d'alerte en priorité (HTTP POST urgent ou WebSocket)
  Serial.printf("[Communication] Alerte '%s' : %s (TODO: envoyer au serveur)\n", alarmType, message);
}

// -------------------------------------------------------
// Traiter les commandes reçues du serveur
// -------------------------------------------------------
void communicationProcessIncomingCommands() {
  if (wifiState != WIFI_CONNECTED) {
    return;
  }

  // TODO: Implémenter :
  // 1. Écoute sur un port TCP ou WebSocket
  // 2. Parsing JSON des commandes
  // 3. Exécution des actions (reconfiguration, nourrissage manuel, etc.)
  // 4. Validation de la clé API
}

// -------------------------------------------------------
// Reconfiguration distante des seuils
// -------------------------------------------------------
bool communicationSetThreshold(const char* paramName, float value) {
  // TODO: Implémenter la mise à jour des seuils via module_configuration
  // Exemples : "temp_min", "temp_max", "ph_min", "ph_max", etc.
  Serial.printf("[Communication] Demande de modification '%s' = %.2f (TODO: implémenter)\n", paramName, value);
  return false;
}

// -------------------------------------------------------
// Configurer les horaires de nourrissage à distance
// -------------------------------------------------------
bool communicationSetFeedingTime(uint8_t hour, uint8_t minute) {
  // TODO: Intégrer avec module_configuration pour ajouter/modifier un horaire
  Serial.printf("[Communication] Demande de nourrissage à %02u:%02u (TODO: implémenter)\n", hour, minute);
  return false;
}

// -------------------------------------------------------
// Déclencher un nourrissage manuel à distance
// -------------------------------------------------------
bool communicationTriggerManualFeed() {
  Serial.println("[Communication] Déclenchement nourrissage manuel (à distance)");
  nourrissageRequestManualFeed();
  return true;
}

// -------------------------------------------------------
// Synchroniser l'heure via NTP ou serveur
// -------------------------------------------------------
bool communicationSyncTime() {
  // TODO: Implémenter la synchronisation NTP ou HTTP header
  // Exemple avec NTP :
  // configTime(0, 0, "pool.ntp.org", "time.nist.gov");
  // ou récupérer du serveur backend

  Serial.println("[Communication] Synchronisation horaire (TODO: implémenter NTP/serveur)");
  return false;
}
