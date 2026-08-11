-- =====================================================================
-- AQUASILURE - Extension v1.1 (bases déjà installées en v1.0 uniquement)
--
-- Pour une installation NEUVE, utilisez directement :
--   sql/aquasilure_schema_v1.sql  (déjà en v1.1 complète)
--
-- Ce script n'est utile que pour migrer une base v1.0 existante.
-- Idempotent (garde-fous information_schema).
-- =====================================================================

USE aquasilure_db;

-- ---- membres_exploitation.est_actif ---------------------------------
SET @col_exists := (
    SELECT COUNT(*)
    FROM information_schema.COLUMNS
    WHERE TABLE_SCHEMA = DATABASE()
      AND TABLE_NAME = 'membres_exploitation'
      AND COLUMN_NAME = 'est_actif'
);

SET @sql := IF(
    @col_exists = 0,
    'ALTER TABLE membres_exploitation ADD COLUMN est_actif BOOLEAN NOT NULL DEFAULT TRUE COMMENT ''Adhesion active dans cette exploitation'' AFTER role',
    'SELECT 1'
);
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

SET @idx_exists := (
    SELECT COUNT(*)
    FROM information_schema.STATISTICS
    WHERE TABLE_SCHEMA = DATABASE()
      AND TABLE_NAME = 'membres_exploitation'
      AND INDEX_NAME = 'idx_membres_exp_actif'
);

SET @sql := IF(
    @idx_exists = 0,
    'CREATE INDEX idx_membres_exp_actif ON membres_exploitation(id_exploitation, est_actif)',
    'SELECT 1'
);
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- ---- journaux_audit -------------------------------------------------
CREATE TABLE IF NOT EXISTS journaux_audit (
    id_audit            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_exploitation     BIGINT UNSIGNED NULL,
    id_acteur           BIGINT UNSIGNED NULL,
    id_cible            BIGINT UNSIGNED NULL,
    action              VARCHAR(80)  NOT NULL,
    entite              VARCHAR(80)  NOT NULL,
    ancienne_valeur     TEXT NULL,
    nouvelle_valeur     TEXT NULL,
    ip_adresse          VARCHAR(45)  NULL,
    detail              TEXT NULL,
    date_creation       DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    CONSTRAINT fk_audit_exploitation FOREIGN KEY (id_exploitation)
        REFERENCES exploitations(id_exploitation)
        ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT fk_audit_acteur FOREIGN KEY (id_acteur)
        REFERENCES utilisateurs(id_utilisateur)
        ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT fk_audit_cible FOREIGN KEY (id_cible)
        REFERENCES utilisateurs(id_utilisateur)
        ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

SET @idx := (SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME='journaux_audit' AND INDEX_NAME='idx_audit_exploitation_date');
SET @sql := IF(@idx=0, 'CREATE INDEX idx_audit_exploitation_date ON journaux_audit(id_exploitation, date_creation)', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

SET @idx := (SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME='journaux_audit' AND INDEX_NAME='idx_audit_acteur_date');
SET @sql := IF(@idx=0, 'CREATE INDEX idx_audit_acteur_date ON journaux_audit(id_acteur, date_creation)', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

SET @idx := (SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME='journaux_audit' AND INDEX_NAME='idx_audit_action_date');
SET @sql := IF(@idx=0, 'CREATE INDEX idx_audit_action_date ON journaux_audit(action, date_creation)', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

-- ---- notifications --------------------------------------------------
CREATE TABLE IF NOT EXISTS notifications (
    id_notification     BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_utilisateur      BIGINT UNSIGNED NOT NULL,
    id_exploitation     BIGINT UNSIGNED NULL,
    type_notification   VARCHAR(80)  NOT NULL,
    titre               VARCHAR(150) NOT NULL,
    message             TEXT NOT NULL,
    est_lue             BOOLEAN NOT NULL DEFAULT FALSE,
    date_creation       DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    date_lecture        DATETIME(3) NULL,
    CONSTRAINT fk_notif_utilisateur FOREIGN KEY (id_utilisateur)
        REFERENCES utilisateurs(id_utilisateur)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_notif_exploitation FOREIGN KEY (id_exploitation)
        REFERENCES exploitations(id_exploitation)
        ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

SET @idx := (SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME='notifications' AND INDEX_NAME='idx_notif_user_lue');
SET @sql := IF(@idx=0, 'CREATE INDEX idx_notif_user_lue ON notifications(id_utilisateur, est_lue, date_creation)', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;
