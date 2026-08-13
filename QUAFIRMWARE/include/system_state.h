#ifndef SYSTEM_STATE_H
#define SYSTEM_STATE_H

struct SensorReadings {
  float inputVoltageV = 0.0;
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

struct AlarmState {
  bool startupComplete = false;

  bool tempAlert = false;
  bool phAlert = false;
  bool turbidityAlert = false;
  bool waterLevelAlert = false;
  bool voltageAlert = false;
};

extern AlarmState g_alarmState;

#endif
