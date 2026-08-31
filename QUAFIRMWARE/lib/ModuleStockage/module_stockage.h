#ifndef MODULE_STOCKAGE_H
#define MODULE_STOCKAGE_H

#include <Arduino.h>

void stockageInit();
void stockageUpdate();

/** Appelée par d'autres modules (ex. ModuleNourrissage) pour journaliser
 un événement ponctuel, en plus des mesures périodiques automatiques.**/
void stockageLogEvent(const char* eventLabel);

// Indique si la carte SD est présente et utilisable.
bool stockageIsReady(); 

/** Capacité totale de la carte SD, en Mo (0 si carte absente/illisible).**/
uint32_t stockageGetTotalMB();

/** Espace utilisé sur la carte SD, en Mo (0 si carte absente/illisible).**/
uint32_t stockageGetUsedMB();

#endif