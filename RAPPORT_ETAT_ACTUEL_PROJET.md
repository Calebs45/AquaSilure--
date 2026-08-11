# AquaSilure — Rapport complet sur l’état actuel du projet

**Date du rapport :** 11 août 2026  
**Périmètre analysé :** code backend FastAPI, base MySQL, migrations Alembic, scripts de démonstration, frontend React/Vite, flux IoT ESP32 et documentation de consolidation.  
**État Git :** les évolutions décrites sont présentes dans l’espace de travail ; elles doivent être revues, migrées puis commit avant tout déploiement.

---

## 1. Résumé exécutif

AquaSilure est une plateforme de supervision et d’assistance à l’élevage aquacole, conçue pour relier :

```text
Exploitations piscicoles
→ Bassins
→ Stations IoT ESP32
→ Capteurs
→ Mesures
→ Analyse IBT
→ Alertes
→ Recommandations
→ Décisions d’élevage
```

Le projet est aujourd’hui à un stade intermédiaire avancé :

- le **backend** est structuré et possède déjà une chaîne fonctionnelle IoT complète ;
- le **frontend** possède des écrans métier, des écrans techniques et une identité visuelle cohérente ;
- le modèle biologique v1.4 et le cycle de vie bassin v1.5/v1.6 ont été introduits de manière additive ;
- les fonctionnalités de déploiement de configuration vers la station, d’ACK firmware et de gestion formelle des installations techniques restent à finaliser.

La direction d’architecture recommandée est désormais claire : ne pas ajouter des composants isolés, mais compléter le cycle unique ci-dessous.

```text
Création bassin
→ Espèce
→ Référentiel biologique
→ Configuration versionnée
→ Validation / activation
→ Code d’installation
→ Association station
→ Déploiement configuration
→ ACK station
→ Mesures
→ IBT / alertes / recommandations
→ Supervision et rapports
```

---

## 2. Objectif métier du produit

AquaSilure vise à donner à un exploitant aquacole une vue claire de l’état réel de son activité et à lui permettre de prendre des décisions basées sur les mesures collectées par des stations connectées.

Le projet couvre quatre domaines.

| Domaine | But |
|---|---|
| Élevage | Organiser exploitations, sites, bassins, espèces et paramètres d’élevage |
| IoT | Appairer une station ESP32, découvrir ses capteurs, recevoir heartbeat et mesures |
| Décision | Calculer l’IBT, détecter les anomalies, générer alertes et recommandations |
| Opérations | Nourrissage, maintenance, calibration, rapports, audit et notifications |

La hiérarchie métier cible est :

```text
Utilisateur
└── Exploitation
    └── Site
        └── Bassin
            ├── Espèce
            ├── Configuration biologique
            ├── Seuils opérationnels
            ├── Station IoT
            │   └── Capteurs
            └── Lots d’acquisition / mesures
```

---

## 3. Architecture technique actuelle

```text
AquaSilure/
├── backend/
│   ├── app/
│   │   ├── api/routes/          Routes FastAPI REST
│   │   ├── config/              Configuration Pydantic
│   │   ├── db/                  Engine async SQLAlchemy / sessions
│   │   ├── dependencies/        JWT, station API key, RBAC
│   │   ├── middlewares/         Logs, rate limit, erreurs, headers
│   │   ├── models/              Modèles ORM
│   │   ├── repositories/        Accès aux données
│   │   ├── schemas/             DTO Pydantic
│   │   ├── security/            JWT, bcrypt, clés station
│   │   ├── services/            Logique métier et IoT
│   │   └── utils/               Pagination, codes, validation IoT
│   ├── alembic/versions/        Migrations 0001 à 0007
│   ├── sql/                     Schéma et extensions MySQL
│   ├── scripts/                 Seeds démo et référentiel biologique
│   ├── tests/                   Tests unitaires
│   └── docker-compose.yml
│
├── frontend/
│   ├── src/api/                 Axios, refresh JWT, services REST
│   ├── src/components/          Layout, champs mot de passe, recherche, primitives UI
│   ├── src/context/             Authentification et préférences locales
│   ├── src/hooks/               Hooks d’accès aux contextes
│   ├── src/pages/               Pages Client et Technicien
│   ├── src/types/               Contrats TypeScript API
│   ├── src/index.css            Design system aqua / dark / light
│   └── DESIGN_SYSTEM.md
│
├── RAPPORT_CONSOLIDATION_ARCHITECTURE.md
├── RAPPORT_ETAT_ACTUEL_PROJET.md
└── FEUILLE_DE_ROUTE_AQUASILURE.md
```

### 3.1 Technologies

| Couche | Technologies réellement utilisées |
|---|---|
| Backend | Python, FastAPI, Pydantic v2, SQLAlchemy 2 async, Alembic |
| Base de données | **MySQL 8** ; le projet n’utilise pas PostgreSQL actuellement |
| Driver DB | aiomysql en async, PyMySQL pour Alembic/synchronisation |
| Frontend | React 19, TypeScript, Vite, React Router, Axios |
| Graphiques | Recharts |
| Icônes | Lucide React |
| Auth utilisateur | JWT access/refresh + bcrypt |
| Auth station | `X-Station-Id` + `X-Station-Api-Key`, clé hashée SHA-256 |
| Tests | pytest / pytest-asyncio, oxlint, TypeScript build |
| Conteneurisation | Dockerfile + docker-compose MySQL/API |

---

## 4. Rôles et séparation des responsabilités

### 4.1 Rôles plateforme

| Rôle plateforme actuel | Usage |
|---|---|
| `CLIENT` | Utilisateur exploitation : propriétaire, gestionnaire, observateur selon adhésion |
| `TECHNICIEN_AQUASILURE` | Opérations techniques multi-exploitations |

Le rôle global `ADMIN_AQUASILURE` est prévu par l’architecture cible, mais n’est pas encore implémenté dans le modèle actif.

### 4.2 Rôles par exploitation

| Rôle membre | Pouvoirs principaux |
|---|---|
| `PROPRIETAIRE` | Gère l’exploitation, les membres, les bassins, les configurations métier |
| `GESTIONNAIRE` | Gère les opérations d’exploitation et les bassins sans administrer les membres |
| `TECHNICIEN` legacy | Compatibilité de données anciennes, opérations métier limitées |
| `OBSERVATEUR` | Lecture seule |

### 4.3 Séparation Client / Technicien

Le principe appliqué est :

```text
Client
→ décide du “quoi” métier
→ espèce, objectifs bassin, nourrissage, décisions, alertes, rapports

Technicien
→ décide du “comment” matériel
→ station, capteurs, calibration, configuration technique, diagnostic, firmware
```

Le Client ne doit pas manipuler GPIO, I²C, firmware ou clés station. Le Technicien ne doit pas modifier le propriétaire, l’espèce, les membres ou les décisions d’élevage.

---

## 5. Parcours fonctionnel actuel

### 5.1 Inscription et connexion

```text
Frontend Login/Register
→ POST /api/v1/auth/register ou /auth/login
→ AuthService
→ Utilisateur MySQL
→ bcrypt vérifie le mot de passe
→ JWT access + refresh
→ AuthContext frontend stocke les jetons
→ GET /auth/me récupère le profil
```

Les jetons sont stockés dans `localStorage` et Axios tente un refresh automatique à la réception d’une réponse 401.

Les comptes de démonstration sont :

```text
admin@aquasilure.cm / Admin123!
tech@aquasilure.cm  / Tech1234!
```

Le suffixe `.local` n’est plus utilisé pour les comptes démo car il est refusé par la validation e-mail standard Pydantic.

### 5.2 Création d’une exploitation

```text
Client connecté
→ POST /exploitations
→ ExploitationService.create
→ création de l’exploitation
→ création automatique de MembreExploitation(PROPRIETAIRE)
→ client devient propriétaire de sa nouvelle exploitation
```

Le propriétaire peut ensuite créer des sites et gérer des membres existants par e-mail.

### 5.3 Création et configuration d’un bassin

Le projet possède désormais deux parcours :

1. le formulaire historique situé dans le détail d’exploitation ;
2. le nouvel assistant `/bassins/nouveau`.

Le parcours cible est le second :

```text
Informations bassin
→ Espèce
→ Paramètres proposés par le référentiel
→ Confirmation
→ Bassin créé
→ Configuration brouillon
→ Validation
→ Activation
→ READY_FOR_INSTALLATION
```

Les champs physiques ajoutés au bassin sont :

```text
Nom
Site
Type de bassin
Volume
Surface
Profondeur moyenne
Profondeur maximale
Date de mise en service
Description
```

### 5.4 Installation station

Le flux actuel est :

```text
Client / propriétaire
→ génère un code d’installation depuis le bassin
→ code temporaire lié au bassin
→ technicien installe physiquement la station
→ station ESP32 envoie POST /iot/register
→ backend vérifie le code
→ crée/associe Station et Capteurs
→ station récupère /iot/config
→ mesures et heartbeat démarrent
```

La génération du code est maintenant conditionnée par une configuration active afin d’éviter l’installation d’une station sur un bassin non configuré.

L’état opérationnel évolue :

```text
READY_FOR_INSTALLATION
→ INSTALLATION_PENDING
→ INSTALLING
→ ONLINE (démonstration / future validation technicien)
```

La validation formelle par le technicien, le déploiement versionné et l’ACK firmware sont les prochaines évolutions à réaliser.

### 5.5 Mesures IoT

La station envoie :

```text
Heartbeat
→ état réseau, batterie, firmware, RSSI, uptime

Measurements
→ identifiant de lot, date, code/type capteur, valeur, qualité

Events
→ événement matériel ou journal technique

Discovery
→ découverte/synchronisation capteurs
```

Le backend valide :

```text
Taille du lot
Nombre de mesures
Horodatage
Valeurs NaN / extrêmes
Appartenance des capteurs à la station
Idempotence de l’identifiant de lot
```

Puis il crée :

```text
LotAcquisition
→ Mesure
→ AnalyseBienEtre
→ Recommandation
→ Alerte
→ Evenement
```

### 5.6 Analyse et alertes

Le Decision Engine actuel :

```text
Mesures
→ seuils actifs du bassin
→ pénalités
→ score IBT / 100
→ état : EXCELLENT / BON / A_SURVEILLER / CRITIQUE
→ alertes
→ recommandations
```

Le moteur utilise encore les seuils opérationnels `Seuil`. La nouvelle configuration biologique synchronise ces seuils seulement après activation, ce qui assure une transition progressive sans casser l’IBT existant.

---

## 6. Modèle de données

### 6.1 Tables métier existantes avant consolidation

```text
utilisateurs
exploitations
membres_exploitation
sites
bassins
stations
capteurs
lots_acquisition
mesures
seuils
analyses_bien_etre
recommandations
alertes
nourrissages
journaux_station
journaux_audit
notifications
invitations_station
calibrations_capteur
interventions_maintenance
evenements
```

### 6.2 Référentiel biologique v1.4

| Table | Rôle |
|---|---|
| `especes` | Espèces élevées : nom commun, scientifique, famille, statut |
| `types_parametre` | TEMP, PH, OXYGEN, TURBIDITY, WATER_LEVEL, FEED_LEVEL |
| `parametres_reference` | Plages biologique, optimum, avertissement, critique par espèce |
| `configurations_bassin` | Version globale de configuration d’un bassin |
| `configuration_bassin_parametres` | Paramètres réellement appliqués dans une version |
| `historique_configurations` | Audit des générations, validations et activations |

### 6.3 Cycle de vie bassin v1.5

| Valeur | Signification |
|---|---|
| `DRAFT` | Bassin en brouillon ou création non finalisée |
| `CONFIGURATION_REQUIRED` | Bassin créé mais pas de configuration active |
| `READY_FOR_INSTALLATION` | Configuration active, bassin prêt pour code installation |
| `INSTALLATION_PENDING` | Code généré, attente intervention technique |
| `INSTALLING` | Station associée, installation technique en cours |
| `ONLINE` | Station opérationnelle et mesures attendues/reçues |
| `OFFLINE` | Station connue mais non joignable |
| `MAINTENANCE` | Intervention technique déclarée |
| `SUSPENDED` | Supervision suspendue volontairement |

Le statut opérationnel est distinct de `bassins.statut` afin de préserver les données existantes et la compatibilité métier.

### 6.4 Points de compatibilité MySQL

Le schéma MySQL historique utilise des clés `BIGINT UNSIGNED`. Les migrations v1.4 ont été ajustées pour que les clés étrangères vers `bassins.id_bassin` et `utilisateurs.id_utilisateur` utilisent aussi `BIGINT UNSIGNED`.

Cette correction évite l’erreur MySQL 3780 :

```text
Referencing column and referenced column in foreign key constraint are incompatible
```

---

## 7. API REST actuelle

### 7.1 Domaines principaux

| Domaine | Routes principales |
|---|---|
| Santé | `/health`, `/ready` |
| Auth | `/auth/register`, `/auth/login`, `/auth/refresh`, `/auth/logout`, `/auth/me` |
| Exploitations | `/exploitations` |
| Membres | `/exploitations/{id}/members` |
| Sites | `/sites` |
| Bassins | `/bassins` |
| Stations métier | `/stations` |
| Capteurs métier | `/capteurs` |
| Mesures | `/mesures` |
| Alertes | `/alertes` |
| Analyses | `/analyses` |
| Recommandations | `/recommandations` |
| Nourrissages | `/nourrissages` |
| Dashboard | `/dashboard/overview`, `/dashboard/historique-mesures` |
| Supervision | `/supervision/bassins`, `/supervision/stations`, `/supervision/capteurs` |
| Rapports | `/rapports/bassin/{id}/synthese` |
| IoT | `/iot/register`, `/iot/heartbeat`, `/iot/measurements`, `/iot/config`, `/iot/events`, `/iot/discovery` |
| Technicien | `/tech/fleet`, `/tech/stations`, `/tech/capteurs` |

### 7.2 Référentiel biologique ajouté

```http
GET  /api/v1/especes
POST /api/v1/especes
PUT  /api/v1/especes/{id_espece}

GET  /api/v1/referentiel/types
GET  /api/v1/referentiel/parametres?id_espece={id}
POST /api/v1/referentiel/parametres
```

### 7.3 Configuration bassin ajoutée

```http
GET  /api/v1/bassins/{id_bassin}/configuration
GET  /api/v1/bassins/{id_bassin}/configuration/latest
POST /api/v1/bassins/{id_bassin}/configuration/generer
PUT  /api/v1/bassins/{id_bassin}/configuration
POST /api/v1/bassins/{id_bassin}/configuration/{id_configuration}/validate
POST /api/v1/bassins/{id_bassin}/configuration/{id_configuration}/activate
GET  /api/v1/bassins/{id_bassin}/configuration/historique
```

---

## 8. Frontend actuel

### 8.1 Design system

Le frontend possède deux thèmes :

```text
Mode sombre : cockpit bleu nuit / turquoise
Mode clair : espace de travail aquatique, fond gris bleuté, cartes blanches
```

Le design system repose sur :

```text
Logo AquaSilure
Navy / bleu pétrole
Turquoise actions
Vert état nominal / navigation active mode clair
Ambre vigilance
Rose critique
```

La charte est documentée dans :

```text
frontend/DESIGN_SYSTEM.md
```

### 8.2 Pages Client

| Route | Fonction |
|---|---|
| `/` | Vue globale des exploitations, bassins, capteurs, IBT, alertes, recommandations |
| `/exploitations` | Liste / création exploitation |
| `/exploitations/:id` | Sites et bassins d’une exploitation |
| `/sites` | Organisation des sites |
| `/bassins` | Catalogue bassin et cycle opérationnel |
| `/bassins/nouveau` | Assistant de création bassin en 4 étapes |
| `/bassins/:id` | Supervision détaillée bassin |
| `/stations` | Vue métier des stations |
| `/capteurs` | Vue métier des capteurs |
| `/alertes` | Centre des alertes |
| `/recommandations` | Recommandations issues des analyses |
| `/nourrissages` | Nourrissages par bassin |
| `/rapports` | Synthèse et export CSV |
| `/membres` | Membres et rôles d’exploitation |
| `/referentiel-biologique` | Consultation espèces et paramètres de référence |
| `/configurations-bassin` | Génération, validation, activation et historique de configuration |
| `/parametres` | Seuils opérationnels hérités / à transformer progressivement |
| `/preferences` | Thème, unités, langue, densité, notifications locales |
| `/profil` | Informations compte et mot de passe |
| `/support` | Assistance et diagnostic API/DB |

### 8.3 Pages Technicien

| Route | Fonction |
|---|---|
| `/tech` | Parc de stations multi-exploitations |
| `/tech/stations/:id` | Détail technique, firmware, clé API, capteurs, logs |
| `/tech/maintenance` | Calibration et intervention contextualisées |
| `/stations` | Liste métier des stations, utilisable comme vue lecture |
| `/capteurs` | Liste lecture des capteurs |

La navigation Technicien est désormais séparée de la navigation Client. Des écrans supplémentaires sont nécessaires pour les installations, déploiements, diagnostics, firmware et incidents formalisés.

### 8.4 Recherche et préférences

Le frontend possède :

```text
Recherche globale client-side
Préférences locales localStorage
Thème clair / sombre
Densité tableau
Langue / fuseau / unités
```

La recherche complète côté backend et la synchronisation serveur des préférences restent à développer.

---

## 9. Scripts de démonstration

### 9.1 Référentiel biologique

```bash
python -m scripts.seed_biological_reference
```

Ce script crée ou vérifie :

```text
Clarias gariepinus
6 types de paramètres
6 références biologiques
```

Les valeurs doivent être validées par une expertise aquacole avant usage de production, même si l’interface Client n’affiche plus cette information de manière intrusive.

### 9.2 Données de télémétrie

```bash
python -m scripts.seed_demo
```

Ce script crée ou vérifie :

```text
Client démo
Technicien démo
Ferme Pilote Yaoundé
Bassin A1
Station ESP32-DEMO-001
6 capteurs
24 lots horaires
144+ mesures
Analyses IBT
Alertes
Recommandations
```

Après v1.4/v1.6, le script tente également de préparer le bassin démo comme modèle : configuration activée et statut opérationnel `ONLINE`.

---

## 10. Migrations et déploiement

Le guide de migration est :

```text
backend/MIGRATION_V1_4.md
```

Pour une base existante créée avant Alembic :

```powershell
alembic stamp 0004_supervision
alembic upgrade head
python -m scripts.seed_biological_reference
python -m scripts.seed_demo
```

Le head attendu après les modifications actuelles est :

```text
0008_station_installation
```

Avant migration non jetable :

```bash
mysqldump -u <user> -p aquasilure_db > aquasilure_backup.sql
```

---

## 11. Sécurité et robustesse

### Présent

```text
JWT access/refresh
Rotation refresh
Denylist en mémoire (MVP mono-instance)
Bcrypt pour utilisateurs
Clé station hashée SHA-256
RBAC par exploitation
Rate limiting auth et IoT
Validation timestamp/NaN/plage IoT
CSP / headers sécurité
Logs requêtes
Audit de plusieurs opérations métier
```

### À renforcer

```text
Redis pour denylist et rate limiting multi-instance
Rôle ADMIN_AQUASILURE
Gestion comptes globaux activation/désactivation
Réinitialisation mot de passe / vérification e-mail
Secrets hors Docker Compose production
CORS de production strict
SSE/WebSocket authentifié
MQTT avec ACL par station
Signature firmware OTA
Audit installation/déploiement complet
```

---

## 12. Qualité actuelle

Les validations réalisées sur le code actuel sont :

```text
Backend pytest : 59 tests réussis
Frontend oxlint : 0 erreur, 0 avertissement
Frontend TypeScript + Vite build : réussi
Alembic head : 0008_station_installation
```

Limites des tests actuels :

```text
Pas de test d’intégration MySQL complet de chaque migration sur une base v1.3 réelle
Pas de test matériel ESP32
Pas de test MQTT
Pas de test E2E navigateur complet
Pas de test de charge sur les séries de mesures
```

---

## 13. Écarts par rapport à la cible finale

### À développer en priorité — chantier Installation/Station

```text
InstallationTechnique
StationConfiguration versionnée
ConfigurationDeployment
Configuration ACK station
Heartbeat historique
StationEvent structuré
Validation installation par technicien
Checklist matériel
Statuts installation et déploiement
```

### À développer ensuite — mesures/alertes

```text
ValidationMesure détaillée
StatistiqueMesure horaire/journalière
AnomalieMesure
AlertRule
HistoriqueAlerte
Accusé de réception
Commentaires/attribution d’alerte
Hystérésis
Persistance avant alerte
```

### À développer après stabilisation IoT

```text
MQTT
SSE/WebSocket frontend
OTA firmware sécurisée
Prediction Engine
Water Quality Score
Recommandation alimentation basée biomasse/activité
Rapports PDF/Excel
Support tickets
Administration plateforme
```

---

## 14. Recommandation finale

La prochaine livraison ne doit pas être un nouveau dashboard.

Elle doit être le vrai module d’installation technique :

```text
Code installation
→ technicien réclame l’installation
→ station identifiée
→ station associée
→ configuration envoyée
→ firmware reçoit
→ firmware applique
→ ACK
→ checklist capteurs
→ calibration
→ validation technicien
→ bassin ONLINE
```

Le firmware doit rester inchangé jusqu’à ce que cette API soit stabilisée et versionnée. Après cela, le firmware reste générique, reçoit une configuration et fonctionne pour différentes espèces et différents bassins sans code métier en dur.

---

## Conclusion

AquaSilure est aujourd’hui une plateforme fonctionnelle de supervision IoT aquacole avec un socle backend solide, un frontend riche et une première consolidation biologique/versionnée en cours.

Le projet doit désormais progresser de façon disciplinée :

```text
Configuration bassin validée
→ installation technique traçable
→ déploiement configuration ACK
→ mesures enrichies
→ alertes robustes
→ IBT explicable
→ recommandations
→ temps réel
```

C’est cette chaîne qui transformera AquaSilure d’un prototype de dashboard IoT en plateforme professionnelle de pilotage aquacole.
