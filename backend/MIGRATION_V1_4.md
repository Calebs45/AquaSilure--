# Migration AquaSilure v1.4–v1.7 — Référentiel biologique, cycle d'installation et assistant bassin

La v1.4 est **additive** : elle conserve utilisateurs, exploitations, bassins, stations, capteurs, lots, mesures, analyses, alertes et seuils existants.

Elle ajoute :

- espèces ;
- types de paramètres ;
- paramètres biologiques de référence ;
- configurations bassin versionnées ;
- paramètres de configuration ;
- historique de configuration ;
- `bassins.id_espece` nullable ;
- `bassins.statut_operationnel` pour le cycle `CONFIGURATION_REQUIRED → READY_FOR_INSTALLATION → INSTALLATION_PENDING → INSTALLING → ONLINE`. 

## Sauvegarde obligatoire

Avant une migration sur une base non jetable :

```bash
mysqldump -u <user> -p aquasilure_db > aquasilure_before_v14.sql
```

## Base existante

```bash
cd backend
source .venv/bin/activate
alembic upgrade head
python -m scripts.seed_biological_reference
python -m scripts.seed_demo
```

Sous PowerShell Windows :

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
alembic upgrade head
python -m scripts.seed_biological_reference
python -m scripts.seed_demo
```

## Docker

Pour une base Docker déjà initialisée :

```bash
cd backend
docker compose up -d --build
docker compose exec api alembic upgrade head
docker compose exec api python -m scripts.seed_biological_reference
docker compose exec api python -m scripts.seed_demo
```

Pour une base Docker de démonstration jetable, le fichier `docker-compose.yml` applique l’extension SQL v1.4 lors de sa première initialisation. Les scripts de seed restent nécessaires pour charger le référentiel provisoire et les données de télémétrie.

## Important — validation scientifique

Les plages initiales `Clarias gariepinus` sont explicitement enregistrées avec :

```text
statut_validation = PROVISOIRE
```

Elles permettent de valider la chaîne technique. Elles ne doivent pas être considérées comme une prescription scientifique de production avant validation par un expert aquacole / vétérinaire.
