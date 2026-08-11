# Audit technique — AquaSilure

**Date d’analyse :** 6 août 2026  
**Révision analysée :** `900b7b1` (`main`, unique commit)  
**Périmètre :** dépôt complet — backend FastAPI, frontend React/Vite, ORM/DDL MySQL, migrations, sécurité, tests, conteneurisation et documentation.

> Cette analyse n’altère pas le code applicatif. Seul ce rapport a été ajouté.

---

## 1. Verdict exécutif

AquaSilure présente une **base métier solide et structurée** : le backend est bien découpé, la séparation des surfaces Client / Technicien / IoT est claire, le RBAC par exploitation est pensé, l’ingestion IoT et le moteur IBT sont déjà substantiels, et les 56 tests Python existants réussissent.

Le projet n’est toutefois **pas livrable côté interface aujourd’hui**, car le build frontend échoue de façon déterministe : `TechMaintenancePage` importe un `maintenanceApi` inexistant. De plus, la route maintenance affiche le mauvais composant, donc la page concernée est inaccessible même si elle compilait.

La priorité immédiate est donc de remettre le frontend au vert, puis de supprimer l’ambiguïté du schéma/migrations et de compléter les contrôles de déploiement et de sécurité avant un pilote réel.

| Axe | État | Conclusion |
|---|---:|---|
| Backend — import, OpenAPI, compilation | ✅ | 67 chemins OpenAPI générés ; compilation Python réussie |
| Backend — tests unitaires | ✅ | **56 / 56** tests passants (2,59 s) |
| Frontend — lint | ⚠️ | 0 erreur, 6 avertissements React Hooks/Fast Refresh |
| Frontend — build TypeScript/Vite | ❌ | Bloqué par l’export `maintenanceApi` absent |
| Tests frontend | ❌ | Aucun test trouvé |
| MySQL / Docker end-to-end | ⚠️ | Non exécuté : Docker n’est pas disponible dans l’environnement d’analyse |
| DDL et migrations | ⚠️ | Fonctionnels en intention, mais plusieurs scripts et consignes contradictoires créent une dette de gouvernance |
| Sécurité de base | ✅/⚠️ | JWT, bcrypt, clés IoT hashées, headers et rate limit présents ; quelques durcissements nécessaires avant production |

---

## 2. Cartographie du produit

### 2.1 Mission métier

AquaSilure supervise l’élevage du silure africain (*Clarias gariepinus*) :

- organisation **Exploitation → Site → Bassin → Station → Capteur** ;
- mesures IoT ESP32 : température, pH, turbidité, oxygène dissous, niveau d’eau et aliment ;
- traitement par lots idempotents ;
- moteur de décision **IBT** : score, état, alertes et recommandations ;
- gestion de membres et rôles à l’échelle d’une exploitation ;
- surfaces distinctes pour clients, techniciens AquaSilure et appareils IoT.

### 2.2 Stack relevée

| Couche | Technologies |
|---|---|
| Frontend | React 19, TypeScript 6, Vite 8, React Router 7, Axios, Recharts, Lucide |
| Backend | Python 3.12 visé, FastAPI, Uvicorn, Pydantic v2, SQLAlchemy 2 async |
| Données | MySQL 8, `aiomysql`, PyMySQL, Alembic |
| Sécurité | JWT access/refresh, bcrypt, SHA-256 des clés station, CORS, headers, rate limiting |
| Infrastructure | Dockerfile, Docker Compose, MySQL 8 |

### 2.3 Organisation du dépôt

```text
AquaSilure/
├── backend/                       # API FastAPI, ORM, services, tests et Docker
│   ├── app/
│   │   ├── api/routes/            # 25 modules de routes
│   │   ├── models/                # 21 modèles ORM métier/supervision
│   │   ├── repositories/          # accès aux données
│   │   ├── services/              # règles métier, IBT, RBAC, IoT, supervision
│   │   └── ...
│   ├── alembic/versions/          # 4 révisions jusqu’à v1.3
│   ├── sql/                       # schéma base v1.2 + extensions v1.2/v1.3
│   └── tests/                     # 56 tests backend
├── frontend/                      # SPA React
│   └── src/{pages,components,api,context,types}/
├── aquasilure_schema_complete_v1_3.sql        # schéma complet alternatif à la racine
└── aquasilure_extension_supervision_v1_3.sql  # copie exacte de l’extension backend
```

---

## 3. Backend : analyse fonctionnelle et architecture

### 3.1 Points forts

1. **Découpage cohérent.** Les routes délèguent aux services, les services utilisent des repositories, et l’ORM est isolé dans `models/`. Cette direction de dépendances est saine et lisible.
2. **Séparation des surfaces.** Le routeur expose une surface métier, une surface technicien (`/tech/*`) et une surface IoT (`/iot/*`). Les responsabilités sont distinctes.
3. **RBAC métier sérieux.** Les droits proviennent de `MembreExploitation`, pas du compte utilisateur global. Les règles sur le dernier propriétaire, l’auto-désactivation et les périmètres inter-exploitations sont couvertes par des tests.
4. **Ingestion IoT structurée.** Le flux authentifie la station, vérifie les codes capteurs, crée lot et mesures, exécute l’IBT et génère alertes/recommandations dans la même unité de travail.
5. **Contrôles déjà présents.** Limites de lot, validation des dates et valeurs IoT, JWT avec `jti`, rotation refresh, journalisation, rate limiting, headers de sécurité et endpoints santé/readiness sont implémentés.
6. **Supervision riche.** Les DTO et services bassin/station/capteur couvrent mesures, séries, santé, alertes, timeline, calibrations et métrologie.

### 3.2 Surface API observée

La spécification OpenAPI se génère correctement et contient **67 chemins**. Les principaux groupes sont :

- Authentification et profil : `/auth/*`, `/users/*` ;
- Métier : exploitations, sites, bassins, stations, capteurs, alertes, nourrissages, mesures, lots, analyses, recommandations, notifications ;
- Supervision F7/F8/F9 : `/supervision/bassins/*`, `/supervision/stations/*`, `/supervision/capteurs/*` ;
- Maintenance : calibrations et interventions ;
- Technicien : fleet, stations, logs, firmware/statut, calibration rapide, rotation de clé ;
- IoT : enregistrement par code, mesure, heartbeat, discovery, config et événements.

### 3.3 Moteur IBT

Le moteur (`backend/app/services/decision_engine.py`) applique des pénalités pour les dépassements avertissement/critique, les valeurs suspectes ou invalides, calcule un score de 0 à 100 et produit :

- état `EXCELLENT`, `BON`, `A_SURVEILLER` ou `CRITIQUE` ;
- alertes par capteur hors seuil ;
- recommandations associées ;
- alerte globale si l’IBT devient critique.

Le code est testable et les scénarios nominal, avertissement, critique, mesure invalide, absence de seuil et score global critique sont déjà couverts. **Les seuils biologiques doivent cependant être validés par un spécialiste piscicole avant mise en production.**

---

## 4. Frontend : analyse d’intégration et couverture

### 4.1 Écrans réellement branchés

| Écran | Route | État |
|---|---|---|
| Connexion / inscription | `/login`, `/register` | Branché |
| Tableau de bord global | `/` | Branché |
| Exploitations / détail | `/exploitations`, `/exploitations/:id` | Branché |
| Bassins / supervision | `/bassins`, `/bassins/:id` | Branché |
| Station / capteur | `/stations/:id`, `/capteurs/:id` | Branché |
| Alertes / notifications | `/alertes`, `/notifications` | Branché |
| Parc technicien | `/tech` | Branché |
| Maintenance technicien | `/tech/maintenance` | **Mauvais composant rendu** |
| Sites | aucune route | **Page orpheline** |
| `TechMaintenancePage` | aucune importation dans `App.tsx` | **Page orpheline** |

### 4.2 Couverture réelle de l’API par le frontend

Le frontend exploite les parcours de base : login, profil courant, exploitations, sites, bassins, dashboard, supervision, station, invitation d’appairage, notifications, statut d’alerte et parc technicien.

Il ne couvre pas encore, entre autres :

- gestion des membres et invitations utilisateur ;
- modification complète des exploitations, sites, bassins et stations ;
- paramètres de bassin/seuils ;
- visualisation/traitement des analyses et recommandations ;
- nourrissages ;
- rapports ;
- journaux ;
- gestion technique détaillée des stations/capteurs, rotation de clé et logs ;
- maintenance (actuellement bloquée) ;
- tout parcours IoT (normal pour une SPA client, à documenter comme interface machine).

### 4.3 Qualité frontend

- Linter : **0 erreur, 6 avertissements**. Quatre effets React dépendent de fonctions `load` non mémorisées/non déclarées dans les dépendances ; deux avertissements Fast Refresh sont liés à `AuthContext.tsx`.
- Build : **échec** (détail dans le registre des anomalies ci-dessous).
- Tests : aucun framework ni fichier de test frontend n’est présent.
- Assets : quelques images/SVG sont non référencés (`hero.png`, `vite.svg`, `favicon.svg`, `icons.svg`) et les logos existent en double dans `public/` et `src/assets/`.

---

## 5. Données, DDL et migrations

### 5.1 État cible

Le modèle cible v1.3 comprend **21 tables**, 2 vues et 8 triggers. Les tables couvrent notamment : utilisateurs, exploitations, sites, membres, bassins, stations, capteurs, lots, mesures, seuils, nourrissages, analyses, recommandations, alertes, journaux, notifications, invitations, calibrations, interventions et événements.

Les index clés existent notamment pour les mesures, lots par station/date, alertes, analyses, événements et calibrations. C’est une bonne base pour les écrans de supervision.

### 5.2 Chemins actuellement possibles

Il existe plusieurs sources/chemins concurrents :

1. **Docker Compose** : applique `backend/sql/aquasilure_schema_v1.sql`, puis les extensions v1.2 et v1.3.
2. **README backend local** : demande de charger seulement `backend/sql/aquasilure_schema_v1.sql` et de marquer Alembic `0001_baseline`.
3. **Alembic** : possède 4 migrations jusqu’à `0004_supervision`.
4. **Racine du dépôt** : fournit `aquasilure_schema_complete_v1_3.sql`, qui contient le schéma complet v1.3.

Le schéma complet à la racine contient 21 tables alors que le README parle encore de « v1.0 / 14 tables ». Son commentaire dit de l’exécuter sous `sql/aquasilure_schema_complete_v1_3.sql` et de recourir à `aquasilure_migrate_v1_0_to_v1_3.sql`, mais le premier chemin n’existe pas à cet emplacement et le script de migration cité n’existe pas dans le dépôt.

### 5.3 Risque et recommandation

**Risque : élevé pour l’exploitation.** Deux développeurs peuvent provisionner deux bases structurellement différentes en suivant des documents valides en apparence.

Il faut choisir et documenter un seul contrat :

- **Installation neuve :** un unique schéma complet v1.3, placé dans `backend/sql/`, appliqué par Docker et par la documentation ;
- **Base existante :** une migration v1.0/v1.2 → v1.3 réellement versionnée et testée ;
- **Alembic :** soit l’outil officiel de migration, soit un simple mécanisme de versionnement/stamp clairement borné. Éviter le mélange de migrations « best effort » et de DDL canonique sans test de cohérence.

---

## 6. Vérifications exécutées

### 6.1 Réussites

```text
Backend Python : compilation bytecode réussie
pytest -q     : 56 passed, 1 avertissement Starlette/TestClient
Alembic heads : 0004_supervision (head)
OpenAPI       : génération réussie, 67 chemins
Frontend lint : 0 erreurs, 6 avertissements
```

### 6.2 Échec bloquant

```text
npm run build
src/pages/TechMaintenancePage.tsx(5,10): error TS2305:
Module '"../api/services"' has no exported member 'maintenanceApi'.
```

### 6.3 Non vérifié dans cet environnement

- `docker compose up` et tests contre un MySQL réel : Docker n’est pas installé ici ;
- import du DDL dans MySQL 8, triggers, vues et migrations sur base vide/existante ;
- flux de bout en bout ESP32 → API → MySQL → interface ;
- performance avec volume réel de mesures ;
- tests navigateur frontend.

---

## 7. Registre priorisé des anomalies et risques

### P0 — à corriger avant toute démonstration web

| ID | Constat | Preuve | Impact | Action recommandée |
|---|---|---|---|---|
| P0-01 | `maintenanceApi` est importé mais inexistant. | `frontend/src/pages/TechMaintenancePage.tsx:5` ; `frontend/src/api/services.ts` n’exporte pas ce service | Le build TypeScript/Vite échoue ; aucun déploiement frontend fiable n’est possible. | Ajouter le service avec `POST /maintenance/capteurs/{id}/calibrations` et `POST /maintenance/interventions`, typer les payloads/réponses, puis refaire build et test. |
| P0-02 | La route maintenance rend `TechFleetPage`, pas `TechMaintenancePage`. | `frontend/src/App.tsx:39` | La maintenance est inaccessible même après correction du build. | Importer et monter `TechMaintenancePage` sur `tech/maintenance`. |

### P1 — à traiter dans le premier sprint de stabilisation

| ID | Constat | Impact | Action recommandée |
|---|---|---|---|
| P1-01 | `.env.example` frontend impose `http://127.0.0.1:8000/api/v1`, ce qui contourne le proxy Vite `/api`. | En usage Docker, mobile, réseau local ou aperçu web, le navigateur cherche son propre localhost et ne joint pas le backend. | Mettre `/api/v1` par défaut pour le dev proxy ; réserver une URL absolue à un fichier de prod documenté. |
| P1-02 | Deux pages sont orphelines : `SitesPage` et `TechMaintenancePage`. | Fonctionnalités existantes mais non accessibles ; dette et confusion. | Soit router/brancher ces pages, soit les retirer/fusionner. |
| P1-03 | La navigation contient des liens sémantiquement faux : « Recommandations » → notifications, « Rapports » → bassins, « Utilisateurs/Paramètres » → profil, « Support » → notifications. | UX trompeuse et fonctionnalités API invisibles. | Établir la carte des écrans MVP, créer les routes dédiées ou masquer les entrées non livrées. |
| P1-04 | Documentation et SQL contradictoires/incomplets : README v1.0/14 tables, DDL v1.3/21 tables, fichier de migration référencé absent, chemins SQL erronés. | Risque de base incomplète et incident de déploiement. | Unifier DDL, Docker, Alembic et README comme décrit au §5.3. |
| P1-05 | Le changement de mot de passe ne révoque pas les tokens déjà émis. | Une session/refresh token volé peut continuer jusqu’à expiration (jusqu’à 7 jours pour refresh). | Stocker une version de session ou les refresh tokens côté serveur ; invalider toutes les sessions à la modification du mot de passe. |
| P1-06 | La validation production du secret ne fait qu’avertir si la clé commence par `dev-`. | Une clé faible de type `change_this...` peut être utilisée en production. | Bloquer le démarrage en production si la clé est par défaut/faible, si `DEBUG=true`, ou si CORS est permissif. |
| P1-07 | Le rate limit fait confiance à `X-Forwarded-For` sans configuration de proxy de confiance. | Un client direct peut forger son IP et contourner la limitation. | N’utiliser ce header qu’après proxy contrôlé, ou normaliser l’IP au niveau du reverse proxy. |
| P1-08 | `IoTService` attrape et ignore toute exception lors de l’écriture des événements. | Cache les erreurs ; après une erreur SQL de flush, une session peut être en rollback et compromettre le commit du lot. | Ne pas masquer les erreurs inattendues ; isoler la fonctionnalité par savepoint ou détecter la migration manquante explicitement. |
| P1-09 | L’audit npm relève 2 vulnérabilités de sévérité haute dans `react-router@7.18.2`. | À analyser avant mise en production (avis GHSA-qwww-vcr4-c8h2). | Mettre à jour vers une version corrigée compatible, vérifier les release notes et exécuter le build/tests. |
| P1-10 | Aucune suite de tests frontend ni test d’intégration avec MySQL. | Les parcours UI/API et le contrat DDL/ORM peuvent régresser sans signal. | Ajouter au minimum tests composants/routes et une CI avec MySQL éphémère. |

### P2 — qualité, résilience et évolutivité

| ID | Constat | Action recommandée |
|---|---|---|
| P2-01 | Les 6 avertissements lint React Hooks/Fast Refresh restent présents. | Mémoriser `load` avec `useCallback`, corriger les dépendances et extraire les exports non composants du contexte si nécessaire. |
| P2-02 | La liste `STATION_API_KEY_HEADER` est configurable mais l’injection FastAPI utilise littéralement `X-Station-Api-Key`. | Soit appliquer réellement la configuration, soit supprimer ce paramètre trompeur. |
| P2-03 | Denylist JWT en mémoire, explicitement MVP. | Redis/DB avec TTL avant plusieurs instances, redémarrages ou haute disponibilité. |
| P2-04 | `SupervisionService` fait plusieurs requêtes par capteur pour les cartes et la fiabilité. | Mesurer avec données réelles ; regrouper les dernières mesures par SQL/window functions si le nombre de capteurs augmente. |
| P2-05 | Des assets et logos sont dupliqués/non utilisés. | Nettoyer ou centraliser les assets après validation visuelle. |
| P2-06 | README frontend parle de `127.0.0.1`, alors que la stratégie proxy relative est préférable. | Réécrire le guide de démarrage et de déploiement. |

---

## 8. Sécurité : bilan détaillé

### Éléments correctement en place

- mots de passe avec bcrypt ;
- JWT access/refresh, `type`, expiration et `jti` ;
- rotation/revocation du refresh présenté ;
- clé de station aléatoire et hashée SHA-256, comparaison constante ;
- authentification séparée station / utilisateur ;
- validation de lot IoT : taille, NaN, bornes extrêmes et horodatage ;
- headers `nosniff`, `DENY`, CSP, referrer/permissions policy, HSTS conditionnel ;
- limitation de requêtes par surface ;
- code de désactivation et contrôle d’appartenance pour le RBAC.

### À ne pas considérer comme « production-ready » sans actions

- denylist en mémoire ;
- pas de révocation globale lors d’un changement de mot de passe ;
- secret production insuffisamment contrôlé au démarrage ;
- `X-Forwarded-For` non fiabilisé ;
- absence d’un mécanisme d’email verification / reset password / MFA (selon niveau de risque attendu) ;
- CORS et secrets Docker de démonstration à remplacer par une configuration externe de production ;
- dépendance React Router signalée par `npm audit`.

---

## 9. Dette de test et stratégie de validation recommandée

### Ce qui est déjà bien testé

Les tests backend couvrent l’import OpenAPI, les gardes d’authentification, le RBAC, le moteur de décision, le calcul santé, la validation de schémas, la sécurité de token, les limites IoT et une partie des middlewares.

### Lacunes principales

1. Aucun test avec MySQL réel, donc triggers, vues, index, contraintes et DDL ne sont pas exécutés en CI.
2. Aucun test d’intégration complet : compte → exploitation → bassin → invitation → station → ingestion → alertes → dashboard.
3. Aucun test frontend (rendu, routes protégées, erreurs API, formulaires, polling).
4. Peu de tests de charge/volume sur les séries de mesures et supervision.

### Pipeline CI minimal à instaurer

1. Backend : format/lint/typecheck, `pytest`, MySQL 8 éphémère, `alembic upgrade`/DDL et tests API end-to-end.
2. Frontend : `npm ci`, `npm run lint`, `npm run build`, tests Vitest/Testing Library.
3. Sécurité : `npm audit --omit=dev`, `pip-audit`, scan des secrets, SAST léger.
4. Contrat : conserver un snapshot OpenAPI et tester les clients frontend contre celui-ci.

---

## 10. Plan de poursuite proposé

### Sprint 0 — remettre le projet exécutable (priorité immédiate)

1. Ajouter `maintenanceApi` et ses types.
2. Corriger la route `/tech/maintenance` et brancher la page réelle.
3. Passer `npm run lint` et `npm run build` sans erreur.
4. Corriger l’URL API relative dans `.env.example`/README.
5. Ajouter au moins un test de build et deux tests de route frontend.

**Résultat attendu :** interface buildable, parcours maintenance accessible, usage dev via proxy fonctionnel.

### Sprint 1 — stabiliser le contrat de données

1. Déclarer un DDL v1.3 unique dans `backend/sql/`.
2. Aligner Docker Compose, README, Alembic et seed sur ce contrat.
3. Ajouter un test MySQL de création à vide et un test de migration.
4. Supprimer/archiver les copies SQL et documents obsolètes.

**Résultat attendu :** installation reproductible d’une base identique dans tous les environnements.

### Sprint 2 — achever le MVP interface

1. Définir précisément les écrans MVP et retirer les liens factices.
2. Brancher sites, membres, paramètres bassin, recommandations, rapports et maintenance selon priorité produit.
3. Ajouter les écrans technicien (logs, rotation clé, calibration) avec protections de rôle visibles.
4. Ajouter des états vides, erreurs, chargement et pagination homogènes.

### Sprint 3 — préproduction

1. Redis pour sessions/révocations et éventuellement rate limit.
2. Validation stricte des secrets/configuration de production.
3. CORS/reverse proxy/HTTPS, sauvegardes MySQL et observabilité.
4. Validation piscicole des seuils et essais terrain ESP32.

---

## Conclusion

Le cœur backend AquaSilure est déjà plus avancé que l’interface : il contient un modèle métier riche, des règles d’autorisation sérieuses et une pipeline IoT crédible. Le dépôt doit maintenant passer d’un état de **prototype backend robuste avec frontend partiellement raccordé** à un MVP démontrable et reproductible.

La correction des deux anomalies P0 frontend est le meilleur premier mouvement : elle est localisée, débloque le build, permet de tester l’interface technique existante et donne une base propre pour la suite.
