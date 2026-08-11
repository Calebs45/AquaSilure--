-- =====================================================================
-- AQUASILURE - Schema MySQL 8.x COMPLET v1.3 (installation neuve)
-- Projet : Station intelligente de surveillance et d'assistance
--          a l'elevage du Silure africain (Clarias gariepinus)
-- Moteur : InnoDB | Encodage : utf8mb4 | Teste MySQL 8.0+
--
-- SOURCE DE VERITE backend Python : dossier /backend
-- Ce fichier = schema UNIQUE a utiliser pour une installation neuve.
--
-- Contenu :
--   - 14 tables metier IoT / elevage
--   - membres_exploitation.est_actif
--   - utilisateurs.role_plateforme (CLIENT | TECHNICIEN_AQUASILURE)
--   - stations : numero_serie, adresse_mac, rssi_wifi, batterie, reseau...
--   - sites + bassins enrichis (code, type, superficie, poissons...)
--   - capteurs enrichis (serie, fabricant, calibration)
--   - journaux_audit, notifications, invitations_station
--   - calibrations_capteur, interventions_maintenance, evenements
--   - recommandations : confiance, benefice, delai
--   - triggers de coherence
--   - vues dashboard
--
-- Installation :
--   mysql -u root -p < sql/aquasilure_schema_complete_v1_3.sql
--
-- Si base v1.0 existante (ne pas DROP) :
--   utiliser plutot : sql/aquasilure_migrate_v1_0_to_v1_3.sql
-- =====================================================================

CREATE DATABASE IF NOT EXISTS aquasilure_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE aquasilure_db;

SET NAMES utf8mb4;
SET time_zone = '+00:00';

-- =====================================================================
-- 1. UTILISATEURS
-- =====================================================================
CREATE TABLE utilisateurs (
    id_utilisateur      BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    prenom              VARCHAR(80)  NOT NULL,
    nom                 VARCHAR(80)  NOT NULL,
    email               VARCHAR(255) NOT NULL,
    mot_de_passe_hash   VARCHAR(255) NOT NULL COMMENT 'Hash bcrypt/argon2 - jamais en clair',
    est_actif           BOOLEAN      NOT NULL DEFAULT TRUE COMMENT 'Compte global actif',
    role_plateforme     ENUM('CLIENT','TECHNICIEN_AQUASILURE') NOT NULL DEFAULT 'CLIENT'
                        COMMENT 'Role plateforme distinct du RBAC exploitation',
    date_creation       DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    date_modification   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
                                      ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT uq_utilisateurs_email UNIQUE (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =====================================================================
-- 2. EXPLOITATIONS
-- =====================================================================
CREATE TABLE exploitations (
    id_exploitation     BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    nom                 VARCHAR(150) NOT NULL,
    localisation        VARCHAR(255) NULL COMMENT 'Ex: Yaounde, Cameroun',
    description         TEXT NULL,
    date_creation       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    date_modification   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
                                  ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =====================================================================
-- 3. SITES (Exploitation -> Site -> Bassin)
-- =====================================================================
CREATE TABLE sites (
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

-- =====================================================================
-- 4. MEMBRES D'EXPLOITATION
-- =====================================================================
CREATE TABLE membres_exploitation (
    id_exploitation     BIGINT UNSIGNED NOT NULL,
    id_utilisateur      BIGINT UNSIGNED NOT NULL,
    role                ENUM('PROPRIETAIRE','GESTIONNAIRE','TECHNICIEN','OBSERVATEUR') NOT NULL,
    est_actif           BOOLEAN NOT NULL DEFAULT TRUE
                        COMMENT 'Adhesion active dans CETTE exploitation',
    date_adhesion       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id_exploitation, id_utilisateur),
    CONSTRAINT fk_membres_exploitation FOREIGN KEY (id_exploitation)
        REFERENCES exploitations(id_exploitation)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_membres_utilisateur FOREIGN KEY (id_utilisateur)
        REFERENCES utilisateurs(id_utilisateur)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_membres_utilisateur ON membres_exploitation(id_utilisateur);
CREATE INDEX idx_membres_exp_actif ON membres_exploitation(id_exploitation, est_actif);

-- =====================================================================
-- 5. BASSINS
-- =====================================================================
CREATE TABLE bassins (
    id_bassin               BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_exploitation         BIGINT UNSIGNED NOT NULL,
    id_site                 BIGINT UNSIGNED NULL,
    nom                     VARCHAR(120) NOT NULL,
    code_bassin             VARCHAR(50) NULL,
    type_bassin             VARCHAR(80) NULL COMMENT 'Ex: bache, beton, montee',
    espece                  VARCHAR(150) NOT NULL DEFAULT 'Clarias gariepinus',
    volume_m3               DECIMAL(10,2) NULL,
    profondeur_m            DECIMAL(6,2) NULL,
    superficie_m2           DECIMAL(10,2) NULL,
    capacite_poissons       INT UNSIGNED NULL,
    nombre_poissons         INT UNSIGNED NULL,
    date_mise_en_service    DATE NULL,
    statut                  ENUM('ACTIF','MAINTENANCE','INACTIF') NOT NULL DEFAULT 'ACTIF',
    date_creation           DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    date_modification       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
                                      ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_bassins_exploitation FOREIGN KEY (id_exploitation)
        REFERENCES exploitations(id_exploitation)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_bassins_site FOREIGN KEY (id_site)
        REFERENCES sites(id_site)
        ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT chk_bassins_volume CHECK (volume_m3 IS NULL OR volume_m3 > 0),
    CONSTRAINT chk_bassins_profondeur CHECK (profondeur_m IS NULL OR profondeur_m > 0),
    CONSTRAINT uq_bassins_exploitation_nom UNIQUE (id_exploitation, nom)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_bassins_exploitation ON bassins(id_exploitation);
CREATE INDEX idx_bassins_site ON bassins(id_site);

-- =====================================================================
-- 6. STATIONS IoT / ESP32
-- =====================================================================
CREATE TABLE stations (
    id_station                  BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_bassin                   BIGINT UNSIGNED NOT NULL,
    identifiant_station         VARCHAR(100) NOT NULL,
    numero_serie                VARCHAR(100) NULL,
    adresse_mac                 VARCHAR(30) NULL,
    nom                         VARCHAR(120) NOT NULL,
    cle_api_hash                VARCHAR(255) NOT NULL COMMENT 'Hash SHA-256 cle API ESP32',
    version_firmware            VARCHAR(50) NULL,
    statut                      ENUM('EN_LIGNE','HORS_LIGNE','MAINTENANCE','DESACTIVEE')
                                 NOT NULL DEFAULT 'HORS_LIGNE',
    derniere_activite           DATETIME(3) NULL COMMENT 'Precision ms synchro IoT',
    rssi_wifi                   INT NULL,
    batterie_pct                DECIMAL(5,2) NULL,
    tension_v                   DECIMAL(6,3) NULL,
    uptime_secondes             BIGINT UNSIGNED NULL,
    ssid                        VARCHAR(64) NULL,
    ip_locale                   VARCHAR(45) NULL,
    nb_redemarrages             INT UNSIGNED NOT NULL DEFAULT 0,
    date_derniere_maintenance   DATETIME NULL,
    date_installation           DATE NULL,
    date_creation               DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    date_modification           DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
                                          ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT uq_stations_identifiant UNIQUE (identifiant_station),
    CONSTRAINT fk_stations_bassin FOREIGN KEY (id_bassin)
        REFERENCES bassins(id_bassin)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_stations_bassin ON stations(id_bassin);
CREATE INDEX idx_stations_statut ON stations(statut);
CREATE UNIQUE INDEX uq_stations_numero_serie ON stations(numero_serie);
CREATE UNIQUE INDEX uq_stations_adresse_mac ON stations(adresse_mac);

-- =====================================================================
-- 7. CAPTEURS
-- =====================================================================
CREATE TABLE capteurs (
    id_capteur                  BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_station                  BIGINT UNSIGNED NOT NULL,
    code_capteur                VARCHAR(50) NOT NULL,
    numero_serie                VARCHAR(100) NULL,
    type_capteur                ENUM(
                                    'TEMPERATURE','PH','TURBIDITE',
                                    'OXYGENE_DISSOUS','NIVEAU_EAU','NIVEAU_ALIMENT'
                                ) NOT NULL COMMENT 'OXYGENE_DISSOUS: extension materielle prevue',
    modele                      VARCHAR(100) NULL,
    fabricant                   VARCHAR(100) NULL,
    unite                       VARCHAR(20) NOT NULL,
    gpio                        VARCHAR(30) NULL,
    statut                      ENUM('ACTIF','DEFAILLANT','MAINTENANCE','DESACTIVE')
                                 NOT NULL DEFAULT 'ACTIF',
    date_calibrage              DATETIME NULL,
    date_prochaine_calibration  DATETIME NULL,
    id_capteur_remplace         BIGINT UNSIGNED NULL COMMENT 'Ancien capteur remplace',
    date_creation               DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    date_modification           DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
                                          ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT uq_capteurs_station_code UNIQUE (id_station, code_capteur),
    CONSTRAINT fk_capteurs_station FOREIGN KEY (id_station)
        REFERENCES stations(id_station)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_capteurs_station ON capteurs(id_station);
CREATE INDEX idx_capteurs_type ON capteurs(type_capteur);

-- =====================================================================
-- 8. LOTS D'ACQUISITION
-- =====================================================================
CREATE TABLE lots_acquisition (
    id_lot              BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_station          BIGINT UNSIGNED NOT NULL,
    identifiant_lot     VARCHAR(150) NOT NULL,
    date_mesure         DATETIME(3) NOT NULL,
    date_reception      DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    statut              ENUM('RECU','TRAITE','PARTIEL','REJETE') NOT NULL DEFAULT 'RECU',
    CONSTRAINT uq_lots_identifiant UNIQUE (identifiant_lot),
    CONSTRAINT fk_lots_station FOREIGN KEY (id_station)
        REFERENCES stations(id_station)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_lots_station_date ON lots_acquisition(id_station, date_mesure);
CREATE INDEX idx_lots_statut_date ON lots_acquisition(statut, date_reception);

-- =====================================================================
-- 9. MESURES — ON DELETE RESTRICT = protection historique IoT
-- =====================================================================
CREATE TABLE mesures (
    id_mesure           BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_lot              BIGINT UNSIGNED NOT NULL,
    id_capteur          BIGINT UNSIGNED NOT NULL,
    valeur              DOUBLE NOT NULL,
    qualite             ENUM('VALIDE','SUSPECTE','INVALIDE') NOT NULL DEFAULT 'VALIDE',
    date_creation       DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    CONSTRAINT uq_mesures_lot_capteur UNIQUE (id_lot, id_capteur),
    CONSTRAINT fk_mesures_lot FOREIGN KEY (id_lot)
        REFERENCES lots_acquisition(id_lot)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_mesures_capteur FOREIGN KEY (id_capteur)
        REFERENCES capteurs(id_capteur)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_mesures_capteur_lot ON mesures(id_capteur, id_lot);
CREATE INDEX idx_mesures_qualite ON mesures(qualite);

-- =====================================================================
-- 10. SEUILS DE SURVEILLANCE
-- =====================================================================
CREATE TABLE seuils (
    id_seuil            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_bassin           BIGINT UNSIGNED NOT NULL,
    type_parametre      ENUM(
                            'TEMPERATURE','PH','TURBIDITE',
                            'OXYGENE_DISSOUS','NIVEAU_EAU','NIVEAU_ALIMENT'
                        ) NOT NULL,
    avertissement_min   DOUBLE NULL,
    avertissement_max   DOUBLE NULL,
    critique_min        DOUBLE NULL,
    critique_max        DOUBLE NULL,
    unite               VARCHAR(20) NOT NULL,
    est_actif           BOOLEAN NOT NULL DEFAULT TRUE,
    date_creation       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    date_modification   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
                                  ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT uq_seuils_bassin_parametre UNIQUE (id_bassin, type_parametre),
    CONSTRAINT fk_seuils_bassin FOREIGN KEY (id_bassin)
        REFERENCES bassins(id_bassin)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT chk_seuils_avertissement CHECK (
        avertissement_min IS NULL OR avertissement_max IS NULL OR
        avertissement_min < avertissement_max
    ),
    CONSTRAINT chk_seuils_min CHECK (
        critique_min IS NULL OR avertissement_min IS NULL OR
        critique_min < avertissement_min
    ),
    CONSTRAINT chk_seuils_max CHECK (
        critique_max IS NULL OR avertissement_max IS NULL OR
        critique_max > avertissement_max
    ),
    CONSTRAINT chk_seuils_critiques CHECK (
        critique_min IS NULL OR critique_max IS NULL OR critique_min < critique_max
    )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_seuils_bassin_actif ON seuils(id_bassin, est_actif);

-- =====================================================================
-- 11. NOURRISSAGES
-- =====================================================================
CREATE TABLE nourrissages (
    id_nourrissage      BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_bassin           BIGINT UNSIGNED NOT NULL,
    id_station          BIGINT UNSIGNED NULL,
    id_utilisateur      BIGINT UNSIGNED NULL,
    quantite_g          DECIMAL(10,2) NOT NULL,
    mode                ENUM('AUTOMATIQUE','PROGRAMME','MANUEL') NOT NULL,
    date_prevue         DATETIME NULL,
    date_debut          DATETIME NULL,
    date_fin            DATETIME NULL,
    statut              ENUM('EN_ATTENTE','EN_COURS','REUSSI','ECHEC','ANNULE')
                         NOT NULL DEFAULT 'EN_ATTENTE',
    date_creation       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    date_modification   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
                                  ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_nourrissages_bassin FOREIGN KEY (id_bassin)
        REFERENCES bassins(id_bassin)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_nourrissages_station FOREIGN KEY (id_station)
        REFERENCES stations(id_station)
        ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT fk_nourrissages_utilisateur FOREIGN KEY (id_utilisateur)
        REFERENCES utilisateurs(id_utilisateur)
        ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT chk_nourrissages_quantite CHECK (quantite_g > 0),
    CONSTRAINT chk_nourrissages_dates CHECK (
        date_fin IS NULL OR date_debut IS NULL OR date_fin >= date_debut
    )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_nourrissages_bassin_date ON nourrissages(id_bassin, date_creation);
CREATE INDEX idx_nourrissages_statut_prevue ON nourrissages(statut, date_prevue);

-- =====================================================================
-- 12. ANALYSES DE BIEN-ETRE / SMART DECISION ENGINE
-- =====================================================================
CREATE TABLE analyses_bien_etre (
    id_analyse          BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_bassin           BIGINT UNSIGNED NOT NULL,
    id_lot              BIGINT UNSIGNED NOT NULL,
    score_ibt           DECIMAL(5,2) NOT NULL COMMENT '0-100',
    etat                ENUM('EXCELLENT','BON','A_SURVEILLER','CRITIQUE') NOT NULL,
    version_moteur      VARCHAR(50) NOT NULL,
    date_analyse        DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    CONSTRAINT uq_analyses_lot UNIQUE (id_lot),
    CONSTRAINT fk_analyses_bassin FOREIGN KEY (id_bassin)
        REFERENCES bassins(id_bassin)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_analyses_lot FOREIGN KEY (id_lot)
        REFERENCES lots_acquisition(id_lot)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT chk_analyses_score CHECK (score_ibt BETWEEN 0 AND 100)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_analyses_bassin_date ON analyses_bien_etre(id_bassin, date_analyse);

-- =====================================================================
-- 13. RECOMMANDATIONS
-- =====================================================================
CREATE TABLE recommandations (
    id_recommandation   BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_analyse          BIGINT UNSIGNED NOT NULL,
    categorie           ENUM(
                            'QUALITE_EAU','NOURRISSAGE','NIVEAU_EAU',
                            'MAINTENANCE','SURVEILLANCE'
                        ) NOT NULL,
    priorite            ENUM('FAIBLE','MOYENNE','ELEVEE','CRITIQUE') NOT NULL,
    message             TEXT NOT NULL,
    confiance           DECIMAL(5,2) NULL COMMENT '0-100',
    benefice_attendu    VARCHAR(255) NULL,
    delai_recommande    VARCHAR(80) NULL,
    statut              ENUM('NOUVELLE','LUE','APPLIQUEE','IGNOREE') NOT NULL DEFAULT 'NOUVELLE',
    date_creation       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    date_modification   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
                                  ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_recommandations_analyse FOREIGN KEY (id_analyse)
        REFERENCES analyses_bien_etre(id_analyse)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_recommandations_analyse ON recommandations(id_analyse);
CREATE INDEX idx_recommandations_statut_priorite ON recommandations(statut, priorite);

-- =====================================================================
-- 14. ALERTES
-- =====================================================================
CREATE TABLE alertes (
    id_alerte                       BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_bassin                       BIGINT UNSIGNED NOT NULL,
    id_capteur                      BIGINT UNSIGNED NULL,
    id_mesure                       BIGINT UNSIGNED NULL COMMENT 'Tracabilite precise',
    id_analyse                      BIGINT UNSIGNED NULL,
    id_utilisateur_prise_en_compte  BIGINT UNSIGNED NULL,
    id_utilisateur_resolution       BIGINT UNSIGNED NULL,
    type_alerte                     VARCHAR(80) NOT NULL,
    gravite                         ENUM('INFORMATION','AVERTISSEMENT','CRITIQUE') NOT NULL,
    titre                           VARCHAR(150) NOT NULL,
    message                         TEXT NOT NULL,
    valeur_detectee                 DOUBLE NULL,
    statut                          ENUM('OUVERTE','PRISE_EN_COMPTE','RESOLUE')
                                     NOT NULL DEFAULT 'OUVERTE',
    date_creation                   DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    date_prise_en_compte            DATETIME(3) NULL,
    date_resolution                 DATETIME(3) NULL,
    CONSTRAINT fk_alertes_bassin FOREIGN KEY (id_bassin)
        REFERENCES bassins(id_bassin)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_alertes_capteur FOREIGN KEY (id_capteur)
        REFERENCES capteurs(id_capteur)
        ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT fk_alertes_mesure FOREIGN KEY (id_mesure)
        REFERENCES mesures(id_mesure)
        ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT fk_alertes_analyse FOREIGN KEY (id_analyse)
        REFERENCES analyses_bien_etre(id_analyse)
        ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT fk_alertes_utilisateur_pec FOREIGN KEY (id_utilisateur_prise_en_compte)
        REFERENCES utilisateurs(id_utilisateur)
        ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT fk_alertes_utilisateur_resolution FOREIGN KEY (id_utilisateur_resolution)
        REFERENCES utilisateurs(id_utilisateur)
        ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT chk_alertes_dates CHECK (
        (date_prise_en_compte IS NULL OR date_prise_en_compte >= date_creation)
        AND
        (date_resolution IS NULL OR date_resolution >= date_creation)
        AND
        (
            date_resolution IS NULL OR date_prise_en_compte IS NULL
            OR date_resolution >= date_prise_en_compte
        )
    )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_alertes_bassin_statut_date ON alertes(id_bassin, statut, date_creation);
CREATE INDEX idx_alertes_mesure ON alertes(id_mesure);
CREATE INDEX idx_alertes_analyse ON alertes(id_analyse);

-- =====================================================================
-- 15. JOURNAUX TECHNIQUES DES STATIONS
-- =====================================================================
CREATE TABLE journaux_station (
    id_journal          BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_station          BIGINT UNSIGNED NOT NULL,
    niveau              ENUM('INFO','AVERTISSEMENT','ERREUR','CRITIQUE') NOT NULL,
    type_evenement      VARCHAR(80) NOT NULL,
    message             TEXT NOT NULL,
    date_creation       DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    CONSTRAINT fk_journaux_station FOREIGN KEY (id_station)
        REFERENCES stations(id_station)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_journaux_station_date ON journaux_station(id_station, date_creation);
CREATE INDEX idx_journaux_niveau_date ON journaux_station(niveau, date_creation);

-- =====================================================================
-- 16. JOURNAUX D'AUDIT
-- =====================================================================
CREATE TABLE journaux_audit (
    id_audit            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_exploitation     BIGINT UNSIGNED NULL,
    id_acteur           BIGINT UNSIGNED NULL COMMENT 'Utilisateur ayant effectue l action',
    id_cible            BIGINT UNSIGNED NULL COMMENT 'Utilisateur cible le cas echeant',
    action              VARCHAR(80)  NOT NULL COMMENT 'MEMBER_INVITE, MEMBER_DEACTIVATE, ...',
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

CREATE INDEX idx_audit_exploitation_date ON journaux_audit(id_exploitation, date_creation);
CREATE INDEX idx_audit_acteur_date ON journaux_audit(id_acteur, date_creation);
CREATE INDEX idx_audit_action_date ON journaux_audit(action, date_creation);

-- =====================================================================
-- 17. NOTIFICATIONS IN-APP
-- =====================================================================
CREATE TABLE notifications (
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

CREATE INDEX idx_notif_user_lue ON notifications(id_utilisateur, est_lue, date_creation);

-- =====================================================================
-- 18. INVITATIONS / CODES ACTIVATION STATION
-- =====================================================================
CREATE TABLE invitations_station (
    id_invitation           BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_bassin               BIGINT UNSIGNED NOT NULL,
    id_utilisateur_createur BIGINT UNSIGNED NULL,
    code_activation         VARCHAR(32) NOT NULL COMMENT 'Ex: AQS-84DF-HK22',
    statut                  ENUM('EN_ATTENTE','UTILISE','EXPIRE','ANNULE')
                             NOT NULL DEFAULT 'EN_ATTENTE',
    id_station              BIGINT UNSIGNED NULL,
    date_expiration         DATETIME NOT NULL,
    date_utilisation        DATETIME NULL,
    date_creation           DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_invitation_code UNIQUE (code_activation),
    CONSTRAINT fk_inv_bassin FOREIGN KEY (id_bassin)
        REFERENCES bassins(id_bassin) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_inv_createur FOREIGN KEY (id_utilisateur_createur)
        REFERENCES utilisateurs(id_utilisateur) ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT fk_inv_station FOREIGN KEY (id_station)
        REFERENCES stations(id_station) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_inv_bassin_statut ON invitations_station(id_bassin, statut);

-- =====================================================================
-- 19. CALIBRATIONS CAPTEUR
-- =====================================================================
CREATE TABLE calibrations_capteur (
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

-- =====================================================================
-- 20. INTERVENTIONS / MAINTENANCE
-- =====================================================================
CREATE TABLE interventions_maintenance (
    id_intervention     BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_exploitation     BIGINT UNSIGNED NULL,
    id_bassin           BIGINT UNSIGNED NULL,
    id_station          BIGINT UNSIGNED NULL,
    id_capteur          BIGINT UNSIGNED NULL,
    id_utilisateur      BIGINT UNSIGNED NULL,
    type_intervention   VARCHAR(80) NOT NULL
                        COMMENT 'INSTALLATION, CALIBRATION, NETTOYAGE, REMPLACEMENT, DIAGNOSTIC, AUTRE',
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

-- =====================================================================
-- 21. EVENEMENTS (timeline unifiee supervision)
-- =====================================================================
CREATE TABLE evenements (
    id_evenement        BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_exploitation     BIGINT UNSIGNED NULL,
    id_site             BIGINT UNSIGNED NULL,
    id_bassin           BIGINT UNSIGNED NULL,
    id_station          BIGINT UNSIGNED NULL,
    id_capteur          BIGINT UNSIGNED NULL,
    type_evenement      VARCHAR(80) NOT NULL
                        COMMENT 'MESURE, ALERTE, ANALYSE, MAINTENANCE, CALIBRATION, STATION, SYSTEME',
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

-- =====================================================================
-- TRIGGERS D'INTEGRITE METIER
-- =====================================================================
DROP TRIGGER IF EXISTS trg_mesures_station_coherente_insert;
DROP TRIGGER IF EXISTS trg_mesures_station_coherente_update;
DROP TRIGGER IF EXISTS trg_analyse_bassin_coherent_insert;
DROP TRIGGER IF EXISTS trg_analyse_bassin_coherent_update;
DROP TRIGGER IF EXISTS trg_nourrissage_station_coherente_insert;
DROP TRIGGER IF EXISTS trg_nourrissage_station_coherente_update;
DROP TRIGGER IF EXISTS trg_alerte_coherente_insert;
DROP TRIGGER IF EXISTS trg_alerte_coherente_update;

DELIMITER $$

CREATE TRIGGER trg_mesures_station_coherente_insert
BEFORE INSERT ON mesures
FOR EACH ROW
BEGIN
    DECLARE station_lot BIGINT UNSIGNED;
    DECLARE station_capteur BIGINT UNSIGNED;

    SELECT id_station INTO station_lot
    FROM lots_acquisition WHERE id_lot = NEW.id_lot;

    SELECT id_station INTO station_capteur
    FROM capteurs WHERE id_capteur = NEW.id_capteur;

    IF station_lot IS NULL OR station_capteur IS NULL OR station_lot <> station_capteur THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Incoherence: le capteur et le lot doivent appartenir a la meme station.';
    END IF;
END$$

CREATE TRIGGER trg_mesures_station_coherente_update
BEFORE UPDATE ON mesures
FOR EACH ROW
BEGIN
    DECLARE station_lot BIGINT UNSIGNED;
    DECLARE station_capteur BIGINT UNSIGNED;

    SELECT id_station INTO station_lot
    FROM lots_acquisition WHERE id_lot = NEW.id_lot;

    SELECT id_station INTO station_capteur
    FROM capteurs WHERE id_capteur = NEW.id_capteur;

    IF station_lot IS NULL OR station_capteur IS NULL OR station_lot <> station_capteur THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Incoherence: le capteur et le lot doivent appartenir a la meme station.';
    END IF;
END$$

CREATE TRIGGER trg_analyse_bassin_coherent_insert
BEFORE INSERT ON analyses_bien_etre
FOR EACH ROW
BEGIN
    DECLARE bassin_lot BIGINT UNSIGNED;

    SELECT s.id_bassin INTO bassin_lot
    FROM lots_acquisition l
    JOIN stations s ON s.id_station = l.id_station
    WHERE l.id_lot = NEW.id_lot;

    IF bassin_lot IS NULL OR bassin_lot <> NEW.id_bassin THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Incoherence: le lot analyse doit appartenir au bassin indique.';
    END IF;
END$$

CREATE TRIGGER trg_analyse_bassin_coherent_update
BEFORE UPDATE ON analyses_bien_etre
FOR EACH ROW
BEGIN
    DECLARE bassin_lot BIGINT UNSIGNED;

    SELECT s.id_bassin INTO bassin_lot
    FROM lots_acquisition l
    JOIN stations s ON s.id_station = l.id_station
    WHERE l.id_lot = NEW.id_lot;

    IF bassin_lot IS NULL OR bassin_lot <> NEW.id_bassin THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Incoherence: le lot analyse doit appartenir au bassin indique.';
    END IF;
END$$

CREATE TRIGGER trg_nourrissage_station_coherente_insert
BEFORE INSERT ON nourrissages
FOR EACH ROW
BEGIN
    DECLARE bassin_station BIGINT UNSIGNED;

    IF NEW.id_station IS NOT NULL THEN
        SELECT id_bassin INTO bassin_station
        FROM stations WHERE id_station = NEW.id_station;

        IF bassin_station IS NULL OR bassin_station <> NEW.id_bassin THEN
            SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Incoherence: la station de nourrissage doit appartenir au bassin indique.';
        END IF;
    END IF;
END$$

CREATE TRIGGER trg_nourrissage_station_coherente_update
BEFORE UPDATE ON nourrissages
FOR EACH ROW
BEGIN
    DECLARE bassin_station BIGINT UNSIGNED;

    IF NEW.id_station IS NOT NULL THEN
        SELECT id_bassin INTO bassin_station
        FROM stations WHERE id_station = NEW.id_station;

        IF bassin_station IS NULL OR bassin_station <> NEW.id_bassin THEN
            SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Incoherence: la station de nourrissage doit appartenir au bassin indique.';
        END IF;
    END IF;
END$$

CREATE TRIGGER trg_alerte_coherente_insert
BEFORE INSERT ON alertes
FOR EACH ROW
BEGIN
    DECLARE bassin_capteur BIGINT UNSIGNED;
    DECLARE bassin_mesure BIGINT UNSIGNED;
    DECLARE bassin_analyse BIGINT UNSIGNED;
    DECLARE capteur_mesure BIGINT UNSIGNED;

    IF NEW.id_capteur IS NOT NULL THEN
        SELECT s.id_bassin INTO bassin_capteur
        FROM capteurs c
        JOIN stations s ON s.id_station = c.id_station
        WHERE c.id_capteur = NEW.id_capteur;

        IF bassin_capteur IS NULL OR bassin_capteur <> NEW.id_bassin THEN
            SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Incoherence: le capteur de l alerte doit appartenir au bassin indique.';
        END IF;
    END IF;

    IF NEW.id_mesure IS NOT NULL THEN
        SELECT s.id_bassin INTO bassin_mesure
        FROM mesures m
        JOIN capteurs c ON c.id_capteur = m.id_capteur
        JOIN stations s ON s.id_station = c.id_station
        WHERE m.id_mesure = NEW.id_mesure;

        IF bassin_mesure IS NULL OR bassin_mesure <> NEW.id_bassin THEN
            SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Incoherence: la mesure de l alerte doit appartenir au bassin indique.';
        END IF;

        IF NEW.id_capteur IS NOT NULL THEN
            SELECT id_capteur INTO capteur_mesure
            FROM mesures WHERE id_mesure = NEW.id_mesure;

            IF capteur_mesure IS NULL OR capteur_mesure <> NEW.id_capteur THEN
                SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Incoherence: la mesure de l alerte ne correspond pas au capteur indique.';
            END IF;
        END IF;
    END IF;

    IF NEW.id_analyse IS NOT NULL THEN
        SELECT id_bassin INTO bassin_analyse
        FROM analyses_bien_etre WHERE id_analyse = NEW.id_analyse;

        IF bassin_analyse IS NULL OR bassin_analyse <> NEW.id_bassin THEN
            SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Incoherence: l analyse de l alerte doit appartenir au bassin indique.';
        END IF;
    END IF;
END$$

CREATE TRIGGER trg_alerte_coherente_update
BEFORE UPDATE ON alertes
FOR EACH ROW
BEGIN
    DECLARE bassin_capteur BIGINT UNSIGNED;
    DECLARE bassin_mesure BIGINT UNSIGNED;
    DECLARE bassin_analyse BIGINT UNSIGNED;
    DECLARE capteur_mesure BIGINT UNSIGNED;

    IF NEW.id_capteur IS NOT NULL THEN
        SELECT s.id_bassin INTO bassin_capteur
        FROM capteurs c
        JOIN stations s ON s.id_station = c.id_station
        WHERE c.id_capteur = NEW.id_capteur;

        IF bassin_capteur IS NULL OR bassin_capteur <> NEW.id_bassin THEN
            SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Incoherence: le capteur de l alerte doit appartenir au bassin indique.';
        END IF;
    END IF;

    IF NEW.id_mesure IS NOT NULL THEN
        SELECT s.id_bassin INTO bassin_mesure
        FROM mesures m
        JOIN capteurs c ON c.id_capteur = m.id_capteur
        JOIN stations s ON s.id_station = c.id_station
        WHERE m.id_mesure = NEW.id_mesure;

        IF bassin_mesure IS NULL OR bassin_mesure <> NEW.id_bassin THEN
            SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Incoherence: la mesure de l alerte doit appartenir au bassin indique.';
        END IF;

        IF NEW.id_capteur IS NOT NULL THEN
            SELECT id_capteur INTO capteur_mesure
            FROM mesures WHERE id_mesure = NEW.id_mesure;

            IF capteur_mesure IS NULL OR capteur_mesure <> NEW.id_capteur THEN
                SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Incoherence: la mesure de l alerte ne correspond pas au capteur indique.';
            END IF;
        END IF;
    END IF;

    IF NEW.id_analyse IS NOT NULL THEN
        SELECT id_bassin INTO bassin_analyse
        FROM analyses_bien_etre WHERE id_analyse = NEW.id_analyse;

        IF bassin_analyse IS NULL OR bassin_analyse <> NEW.id_bassin THEN
            SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Incoherence: l analyse de l alerte doit appartenir au bassin indique.';
        END IF;
    END IF;
END$$

DELIMITER ;

-- =====================================================================
-- VUES UTILES BACKEND / DASHBOARD
-- =====================================================================
CREATE OR REPLACE VIEW vue_dernieres_mesures AS
SELECT
    x.id_bassin,
    x.nom_bassin,
    x.id_station,
    x.identifiant_station,
    x.id_capteur,
    x.code_capteur,
    x.type_capteur,
    x.unite,
    x.id_mesure,
    x.valeur,
    x.qualite,
    x.date_mesure
FROM (
    SELECT
        b.id_bassin AS id_bassin,
        b.nom AS nom_bassin,
        s.id_station AS id_station,
        s.identifiant_station AS identifiant_station,
        c.id_capteur AS id_capteur,
        c.code_capteur AS code_capteur,
        c.type_capteur AS type_capteur,
        c.unite AS unite,
        m.id_mesure AS id_mesure,
        m.valeur AS valeur,
        m.qualite AS qualite,
        l.date_mesure AS date_mesure,
        ROW_NUMBER() OVER (
            PARTITION BY c.id_capteur
            ORDER BY l.date_mesure DESC, m.id_mesure DESC
        ) AS rang_mesure
    FROM mesures m
    JOIN lots_acquisition l ON l.id_lot = m.id_lot
    JOIN capteurs c ON c.id_capteur = m.id_capteur
    JOIN stations s ON s.id_station = c.id_station
    JOIN bassins b ON b.id_bassin = s.id_bassin
) AS x
WHERE x.rang_mesure = 1;

CREATE OR REPLACE VIEW vue_alertes_actives AS
SELECT
    a.id_alerte,
    a.id_bassin,
    b.nom AS nom_bassin,
    a.id_capteur,
    c.code_capteur,
    a.id_mesure,
    a.id_analyse,
    a.type_alerte,
    a.gravite,
    a.titre,
    a.message,
    a.valeur_detectee,
    a.statut,
    a.date_creation
FROM alertes a
JOIN bassins b ON b.id_bassin = a.id_bassin
LEFT JOIN capteurs c ON c.id_capteur = a.id_capteur
WHERE a.statut IN ('OUVERTE', 'PRISE_EN_COMPTE');

-- =====================================================================
-- FIN DU SCRIPT AQUASILURE v1.3 COMPLETE
-- Compatible backend supervision F7/F8/F9 + IoT + tech + metier
-- Aucun mot de passe / secret / seuil biologique precharge
-- =====================================================================
