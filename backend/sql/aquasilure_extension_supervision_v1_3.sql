-- =====================================================================
-- AQUASILURE - Extension v1.3 — Supervision (Sites, enrichissements, santé)
-- Additive only — bases v1.2 déjà déployées
-- Compatible dashboards F7 Bassin / F8 Station / F9 Capteur
-- =====================================================================

USE aquasilure_db;

-- ---- sites (Exploitation → Site → Bassin) ---------------------------
CREATE TABLE IF NOT EXISTS sites (
    id_site             BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_exploitation     BIGINT UNSIGNED NOT NULL,
    nom                 VARCHAR(150) NOT NULL,
    code_site           VARCHAR(50) NULL,
    localisation        VARCHAR(255) NULL,
    description         TEXT NULL,
    latitude            DECIMAL(10,7) NULL,
    longitude           DECIMAL(10,7) NULL,
    est_actif           BOOLEAN NOT NULL DEFAULT TRUE,
    date_creation       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    date_modification   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
                                  ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_sites_exploitation FOREIGN KEY (id_exploitation)
        REFERENCES exploitations(id_exploitation)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT uq_sites_exploitation_nom UNIQUE (id_exploitation, nom)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_sites_exploitation ON sites(id_exploitation);

-- ---- bassins enrichis -----------------------------------------------
SET @c := (SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='bassins' AND COLUMN_NAME='id_site');
SET @sql := IF(@c=0, 'ALTER TABLE bassins ADD COLUMN id_site BIGINT UNSIGNED NULL AFTER id_exploitation', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

SET @c := (SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='bassins' AND COLUMN_NAME='code_bassin');
SET @sql := IF(@c=0, 'ALTER TABLE bassins ADD COLUMN code_bassin VARCHAR(50) NULL AFTER nom', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

SET @c := (SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='bassins' AND COLUMN_NAME='type_bassin');
SET @sql := IF(@c=0, 'ALTER TABLE bassins ADD COLUMN type_bassin VARCHAR(80) NULL COMMENT ''Ex: bache, beton, montee'' AFTER code_bassin', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

SET @c := (SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='bassins' AND COLUMN_NAME='superficie_m2');
SET @sql := IF(@c=0, 'ALTER TABLE bassins ADD COLUMN superficie_m2 DECIMAL(10,2) NULL AFTER profondeur_m', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

SET @c := (SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='bassins' AND COLUMN_NAME='capacite_poissons');
SET @sql := IF(@c=0, 'ALTER TABLE bassins ADD COLUMN capacite_poissons INT UNSIGNED NULL AFTER superficie_m2', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

SET @c := (SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='bassins' AND COLUMN_NAME='nombre_poissons');
SET @sql := IF(@c=0, 'ALTER TABLE bassins ADD COLUMN nombre_poissons INT UNSIGNED NULL AFTER capacite_poissons', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

SET @c := (SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='bassins' AND COLUMN_NAME='date_mise_en_service');
SET @sql := IF(@c=0, 'ALTER TABLE bassins ADD COLUMN date_mise_en_service DATE NULL AFTER nombre_poissons', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

-- FK bassins → sites (si absente)
SET @fk := (
  SELECT COUNT(*) FROM information_schema.TABLE_CONSTRAINTS
  WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='bassins' AND CONSTRAINT_NAME='fk_bassins_site'
);
SET @sql := IF(@fk=0,
  'ALTER TABLE bassins ADD CONSTRAINT fk_bassins_site FOREIGN KEY (id_site) REFERENCES sites(id_site) ON DELETE SET NULL ON UPDATE CASCADE',
  'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

CREATE INDEX idx_bassins_site ON bassins(id_site);

-- ---- stations enrichies (supervision technique) ---------------------
SET @c := (SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='stations' AND COLUMN_NAME='batterie_pct');
SET @sql := IF(@c=0, 'ALTER TABLE stations ADD COLUMN batterie_pct DECIMAL(5,2) NULL AFTER rssi_wifi', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

SET @c := (SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='stations' AND COLUMN_NAME='tension_v');
SET @sql := IF(@c=0, 'ALTER TABLE stations ADD COLUMN tension_v DECIMAL(6,3) NULL AFTER batterie_pct', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

SET @c := (SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='stations' AND COLUMN_NAME='uptime_secondes');
SET @sql := IF(@c=0, 'ALTER TABLE stations ADD COLUMN uptime_secondes BIGINT UNSIGNED NULL AFTER tension_v', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

SET @c := (SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='stations' AND COLUMN_NAME='ssid');
SET @sql := IF(@c=0, 'ALTER TABLE stations ADD COLUMN ssid VARCHAR(64) NULL AFTER uptime_secondes', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

SET @c := (SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='stations' AND COLUMN_NAME='ip_locale');
SET @sql := IF(@c=0, 'ALTER TABLE stations ADD COLUMN ip_locale VARCHAR(45) NULL AFTER ssid', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

SET @c := (SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='stations' AND COLUMN_NAME='nb_redemarrages');
SET @sql := IF(@c=0, 'ALTER TABLE stations ADD COLUMN nb_redemarrages INT UNSIGNED NOT NULL DEFAULT 0 AFTER ip_locale', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

SET @c := (SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='stations' AND COLUMN_NAME='date_derniere_maintenance');
SET @sql := IF(@c=0, 'ALTER TABLE stations ADD COLUMN date_derniere_maintenance DATETIME NULL AFTER nb_redemarrages', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

-- ---- capteurs enrichis ----------------------------------------------
SET @c := (SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='capteurs' AND COLUMN_NAME='numero_serie');
SET @sql := IF(@c=0, 'ALTER TABLE capteurs ADD COLUMN numero_serie VARCHAR(100) NULL AFTER code_capteur', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

SET @c := (SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='capteurs' AND COLUMN_NAME='fabricant');
SET @sql := IF(@c=0, 'ALTER TABLE capteurs ADD COLUMN fabricant VARCHAR(100) NULL AFTER modele', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

SET @c := (SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='capteurs' AND COLUMN_NAME='date_prochaine_calibration');
SET @sql := IF(@c=0, 'ALTER TABLE capteurs ADD COLUMN date_prochaine_calibration DATETIME NULL AFTER date_calibrage', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

SET @c := (SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='capteurs' AND COLUMN_NAME='id_capteur_remplace');
SET @sql := IF(@c=0, 'ALTER TABLE capteurs ADD COLUMN id_capteur_remplace BIGINT UNSIGNED NULL AFTER date_prochaine_calibration', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

-- ---- calibrations_capteur -------------------------------------------
CREATE TABLE IF NOT EXISTS calibrations_capteur (
    id_calibration      BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_capteur          BIGINT UNSIGNED NOT NULL,
    id_utilisateur      BIGINT UNSIGNED NULL,
    methode             VARCHAR(120) NULL,
    resultat            VARCHAR(80) NULL COMMENT 'OK, ECHEC, PARTIEL',
    notes               TEXT NULL,
    date_calibration    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    date_prochaine      DATETIME NULL,
    CONSTRAINT fk_calib_capteur FOREIGN KEY (id_capteur)
        REFERENCES capteurs(id_capteur) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_calib_user FOREIGN KEY (id_utilisateur)
        REFERENCES utilisateurs(id_utilisateur) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_calib_capteur_date ON calibrations_capteur(id_capteur, date_calibration);

-- ---- interventions_maintenance --------------------------------------
CREATE TABLE IF NOT EXISTS interventions_maintenance (
    id_intervention     BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_exploitation     BIGINT UNSIGNED NULL,
    id_bassin           BIGINT UNSIGNED NULL,
    id_station          BIGINT UNSIGNED NULL,
    id_capteur          BIGINT UNSIGNED NULL,
    id_utilisateur      BIGINT UNSIGNED NULL,
    type_intervention   VARCHAR(80) NOT NULL COMMENT 'INSTALLATION, CALIBRATION, NETTOYAGE, REMPLACEMENT, DIAGNOSTIC, AUTRE',
    titre               VARCHAR(150) NOT NULL,
    compte_rendu        TEXT NULL,
    pieces_remplacees   TEXT NULL,
    date_intervention   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    date_creation       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_interv_exp FOREIGN KEY (id_exploitation)
        REFERENCES exploitations(id_exploitation) ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT fk_interv_bassin FOREIGN KEY (id_bassin)
        REFERENCES bassins(id_bassin) ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT fk_interv_station FOREIGN KEY (id_station)
        REFERENCES stations(id_station) ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT fk_interv_capteur FOREIGN KEY (id_capteur)
        REFERENCES capteurs(id_capteur) ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT fk_interv_user FOREIGN KEY (id_utilisateur)
        REFERENCES utilisateurs(id_utilisateur) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_interv_bassin_date ON interventions_maintenance(id_bassin, date_intervention);
CREATE INDEX idx_interv_station_date ON interventions_maintenance(id_station, date_intervention);

-- ---- evenements (timeline unifiée) ----------------------------------
CREATE TABLE IF NOT EXISTS evenements (
    id_evenement        BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_exploitation     BIGINT UNSIGNED NULL,
    id_site             BIGINT UNSIGNED NULL,
    id_bassin           BIGINT UNSIGNED NULL,
    id_station          BIGINT UNSIGNED NULL,
    id_capteur          BIGINT UNSIGNED NULL,
    type_evenement      VARCHAR(80) NOT NULL COMMENT 'MESURE, ALERTE, ANALYSE, MAINTENANCE, CALIBRATION, STATION, SYSTEME',
    niveau              ENUM('INFO','AVERTISSEMENT','ERREUR','CRITIQUE') NOT NULL DEFAULT 'INFO',
    titre               VARCHAR(150) NOT NULL,
    message             TEXT NULL,
    payload_json        TEXT NULL,
    date_evenement      DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    CONSTRAINT fk_evt_exp FOREIGN KEY (id_exploitation)
        REFERENCES exploitations(id_exploitation) ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT fk_evt_site FOREIGN KEY (id_site)
        REFERENCES sites(id_site) ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT fk_evt_bassin FOREIGN KEY (id_bassin)
        REFERENCES bassins(id_bassin) ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT fk_evt_station FOREIGN KEY (id_station)
        REFERENCES stations(id_station) ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT fk_evt_capteur FOREIGN KEY (id_capteur)
        REFERENCES capteurs(id_capteur) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_evt_bassin_date ON evenements(id_bassin, date_evenement);
CREATE INDEX idx_evt_station_date ON evenements(id_station, date_evenement);
CREATE INDEX idx_evt_type_date ON evenements(type_evenement, date_evenement);

-- ---- recommandations enrichies (IA) ---------------------------------
SET @c := (SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='recommandations' AND COLUMN_NAME='confiance');
SET @sql := IF(@c=0, 'ALTER TABLE recommandations ADD COLUMN confiance DECIMAL(5,2) NULL COMMENT ''0-100'' AFTER message', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

SET @c := (SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='recommandations' AND COLUMN_NAME='benefice_attendu');
SET @sql := IF(@c=0, 'ALTER TABLE recommandations ADD COLUMN benefice_attendu VARCHAR(255) NULL AFTER confiance', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

SET @c := (SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='recommandations' AND COLUMN_NAME='delai_recommande');
SET @sql := IF(@c=0, 'ALTER TABLE recommandations ADD COLUMN delai_recommande VARCHAR(80) NULL AFTER benefice_attendu', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;
