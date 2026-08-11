-- =====================================================================
-- AQUASILURE v1.4 — Référentiel biologique et configurations bassin
-- Migration additive : conserve les tables v1.3, mesures, alertes et seuils.
-- Appliquer après aquasilure_schema_v1.sql + extensions v1.2/v1.3.
-- =====================================================================

USE aquasilure_db;

CREATE TABLE IF NOT EXISTS especes (
    id_espece           BIGINT AUTO_INCREMENT PRIMARY KEY,
    code                VARCHAR(50) NOT NULL,
    nom_scientifique    VARCHAR(150) NOT NULL,
    nom_commun          VARCHAR(150) NOT NULL,
    famille             VARCHAR(120) NULL,
    description         TEXT NULL,
    image_url           VARCHAR(500) NULL,
    statut_validation   VARCHAR(20) NOT NULL DEFAULT 'PROVISOIRE',
    est_actif           BOOLEAN NOT NULL DEFAULT TRUE,
    date_creation       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    date_modification   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT uq_especes_code UNIQUE (code),
    CONSTRAINT uq_especes_scientifique UNIQUE (nom_scientifique),
    CONSTRAINT chk_especes_validation CHECK (statut_validation IN ('PROVISOIRE','VALIDE','ARCHIVEE'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS types_parametre (
    id_type_parametre   BIGINT AUTO_INCREMENT PRIMARY KEY,
    code                VARCHAR(50) NOT NULL,
    libelle             VARCHAR(120) NOT NULL,
    description         TEXT NULL,
    unite_defaut        VARCHAR(20) NOT NULL,
    code_capteur_legacy VARCHAR(50) NULL,
    est_actif           BOOLEAN NOT NULL DEFAULT TRUE,
    date_creation       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    date_modification   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT uq_types_parametre_code UNIQUE (code),
    CONSTRAINT uq_types_parametre_legacy UNIQUE (code_capteur_legacy)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS parametres_reference (
    id_parametre_reference BIGINT AUTO_INCREMENT PRIMARY KEY,
    id_espece           BIGINT NOT NULL,
    id_type_parametre   BIGINT NOT NULL,
    unite               VARCHAR(20) NOT NULL,
    minimum             DOUBLE NULL,
    maximum             DOUBLE NULL,
    optimum_min         DOUBLE NULL,
    optimum_max         DOUBLE NULL,
    avertissement_min   DOUBLE NULL,
    avertissement_max   DOUBLE NULL,
    critique_min        DOUBLE NULL,
    critique_max        DOUBLE NULL,
    description         TEXT NULL,
    source              VARCHAR(255) NULL,
    statut_validation   VARCHAR(20) NOT NULL DEFAULT 'PROVISOIRE',
    version             INT NOT NULL DEFAULT 1,
    est_actif           BOOLEAN NOT NULL DEFAULT TRUE,
    date_creation       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    date_modification   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_ref_espece FOREIGN KEY (id_espece) REFERENCES especes(id_espece) ON DELETE RESTRICT,
    CONSTRAINT fk_ref_type FOREIGN KEY (id_type_parametre) REFERENCES types_parametre(id_type_parametre) ON DELETE RESTRICT,
    CONSTRAINT uq_ref_espece_param_version UNIQUE (id_espece, id_type_parametre, version),
    CONSTRAINT chk_ref_validation CHECK (statut_validation IN ('PROVISOIRE','VALIDE','ARCHIVEE'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX idx_ref_espece_actif ON parametres_reference(id_espece, est_actif);

-- Additive nullable foreign key: old free-text bassins.espece remains valid during migration.
SET @col_exists := (SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='bassins' AND COLUMN_NAME='id_espece');
SET @sql := IF(@col_exists=0, 'ALTER TABLE bassins ADD COLUMN id_espece BIGINT NULL AFTER id_site', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;
SET @idx_exists := (SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='bassins' AND INDEX_NAME='idx_bassins_espece');
SET @sql := IF(@idx_exists=0, 'CREATE INDEX idx_bassins_espece ON bassins(id_espece)', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;
-- FK is deliberately created only after the column exists; ignore duplicate constraint deployments.
SET @fk_exists := (SELECT COUNT(*) FROM information_schema.TABLE_CONSTRAINTS WHERE CONSTRAINT_SCHEMA=DATABASE() AND TABLE_NAME='bassins' AND CONSTRAINT_NAME='fk_bassins_espece');
SET @sql := IF(@fk_exists=0, 'ALTER TABLE bassins ADD CONSTRAINT fk_bassins_espece FOREIGN KEY (id_espece) REFERENCES especes(id_espece) ON DELETE SET NULL ON UPDATE CASCADE', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

CREATE TABLE IF NOT EXISTS configurations_bassin (
    id_configuration_bassin BIGINT AUTO_INCREMENT PRIMARY KEY,
    id_bassin           BIGINT UNSIGNED NOT NULL,
    id_espece           BIGINT NOT NULL,
    id_utilisateur_createur BIGINT UNSIGNED NULL,
    version             INT NOT NULL,
    statut              VARCHAR(20) NOT NULL DEFAULT 'BROUILLON',
    origine             VARCHAR(30) NOT NULL DEFAULT 'REFERENCE',
    motif               TEXT NULL,
    est_active          BOOLEAN NOT NULL DEFAULT FALSE,
    date_activation     DATETIME NULL,
    date_creation       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_config_bassin FOREIGN KEY (id_bassin) REFERENCES bassins(id_bassin) ON DELETE CASCADE,
    CONSTRAINT fk_config_espece FOREIGN KEY (id_espece) REFERENCES especes(id_espece) ON DELETE RESTRICT,
    CONSTRAINT fk_config_createur FOREIGN KEY (id_utilisateur_createur) REFERENCES utilisateurs(id_utilisateur) ON DELETE SET NULL,
    CONSTRAINT uq_configuration_bassin_version UNIQUE (id_bassin, version)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX idx_configuration_bassin_active ON configurations_bassin(id_bassin, est_active);

CREATE TABLE IF NOT EXISTS configuration_bassin_parametres (
    id_configuration_bassin_parametre BIGINT AUTO_INCREMENT PRIMARY KEY,
    id_configuration_bassin BIGINT NOT NULL,
    id_type_parametre   BIGINT NOT NULL,
    id_parametre_reference BIGINT NULL,
    unite               VARCHAR(20) NOT NULL,
    minimum             DOUBLE NULL,
    maximum             DOUBLE NULL,
    optimum_min         DOUBLE NULL,
    optimum_max         DOUBLE NULL,
    avertissement_min   DOUBLE NULL,
    avertissement_max   DOUBLE NULL,
    critique_min        DOUBLE NULL,
    critique_max        DOUBLE NULL,
    est_actif           BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT fk_config_param_config FOREIGN KEY (id_configuration_bassin) REFERENCES configurations_bassin(id_configuration_bassin) ON DELETE CASCADE,
    CONSTRAINT fk_config_param_type FOREIGN KEY (id_type_parametre) REFERENCES types_parametre(id_type_parametre) ON DELETE RESTRICT,
    CONSTRAINT fk_config_param_ref FOREIGN KEY (id_parametre_reference) REFERENCES parametres_reference(id_parametre_reference) ON DELETE SET NULL,
    CONSTRAINT uq_configuration_parametre UNIQUE (id_configuration_bassin, id_type_parametre)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS historique_configurations (
    id_historique_configuration BIGINT AUTO_INCREMENT PRIMARY KEY,
    id_configuration_bassin BIGINT NOT NULL,
    id_utilisateur      BIGINT UNSIGNED NULL,
    action              VARCHAR(80) NOT NULL,
    motif               TEXT NULL,
    ancienne_valeur     TEXT NULL,
    nouvelle_valeur     TEXT NULL,
    date_creation       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_histo_config FOREIGN KEY (id_configuration_bassin) REFERENCES configurations_bassin(id_configuration_bassin) ON DELETE CASCADE,
    CONSTRAINT fk_histo_config_user FOREIGN KEY (id_utilisateur) REFERENCES utilisateurs(id_utilisateur) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX idx_histo_configuration_date ON historique_configurations(id_configuration_bassin, date_creation);

-- Provisional catalog for Clarias gariepinus. Values must be validated by a fish-health expert before production use.
INSERT IGNORE INTO especes (code, nom_scientifique, nom_commun, famille, description, statut_validation, est_actif)
VALUES ('CLARIAS_GARIEPINUS', 'Clarias gariepinus', 'Silure africain', 'Clariidae', 'Référence de démonstration — validation scientifique requise.', 'PROVISOIRE', TRUE);

INSERT IGNORE INTO types_parametre (code, libelle, unite_defaut, code_capteur_legacy) VALUES
('TEMP', 'Température', '°C', 'TEMPERATURE'),
('PH', 'Potentiel hydrogène', 'pH', 'PH'),
('OXYGEN', 'Oxygène dissous', 'mg/L', 'OXYGENE_DISSOUS'),
('TURBIDITY', 'Turbidité', 'NTU', 'TURBIDITE'),
('WATER_LEVEL', 'Niveau d''eau', '%', 'NIVEAU_EAU'),
('FEED_LEVEL', 'Niveau d''aliment', '%', 'NIVEAU_ALIMENT');

-- The service/seed creates versions and configuration snapshots; this SQL only establishes the catalog.
