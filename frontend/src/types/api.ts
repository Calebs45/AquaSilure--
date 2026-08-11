export type RolePlateforme = 'CLIENT' | 'TECHNICIEN_AQUASILURE'
export type RoleMembre = 'PROPRIETAIRE' | 'GESTIONNAIRE' | 'TECHNICIEN' | 'OBSERVATEUR'
export type StatutBassin = 'ACTIF' | 'MAINTENANCE' | 'INACTIF'
export type StatutStation = 'EN_LIGNE' | 'HORS_LIGNE' | 'MAINTENANCE' | 'DESACTIVEE'
export type StatutCapteur = 'ACTIF' | 'DEFAILLANT' | 'MAINTENANCE' | 'DESACTIVE'
export type EtatBienEtre = 'EXCELLENT' | 'BON' | 'A_SURVEILLER' | 'CRITIQUE'
export type GraviteAlerte = 'INFORMATION' | 'AVERTISSEMENT' | 'CRITIQUE'
export type StatutAlerte = 'OUVERTE' | 'PRISE_EN_COMPTE' | 'RESOLUE'
export type StatutRecommandation = 'NOUVELLE' | 'VUE' | 'APPLIQUEE' | 'REJETEE'
export type TypeCapteur =
  | 'TEMPERATURE'
  | 'PH'
  | 'TURBIDITE'
  | 'OXYGENE_DISSOUS'
  | 'NIVEAU_EAU'
  | 'NIVEAU_ALIMENT'

export type StatutValidationReference = 'PROVISOIRE' | 'VALIDE' | 'ARCHIVEE'

export interface Espece {
  id_espece: number
  code: string
  nom_scientifique: string
  nom_commun: string
  famille?: string | null
  description?: string | null
  image_url?: string | null
  statut_validation: StatutValidationReference
  est_actif: boolean
  date_creation: string
  date_modification: string
}

export interface TypeParametreReference {
  id_type_parametre: number
  code: string
  libelle: string
  description?: string | null
  unite_defaut: string
  code_capteur_legacy?: string | null
  est_actif: boolean
}

export interface ParametreReference {
  id_parametre_reference: number
  id_espece: number
  id_type_parametre: number
  unite: string
  minimum?: number | null
  maximum?: number | null
  optimum_min?: number | null
  optimum_max?: number | null
  avertissement_min?: number | null
  avertissement_max?: number | null
  critique_min?: number | null
  critique_max?: number | null
  description?: string | null
  source?: string | null
  statut_validation: StatutValidationReference
  version: number
  est_actif: boolean
  date_creation: string
  date_modification: string
  type_parametre?: TypeParametreReference | null
}

export interface ConfigurationBassinParametre {
  id_configuration_bassin_parametre: number
  id_type_parametre: number
  id_parametre_reference?: number | null
  type_parametre?: TypeParametreReference | null
  unite: string
  minimum?: number | null
  maximum?: number | null
  optimum_min?: number | null
  optimum_max?: number | null
  avertissement_min?: number | null
  avertissement_max?: number | null
  critique_min?: number | null
  critique_max?: number | null
  est_actif: boolean
}

export interface ConfigurationBassin {
  id_configuration_bassin: number
  id_bassin: number
  id_espece: number
  version: number
  statut: string
  origine: string
  motif?: string | null
  est_active: boolean
  date_activation?: string | null
  date_creation: string
  parametres: ConfigurationBassinParametre[]
}

export interface HistoriqueConfiguration {
  id_historique_configuration: number
  id_configuration_bassin: number
  id_utilisateur?: number | null
  action: string
  motif?: string | null
  ancienne_valeur?: string | null
  nouvelle_valeur?: string | null
  date_creation: string
}

export interface TokenResponse {
  access_token: string
  refresh_token: string
  token_type: string
  expires_in: number
  role_plateforme: RolePlateforme
}

export interface User {
  id_utilisateur: number
  prenom: string
  nom: string
  email: string
  est_actif: boolean
  role_plateforme: RolePlateforme
  date_creation: string
  date_modification: string
}

export interface UserPublic {
  id_utilisateur: number
  prenom: string
  nom: string
  email: string
}

export interface Exploitation {
  id_exploitation: number
  nom: string
  localisation?: string | null
  description?: string | null
  date_creation: string
  date_modification: string
}

export interface ExploitationWithRole extends Exploitation {
  role: RoleMembre
  membre_est_actif?: boolean
}

export interface Membre {
  id_exploitation: number
  id_utilisateur: number
  role: RoleMembre
  est_actif: boolean
  date_adhesion: string
  prenom?: string | null
  nom?: string | null
  email?: string | null
  compte_est_actif?: boolean | null
}

export interface Site {
  id_site: number
  id_exploitation: number
  nom: string
  code_site?: string | null
  localisation?: string | null
  description?: string | null
  latitude?: number | null
  longitude?: number | null
  est_actif: boolean
  date_creation: string
  date_modification: string
}

export interface Bassin {
  id_bassin: number
  id_exploitation: number
  id_site?: number | null
  id_espece?: number | null
  nom: string
  code_bassin?: string | null
  type_bassin?: string | null
  espece: string
  volume_m3?: number | null
  profondeur_m?: number | null
  profondeur_max_m?: number | null
  superficie_m2?: number | null
  description?: string | null
  capacite_poissons?: number | null
  nombre_poissons?: number | null
  date_mise_en_service?: string | null
  statut: StatutBassin
  statut_operationnel?: string
  date_creation: string
  date_modification: string
}

export interface ParametreBassin {
  type_parametre: TypeCapteur
  minimum?: number | null
  maximum?: number | null
  unite: string
  est_actif: boolean
}

export interface ParametresBassin {
  id_bassin: number
  parametres: ParametreBassin[]
}

export interface HealthScore {
  score: number
  label: string
  details?: Record<string, unknown>
}

export interface MesureCarte {
  type_capteur: TypeCapteur
  libelle: string
  unite: string
  valeur?: number | null
  valeur_precedente?: number | null
  variation?: number | null
  statut_seuil: string
  date_mesure?: string | null
  id_capteur?: number | null
  id_mesure?: number | null
}

export interface CapteurFiabilite {
  id_capteur: number
  libelle: string
  type_capteur: TypeCapteur
  statut: StatutCapteur
  health: HealthScore
  derniere_mesure?: number | null
  date_derniere_mesure?: string | null
  date_calibrage?: string | null
}

export interface AlerteLite {
  id_alerte: number
  id_bassin: number
  gravite: GraviteAlerte
  titre: string
  message: string
  type_alerte: string
  valeur_detectee?: number | null
  statut: StatutAlerte
  date_creation: string
}

export interface Alerte extends AlerteLite {
  id_capteur?: number | null
  id_mesure?: number | null
  id_analyse?: number | null
  date_prise_en_compte?: string | null
  date_resolution?: string | null
}

export interface RecommandationLite {
  id_recommandation: number
  priorite: string
  categorie: string
  message: string
  confiance?: number | null
  benefice_attendu?: string | null
  delai_recommande?: string | null
  statut: string
}

export interface Recommandation extends RecommandationLite {
  id_analyse: number
  date_creation: string
  date_modification: string
}

export interface Analyse {
  id_analyse: number
  id_bassin: number
  id_lot: number
  score_ibt: number
  etat: EtatBienEtre
  version_moteur: string
  date_analyse: string
  recommandations: Recommandation[]
}

export interface Evenement {
  id_evenement?: number | null
  type_evenement: string
  niveau: string
  titre: string
  message?: string | null
  date_evenement: string
  id_station?: number | null
  id_capteur?: number | null
}

export interface BassinSupervision {
  id_bassin: number
  nom: string
  code_bassin?: string | null
  type_bassin?: string | null
  espece: string
  statut: StatutBassin
  statut_operationnel?: string
  id_exploitation: number
  nom_exploitation?: string | null
  id_site?: number | null
  nom_site?: string | null
  volume_m3?: number | null
  profondeur_m?: number | null
  profondeur_max_m?: number | null
  superficie_m2?: number | null
  description?: string | null
  capacite_poissons?: number | null
  nombre_poissons?: number | null
  date_mise_en_service?: string | null
  etat_general: string
  health: HealthScore
  ibt?: number | null
  ibt_etat?: EtatBienEtre | null
  ibt_date?: string | null
  derniere_mesure_at?: string | null
  derniere_sync_station_at?: string | null
  mesures: MesureCarte[]
  capteurs: CapteurFiabilite[]
  alertes: AlerteLite[]
  recommandations: RecommandationLite[]
  analyse_ia?: string | null
  timeline: Evenement[]
  stations_resume: Array<{
    id_station: number
    nom: string
    statut: string
    en_ligne: boolean
    derniere_activite?: string | null
    firmware?: string | null
  }>
}

export interface StationSupervision {
  id_station: number
  nom: string
  identifiant_station: string
  numero_serie?: string | null
  adresse_mac?: string | null
  id_bassin: number
  nom_bassin?: string | null
  statut: StatutStation
  health: HealthScore
  version_firmware?: string | null
  derniere_activite?: string | null
  rssi_wifi?: number | null
  batterie_pct?: number | null
  tension_v?: number | null
  uptime_secondes?: number | null
  ssid?: string | null
  ip_locale?: string | null
  nb_redemarrages: number
  date_installation?: string | null
  date_derniere_maintenance?: string | null
  capteurs: Array<Record<string, unknown>>
  flux_recent: Array<Record<string, unknown>>
  journaux: Array<Record<string, unknown>>
  timeline: Evenement[]
}

export interface CapteurSupervision {
  id_capteur: number
  code_capteur: string
  libelle: string
  type_capteur: TypeCapteur
  unite: string
  statut: StatutCapteur
  health: HealthScore
  modele?: string | null
  fabricant?: string | null
  numero_serie?: string | null
  gpio?: string | null
  id_station: number
  nom_station?: string | null
  id_bassin?: number | null
  nom_bassin?: string | null
  valeur_actuelle?: number | null
  date_mesure?: string | null
  date_calibrage?: string | null
  date_prochaine_calibration?: string | null
  id_capteur_remplace?: number | null
  serie: Array<{ date_mesure: string; valeur: number; qualite?: string }>
  calibrations: Calibration[]
  performances: Record<string, unknown>
  anomalies: string[]
  timeline: Evenement[]
}

export interface SeriePoint {
  date_mesure: string
  valeur: number
  type_capteur?: string | null
  code_capteur?: string | null
  qualite?: string | null
}

export interface StationMetier {
  id_station: number
  nom: string
  id_bassin: number
  statut: StatutStation
  en_ligne: boolean
  derniere_communication?: string | null
  version_firmware?: string | null
  capteurs: Array<{
    id_capteur: number
    type_capteur: TypeCapteur
    libelle: string
    unite: string
    statut: string
    derniere_valeur?: number | null
    date_derniere_mesure?: string | null
  }>
}

export interface TechCapteur {
  id_capteur: number
  id_station: number
  code_capteur: string
  type_capteur: TypeCapteur
  modele?: string | null
  unite: string
  gpio?: string | null
  statut: StatutCapteur
  date_calibrage?: string | null
  date_creation: string
  date_modification: string
}

export interface TechStation {
  id_station: number
  id_bassin: number
  identifiant_station: string
  numero_serie?: string | null
  adresse_mac?: string | null
  nom: string
  version_firmware?: string | null
  statut: StatutStation
  derniere_activite?: string | null
  rssi_wifi?: number | null
  date_installation?: string | null
  date_creation: string
  date_modification: string
  capteurs: TechCapteur[]
}

export interface NotificationItem {
  id_notification: number
  id_utilisateur: number
  id_exploitation?: number | null
  type_notification: string
  titre: string
  message: string
  est_lue: boolean
  date_creation: string
  date_lecture?: string | null
}

export interface InvitationStation {
  id_invitation: number
  id_bassin: number
  code_activation: string
  statut: string
  date_expiration: string
  date_creation: string
  message?: string
}

export interface Nourrissage {
  id_nourrissage: number
  id_bassin: number
  id_station?: number | null
  id_utilisateur?: number | null
  quantite_g: number
  mode: 'MANUEL' | 'AUTOMATIQUE' | string
  date_prevue?: string | null
  date_debut?: string | null
  date_fin?: string | null
  statut: string
  date_creation: string
  date_modification: string
}

export interface InstallationTechnique {
  id_installation: number
  id_bassin: number
  id_invitation?: number | null
  id_station?: number | null
  id_technicien?: number | null
  id_configuration_bassin?: number | null
  statut: string
  notes?: string | null
  resultat_test_json?: string | null
  date_debut?: string | null
  date_fin?: string | null
  date_creation: string
  nom_bassin?: string | null
  nom_exploitation?: string | null
  code_installation?: string | null
  configuration_version?: number | null
}

export interface Calibration {
  id_calibration: number
  id_capteur?: number
  methode?: string | null
  resultat?: string | null
  notes?: string | null
  date_calibration?: string | null
  date_prochaine?: string | null
}

export interface Intervention {
  id_intervention: number
  type_intervention: string
  titre: string
  date_intervention?: string | null
}

export interface RapportBassin {
  id_bassin: number
  nom_bassin: string
  periode_jours: number
  depuis: string
  ibt_moyen?: number | null
  ibt_min?: number | null
  ibt_max?: number | null
  nb_analyses: number
  alertes_periode: number
  alertes_ouvertes: number
  nourrissages_periode: number
  historique_ibt: Array<{ date: string; score_ibt: number; etat: string }>
}

export interface DashboardOverview {
  generated_at: string
  id_exploitation?: number | null
  counters: {
    exploitations: number
    bassins: number
    stations: number
    stations_en_ligne: number
    capteurs: number
    alertes_ouvertes: number
    alertes_critiques: number
    nourrissages_aujourdhui: number
  }
  ibt_moyen?: number | null
  etat_global?: EtatBienEtre | null
  repartition_etats: Record<string, number>
  alertes_actives: AlerteLite[]
  dernieres_mesures: Array<{
    id_bassin: number
    nom_bassin: string
    id_station: number
    identifiant_station: string
    id_capteur: number
    code_capteur: string
    type_capteur: string
    unite: string
    id_mesure?: number | null
    valeur?: number | null
    qualite?: string | null
    date_mesure?: string | null
  }>
  stations: Array<{
    id_station: number
    identifiant_station: string
    nom: string
    id_bassin: number
    statut: StatutStation
    derniere_activite?: string | null
    version_firmware?: string | null
  }>
  historique_ibt: Array<{ id_analyse: number; id_bassin: number; score_ibt: number; etat: EtatBienEtre; date_analyse: string }>
}
