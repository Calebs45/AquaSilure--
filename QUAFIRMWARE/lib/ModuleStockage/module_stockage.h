#ifndef MODULE_STOCKAGE_H
#define MODULE_STOCKAGE_H

#include <Arduino.h>

void stockageInit();
void stockageUpdate();

// Appelée par d'autres modules (ex. ModuleNourrissage) pour journaliser
// un événement ponctuel, en plus des mesures périodiques automatiques.
void stockageLogEvent(const char* eventLabel);

// Indique si la carte SD est présente et utilisable.
bool stockageIsReady();

#endif