#ifndef SYSTEM_STATE_H
#define SYSTEM_STATE_H

struct SensorReadings {
  float temperature = 0.0;
  bool  tempConnected = false;

  float phValue = 0.0;
  bool  phConnected = false;

  float turbidity = 0.0;
  bool  turbidityConnected = false;

  float waterSurfaceDistanceCm = 0.0;
  float waterLevelCm = 0.0;
  bool  ultrasonicOk = false;

  float feedWeightG = 0.0;
  bool  hx711Connected = false;
};

extern SensorReadings g_readings;

#endif
