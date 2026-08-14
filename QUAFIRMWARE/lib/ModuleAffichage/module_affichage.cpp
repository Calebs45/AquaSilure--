#include "module_affichage.h"
#include "system_state.h"
#include "module_configuration.h"
#include "module_stockage.h"
#include <TFT_eSPI.h>

static TFT_eSPI tft = TFT_eSPI();

// ---------------------------------------------------------
// Rafraîchissement non-bloquant : on ne redessine pas à
// chaque cycle, seulement toutes les REFRESH_INTERVAL_MS.
// ---------------------------------------------------------
static unsigned long lastRefreshTime = 0;
static const unsigned long REFRESH_INTERVAL_MS = 500;

// ---------------------------------------------------------
// Mise en page — calculée dynamiquement dans affichageInit()
// à partir des dimensions réelles de l'écran (tft.width() /
// tft.height()), pour rester valide aussi bien en simulation
// (240x320) qu'en matériel réel (128x128).
// ---------------------------------------------------------
static const uint8_t DATA_ROW_COUNT = 8; // temp, pH, turbidité, eau, aliment, VIN, heure, SD

static int labelX;
static int valueX;
static int rowHeight;
static int rowY[DATA_ROW_COUNT];
static uint8_t activeFont;      // 1 (GLCD compact) ou 2 (16px)
static int valueClearWidth;     // largeur de la zone à effacer avant redessin

static int alertY;
static int alertIconSize;
static int alertSpacing;

enum RowIndex {
  ROW_TEMP = 0,
  ROW_PH,
  ROW_TURB,
  ROW_WATER,
  ROW_FEED,
  ROW_VOLT,
  ROW_TIME,
  ROW_SD
};

static void computeLayout() {
  const int screenW = tft.width();
  const int screenH = tft.height();

  int alertAreaHeight = screenH * 0.18f;
  if (alertAreaHeight < 20) alertAreaHeight = 20;

  int dataAreaHeight = screenH - alertAreaHeight;
  rowHeight = dataAreaHeight / DATA_ROW_COUNT;

  labelX = 4;
  valueX = static_cast<int>(screenW * 0.55f);
  valueClearWidth = screenW - valueX - 4;

  for (uint8_t i = 0; i < DATA_ROW_COUNT; ++i) {
    rowY[i] = 2 + i * rowHeight;
  }

  alertY = screenH - alertAreaHeight + 4;
  alertIconSize = alertAreaHeight - 8;
  if (alertIconSize < 6) alertIconSize = 6;
  alertSpacing = screenW / 5;

  activeFont = (screenW >= 200) ? 2 : 1;
}

static const char* rowLabel(RowIndex row) {
  switch (row) {
    case ROW_TEMP:   return "Temp";
    case ROW_PH:     return "pH";
    case ROW_TURB:   return "Turbidite";
    case ROW_WATER:  return "Niveau eau";
    case ROW_FEED:   return "Aliment";
    case ROW_VOLT:   return "VIN";
    case ROW_TIME:   return "Heure";
    case ROW_SD:     return "Stockage SD";
  }
  return "";
}

void affichageInit() {
  tft.init();
  tft.setRotation(1); // paysage
  computeLayout();

  tft.fillScreen(TFT_BLACK);
  tft.setTextDatum(TL_DATUM);
  tft.setTextFont(activeFont);
  tft.setTextColor(TFT_WHITE, TFT_BLACK);

  for (uint8_t i = 0; i < DATA_ROW_COUNT; ++i) {
    tft.drawString(rowLabel(static_cast<RowIndex>(i)), labelX, rowY[i]);
  }

  Serial.printf("[Affichage] Initialisation terminee. Ecran %dx%d, police %d.\n",
                tft.width(), tft.height(), activeFont);
}

static void drawValue(RowIndex row, const String& text, uint16_t color) {
  int y = rowY[row];
  tft.fillRect(valueX, y, valueClearWidth, rowHeight - 2, TFT_BLACK);
  tft.setTextColor(color, TFT_BLACK);
  tft.setTextFont(activeFont);
  tft.drawString(text, valueX, y);
}

static void updateReadings() {
  if (g_readings.tempConnected) {
    drawValue(ROW_TEMP, String(g_readings.temperature, 1) + "C", TFT_WHITE);
  } else {
    drawValue(ROW_TEMP, "--- déconnecté", TFT_DARKGREY);
  }

  if (g_readings.phConnected) {
    drawValue(ROW_PH, String(g_readings.phValue, 2), TFT_WHITE);
  } else {
    drawValue(ROW_PH, "--- déconnecté", TFT_DARKGREY);
  }

  if (g_readings.turbidityConnected) {
    drawValue(ROW_TURB, String(g_readings.turbidity, 1) + "%", TFT_WHITE);
  } else {
    drawValue(ROW_TURB, "--- déconnecté", TFT_DARKGREY);
  }

  if (g_readings.ultrasonicOk) {
    drawValue(ROW_WATER, String(g_readings.waterLevelCm, 1) + "cm", TFT_WHITE);
  } else {
    drawValue(ROW_WATER, "--- deconnecté", TFT_DARKGREY);
  }

  if (g_readings.hx711Connected) {
    drawValue(ROW_FEED, String(g_readings.feedWeightG, 1) + "g", TFT_WHITE);
  } else {
    drawValue(ROW_FEED, "--- déconnecté", TFT_DARKGREY);
  }

  drawValue(ROW_VOLT, String(g_readings.inputVoltageV, 2) + "V", TFT_WHITE);

  // --- Heure réelle via RTC DS1307 (remplace l'ancien uptime) ---
  if (isRtcAvailable()) {
    uint8_t h = 0, m = 0, s = 0;
    getCurrentTime(h, m, s);
    char buf[10];
    snprintf(buf, sizeof(buf), "%02u:%02u:%02u", h, m, s);
    drawValue(ROW_TIME, String(buf), TFT_CYAN);
  } else {
    drawValue(ROW_TIME, "RTC absent", TFT_DARKGREY);
  }

  // --- Capacité de stockage SD ---
  if (stockageIsReady()) {
    uint32_t usedMB = stockageGetUsedMB();
    uint32_t totalMB = stockageGetTotalMB();
    drawValue(ROW_SD, String(usedMB) + "/" + String(totalMB) + "Mo", TFT_WHITE);
  } else {
    drawValue(ROW_SD, "SD absente", TFT_DARKGREY);
  }
}

static void drawAlertIcon(int index, bool active, bool sensorKnownOff) {
  int x = labelX + index * alertSpacing;
  uint16_t color;
  if (sensorKnownOff)  color = TFT_DARKGREY;
  else if (active)     color = TFT_RED;
  else                 color = TFT_GREEN;

  tft.fillRect(x, alertY, alertIconSize, alertIconSize, color);
}

static void updateAlertIcons() {
  drawAlertIcon(0, g_alarmState.tempAlert,       !g_readings.tempConnected);
  drawAlertIcon(1, g_alarmState.phAlert,         !g_readings.phConnected);
  drawAlertIcon(2, g_alarmState.turbidityAlert,  !g_readings.turbidityConnected);
  drawAlertIcon(3, g_alarmState.waterLevelAlert, !g_readings.ultrasonicOk);
  drawAlertIcon(4, g_alarmState.voltageAlert,    false);
}

void affichageUpdate() {
  unsigned long now = millis();
  if (now - lastRefreshTime < REFRESH_INTERVAL_MS) return;
  lastRefreshTime = now;

  updateReadings();
  updateAlertIcons();
}