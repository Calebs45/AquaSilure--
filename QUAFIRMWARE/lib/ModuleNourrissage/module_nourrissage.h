#ifndef MODULE_NOURRISSAGE_H
#define MODULE_NOURRISSAGE_H

void nourrissageInit();
void nourrissageUpdate();

// Déclenchement manuel — utilisable par le bouton physique,
// et réutilisable plus tard par ModuleCommunication (commande Dashboard).
void nourrissageRequestManualFeed();

#endif