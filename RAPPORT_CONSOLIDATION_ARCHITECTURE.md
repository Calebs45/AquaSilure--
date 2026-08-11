# AquaSilure — Rapport de consolidation de l’architecture

**État analysé :** backend FastAPI + MySQL + frontend React/Vite + intégration IoT ESP32  
**Objectif :** arrêter l’ajout ponctuel de pages et stabiliser un modèle métier unique avant toute évolution du firmware.

---

## 1. Conclusion exécutive

La décision de passer à une phase de consolidation est la bonne. AquaSilure n’est plus un prototype minimal : l’API possède déjà des surfaces métier, technique et IoT, le frontend couvre la supervision et l’appairage, et une chaîne complète mesure → analyse → alerte → recommandation existe.

Le principal risque n’est plus l’absence de fonctionnalités. Il est désormais la **duplication de concepts métier** : créer de nouvelles tables `Station`, `Measurement`, `Alert` ou `Configuration` sans raccorder les objets déjà opérationnels provoquerait deux sources de vérité et rendrait le firmware, les dashboards et le Decision Engine incohérents.

La consolidation doit donc être **additive et compatible** : faire évoluer les entités existantes, introduire les référentiels et l’historisation, puis basculer progressivement les services et le frontend vers le nouveau contrat.

---

## 2. Architecture actuelle

```text
AquaSilure/
├── backend/
│   ├── app/
│   │   ├── api/routes/           # API métier, technicien et IoT
│   │   ├── models/               # ORM SQLAlchemy
│   │   ├── repositories/         # accès MySQL
│   │   ├── services/             # métier, RBAC, IoT, IBT, supervision
│   │   ├── schemas/              # contrats Pydantic
│   │   └── middlewares/          # logs, rate-limit, erreurs, headers
│   ├── alembic/                  # migrations jusqu’à v1.4
│   ├── sql/                      # DDL et extensions MySQL
│   ├── scripts/                  # seeds métier et télémétrie
│   └── tests/
├── frontend/
│   ├── src/pages/                # écrans métier et technique
│   ├── src/api/                  # client Axios et services API
│   ├── src/context/              # auth et préférences locales
│   └── DESIGN_SYSTEM.md
└── documentation d’analyse et de consolidation
```

### 2.1 Acteurs actuels

| Acteur | Authentification | Périmètre |
|---|---|---|
| Client / propriétaire | JWT | Ses exploitations, membres, bassins, rapports, alertes et paramètres métier |
| Gestionnaire | JWT + adhésion | Opérations métier de son exploitation selon RBAC |
| Observateur | JWT + adhésion | Lecture seule |
| Technicien AquaSilure | JWT + `TECHNICIEN_AQUASILURE` | Parc IoT multi-fermes, calibration, logs, maintenance, clés API |
| Station ESP32 | `X-Station-Id` + clé API | Appairage, heartbeat, discovery, mesures, événements, récupération configuration |

> Le rôle plateforme `ADMIN_AQUASILURE` n’existe pas encore ; il doit être ajouté dans la phase Administration, pas simulé dans le frontend.

---

## 3. Fonctionnement actuel et circulation des informations

### 3.1 Création d’une exploitation par un client

```text
Client inscrit / connecté
  → POST /exploitations
  → création Exploitation
  → création automatique de MembreExploitation avec rôle PROPRIETAIRE
  → frontend : Exploitations → Sites → Bassins
```

Le propriétaire peut ensuite créer des sites et bassins, inviter des membres et définir des paramètres de bassin. Les droits sont contrôlés par `MembreExploitation`, non par l’identité globale du compte.

### 3.2 Installation et appairage d’une station

```text
Propriétaire ou gestionnaire
  → sélectionne un bassin
  → génère un code d’activation temporaire
  → le technicien installe physiquement l’ESP32 et les capteurs
  → l’ESP32 envoie POST /iot/register avec le code
  → API crée la Station, sa clé API hashée et les Capteurs
  → le propriétaire voit la station, sans GPIO ni clé API
  → le technicien voit la surface matérielle détaillée
```

Ce modèle est déjà sain : le client ne saisit pas les GPIO et n’enregistre pas manuellement un capteur.

### 3.3 Flux de mesure actuel

```text
ESP32
  → POST /iot/heartbeat              (présence, batterie, RSSI, firmware)
  → POST /iot/measurements           (lot de mesures)
  → validation : taille, timestamp, valeurs, capteur station
  → lots_acquisition + mesures
  → Decision Engine IBT
  → analyses_bien_etre
  → recommandations + alertes
  → événements / journal
  → dashboard frontend par polling
```

Le frontend affiche les cartes bassin, dernières mesures, capteurs, analyses IBT, alertes, recommandations et rapports lorsque les lots existent.

### 3.4 Maintenance technique actuelle

```text
Technicien
  → sélectionne Station puis Capteur
  → calibration ou intervention
  → calibrations_capteur / interventions_maintenance / evenements
  → historique et état du capteur mis à jour
```

---

## 4. Ce qui existe déjà par rapport aux six chantiers

| Chantier proposé | État existant | Décision de consolidation |
|---|---|---|
| Référentiel espèces et paramètres | `Bassin.espece` texte ; `Seuil` par bassin | Ajouter des référentiels, puis générer des `Seuil` compatibles pendant la transition |
| Station IoT métier | `Station` contient série, MAC, firmware, statut, RSSI, batterie, uptime, IP et maintenance | Ne pas recréer `Station` ; ajouter configuration versionnée, heartbeat historique, événements structurés et OTA |
| Mesures | `LotAcquisition`, `Mesure`, qualité, validations, IBT | Ne pas recréer `Measurement` ; enrichir validation, statistiques, agrégation et traçabilité |
| Alertes | `Alerte`, statuts, notifications et événements | Ajouter règles, occurrences, accusés de réception, historique et notifications structurées |
| IA | Decision Engine IBT, recommandations, scores santé | Versionner les explications, ajouter scores eau/prédiction après validation des données |
| Dashboard | Global, bassin, station, capteur, technique | Recentrer sur les nouveaux agrégats et la hiérarchie active, sans refaire les écrans de zéro |

---

## 5. Architecture cible recommandée

### 5.1 Référentiel biologique et configuration de bassin

```text
Espece
  └── ParametreReference
        └── TypeParametre

Bassin
  └── ConfigurationBassin (version active)
        └── ConfigurationBassinParametre
              └── Seuil actif dérivé pour compatibilité moteur IBT

HistoriqueConfiguration
```

#### Nouvelles entités proposées

| Entité | Responsabilité |
|---|---|
| `Espece` | Référentiel administratif des espèces élevées |
| `TypeParametre` | Référentiel extensible TEMP, PH, OXYGENE, TURBIDITE, NIVEAU_EAU, NIVEAU_ALIMENT… |
| `ParametreReference` | Plages biologiques de référence par espèce et paramètre |
| `ConfigurationBassin` | Version de configuration appliquée à un bassin |
| `ConfigurationBassinParametre` | Valeurs appliquées et personnalisées pour chaque paramètre |
| `HistoriqueConfiguration` | Auteur, raison, avant/après, date et action |

#### Règle essentielle

Les valeurs biologiques ne doivent pas être présentées comme scientifiques tant qu’elles ne sont pas validées par un spécialiste. Toute donnée initiale doit porter un statut :

```text
PROVISOIRE | VALIDE | ARCHIVEE
```

### 5.2 Station IoT : évolution sans duplication

L’entité `Station` existe déjà et doit être conservée. Ajouter :

| Entité | Rôle |
|---|---|
| `StationConfiguration` | intervals, timezone, Wi-Fi non secret, version de config, version appliquée |
| `StationEvent` | événement technique structuré : redémarrage, réseau, batterie, configuration, capteur |
| `Heartbeat` | historique compact des heartbeats et diagnostics matériel |
| `FirmwareUpdate` | cible OTA, version, statut, dates, résultat |

Les champs déjà présents sur `Station` restent le **dernier état connu**, tandis que les nouvelles tables conservent l’historique.

### 5.3 Mesures : extension du flux actuel

| Entité | Rôle |
|---|---|
| `Mesure` existante | valeur persistée, capteur, lot, qualité |
| `ValidationMesure` | raison de rejet/correction, valeur brute/nettoyée, règle appliquée |
| `StatistiqueMesure` | agrégations horaires/journalières par bassin/capteur/type |
| `AnomalieMesure` | valeur figée, dérive, bruit, rupture de série, incohérence |

Le pipeline cible est :

```text
Réception → validation → normalisation → persistance → agrégation
→ décision IBT → anomalies → alertes → notifications → dashboard
```

### 5.4 Alertes : évolution de l’objet existant

| Entité | Rôle |
|---|---|
| `RegleAlerte` | seuil, durée, confirmation, priorité, déduplication |
| `Alerte` existante | incident métier courant ou archivé |
| `HistoriqueAlerte` | transitions, commentaires, acteur, motif |
| `AccuseReceptionAlerte` | utilisateur, date, action prise |
| `NotificationAlerte` | livraison in-app / e-mail / push et statut |

Une alerte ne doit plus être seulement « hors seuil ». Elle doit avoir une règle, une persistance temporelle, une attribution, un historique et une résolution documentée.

---

## 6. API cible par domaine

### Référentiel biologique

```http
GET    /api/v1/especes
POST   /api/v1/especes
PUT    /api/v1/especes/{id}
DELETE /api/v1/especes/{id}

GET    /api/v1/referentiel/parametres?id_espece=
PUT    /api/v1/referentiel/parametres/{id}
POST   /api/v1/referentiel/parametres/{id}/dupliquer
```

### Configuration bassin

```http
POST /api/v1/bassins/{id}/configuration/generer
GET  /api/v1/bassins/{id}/configuration
PUT  /api/v1/bassins/{id}/configuration
GET  /api/v1/bassins/{id}/configuration/historique
```

### Station et IoT

Les routes IoT principales existent déjà :

```http
POST /iot/register
POST /iot/heartbeat
GET  /iot/config
POST /iot/measurements
POST /iot/events
```

Elles doivent évoluer vers un payload versionné (`schema_version`) et enrichi d’un accusé de réception de configuration.

### Alertes

```http
GET  /api/v1/alertes?exploitation=&bassin=&statut=&gravite=
POST /api/v1/alertes/{id}/acknowledgements
POST /api/v1/alertes/{id}/comments
POST /api/v1/alertes/{id}/assign
PATCH /api/v1/alertes/{id}/resolve
GET  /api/v1/alert-rules
```

---

## 7. Frontend cible

### Création d’un bassin

```text
Choisir exploitation
  → choisir site (facultatif)
  → choisir espèce
  → charger ParametreReference
  → prévisualiser paramètres et plages
  → personnaliser si autorisé
  → valider ConfigurationBassin v1
  → générer les seuils opérationnels
```

### Navigation cible

```text
Vue globale
  → Exploitation
    → Site
      → Bassin
        → Station
          → Capteur
```

Chaque niveau doit afficher son résumé et sa navigation descendante ; les détails techniques restent réservés à la surface Technicien.

### Pages à livrer après API

| Page | Public |
|---|---|
| Espèces | Administrateur plateforme / référentiel |
| Référentiel biologique | Administrateur et expert métier |
| Configuration bassin | Propriétaire, gestionnaire, technicien selon droit |
| Historique configuration | Propriétaire, gestionnaire, admin |
| Stations | Métier et technicien, vues distinctes |
| Centre alertes enrichi | Membres autorisés et technicien |
| Administration | `ADMIN_AQUASILURE` uniquement |

---

## 8. Plan d’implémentation sans régression

### Phase A — Gouvernance du schéma

1. Déclarer un DDL v1.4 unique ;
2. ajouter une migration Alembic v1.4 additive ;
3. conserver les tables actuelles ;
4. ajouter les clés étrangères nullable de transition ;
5. documenter une procédure de rollback et une sauvegarde avant migration.

### Phase B — Chantier 1 : référentiel et configuration

1. Ajouter `Espece`, `TypeParametre`, `ParametreReference`, `ConfigurationBassin`, `ConfigurationBassinParametre`, `HistoriqueConfiguration` ;
2. ajouter `bassins.id_espece` nullable ;
3. migrer progressivement `bassins.espece` vers le référentiel ;
4. créer `ConfigurationGenerator` ;
5. générer/réconcilier les `Seuil` actifs existants ;
6. écrire tests de génération et d’audit ;
7. créer les interfaces frontend de sélection d’espèce et configuration.

### Phase C — Chantier 2 : station versionnée

1. Ajouter configuration, heartbeats, événements et firmware ;
2. préserver la table `stations` comme dernier état connu ;
3. versionner le format `GET /iot/config` ;
4. créer la vue technicien de configuration et historique ;
5. ne modifier le firmware qu’après stabilisation de ce contrat.

### Phase D — Chantiers 3, 4 et 5

1. enrichir validation/qualité/statistiques de mesure ;
2. créer règles et historiques d’alerte ;
3. déplacer les pénalités IBT vers des règles versionnées et explicables ;
4. ajouter prédictions uniquement après collecte de données validées ;
5. conserver l’IBT actuel comme version `1.x` jusqu’à validation de la version suivante.

### Phase E — Chantier 6 : dashboard de supervision

1. créer les agrégats API exploitation/site/bassin ;
2. brancher les dashboards sur les nouveaux agrégats ;
3. ajouter SSE/WebSocket après stabilisation des événements ;
4. retirer les anciens chemins uniquement après migration complète.

---

## 9. Ce qui doit être amélioré dans l’état actuel

### Priorité critique

1. **Une seule source de vérité SQL.** Le dépôt contient plusieurs scripts/copies et des README qui ne sont pas tous alignés. Avant v1.4, choisir un DDL canonique, une stratégie Alembic et une procédure de bootstrap unique.
2. **Référentiel biologique validé.** Ne pas figer des seuils comme scientifiques sans validation d’un spécialiste aquacole.
3. **Séparation compte global / adhésion.** Déjà présente en grande partie, mais l’administration globale nécessite `ADMIN_AQUASILURE` et des endpoints dédiés.
4. **Schéma de données avant firmware.** Ne pas changer les payloads ESP32 tant que les contrats IoT ne sont pas versionnés.

### Priorité haute

1. Historique réel de heartbeat et configuration station ;
2. alertes avec commentaires, accusés de réception, attribution et règles ;
3. agrégations de mesures au lieu de requêtes brutes à grande échelle ;
4. préférences utilisateur synchronisées côté backend ;
5. recherche globale backend paginée et RBAC.

### Priorité produit

1. Dashboard Site et Dashboard Exploitation dédiés ;
2. rapports planifiés et exportables ;
3. support/tickets ;
4. canaux de notification ;
5. réel temps réel SSE/WebSocket lorsque les événements sont stabilisés.

---

## 10. Position sur le firmware

Le firmware doit rester stable pendant les Phases A et B. C’est la bonne stratégie.

Le firmware ne doit évoluer qu’après validation de :

```text
- version du payload mesures ;
- version de configuration station ;
- format heartbeat ;
- règles de reprise réseau ;
- stratégie OTA ;
- identifiants et rotation de clé ;
- gestion des erreurs et accusés de réception.
```

Une fois ce contrat figé, le firmware reste générique : il télécharge sa configuration, découvre ses capteurs, transmet ses mesures et n’embarque pas les règles biologiques métier.

---

## 11. Modifications effectivement réalisées — v1.4 (première livraison de consolidation)

La stratégie choisie est **additive** et le référentiel initial `Clarias gariepinus` est **PROVISOIRE**.

### Backend

- Ajout des modèles : `Espece`, `TypeParametre`, `ParametreReference`, `ConfigurationBassin`, `ConfigurationBassinParametre`, `HistoriqueConfiguration`.
- Ajout nullable de `bassins.id_espece`, sans retirer le champ historique `bassins.espece`.
- Ajout de `BasinConfigurationService` :
  - génération d’une version de configuration depuis l’espèce ;
  - archivage de l’ancienne version ;
  - historique avec motif et auteur ;
  - synchronisation des `Seuil` existants afin que le moteur IBT actuel continue de fonctionner.
- Ajout de l’API référentiel :
  - `GET/POST/PUT /api/v1/especes` ;
  - `GET /api/v1/referentiel/types` ;
  - `GET/POST /api/v1/referentiel/parametres` ;
  - `GET/POST/PUT /api/v1/bassins/{id}/configuration` ;
  - `GET /api/v1/bassins/{id}/configuration/historique`.
- Ajout des migrations Alembic `0005_reference_v14`, `0006_installation_lifecycle`, `0007_basin_wizard_fields` et `0008_station_installation`, des extensions SQL v1.4 à v1.7, et du cycle `CONFIGURATION_REQUIRED → READY_FOR_INSTALLATION → INSTALLATION_PENDING → INSTALLING → ONLINE`.
- Ajout du seed `scripts/seed_biological_reference.py`.

### Frontend

- Ajout de la page **Référentiel biologique**.
- Ajout de la page **Configuration biologique du bassin**.
- Ajout de la sélection d’espèce lors de la création d’un bassin.
- Affichage visible du statut `PROVISOIRE` afin de ne pas faire passer les valeurs démo pour des références scientifiques validées.

### Vérifications exécutées

```text
Backend pytest : 59 passed
Frontend lint : 0 erreur, 0 avertissement
Frontend build : réussi
OpenAPI : 74 chemins, dont les routes v1.4
Alembic head : 0008_station_installation
```

### Migration à exécuter avant utilisation

Voir le guide exact :

```text
backend/MIGRATION_V1_4.md
```

Résumé :

```bash
alembic upgrade head
python -m scripts.seed_biological_reference
python -m scripts.seed_demo
```

---

## Conclusion

AquaSilure possède déjà une fondation fonctionnelle : hiérarchie métier, RBAC, appairage IoT, mesures, IBT, alertes, recommandations, maintenance et dashboards. La v1.4 ne remplace pas cette fondation ; elle la professionnalise avec un référentiel biologique, des configurations versionnées, des données historiques et des règles explicables.

La prochaine livraison doit être le **Chantier 2 : StationConfiguration, Heartbeat historique, StationEvent structuré et contrat IoT versionné**, sans modifier le firmware avant que cette API soit figée.
