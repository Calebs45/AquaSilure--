#ifndef PINOUT_H
#define PINOUT_H

// ---------- Capteurs ----------
#define PIN_DS18B20       4
#define PIN_PH_ADC        34
#define PIN_TURBIDITY_ADC 35
#define PIN_HX711_DT      26
#define PIN_HX711_SCK     27

// ---------- RTC DS1307 (I2C) ----------
#define PIN_RTC_SDA       16
#define PIN_RTC_SCL       22

// ---------- JSN-SR04T (niveau d'eau) ----------
#define PIN_TRIG          33
#define PIN_ECHO          14

// ---------- Servo (nourrissage) ----------
#define PIN_SERVO         13

// ---------- Bus SPI partagé (TFT + MicroSD) ----------
#define PIN_SPI_MOSI      23
#define PIN_SPI_MISO      19
#define PIN_SPI_SCK       18

// ---------- Écran TFT (lignes propres, en plus du bus SPI commun) ----------
#define PIN_TFT_CS        5
#define PIN_TFT_DC        2
#define TFT_RST_PIN       -1   // câblé en dur sur 3.3V (pas de GPIO utilisé)


// ---------- Carte MicroSD (ligne CS propre, en plus du bus SPI commun) ----------
#define PIN_SD_CS         21


// ---------- LEDs d'état ----------
#define PIN_LED1          12
#define PIN_LED2          0    // strapping pin -> LED la moins critique
#define PIN_LED3          25
#define PIN_LED4          32
#define PIN_LED5          17

// ---------- Buzzer ----------
#define PIN_BUZZER        15

#endif