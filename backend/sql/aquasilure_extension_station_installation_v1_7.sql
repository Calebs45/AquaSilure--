-- AQUASILURE v1.7 — Installation technique, déploiement configuration, ACK et heartbeat
USE aquasilure_db;

-- Prefer Alembic migration 0008 for existing databases. This extension is for fresh Docker initialization.
ALTER TABLE stations ADD COLUMN IF NOT EXISTS configuration_version_appliquee INT NULL;
ALTER TABLE stations ADD COLUMN IF NOT EXISTS derniere_sync_configuration DATETIME NULL;
ALTER TABLE stations ADD COLUMN IF NOT EXISTS temperature_esp_c DOUBLE NULL;

CREATE TABLE IF NOT EXISTS installations_techniques (
 id_installation BIGINT AUTO_INCREMENT PRIMARY KEY,
 id_bassin BIGINT UNSIGNED NOT NULL,
 id_invitation BIGINT UNSIGNED NULL UNIQUE,
 id_station BIGINT UNSIGNED NULL,
 id_technicien BIGINT UNSIGNED NULL,
 id_configuration_bassin BIGINT NULL,
 statut VARCHAR(40) NOT NULL DEFAULT 'PENDING',
 notes TEXT NULL,
 resultat_test_json TEXT NULL,
 date_debut DATETIME NULL,
 date_fin DATETIME NULL,
 date_creation DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 date_modification DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 FOREIGN KEY (id_bassin) REFERENCES bassins(id_bassin) ON DELETE CASCADE,
 FOREIGN KEY (id_invitation) REFERENCES invitations_station(id_invitation) ON DELETE SET NULL,
 FOREIGN KEY (id_station) REFERENCES stations(id_station) ON DELETE SET NULL,
 FOREIGN KEY (id_technicien) REFERENCES utilisateurs(id_utilisateur) ON DELETE SET NULL,
 FOREIGN KEY (id_configuration_bassin) REFERENCES configurations_bassin(id_configuration_bassin) ON DELETE SET NULL,
 INDEX idx_installation_bassin_statut (id_bassin, statut),
 INDEX idx_installation_technicien (id_technicien)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS configurations_station (
 id_configuration_station BIGINT AUTO_INCREMENT PRIMARY KEY,
 id_station BIGINT UNSIGNED NOT NULL,
 version INT NOT NULL,
 intervalle_mesure_sec INT NOT NULL DEFAULT 60,
 intervalle_upload_sec INT NOT NULL DEFAULT 300,
 intervalle_heartbeat_sec INT NOT NULL DEFAULT 30,
 timezone VARCHAR(64) NOT NULL DEFAULT 'Africa/Douala',
 payload_json TEXT NULL,
 est_active BOOLEAN NOT NULL DEFAULT TRUE,
 date_creation DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY (id_station) REFERENCES stations(id_station) ON DELETE CASCADE,
 UNIQUE KEY uq_station_configuration_version (id_station, version),
 INDEX idx_station_config_active (id_station, est_active)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS deploiements_configuration (
 id_deploiement BIGINT AUTO_INCREMENT PRIMARY KEY,
 id_station BIGINT UNSIGNED NOT NULL,
 id_configuration_bassin BIGINT NOT NULL,
 id_configuration_station BIGINT NULL,
 version_configuration_bassin INT NOT NULL,
 statut VARCHAR(30) NOT NULL DEFAULT 'PENDING',
 date_envoi DATETIME NULL,
 date_reception DATETIME NULL,
 date_application DATETIME NULL,
 date_ack DATETIME NULL,
 erreur TEXT NULL,
 date_creation DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY (id_station) REFERENCES stations(id_station) ON DELETE CASCADE,
 FOREIGN KEY (id_configuration_bassin) REFERENCES configurations_bassin(id_configuration_bassin) ON DELETE RESTRICT,
 FOREIGN KEY (id_configuration_station) REFERENCES configurations_station(id_configuration_station) ON DELETE SET NULL,
 INDEX idx_deployment_station_status (id_station, statut)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS heartbeats_station (
 id_heartbeat BIGINT AUTO_INCREMENT PRIMARY KEY,
 id_station BIGINT UNSIGNED NOT NULL,
 rssi_wifi INT NULL,
 batterie_pct DOUBLE NULL,
 tension_v DOUBLE NULL,
 uptime_secondes INT NULL,
 version_firmware VARCHAR(50) NULL,
 message VARCHAR(500) NULL,
 date_reception DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY (id_station) REFERENCES stations(id_station) ON DELETE CASCADE,
 INDEX idx_heartbeat_station_date (id_station, date_reception)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
