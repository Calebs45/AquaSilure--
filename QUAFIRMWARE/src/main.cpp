#include <Arduino.h>
#include "system_state.h"
#include "module_configuration.h"
#include "module_acquisition.h"

SensorReadings g_readings;

void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println("QUAFIRMWARE - demarrage");

  configurationInit();
  acquisitionInit();
}

void loop() {
  configurationUpdate();
  acquisitionUpdate();

  // Affichage temporaire de controle dans le moniteur serie.
  static unsigned long lastPrint = 0;
  if (millis() - lastPrint >= 2000) {
    lastPrint = millis();
    Serial.printf(
      "Temp: %.2f C (connecte: %d) | Distance eau: %.2f cm | "
      "Niveau eau: %.2f cm (ok: %d) | pH: %.2f | Turbidite: %.1f %% | "
      "Poids nourriture: %.2f g\n",
      g_readings.temperature, g_readings.tempConnected,
      g_readings.waterSurfaceDistanceCm, g_readings.waterLevelCm,
      g_readings.ultrasonicOk, g_readings.phValue,
      g_readings.turbidity, g_readings.feedWeightG);
  }
}
