import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { AlertTriangle, Building2, Fish, MapPinned, Search, UserRound, Waves, X } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { bassinApi, exploitationApi, siteApi, stationApi, userApi } from '../api/services'
import type { Bassin, Site, StationMetier, UserPublic } from '../types/api'

type SearchItem = {
  id: string
  label: string
  detail: string
  to: string
  kind: 'module' | 'exploitation' | 'site' | 'bassin' | 'station' | 'capteur' | 'user'
}

const modules: SearchItem[] = [
  { id: 'm-dashboard', label: 'Vue globale', detail: 'Cockpit de supervision', to: '/', kind: 'module' },
  { id: 'm-alerts', label: 'Centre d’alertes', detail: 'Alertes actives et historique', to: '/alertes', kind: 'module' },
  { id: 'm-reco', label: 'Recommandations IA', detail: 'Actions proposées par les analyses', to: '/recommandations', kind: 'module' },
  { id: 'm-reports', label: 'Rapports', detail: 'Synthèses et export CSV', to: '/rapports', kind: 'module' },
  { id: 'm-members', label: 'Membres et accès', detail: 'Invitations et rôles', to: '/membres', kind: 'module' },
  { id: 'm-settings', label: 'Préférences', detail: 'Affichage, unités et alertes', to: '/preferences', kind: 'module' },
]

function iconFor(kind: SearchItem['kind']) {
  if (kind === 'exploitation') return <Building2 size={16} />
  if (kind === 'site') return <MapPinned size={16} />
  if (kind === 'bassin') return <Waves size={16} />
  if (kind === 'station') return <Fish size={16} />
  if (kind === 'capteur') return <AlertTriangle size={16} />
  if (kind === 'user') return <UserRound size={16} />
  return <Search size={16} />
}

export function GlobalSearch({ open, onClose, initialQuery = '' }: { open: boolean; onClose: () => void; initialQuery?: string }) {
  const navigate = useNavigate()
  const inputRef = useRef<HTMLInputElement>(null)
  const [query, setQuery] = useState(initialQuery)
  const [items, setItems] = useState<SearchItem[]>(modules)
  const [loading, setLoading] = useState(false)

  const loadIndex = useCallback(async () => {
    setLoading(true)
    try {
      const exploitations = await exploitationApi.listMine()
      const groups = await Promise.all(exploitations.map(async (exp) => {
        const [sites, bassins] = await Promise.all([siteApi.list(exp.id_exploitation).catch(() => [] as Site[]), bassinApi.list(exp.id_exploitation).catch(() => [] as Bassin[])])
        const stationGroups = await Promise.all(bassins.map(async (bassin) => ({ bassin, stations: await stationApi.listByBassin(bassin.id_bassin).catch(() => [] as StationMetier[]) })))
        return { exp, sites, bassins, stationGroups }
      }))
      const indexed = groups.flatMap(({ exp, sites, bassins, stationGroups }) => [
        { id: `exp-${exp.id_exploitation}`, label: exp.nom, detail: `Exploitation · ${exp.localisation || 'localisation non renseignée'}`, to: `/exploitations/${exp.id_exploitation}`, kind: 'exploitation' as const },
        ...sites.map((site) => ({ id: `site-${site.id_site}`, label: site.nom, detail: `Site · ${exp.nom}`, to: `/exploitations/${exp.id_exploitation}`, kind: 'site' as const })),
        ...bassins.map((bassin) => ({ id: `bassin-${bassin.id_bassin}`, label: bassin.nom, detail: `Bassin · ${exp.nom} · ${bassin.code_bassin || bassin.espece}`, to: `/bassins/${bassin.id_bassin}`, kind: 'bassin' as const })),
        ...stationGroups.flatMap(({ bassin, stations }) => stations.flatMap((station) => [
          { id: `station-${station.id_station}`, label: station.nom, detail: `Station · ${bassin.nom} · ${station.statut}`, to: `/stations/${station.id_station}`, kind: 'station' as const },
          ...station.capteurs.map((sensor) => ({ id: `sensor-${sensor.id_capteur}`, label: sensor.libelle, detail: `Capteur ${sensor.type_capteur} · ${station.nom}`, to: `/capteurs/${sensor.id_capteur}`, kind: 'capteur' as const })),
        ])),
      ])
      setItems([...modules, ...indexed])
    } finally { setLoading(false) }
  }, [])

  useEffect(() => {
    if (!open) return
    setQuery(initialQuery)
    void loadIndex()
    window.setTimeout(() => inputRef.current?.focus(), 0)
  }, [initialQuery, loadIndex, open])

  useEffect(() => {
    if (!open) return
    function onKey(event: KeyboardEvent) { if (event.key === 'Escape') onClose() }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose, open])

  const results = useMemo(() => {
    const needle = query.trim().toLocaleLowerCase('fr-FR')
    if (!needle) return items.slice(0, 10)
    return items.filter((item) => `${item.label} ${item.detail}`.toLocaleLowerCase('fr-FR').includes(needle)).slice(0, 12)
  }, [items, query])

  async function searchUsers() {
    if (query.trim().length < 2) return
    try {
      const users = await userApi.search(query.trim())
      const mapped: SearchItem[] = users.map((user: UserPublic) => ({ id: `user-${user.id_utilisateur}`, label: `${user.prenom} ${user.nom}`, detail: `Utilisateur · ${user.email}`, to: '/membres', kind: 'user' }))
      setItems((current) => [...current.filter((item) => item.kind !== 'user'), ...mapped])
    } catch { /* The member page remains available if this optional search is forbidden. */ }
  }

  if (!open) return null
  return (
    <div className="command-overlay" role="presentation" onMouseDown={onClose}>
      <section className="command-dialog" role="dialog" aria-modal="true" aria-label="Recherche AquaSilure" onMouseDown={(event) => event.stopPropagation()}>
        <div className="command-input-wrap"><Search size={18} /><input ref={inputRef} value={query} onChange={(event) => setQuery(event.target.value)} onKeyDown={(event) => { if (event.key === 'Enter') void searchUsers() }} placeholder="Rechercher une exploitation, un bassin, une station, un capteur…" /><button type="button" onClick={onClose} aria-label="Fermer la recherche"><X size={18} /></button></div>
        <div className="command-hint"><span>{loading ? 'Indexation de vos ressources…' : `${results.length} résultat(s)`}</span><span>Entrée : rechercher les utilisateurs · Échap : fermer</span></div>
        <div className="command-results">{results.length === 0 ? <div className="command-empty">Aucun résultat. Essayez le nom, le code ou le type d’équipement.</div> : results.map((item) => <button type="button" className="command-item" key={item.id} onClick={() => { navigate(item.to); onClose() }}><span className={`command-icon kind-${item.kind}`}>{iconFor(item.kind)}</span><span><strong>{item.label}</strong><small>{item.detail}</small></span></button>)}</div>
      </section>
    </div>
  )
}
