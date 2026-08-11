-- AQUASILURE v1.6 — Champs physiques/contextuels assistant bassin
USE aquasilure_db;

SET @c := (SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='bassins' AND COLUMN_NAME='profondeur_max_m');
SET @sql := IF(@c=0, 'ALTER TABLE bassins ADD COLUMN profondeur_max_m DECIMAL(6,2) NULL AFTER profondeur_m', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;

SET @c := (SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='bassins' AND COLUMN_NAME='description');
SET @sql := IF(@c=0, 'ALTER TABLE bassins ADD COLUMN description TEXT NULL AFTER superficie_m2', 'SELECT 1');
PREPARE s FROM @sql; EXECUTE s; DEALLOCATE PREPARE s;
