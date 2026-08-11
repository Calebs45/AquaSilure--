import { api } from './client'
import type {
  Alerte,
  Analyse,
  Bassin,
  BassinSupervision,
  Calibration,
  CapteurSupervision,
  ConfigurationBassin,
  Espece,
  HistoriqueConfiguration,
  ParametreReference,
  TypeParametreReference,
  DashboardOverview,
  Exploitation,
  ExploitationWithRole,
  Intervention,
  InstallationTechnique,
  InvitationStation,
  Membre,
  Nourrissage,
  NotificationItem,
  ParametreBassin,
  ParametresBassin,
  RapportBassin,
  Recommandation,
  SeriePoint,
  Site,
  StationMetier,
  StationSupervision,
  TechCapteur,
  TechStation,
  TokenResponse,
  User,
  UserPublic,
} from '../types/api'

const data = <T>(promise: Promise<{ data: T }>) => promise.then((response) => response.data)

export const healthApi = {
  health: () => data(api.get<{ status: string; service: string; env: string; version: string }>('/health')),
  ready: () => data(api.get<{ status: string; database: string }>('/ready')),
}

export const authApi = {
  login: (email: string, mot_de_passe: string) =>
    data(api.post<TokenResponse>('/auth/login', { email, mot_de_passe })),
  register: (payload: { prenom: string; nom: string; email: string; mot_de_passe: string }) =>
    data(api.post<User>('/auth/register', payload)),
  me: () => data(api.get<User>('/auth/me')),
  updateMe: (payload: { prenom?: string; nom?: string }) => data(api.patch<User>('/auth/me', payload)),
  changePassword: (payload: { mot_de_passe_actuel: string; nouveau_mot_de_passe: string }) =>
    data(api.post('/auth/me/password', payload)),
  logout: (refresh_token?: string) => data(api.post('/auth/logout', refresh_token ? { refresh_token } : {})),
}

export const userApi = {
  search: (q: string, limit = 20) => data(api.get<UserPublic[]>('/users/search', { params: { q, limit } })),
  get: (id: number) => data(api.get<UserPublic>(`/users/${id}`)),
}

export const exploitationApi = {
  listMine: (include_inactive = false) =>
    data(api.get<ExploitationWithRole[]>('/exploitations', { params: { include_inactive } })),
  create: (payload: { nom: string; localisation?: string; description?: string }) =>
    data(api.post<Exploitation>('/exploitations', payload)),
  get: (id: number) => data(api.get<Exploitation>(`/exploitations/${id}`)),
  update: (id: number, payload: Partial<Pick<Exploitation, 'nom' | 'localisation' | 'description'>>) =>
    data(api.patch<Exploitation>(`/exploitations/${id}`, payload)),
}

export const memberApi = {
  list: (idExploitation: number, actifs_only = false) =>
    data(api.get<Membre[]>(`/exploitations/${idExploitation}/members`, { params: { actifs_only } })),
  invite: (idExploitation: number, payload: { email: string; role: string }) =>
    data(api.post<Membre>(`/exploitations/${idExploitation}/members`, payload)),
  changeRole: (idExploitation: number, idUtilisateur: number, role: string) =>
    data(api.patch<Membre>(`/exploitations/${idExploitation}/members/${idUtilisateur}/change-role`, { role })),
  activate: (idExploitation: number, idUtilisateur: number) =>
    data(api.patch<Membre>(`/exploitations/${idExploitation}/members/${idUtilisateur}/activate`)),
  deactivate: (idExploitation: number, idUtilisateur: number) =>
    data(api.patch<Membre>(`/exploitations/${idExploitation}/members/${idUtilisateur}/deactivate`)),
  remove: (idExploitation: number, idUtilisateur: number) =>
    data(api.delete(`/exploitations/${idExploitation}/members/${idUtilisateur}`)),
}

export const siteApi = {
  list: (id_exploitation: number) => data(api.get<Site[]>('/sites', { params: { id_exploitation } })),
  get: (id: number) => data(api.get<Site>(`/sites/${id}`)),
  create: (payload: {
    id_exploitation: number
    nom: string
    code_site?: string
    localisation?: string
    description?: string
    latitude?: number
    longitude?: number
  }) => data(api.post<Site>('/sites', payload)),
  update: (id: number, payload: Partial<Omit<Site, 'id_site' | 'id_exploitation' | 'date_creation' | 'date_modification'>>) =>
    data(api.patch<Site>(`/sites/${id}`, payload)),
}

export const bassinApi = {
  list: (id_exploitation: number) => data(api.get<Bassin[]>('/bassins', { params: { id_exploitation } })),
  get: (id: number) => data(api.get<Bassin>(`/bassins/${id}`)),
  create: (payload: Partial<Bassin> & { id_exploitation: number; nom: string }) => data(api.post<Bassin>('/bassins', payload)),
  update: (id: number, payload: Partial<Bassin>) => data(api.patch<Bassin>(`/bassins/${id}`, payload)),
  getParameters: (id: number) => data(api.get<ParametresBassin>(`/bassins/${id}/parametres`)),
  saveParameters: (id: number, parametres: ParametreBassin[]) =>
    data(api.put<ParametresBassin>(`/bassins/${id}/parametres`, { parametres })),
}

export const referentielApi = {
  species: () => data(api.get<Espece[]>('/especes')),
  references: (id_espece: number) => data(api.get<ParametreReference[]>('/referentiel/parametres', { params: { id_espece } })),
  parameterTypes: () => data(api.get<TypeParametreReference[]>('/referentiel/types')),
  activeConfiguration: (id_bassin: number) => data(api.get<ConfigurationBassin>(`/bassins/${id_bassin}/configuration`)),
  latestConfiguration: (id_bassin: number) => data(api.get<ConfigurationBassin>(`/bassins/${id_bassin}/configuration/latest`)),
  generateConfiguration: (id_bassin: number, payload: { id_espece: number; motif?: string }) =>
    data(api.post<ConfigurationBassin>(`/bassins/${id_bassin}/configuration/generer`, payload)),
  updateConfiguration: (id_bassin: number, payload: { parametres: ConfigurationBassin['parametres']; motif?: string }) =>
    data(api.put<ConfigurationBassin>(`/bassins/${id_bassin}/configuration`, payload)),
  validateConfiguration: (id_bassin: number, id_configuration: number, motif?: string) =>
    data(api.post<ConfigurationBassin>(`/bassins/${id_bassin}/configuration/${id_configuration}/validate`, { motif })),
  activateConfiguration: (id_bassin: number, id_configuration: number, motif?: string) =>
    data(api.post<ConfigurationBassin>(`/bassins/${id_bassin}/configuration/${id_configuration}/activate`, { motif })),
  configurationHistory: (id_bassin: number) => data(api.get<HistoriqueConfiguration[]>(`/bassins/${id_bassin}/configuration/historique`)),
}

export const dashboardApi = {
  overview: (id_exploitation?: number) =>
    data(api.get<DashboardOverview>('/dashboard/overview', { params: id_exploitation ? { id_exploitation } : undefined })),
  history: (id_bassin: number, params?: { type_capteur?: string; hours?: number; limit?: number }) =>
    data(api.get<{ id_bassin: number; type_capteur?: string; points: SeriePoint[] }>('/dashboard/historique-mesures', { params: { id_bassin, ...params } })),
}

export const supervisionApi = {
  bassin: (id: number) => data(api.get<BassinSupervision>(`/supervision/bassins/${id}`)),
  bassinSeries: (id: number, params?: { type_capteur?: string; hours?: number; limit?: number }) =>
    data(api.get<SeriePoint[]>(`/supervision/bassins/${id}/series`, { params })),
  bassinTimeline: (id: number, limit = 50) => data(api.get(`/supervision/bassins/${id}/timeline`, { params: { limit } })),
  station: (id: number) => data(api.get<StationSupervision>(`/supervision/stations/${id}`)),
  capteur: (id: number, hours = 24) => data(api.get<CapteurSupervision>(`/supervision/capteurs/${id}`, { params: { hours } })),
}

export const stationApi = {
  listByBassin: (id_bassin: number) => data(api.get<StationMetier[]>('/stations', { params: { id_bassin } })),
  get: (id: number) => data(api.get<StationMetier>(`/stations/${id}`)),
  rename: (id: number, nom: string) => data(api.patch<StationMetier>(`/stations/${id}`, { nom })),
  sensors: (id_station: number) => data(api.get<StationMetier['capteurs']>('/capteurs', { params: { id_station } })),
}

export const invitationApi = {
  create: (id_bassin: number, duree_heures = 48) =>
    data(api.post<InvitationStation>('/invitations-station', { id_bassin, duree_heures })),
  list: (id_bassin: number) => data(api.get<InvitationStation[]>('/invitations-station', { params: { id_bassin } })),
  cancel: (id: number) => data(api.delete<InvitationStation>(`/invitations-station/${id}`)),
}

export const alerteApi = {
  list: (id_bassin: number, params?: { statut?: string; actives_only?: boolean; offset?: number; limit?: number }) =>
    data(api.get<Alerte[]>('/alertes', { params: { id_bassin, ...params } })),
  get: (id: number) => data(api.get<Alerte>(`/alertes/${id}`)),
  updateStatut: (id: number, statut: string) => data(api.patch<Alerte>(`/alertes/${id}`, { statut })),
}

export const analyseApi = {
  list: (id_bassin: number, offset = 0, limit = 50) =>
    data(api.get<Analyse[]>('/analyses', { params: { id_bassin, offset, limit } })),
  get: (id: number) => data(api.get<Analyse>(`/analyses/${id}`)),
}

export const recommandationApi = {
  get: (id: number) => data(api.get<Recommandation>(`/recommandations/${id}`)),
  update: (id: number, statut: string) => data(api.patch<Recommandation>(`/recommandations/${id}`, { statut })),
}

export const notificationApi = {
  list: (unread_only = false) => data(api.get<NotificationItem[]>('/notifications', { params: { unread_only } })),
  markRead: (id: number) => data(api.patch(`/notifications/${id}/read`)),
}

export const nourrissageApi = {
  list: (id_bassin: number, offset = 0, limit = 50) =>
    data(api.get<Nourrissage[]>('/nourrissages', { params: { id_bassin, offset, limit } })),
  create: (payload: {
    id_bassin: number
    quantite_g: number
    mode: string
    id_station?: number
    date_prevue?: string
    statut?: string
  }) => data(api.post<Nourrissage>('/nourrissages', payload)),
  update: (id: number, payload: Partial<Nourrissage>) => data(api.patch<Nourrissage>(`/nourrissages/${id}`, payload)),
}

export const rapportApi = {
  bassin: (id_bassin: number, jours = 7) => data(api.get<RapportBassin>(`/rapports/bassin/${id_bassin}/synthese`, { params: { jours } })),
}

export const maintenanceApi = {
  listCalibrations: (id_capteur: number) => data(api.get<Calibration[]>(`/maintenance/capteurs/${id_capteur}/calibrations`)),
  createCalibration: (id_capteur: number, payload: { methode?: string; resultat?: string; notes?: string; date_prochaine?: string }) =>
    data(api.post<Calibration>(`/maintenance/capteurs/${id_capteur}/calibrations`, payload)),
  createIntervention: (payload: {
    type_intervention: string
    titre: string
    compte_rendu?: string
    pieces_remplacees?: string
    id_bassin?: number
    id_station?: number
    id_capteur?: number
    id_exploitation?: number
  }) => data(api.post<Intervention>('/maintenance/interventions', payload)),
}

export const techApi = {
  fleet: () => data(api.get<{ exploitations: number; stations_total: number; stations_en_ligne: number; stations_hors_ligne: number; stations_maintenance: number }>('/tech/fleet')),
  installations: (statut?: string) => data(api.get<InstallationTechnique[]>('/tech/installations', { params: statut ? { statut } : undefined })),
  startInstallation: (id: number, notes?: string) => data(api.post<InstallationTechnique>(`/tech/installations/${id}/start`, { notes })),
  completeInstallation: (id: number, payload?: { notes?: string; resultat_test_json?: string }) => data(api.post<InstallationTechnique>(`/tech/installations/${id}/complete`, payload || {})),

  stations: (params?: { id_exploitation?: number; statut?: string; offset?: number; limit?: number }) => data(api.get<TechStation[]>('/tech/stations', { params })),
  station: (id: number) => data(api.get<TechStation>(`/tech/stations/${id}`)),
  updateStation: (id: number, payload: { nom?: string; statut?: string; version_firmware?: string }) => data(api.patch<TechStation>(`/tech/stations/${id}`, payload)),
  rotateKey: (id: number) => data(api.post<{ id_station: number; api_key: string; message: string }>(`/tech/stations/${id}/rotate-key`)),
  logs: (id: number, params?: { offset?: number; limit?: number }) => data(api.get<Array<{ id_journal: number; niveau: string; type_evenement: string; message: string; date_creation: string }>>(`/tech/stations/${id}/logs`, { params })),
  updateSensor: (id: number, payload: { modele?: string; gpio?: string; statut?: string; date_calibrage?: string; unite?: string }) => data(api.patch<TechCapteur>(`/tech/capteurs/${id}`, payload)),
  calibrateSensor: (id: number) => data(api.post<TechCapteur>(`/tech/capteurs/${id}/calibrate`)),
}
