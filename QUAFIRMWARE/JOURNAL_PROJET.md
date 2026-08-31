# Journal de projet — QUAFIRMWARE

Ce document est le journal de suivi du firmware ESP32 du prototype iot (QUAHARDSTAION) DU système de station aquacole intélligente. Toute modification fonctionnelle, matérielle ou de configuration doit y être ajoutée au moment où elle est réalisée, avec son niveau de validation.

## Règle de mise à jour

Pour chaque intervention, ajouter une entrée en tête de la section « Historique des modifications » avec :

- la date ;
- les fichiers ou modules concernés ;
- l'objectif et le changement réalisé ;
- la validation effectuée (compilation, test sur carte, test capteur, etc.) ;
- les paramètres provisoires, limites ou actions restantes.

Ne pas marquer une fonction comme validée matériellement tant qu'elle n'a pas été testée sur l'ESP32 et avec le capteur concerné.

## État d'avancement initial — 14 août 2026

### Plateforme

- Cible : ESP32 Dev Module (`esp32dev`) avec le framework Arduino.
- Environnement : PlatformIO, plateforme `espressif32` 7.0.1.
- Dépendances déclarées : DallasTemperature, OneWire et TFT_eSPI.
- Compilation : **réussie le 14 août 2026** avec `platformio run`.
- Occupation mémoire lors de cette compilation : RAM 22 768 octets / 327 680 (6,9 %) ; flash 362 529 octets / 1 310 720 (27,7 %).

### Modules

| Module | État | Fonctionnalités présentes | Reste à faire / valider |
| --- | --- | --- | --- |
| Acquisition | Partiellement implémenté | DS18B20, pH ADC, turbidité ADC, ultrason JSN-SR04T et cellule HX711 ; mesures regroupées dans `g_readings`. | Tests avec chaque capteur et calibrations réelles. |
| Configuration | Partiellement implémenté | Seuils, Wi-Fi, hauteur de bassin, horaires de nourrissage et initialisation I2C/RTC. | Persistance et reconfiguration distante ; identifiants Wi-Fi réels ; lecture/usage RTC à compléter. |
| Alarmes | Implémenté à valider sur matériel | LEDs, buzzer, séquence de démarrage, surveillance tension VIN et seuils température/pH/turbidité/niveau. | Vérifier le câblage, les seuils, le pont diviseur VIN et le comportement des alertes. |
| Stockage | Implémenté à valider sur matériel | Journal CSV sur carte SD toutes les 5 s et journalisation d'événements. | Tester la carte SD, la reprise après erreur et la synchronisation réseau future. |
| Affichage | Non implémenté | Fichiers de module présents mais vides ; TFT_eSPI est déclaré. | Concevoir et implémenter l'interface TFT. |
| Communication | Non implémenté | Fichiers de module présents mais vides. | Wi-Fi, protocole backend, sécurité, synchronisation et configuration distante. |
| Nourrissage | Non implémenté | Fichiers de module présents mais vides ; broche servo et horaires définis. | RTC effectif, planification, commande servo, sécurité et journalisation. |
| Intégration | Partiellement implémenté | `main.cpp` initialise et met à jour configuration, acquisition, stockage et alarmes ; sortie de contrôle sur le moniteur série. | Intégrer affichage, communication et nourrissage. |

### Mesures et paramètres à traiter comme provisoires

- **pH** : la conversion utilise actuellement une tension neutre de 2,5 V et 0,18 V par unité de pH. La calibration doit être réalisée avec des solutions tampon pH 4, 7 et idéalement 10.
- **HX711** : `HX711_COUNTS_PER_GRAM` vaut 1,0. La tare et la calibration avec un poids connu sont indispensables avant d'utiliser le poids affiché.
- **Niveau d'eau** : la distance brute capteur-surface et le niveau calculé sont distincts. Le niveau est calculé par `hauteur_bassin - distance_surface`. La hauteur actuelle de bassin est 100 cm et doit être remplacée par la valeur physique mesurée ou reçue lors de l'association de la station.
- **Seuils biologiques** : température, pH, turbidité et niveau minimal sont des valeurs de départ à valider avec l'équipe piscicole pour l'élevage visé.
- **Wi-Fi** : les identifiants sont encore `TODO_SSID` et `TODO_PASSWORD`.
- **RTC** : la présence I2C à l'adresse `0x68` est vérifiée, mais la date et l'heure ne sont pas encore exploitées.

### Avertissements de compilation connus

- La compilation est réussie, mais des avertissements proviennent des bibliothèques OneWire et TFT_eSPI.
- `TFT_WIDTH` et `TFT_HEIGHT` sont redéfinis : le projet impose 128 × 128 tandis que le pilote ILI9341 définit 240 × 320. Le modèle réel de l'écran et sa configuration TFT_eSPI doivent être confirmés avant l'implémentation de l'affichage.
- Les fonctions tactiles TFT_eSPI ne sont pas configurées (`TOUCH_CS` absent). Cela est sans incidence tant que le tactile n'est pas requis.

## Historique des modifications

### 2026-08-14 — Intégration du nourrissage et de la communication

- Fichiers/modules : `lib/ModuleNourrissage/module_nourrissage.cpp`, `lib/ModuleNourrissage/module_nourrissage.h`, `lib/ModuleCommunication/module_communication.cpp`, `lib/ModuleCommunication/module_communication.h`, `src/main.cpp`.
- Réalisé : le nourrissage est initialisé et mis à jour dans la boucle principale. Il gère le bouton manuel avec anti-rebond, une séquence de servo non bloquante (ouverture progressive, maintien 3 s, fermeture), les horaires configurés et l'anti-répétition par minute. `nourrissageRequestManualFeed()` est exposée pour les autres modules.
- Réalisé : le module de communication est intégré à la boucle principale. Il initialise le Wi-Fi en mode station, suit son état, prévoit la transmission périodique des mesures et expose `communicationTriggerManualFeed()`, qui transmet une demande au module de nourrissage.
- Validation : `platformio run` réussi le 14 août 2026 pour `esp32dev-sim` et `esp32dev-hardware`. Le doublon de `manualTriggerRequested` et de `nourrissageRequestManualFeed()` signalé par le compilateur n'est plus présent. Occupation mémoire : simulation RAM 23 472 octets (7,2 %), flash 402 953 octets (30,7 %) ; matériel RAM 23 472 octets (7,2 %), flash 403 233 octets (30,8 %).
- Reste à faire / limites : aucun essai sur ESP32, bouton, servo ou RTC n'a été réalisé. La connexion attend des identifiants Wi-Fi valides ; l'adresse backend, le port et la clé API sont provisoires. L'envoi HTTP, la réception/parsing des commandes, la reconfiguration distante et la synchronisation NTP restent à implémenter. Le test automatique de nourrissage après 7 s dans `main.cpp` est temporaire et doit être retiré avant le déploiement.

### 2026-08-14 — Création du journal de projet et audit initial

- Fichier ajouté : `JOURNAL_PROJET.md`.
- Réalisé : analyse de la structure actuelle et consignation de l'état des modules, des calibrations à effectuer et des points en attente.
- Validation : `platformio run` exécuté avec succès pour l'environnement `esp32dev`.
- Limite : aucune programmation sur carte ESP32 ni test de capteur n'a été effectué dans cet audit.

<!--
Modèle pour une nouvelle entrée :

### AAAA-MM-JJ — Titre court de l'évolution

- Fichiers/modules : ...
- Réalisé : ...
- Validation : ...
- Reste à faire / limites : ...
-->
