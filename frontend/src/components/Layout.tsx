import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import {
  Activity, Bell, BookOpenCheck, Brain, ChevronDown, CircuitBoard, FileBarChart2, FlaskConical, LayoutDashboard,
  LifeBuoy, LogOut, MapPinned, MoonStar, Radio, Search, Settings2, SlidersHorizontal,
  SunMedium, Users, Utensils, Waves, Wrench,
} from 'lucide-react'
import { useCallback, useEffect, useMemo, useState } from 'react'
import { notificationApi } from '../api/services'
import { useAuth } from '../hooks/useAuth'
import { usePreferences } from '../hooks/usePreferences'
import { GlobalSearch } from './GlobalSearch'

type NavItem = { to: string; label: string; icon: typeof LayoutDashboard; end?: boolean; badge?: number }

export function AppLayout() {
  const { user, logout, isTechnicien } = useAuth()
  const { preferences, updatePreferences } = usePreferences()
  const navigate = useNavigate()
  const [unread, setUnread] = useState(0)
  const [searchOpen, setSearchOpen] = useState(false)
  const [searchQuery, setSearchQuery] = useState('')

  const loadUnread = useCallback(async () => {
    try { setUnread((await notificationApi.list(true)).length) } catch { setUnread(0) }
  }, [])
  useEffect(() => { void loadUnread() }, [loadUnread])

  const clientSupervision: NavItem[] = useMemo(() => [
    { to: '/', label: 'Vue globale', icon: LayoutDashboard, end: true },
    { to: '/exploitations', label: 'Exploitations', icon: MapPinned },
    { to: '/sites', label: 'Sites', icon: MapPinned },
    { to: '/bassins', label: 'Bassins', icon: Waves },
    { to: '/stations', label: 'Stations', icon: Radio },
    { to: '/capteurs', label: 'Capteurs', icon: CircuitBoard },
    { to: '/alertes', label: 'Alertes', icon: Activity, badge: unread || undefined },
  ], [unread])
  const clientPilotage: NavItem[] = [
    { to: '/recommandations', label: 'Recommandations IA', icon: Brain },
    { to: '/nourrissages', label: 'Nourrissages', icon: Utensils },
    { to: '/rapports', label: 'Rapports', icon: FileBarChart2 },
  ]
  const clientGestion: NavItem[] = [
    { to: '/membres', label: 'Membres et accès', icon: Users },
    { to: '/referentiel-biologique', label: 'Référentiel biologique', icon: BookOpenCheck },
    { to: '/configurations-bassin', label: 'Configuration bassin', icon: FlaskConical },
    { to: '/parametres', label: 'Seuils opérationnels', icon: SlidersHorizontal },
  ]
  const techSupervision: NavItem[] = [
    { to: '/tech', label: 'Vue technique', icon: LayoutDashboard, end: true },
    { to: '/exploitations', label: 'Exploitations', icon: MapPinned },
    { to: '/sites', label: 'Sites', icon: MapPinned },
    { to: '/bassins', label: 'Bassins', icon: Waves },
  ]
  const techInfrastructure: NavItem[] = [
    { to: '/tech/installations', label: 'Installations', icon: Wrench },
    { to: '/tech', label: 'Stations', icon: Radio },
    { to: '/capteurs', label: 'Capteurs', icon: CircuitBoard },
  ]
  const techMaintenance: NavItem[] = [
    { to: '/tech/maintenance', label: 'Maintenance et calibration', icon: Wrench },
    { to: '/support', label: 'Diagnostic et assistance', icon: LifeBuoy },
  ]
  const account: NavItem[] = [
    { to: '/preferences', label: 'Préférences', icon: Settings2 },
    { to: '/profil', label: 'Profil et sécurité', icon: Settings2 },
  ]

  return (
    <div className="app-shell">
      <header className="topbar">
        <button className="topbar-brand" type="button" onClick={() => navigate('/')} aria-label="Accueil AquaSilure">
          <img src="/logo.png" alt="" className="brand-logo" />
          <div className="brand-text"><span className="brand-title">AquaSilure</span><span className="brand-sub">Pilotage piscicole intelligent</span></div>
        </button>
        <form className="topbar-search" onSubmit={(event) => { event.preventDefault(); setSearchOpen(true) }} role="search">
          <Search size={16} aria-hidden="true" />
          <input value={searchQuery} onFocus={() => setSearchOpen(true)} onChange={(event) => { setSearchQuery(event.target.value); setSearchOpen(true) }} placeholder="Rechercher une ressource ou une action…" aria-label="Rechercher dans AquaSilure" />
          <kbd>⌘ K</kbd>
        </form>
        <div className="topbar-actions">
          <button className="chip-select" type="button" onClick={() => navigate('/exploitations')}><MapPinned size={15} /> Exploitations <ChevronDown size={14} /></button>
          <button className="icon-btn theme-toggle" type="button" onClick={() => updatePreferences({ theme: preferences.theme === 'dark' ? 'light' : 'dark' })} title="Changer le thème" aria-label="Changer le thème">{preferences.theme === 'dark' ? <SunMedium size={17} /> : <MoonStar size={17} />}</button>
          <button className="icon-btn" type="button" onClick={() => navigate('/notifications')} title="Notifications" aria-label="Ouvrir les notifications"><Bell size={17} />{unread > 0 && <span className="ping">{unread > 9 ? '9+' : unread}</span>}</button>
          <button className="user-pill" type="button" onClick={() => navigate('/profil')}><span className="avatar">{(user?.prenom?.[0] || 'U').toUpperCase()}{(user?.nom?.[0] || '').toUpperCase()}</span><span className="meta"><span className="name">{user?.prenom} {user?.nom}</span><span className="role">{isTechnicien ? 'Technicien AquaSilure' : 'Espace exploitation'}</span></span><ChevronDown size={14} color="var(--text-subtle)" /></button>
        </div>
      </header>
      <aside className="sidebar" aria-label="Navigation principale">
        {isTechnicien ? <>
          <NavGroup label="Supervision technique" items={techSupervision} />
          <NavGroup label="Infrastructure IoT" items={techInfrastructure} />
          <NavGroup label="Maintenance" items={techMaintenance} />
          <NavGroup label="Compte" items={account} />
        </> : <>
          <NavGroup label="Supervision" items={clientSupervision} />
          <NavGroup label="Pilotage" items={clientPilotage} />
          <NavGroup label="Gestion" items={clientGestion} />
          <NavGroup label="Compte" items={[...account, { to: '/support', label: 'Assistance', icon: LifeBuoy }]} />
        </>}
        <button type="button" className="sidebar-logout sidebar-signout" onClick={async () => { await logout(); navigate('/login') }}><LogOut size={15} /> Déconnexion</button>
      </aside>
      <main className="main"><Outlet /></main>
      <GlobalSearch open={searchOpen} initialQuery={searchQuery} onClose={() => { setSearchOpen(false); setSearchQuery('') }} />
    </div>
  )
}

function NavGroup({ label, items }: { label: string; items: NavItem[] }) {
  return <div className="nav-group"><div className="nav-section-label">{label}</div><nav className="nav">{items.map((item) => <NavItemLink key={item.to} item={item} />)}</nav></div>
}

function NavItemLink({ item }: { item: NavItem }) {
  return <NavLink to={item.to} end={item.end} className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}><span className="nav-ico"><item.icon size={16} /></span><span>{item.label}</span>{item.badge ? <span className="nav-badge">{item.badge}</span> : null}</NavLink>
}
