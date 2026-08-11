import { lazy, Suspense } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider } from './context/AuthContext'
import { PreferencesProvider } from './context/PreferencesContext'
import { ProtectedRoute } from './components/ProtectedRoute'
import { AppLayout } from './components/Layout'
import { LoadingBlock } from './components/ui'

const LoginPage = lazy(() => import('./pages/LoginPage').then((module) => ({ default: module.LoginPage })))
const RegisterPage = lazy(() => import('./pages/RegisterPage').then((module) => ({ default: module.RegisterPage })))
const GlobalDashboard = lazy(() => import('./pages/GlobalDashboard').then((module) => ({ default: module.GlobalDashboard })))
const ExploitationsPage = lazy(() => import('./pages/ExploitationsPage').then((module) => ({ default: module.ExploitationsPage })))
const ExploitationDetailPage = lazy(() => import('./pages/ExploitationDetailPage').then((module) => ({ default: module.ExploitationDetailPage })))
const BassinsPage = lazy(() => import('./pages/BassinsPage').then((module) => ({ default: module.BassinsPage })))
const BasinCreateWizardPage = lazy(() => import('./pages/BasinCreateWizardPage').then((module) => ({ default: module.BasinCreateWizardPage })))
const StationsPage = lazy(() => import('./pages/EquipmentPages').then((module) => ({ default: module.StationsPage })))
const SensorsPage = lazy(() => import('./pages/EquipmentPages').then((module) => ({ default: module.SensorsPage })))
const BassinSupervisionPage = lazy(() => import('./pages/BassinSupervisionPage').then((module) => ({ default: module.BassinSupervisionPage })))
const StationSupervisionPage = lazy(() => import('./pages/StationSupervisionPage').then((module) => ({ default: module.StationSupervisionPage })))
const CapteurSupervisionPage = lazy(() => import('./pages/CapteurSupervisionPage').then((module) => ({ default: module.CapteurSupervisionPage })))
const AlertesPage = lazy(() => import('./pages/AlertesPage').then((module) => ({ default: module.AlertesPage })))
const NotificationsPage = lazy(() => import('./pages/NotificationsPage').then((module) => ({ default: module.NotificationsPage })))
const TechFleetPage = lazy(() => import('./pages/TechFleetPage').then((module) => ({ default: module.TechFleetPage })))
const TechMaintenancePage = lazy(() => import('./pages/TechMaintenancePage').then((module) => ({ default: module.TechMaintenancePage })))
const TechInstallationsPage = lazy(() => import('./pages/TechInstallationsPage').then((module) => ({ default: module.TechInstallationsPage })))
const TechStationDetailPage = lazy(() => import('./pages/TechStationDetailPage').then((module) => ({ default: module.TechStationDetailPage })))
const ProfilePage = lazy(() => import('./pages/ProfilePage').then((module) => ({ default: module.ProfilePage })))
const SitesPage = lazy(() => import('./pages/SitesPage').then((module) => ({ default: module.SitesPage })))
const MembersPage = lazy(() => import('./pages/MembersPage').then((module) => ({ default: module.MembersPage })))
const RecommendationsPage = lazy(() => import('./pages/RecommendationsPage').then((module) => ({ default: module.RecommendationsPage })))
const FeedingsPage = lazy(() => import('./pages/FeedingsPage').then((module) => ({ default: module.FeedingsPage })))
const ReportsPage = lazy(() => import('./pages/ReportsPage').then((module) => ({ default: module.ReportsPage })))
const BasinParametersPage = lazy(() => import('./pages/BasinParametersPage').then((module) => ({ default: module.BasinParametersPage })))
const BasinConfigurationPage = lazy(() => import('./pages/BasinConfigurationPage').then((module) => ({ default: module.BasinConfigurationPage })))
const SpeciesReferencePage = lazy(() => import('./pages/SpeciesReferencePage').then((module) => ({ default: module.SpeciesReferencePage })))
const SettingsPage = lazy(() => import('./pages/SettingsPage').then((module) => ({ default: module.SettingsPage })))
const SupportPage = lazy(() => import('./pages/SupportPage').then((module) => ({ default: module.SupportPage })))

function RouteLoading() {
  return <div className="route-loading"><LoadingBlock rows={5} /></div>
}

export default function App() {
  return (
    <PreferencesProvider>
      <AuthProvider>
        <BrowserRouter>
        <Suspense fallback={<RouteLoading />}>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route element={<ProtectedRoute />}>
              <Route element={<AppLayout />}>
                <Route index element={<GlobalDashboard />} />
                <Route path="exploitations" element={<ExploitationsPage />} />
                <Route path="exploitations/:id" element={<ExploitationDetailPage />} />
                <Route path="sites" element={<SitesPage />} />
                <Route path="bassins" element={<BassinsPage />} />
                <Route path="bassins/nouveau" element={<BasinCreateWizardPage />} />
                <Route path="bassins/:id" element={<BassinSupervisionPage />} />
                <Route path="stations" element={<StationsPage />} />
                <Route path="capteurs" element={<SensorsPage />} />
                <Route path="stations/:id" element={<StationSupervisionPage />} />
                <Route path="capteurs/:id" element={<CapteurSupervisionPage />} />
                <Route path="alertes" element={<AlertesPage />} />
                <Route path="recommandations" element={<RecommendationsPage />} />
                <Route path="nourrissages" element={<FeedingsPage />} />
                <Route path="rapports" element={<ReportsPage />} />
                <Route path="parametres" element={<BasinParametersPage />} />
                <Route path="configurations-bassin" element={<BasinConfigurationPage />} />
                <Route path="referentiel-biologique" element={<SpeciesReferencePage />} />
                <Route path="preferences" element={<SettingsPage />} />
                <Route path="support" element={<SupportPage />} />
                <Route path="membres" element={<MembersPage />} />
                <Route path="notifications" element={<NotificationsPage />} />
                <Route path="tech" element={<TechFleetPage />} />
                <Route path="tech/installations" element={<TechInstallationsPage />} />
                <Route path="tech/stations/:id" element={<TechStationDetailPage />} />
                <Route path="tech/maintenance" element={<TechMaintenancePage />} />
                <Route path="profil" element={<ProfilePage />} />
              </Route>
            </Route>
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
          </Suspense>
        </BrowserRouter>
      </AuthProvider>
    </PreferencesProvider>
  )
}
