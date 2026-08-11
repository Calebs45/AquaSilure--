-- =====================================================================
-- AQUASILURE - Extension v1.2 — Architecture métier / technicien / IoT
-- Additive only (bases v1.1 déjà déployées)
-- =====================================================================

USE aquasilure_db;

-- ---- utilisateurs.role_plateforme -----------------------------------
SET @col := (
  SELECT COUNT(*) FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME='utilisateurs' AND COLUMN_NAME='role_plateforme'
);
SET @sql := IF(@col=0,
  'ALTER TABLE utilisateurs ADD COLUMN role_plateforme ENUM(''CLIENT'',''TECHNICIEN_AQUASILURE'') NOT NULL DEFAULT ''CLIENT'' COMMENT ''Rôle plateforme distinct du RBAC exploitation'' AFTER est_actif',
  'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

-- ---- stations : identité matérielle ---------------------------------
SET @col := (SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='stations' AND COLUMN_NAME='numero_serie');
SET @sql := IF(@col=0, 'ALTER TABLE stations ADD COLUMN numero_serie VARCHAR(100) NULL AFTER identifiant_station', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

SET @col := (SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='stations' AND COLUMN_NAME='adresse_mac');
SET @sql := IF(@col=0, 'ALTER TABLE stations ADD COLUMN adresse_mac VARCHAR(30) NULL AFTER numero_serie', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

SET @col := (SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='stations' AND COLUMN_NAME='rssi_wifi');
SET @sql := IF(@col=0, 'ALTER TABLE stations ADD COLUMN rssi_wifi INT NULL AFTER derniere_activite', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

SET @idx := (SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='stations' AND INDEX_NAME='uq_stations_numero_serie');
SET @sql := IF(@idx=0, 'CREATE UNIQUE INDEX uq_stations_numero_serie ON stations(numero_serie)', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

SET @idx := (SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='stations' AND INDEX_NAME='uq_stations_adresse_mac');
SET @sql := IF(@idx=0, 'CREATE UNIQUE INDEX uq_stations_adresse_mac ON stations(adresse_mac)', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

-- ---- invitations / codes d'activation station -----------------------
CREATE TABLE IF NOT EXISTS invitations_station (
    id_invitation       BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_bassin           BIGINT UNSIGNED NOT NULL,
    id_utilisateur_createur BIGINT UNSIGNED NULL,
    code_activation     VARCHAR(32) NOT NULL COMMENT 'Ex: AQS-84DF-HK22',
    statut              ENUM('EN_ATTENTE','UTILISE','EXPIRE','ANNULE') NOT NULL DEFAULT 'EN_ATTENTE',
    id_station          BIGINT UNSIGNED NULL COMMENT 'Renseigné après claim ESP32',
    date_expiration     DATETIME NOT NULL,
    date_utilisation    DATETIME NULL,
    date_creation       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_invitation_code UNIQUE (code_activation),
    CONSTRAINT fk_inv_bassin FOREIGN KEY (id_bassin)
        REFERENCES bassins(id_bassin) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_inv_createur FOREIGN KEY (id_utilisateur_createur)
        REFERENCES utilisateurs(id_utilisateur) ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT fk_inv_station FOREIGN KEY (id_station)
        REFERENCES stations(id_station) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_inv_bassin_statut ON invitations_station(id_bassin, statut);
