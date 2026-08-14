#ifndef PINOUT_H
#define PINOUT_H

// ---------- Bouton poussoir nourrissage manuel ----------
#define PIN_MANUAL_FEED_BUTTON  39   // GPIO39 / VN — pull-down externe requis (10k)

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
#define PIN_LEDgreen      0    // strapping pin -> état système / alimentation
#define PIN_LEDbleu       25   // niveau d'eau
#define PIN_LEDyellow     32   // turbidité
#define PIN_LEDorange     12   // température
#define PIN_LEDred        17   // pH

// ---------- Supervision alimentation ----------
// VIN doit etre raccorde a cette entree via un pont diviseur 100k/27k.
#define PIN_VIN_ADC       36   // ADC1_CH0

// ---------- Buzzer ----------
#define PIN_BUZZER         15

#endif
