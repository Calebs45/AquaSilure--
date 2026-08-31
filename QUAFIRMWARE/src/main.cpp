#include <Arduino.h>
#include "system_state.h"
#include "module_configuration.h"
#include "module_acquisition.h"
#include "module_stockage.h"
#include "module_alarme.h"
#include "module_affichage.h"
#include "module_nourrissage.h"
#include "module_communication.h"
 
 
SensorReadings g_readings;
// g_alarmState est défini dans module_alarme.cpp
 
void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println("QUAFIRMWARE - demarrage");
  esp_reset_reason_t raison = esp_reset_reason();
Serial.printf("Raison du dernier reset : %d ", raison);
if (raison == ESP_RST_BROWNOUT) {
  Serial.println("(BROWNOUT confirmé - chute de tension)");
} else if (raison == ESP_RST_POWERON) {
  Serial.println("(démarrage normal, pas de reset)");
} else {
  Serial.println("(autre cause)");
}
  configurationInit();
  acquisitionInit();
  affichageInit();
  stockageInit();
  alarmeInit();          // <-- démarre le chrono du buzzer (bootTime = millis())
  nourrissageInit();
  communicationInit();   // <-- appelé APRÈS, peut bloquer plusieurs secondes
}
 
void loop() {
  configurationUpdate();
  acquisitionUpdate();
  stockageUpdate();
  alarmeUpdate();
  affichageUpdate();
  nourrissageUpdate();
  communicationUpdate();
 
  //test de la celule de nourrisage.
  static bool testTriggered = false;
  if (!testTriggered && millis() > 7000) {
    testTriggered = true;
    nourrissageRequestManualFeed();
  }
 
  // Affichage temporaire de controle dans le moniteur serie.
  static unsigned long lastPrint = 0;
    if (millis() - lastPrint >= 2000) {
      lastPrint = millis();
      Serial.printf(
        "Temp: %.2f C (connecte: %d)\n | Distance eau: %.2f cm | "
        "Niveau eau: %.2f cm (ok: %d) \n| pH: %.2f | Turbidite: %.1f %% |\n"
        "Poids nourriture: %.2f g\n || SD: %d\n", 
      g_readings.temperature, g_readings.tempConnected,
      g_readings.waterSurfaceDistanceCm, g_readings.waterLevelCm,
      g_readings.ultrasonicOk, g_readings.phValue,
      g_readings.turbidity, g_readings.feedWeightG,
   stockageIsReady() ? 1 : 0);
  }
 
}
