-- =====================================================================
-- AQUASILURE v1.5 — Cycle de vie opérationnel d'un bassin
-- Additif : statut métier historique conservé dans bassins.statut.
-- =====================================================================

USE aquasilure_db;

SET @col_exists := (
  SELECT COUNT(*) FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='bassins' AND COLUMN_NAME='statut_operationnel'
);
SET @sql := IF(
  @col_exists=0,
  'ALTER TABLE bassins ADD COLUMN statut_operationnel VARCHAR(40) NOT NULL DEFAULT ''CONFIGURATION_REQUIRED'' AFTER statut',
  'SELECT 1'
);
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

SET @idx_exists := (
  SELECT COUNT(*) FROM information_schema.STATISTICS
  WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='bassins' AND INDEX_NAME='idx_bassins_statut_operationnel'
);
SET @sql := IF(@idx_exists=0, 'CREATE INDEX idx_bassins_statut_operationnel ON bassins(statut_operationnel)', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

-- Valid lifecycle values managed by the API:
-- DRAFT | CONFIGURATION_REQUIRED | READY_FOR_INSTALLATION |
-- INSTALLATION_PENDING | INSTALLING | ONLINE | OFFLINE | MAINTENANCE | SUSPENDED
