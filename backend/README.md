# AquaSilure Backend

API **FastAPI** professionnelle pour la station intelligente de surveillance et d’assistance à l’élevage du **Silure africain** (*Clarias gariepinus*).

Alignée **strictement** sur le schéma MySQL `aquasilure_db` v1.0  
(14 tables · triggers de cohérence · vues dashboard — **aucune modification** du SQL métier).

---

## Architecture produit (3 surfaces)

```
                 AquaSilure Backend API
                          │
        ┌─────────────────┼─────────────────┐
        ▼                 ▼                 ▼
 Interface Client   Interface Technicien   Station ESP32
 (métier)           (maintenance)          (machine)
```

| Surface | Préfixe | Acteurs | Exemples |
|---------|---------|---------|----------|
| **Métier** | `/auth`, `/exploitations`, `/bassins`, `/stations`, `/alertes`, `/invitations-station`, `/dashboard`… | Propriétaire, Gestionnaire, Observateur | Voir mesures, traiter alertes, générer code d'appairage |
| **Technicien** | `/tech/*` | `role_plateforme=TECHNICIEN_AQUASILURE` | GPIO, calibration, rotate-key, logs bruts, fleet |
| **IoT** | `/iot/*` | ESP32 (`X-Station-Id` + `X-Station-Api-Key`) | register, measurements, heartbeat, discovery, config |

### Appairage d'une station (plus de POST /stations manuel)

1. Client : `POST /invitations-station` → code `AQS-XXXX-XXXX`
2. ESP32 : `POST /iot/register` { code, numero_serie, mac, capteurs[] }
3. Backend crée station + clé API + capteurs automatiquement
4. Client voit la station en vue métier (sans GPIO / clé)

### Paramètres bassin (plus de CRUD /seuils côté client)

`GET/PUT /bassins/{id}/parametres` — min/max fonctionnels ; le backend dérive avertissement/critique.

### Rôles

- **Plateforme** : `CLIENT` | `TECHNICIEN_AQUASILURE` (`utilisateurs.role_plateforme`)
- **Exploitation** : `PROPRIETAIRE` | `GESTIONNAIRE` | `OBSERVATEUR` (+ `TECHNICIEN` legacy)

Extension SQL : `sql/aquasilure_extension_architecture_v1_2.sql`


## Architecture (Clean Architecture / DDD lite)

```
backend/
├── app/
│   ├── main.py                 # Entrypoint FastAPI
│   ├── config/                 # Settings (pydantic-settings)
│   ├── core/                   # Exceptions domaine
│   ├── security/               # JWT, bcrypt, API keys station
│   ├── dependencies/           # Injection FastAPI (user, station, RBAC)
│   ├── middlewares/            # Logging requêtes, error handlers
│   ├── db/                     # Engine async + Base ORM
│   ├── models/                 # 14 modèles SQLAlchemy 2.x
│   ├── schemas/                # DTOs Pydantic v2
│   ├── repositories/           # Accès données (pas de SQL dans services)
│   ├── services/               # Logique métier + Decision Engine IBT
│   ├── api/routes/             # Routes REST versionnées
│   └── utils/                  # Pagination, logging
├── alembic/                    # Migrations (baseline no-op + stamp)
├── sql/aquasilure_schema_v1.sql
├── scripts/seed_demo.py
├── tests/
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── README.md
```

**Flux de dépendances**

```
API (routes) → Services → Repositories → Models → MySQL 8
                 ↘ Decision Engine (IBT)
```

---


## MVP hardening (sécurité opérationnelle)

| Mesure | Détail |
|--------|--------|
| Rate limiting | Auth / IoT / global (configurable `.env`) → HTTP 429 |
| Logout réel | Denylist JWT (`jti`) access + refresh ; rotation au refresh |
| Validation IoT | Taille lot, NaN/plage valeurs, skew horodatage passé/futur |
| Security headers | `X-Content-Type-Options`, `X-Frame-Options`, CSP, HSTS (prod) |
| Rapports | `GET /api/v1/rapports/bassin/{id}/synthese?jours=7` |

Variables : voir `.env.example` (`RATE_LIMIT_*`, `IOT_*`, `SECURITY_HEADERS_ENABLED`).

> Denylist JWT = mémoire processus (MVP mono-instance). Multi-replicas → Redis.

## Stack

| Couche | Techno |
|--------|--------|
| Runtime | Python 3.12 |
| API | FastAPI + Uvicorn |
| Validation | Pydantic v2 |
| ORM | SQLAlchemy 2.x async (`Mapped` / `mapped_column`) |
| DB driver | `aiomysql` (async) · `PyMySQL` (Alembic / sync) |
| Migrations | Alembic |
| Auth user | JWT (access + refresh) + bcrypt |
| Auth station | `X-Station-Id` + `X-Station-Api-Key` (SHA-256) |
| Conteneurs | Docker + docker-compose |
| Tests | pytest + pytest-asyncio |

---

## Démarrage rapide

### Option A — Docker (recommandé)

```bash
cd backend
docker compose up -d --build
# API  → http://localhost:8000
# Docs → http://localhost:8000/docs
```

Le schéma SQL est appliqué automatiquement au premier démarrage MySQL.

### Option B — Local

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # adapter MYSQL_* et SECRET_KEY

# Appliquer le schéma officiel
mysql -u root -p < sql/aquasilure_schema_v1.sql

# (optionnel) marquer Alembic
alembic stamp 0001_baseline

uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Données de démonstration

Après la migration v1.4, initialisez d’abord le référentiel biologique puis les données IoT :

```bash
python -m scripts.seed_biological_reference
python -m scripts.seed_demo
# Client : admin@aquasilure.cm / Admin123!
# Tech   : tech@aquasilure.cm / Tech1234!
# Station: ESP32-DEMO-001
# API key: affichée une seule fois
```

> Le référentiel Clarias livré par le script est marqué `PROVISOIRE`. Ses plages doivent être validées par un spécialiste aquacole avant toute utilisation de production.

---

## Authentification

### Utilisateur (JWT)

```http
POST /api/v1/auth/register
POST /api/v1/auth/login
→ { "access_token", "refresh_token", "token_type": "bearer", "expires_in" }

Authorization: Bearer <access_token>
POST /api/v1/auth/refresh
POST /api/v1/auth/logout
```

### Station ESP32

```http
POST /api/v1/station/auth          # body: identifiant + api_key
POST /api/v1/station/lot           # headers X-Station-Id + X-Station-Api-Key
POST /api/v1/station/heartbeat
POST /api/v1/station/log
GET  /api/v1/station/config
```

La clé API n’est stockée qu’en **hash SHA-256**.  
Elle n’est renvoyée qu’à la création de station ou via `POST /stations/{id}/rotate-key`.

---

## Endpoints principaux

Préfixe global : **`/api/v1`**

| Groupe | Chemins |
|--------|---------|
| Health | `GET /health` · `GET /ready` |
| Auth | `/auth/register` · `login` · `refresh` · `logout` · `me` |
| Users | `/users` · `/users/{id}` · activate/deactivate |
| Exploitations | CRUD + `/membres` |
| Bassins | CRUD |
| Stations | CRUD · rotate-key · journaux |
| Capteurs | CRUD |
| Seuils | CRUD (soft-disable) |
| Lots / Mesures | lecture JWT |
| Analyses / Recommandations | lecture + maj statut |
| Alertes | liste · détail · prise en compte / résolution · manuelle |
| Nourrissages | CRUD métier |
| Dashboard | `/dashboard/overview` · `/dashboard/historique-mesures` |
| Logs | `/logs` |
| Station ESP32 | `/station/*` |
| IoT legacy | `/iot/*` (compat) |

Swagger : `/docs` · ReDoc : `/redoc`

---

## Pipeline IoT (ingestion)

1. Auth station (clé API).
2. Validation des `code_capteur` contre la station.
3. Insert `lots_acquisition` + `mesures` (idempotence sur `identifiant_lot`).
4. **Decision Engine v1.0.0** :
   - compare aux seuils actifs du bassin ;
   - calcule le **score IBT** (0–100) et l’**état** ;
   - crée `analyses_bien_etre`, `recommandations`, `alertes`.
5. Réponse avec `score_ibt`, `etat`, `alertes_creees`.

Exemple payload :

```json
{
  "identifiant_lot": "LOT-2026-08-01-001",
  "date_mesure": "2026-08-01T08:15:00.000",
  "mesures": [
    { "code_capteur": "TEMP-01", "valeur": 27.4, "qualite": "VALIDE" },
    { "code_capteur": "PH-01", "valeur": 7.1, "qualite": "VALIDE" },
    { "code_capteur": "DO-01", "valeur": 4.8, "qualite": "VALIDE" }
  ]
}
```

---

## RBAC (par exploitation)

Les droits **ne sont jamais** sur `Utilisateur`. Ils viennent de `MembreExploitation` :

```
Utilisateur → MembreExploitation (role + est_actif) → Exploitation
```

| Rôle | Droits |
|------|--------|
| PROPRIETAIRE | Tout + **gestion membres** (invite / rôle / activate / deactivate / remove) |
| GESTIONNAIRE | Config exploitation, bassins, stations, seuils — **pas** les comptes |
| TECHNICIEN | Stations, capteurs, seuils, analyses, alertes, nourrissages |
| OBSERVATEUR | Lecture seule |

### Membres (admin)

```
GET    /api/v1/exploitations/{id}/members
POST   /api/v1/exploitations/{id}/members
GET    /api/v1/exploitations/{id}/members/{id_utilisateur}
PATCH  /api/v1/exploitations/{id}/members/{id_utilisateur}/change-role
PATCH  /api/v1/exploitations/{id}/members/{id_utilisateur}/activate
PATCH  /api/v1/exploitations/{id}/members/{id_utilisateur}/deactivate
DELETE /api/v1/exploitations/{id}/members/{id_utilisateur}
```

Règles métier :
- pas d’auto-désactivation / auto-réactivation (400)
- au moins un **PROPRIETAIRE actif** (409)
- périmètre strict de l’exploitation (403)
- audit (`journaux_audit`) + notification in-app

### Users (profil uniquement)

```
GET   /api/v1/users/me
PATCH /api/v1/users/me
PATCH /api/v1/users/me/password
GET   /api/v1/users/search?q=
GET   /api/v1/users/{id}
```

Extension SQL : `sql/aquasilure_extension_members_v1_1.sql`  
(`est_actif` sur membres + tables audit/notifications).

---

## Alembic

Le schéma canonique (tables **+ triggers + vues**) reste le fichier SQL.

```bash
# Après import SQL
alembic stamp 0001_baseline

# Évolutions ORM ultérieures
alembic revision --autogenerate -m "add column X"
alembic upgrade head
```

---

## Tests

```bash
pip install -r requirements.txt
pytest -q
```

Couverture unitaire sans MySQL : sécurité, schemas, decision engine, OpenAPI, pagination.

---

## Production — checklist

1. `SECRET_KEY` long et aléatoire  
2. Ne pas committer `.env`  
3. Appliquer `sql/aquasilure_schema_v1.sql` (pas seulement `create_all`)  
4. Valider scientifiquement les seuils biologiques  
5. HTTPS + CORS restreint  
6. Sauvegardes MySQL régulières  
7. Les triggers MySQL garantissent la cohérence même hors API  

---

## Compatibilité schéma SQL

Le backend **ne modifie pas** :

- tables / colonnes  
- clés étrangères / ON DELETE  
- CHECKs  
- triggers  
- vues (`vue_dernieres_mesures`, `vue_alertes_actives`)

Les modèles ORM et les services sont calés sur ce contrat.

---

## Licence / projet

**AquaSilure** — Backend opérationnel v1.0 — prêt pour dashboard React/Vue/Angular et stations ESP32.
