import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Activity, BellRing, Brain, Building2, Droplets, Gauge,
  MapPinned, Radio, RefreshCw, Sparkles, Thermometer, Waves,
} from 'lucide-react'
import {
  Area, AreaChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer,
  Tooltip, XAxis, YAxis,
} from 'recharts'
import { bassinApi, dashboardApi, exploitationApi, siteApi, supervisionApi } from '../api/services'
import { getErrorMessage } from '../api/client'
import type { BassinSupervision, DashboardOverview } from '../types/api'
import { Badge, Button, Card, EmptyState, KpiCard, LoadingBlock, PageHeader, ScoreRing } from '../components/ui'
import { formatNumber, formatRelative, graviteVariant, seuilVariant } from '../lib/format'

const PIE_COLORS = ['#e85d7d', '#f5a524', '#29b6f6']

function sensorIcon(type: string) {
  if (type === 'TEMPERATURE') return <Thermometer size={15} />
  if (type === 'PH' || type === 'OXYGENE_DISSOUS') return <Droplets size={15} />
  return <Gauge size={15} />
}

export function GlobalDashboard() {
  const [overview, setOverview] = useState<DashboardOverview | null>(null)
  const [bassins, setBassins] = useState<BassinSupervision[]>([])
  const [siteCount, setSiteCount] = useState(0)
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)
  const [error, setError] = useState('')

  const load = useCallback(async (silent = false) => {
    if (silent) setRefreshing(true)
    else setLoading(true)
    try {
      const [dashboard, exps] = await Promise.all([dashboardApi.overview(), exploitationApi.listMine()])
      const hierarchy = await Promise.all(exps.map(async (exp) => {
        const [sites, bassinList] = await Promise.all([
          siteApi.list(exp.id_exploitation).catch(() => []),
          bassinApi.list(exp.id_exploitation).catch(() => []),
        ])
        return { sites, bassinList }
      }))
      const basinList = hierarchy.flatMap((item) => item.bassinList)
      const live = await Promise.all(
        basinList.slice(0, 8).map((bassin) => supervisionApi.bassin(bassin.id_bassin).catch(() => null)),
      )
      setOverview(dashboard)
      setSiteCount(hierarchy.reduce((total, item) => total + item.sites.length, 0))
      setBassins(live.filter((item): item is BassinSupervision => item !== null))
      setError('')
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setLoading(false)
      setRefreshing(false)
    }
  }, [])

  useEffect(() => {
    void load()
    const timer = window.setInterval(() => void load(true), 30000)
    return () => window.clearInterval(timer)
  }, [load])

  const ibtSeries = useMemo(() => [...(overview?.historique_ibt || [])].reverse().slice(-24).map((point) => ({
    label: String(point.date_analyse || '').slice(11, 16),
    ibt: Number(point.score_ibt ?? 0),
  })), [overview])

  const alertPie = useMemo(() => {
    const list = overview?.alertes_actives || []
    return [
      { name: 'Critiques', value: list.filter((item) => item.gravite === 'CRITIQUE').length },
      { name: 'À surveiller', value: list.filter((item) => item.gravite === 'AVERTISSEMENT').length },
      { name: 'Information', value: list.filter((item) => item.gravite === 'INFORMATION').length },
    ].filter((item) => item.value > 0)
  }, [overview])

  const recommendations = useMemo(() => bassins
    .flatMap((bassin) => bassin.recommandations.map((item) => ({ ...item, bassinNom: bassin.nom })))
    .sort((a, b) => (a.priorite < b.priorite ? 1 : -1))
    .slice(0, 4), [bassins])

  const activity = useMemo(() => {
    const rows: Array<{ title: string; when: string; tone: string }> = []
    for (const alert of overview?.alertes_actives.slice(0, 3) || []) {
      rows.push({ title: alert.titre, when: formatRelative(alert.date_creation), tone: alert.gravite === 'CRITIQUE' ? 'critical' : 'warning' })
    }
    for (const station of overview?.stations.slice(0, 3) || []) {
      rows.push({ title: `${station.nom} · ${station.statut}`, when: formatRelative(station.derniere_activite), tone: station.statut === 'EN_LIGNE' ? 'success' : 'neutral' })
    }
    return rows.slice(0, 6)
  }, [overview])

  if (loading) return <div className="page"><PageHeader title="Vue globale" subtitle="Préparation du cockpit de supervision…" /><Card><LoadingBlock rows={8} /></Card></div>
  if (error) return <div className="page"><PageHeader title="Vue globale" /><Card><p className="error-text">{error}</p><p className="muted">Vérifiez la connexion API et la base de données avant de reprendre.</p></Card></div>

  const counters = overview?.counters
  const uptime = counters && counters.stations > 0 ? Math.round((counters.stations_en_ligne / counters.stations) * 100) : 0
  const latestMeasures = overview?.dernieres_mesures || []

  return (
    <div className="page fade-in">
      <PageHeader
        title={<><span>Vue globale</span><span className="badge badge-info"><Sparkles size={12} /> En direct</span></>}
        subtitle="L’état général de vos exploitations, de la qualité de l’eau et des équipements connectés."
        actions={<><span className="live-indicator"><i /> Mise à jour automatique · 30 s</span><Button variant="ghost" className="btn-sm" onClick={() => void load(true)} loading={refreshing}><RefreshCw size={15} /> Actualiser</Button></>}
      />

      <section className="grid grid-6" aria-label="Indicateurs clés">
        <KpiCard tone="blue" label="Exploitations" value={counters?.exploitations ?? 0} hint="Accès autorisés" icon={<Building2 size={18} color="var(--blue)" />} />
        <KpiCard tone="cyan" label="Sites" value={siteCount} hint="Zones organisées" icon={<MapPinned size={18} color="var(--brand-300)" />} />
        <KpiCard tone="green" label="Bassins" value={counters?.bassins ?? 0} hint="En production" icon={<Waves size={18} color="var(--emerald)" />} />
        <KpiCard tone="violet" label="Stations en ligne" value={`${counters?.stations_en_ligne ?? 0}/${counters?.stations ?? 0}`} hint={`${uptime}% disponibles`} icon={<Radio size={18} color="var(--indigo)" />} />
        <KpiCard tone="rose" label="Alertes actives" value={counters?.alertes_ouvertes ?? 0} hint={`${counters?.alertes_critiques ?? 0} critique(s)`} icon={<BellRing size={18} color="var(--rose)" />} />
        <KpiCard tone="amber" label="IBT moyen" value={formatNumber(overview?.ibt_moyen, 0)} hint={overview?.etat_global?.replaceAll('_', ' ') || 'En attente'} icon={<Activity size={18} color="var(--amber)" />} />
      </section>

      <section className="grid grid-12" aria-label="Situation de production">
        <Card className="span-7" title="Situation des bassins" action={<Link className="inline-link" to="/bassins">Voir tous les bassins</Link>}>
          {bassins.length === 0 ? <EmptyState title="Aucun bassin supervisé" hint="Créez un bassin puis appairez une station pour commencer à visualiser les données." /> : <div className="basin-overview-grid">
            {bassins.map((bassin) => <Link className="basin-overview-card" to={`/bassins/${bassin.id_bassin}`} key={bassin.id_bassin}>
              <div className="basin-overview-head"><div><span className="basin-overview-site">{bassin.nom_site || bassin.nom_exploitation || 'Bassin'}</span><strong>{bassin.nom}</strong></div><Badge variant={seuilVariant(bassin.etat_general)}>{bassin.etat_general}</Badge></div>
              <div className="basin-overview-score"><ScoreRing score={bassin.health.score} label="Santé" size={70} /><div><span>Indice IBT</span><strong>{formatNumber(bassin.ibt, 0)}<small>/100</small></strong><em>{bassin.ibt_etat?.replaceAll('_', ' ') || 'Analyse en attente'}</em></div></div>
              <div className="basin-mini-measures">{bassin.mesures.slice(0, 3).map((measure) => <span key={measure.type_capteur}>{sensorIcon(measure.type_capteur)} {measure.libelle} <b>{formatNumber(measure.valeur)} {measure.unite}</b></span>)}</div>
              <div className="basin-overview-foot"><span>{bassin.stations_resume.filter((station) => station.en_ligne).length}/{bassin.stations_resume.length} station(s) en ligne</span><span>{bassin.alertes.length} alerte(s)</span></div>
            </Link>)}
          </div>}
        </Card>
        <Card className="span-5" title="Dernières mesures des capteurs" action={<span className="chart-caption">Valeurs reçues</span>}>
          {latestMeasures.length === 0 ? <EmptyState title="Aucune mesure reçue" hint="Les valeurs apparaîtront dès que les stations IoT enverront leurs premiers lots." /> : <div className="latest-measure-list">{latestMeasures.slice(0, 7).map((measure) => <Link to={`/capteurs/${measure.id_capteur}`} className="latest-measure-row" key={measure.id_capteur}><span className="latest-measure-icon">{sensorIcon(measure.type_capteur)}</span><span className="latest-measure-label"><strong>{measure.code_capteur}</strong><small>{measure.nom_bassin} · {measure.type_capteur.replaceAll('_', ' ')}</small></span><span className="latest-measure-value">{formatNumber(measure.valeur)} <small>{measure.unite}</small></span><span className="latest-measure-time">{formatRelative(measure.date_mesure)}</span></Link>)}</div>}
        </Card>
      </section>

      <section className="grid grid-12" aria-label="Analyse et activité">
        <Card className="span-6" title="Évolution de l’IBT moyen" action={<span className="chart-caption">Dernières analyses disponibles</span>}>
          {ibtSeries.length === 0 ? <EmptyState title="Historique IBT en attente" hint="Les analyses apparaissent après la réception de mesures IoT." /> : <div className="dashboard-chart"><ResponsiveContainer><AreaChart data={ibtSeries}><defs><linearGradient id="ibtFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#11b8c2" stopOpacity={.45} /><stop offset="1" stopColor="#11b8c2" stopOpacity={0} /></linearGradient></defs><CartesianGrid stroke="rgba(151,174,195,.14)" vertical={false} /><XAxis dataKey="label" stroke="var(--text-4)" fontSize={10} tickLine={false} /><YAxis domain={[0, 100]} stroke="var(--text-4)" fontSize={11} tickLine={false} width={30} /><Tooltip contentStyle={{ background: '#173d57', border: '1px solid rgba(61,225,197,.25)', borderRadius: 12 }} /><Area type="monotone" dataKey="ibt" stroke="#2ad1d1" strokeWidth={2.5} fill="url(#ibtFill)" /></AreaChart></ResponsiveContainer></div>}
        </Card>
        <Card className="span-3" title="Alertes par niveau">{alertPie.length === 0 ? <EmptyState title="Aucune alerte" hint="Situation nominale." /> : <div className="alert-pie"><div><ResponsiveContainer><PieChart><Pie data={alertPie} dataKey="value" innerRadius={40} outerRadius={60} paddingAngle={3}>{alertPie.map((_, index) => <Cell key={index} fill={PIE_COLORS[index]} />)}</Pie></PieChart></ResponsiveContainer></div><div>{alertPie.map((item, index) => <span key={item.name}><i style={{ background: PIE_COLORS[index] }} />{item.name}<b>{item.value}</b></span>)}</div></div>}</Card>
        <Card className="span-3" title="Activité récente">{activity.length === 0 ? <EmptyState title="Pas encore d’activité" hint="Les événements apparaîtront avec les mesures et alertes." /> : <div className="activity-list">{activity.map((item, index) => <div className="activity-row" key={`${item.title}-${index}`}><i className={`activity-dot ${item.tone}`} /><span><strong>{item.title}</strong><small>{item.when}</small></span></div>)}</div>}</Card>
      </section>

      <section className="grid grid-12" aria-label="Priorités de décision">
        <Card className="span-6" title="Alertes prioritaires" action={<Link className="inline-link" to="/alertes">Ouvrir le centre d’alertes</Link>}>
          {(overview?.alertes_actives.length || 0) === 0 ? <EmptyState title="Aucune alerte prioritaire" hint="Les bassins surveillés sont actuellement dans une situation nominale." /> : <div className="priority-list">{overview!.alertes_actives.slice(0, 4).map((alert) => <Link className="priority-alert" to={`/bassins/${alert.id_bassin}`} key={alert.id_alerte}><i className={`priority-line ${alert.gravite.toLowerCase()}`} /><span><Badge variant={graviteVariant(alert.gravite)}>{alert.gravite}</Badge><strong>{alert.titre}</strong><small>{alert.type_alerte} · détectée {formatRelative(alert.date_creation)}</small></span></Link>)}</div>}
        </Card>
        <Card className="span-6" title={<span className="title-with-icon"><Brain size={16} /> Recommandations IA</span>} action={<Link className="inline-link" to="/recommandations">Voir les recommandations</Link>}>
          {recommendations.length === 0 ? <EmptyState title="Aucune recommandation en attente" hint="Les recommandations seront générées à partir des analyses de mesures." /> : <div className="recommendation-preview">{recommendations.map((item) => <Link to="/recommandations" key={item.id_recommandation}><Badge variant={item.priorite === 'CRITIQUE' ? 'danger' : item.priorite === 'ELEVEE' ? 'warning' : 'info'}>{item.priorite}</Badge><div><strong>{item.bassinNom}</strong><p>{item.message}</p><small>Confiance {item.confiance ?? '—'}% · {item.delai_recommande || 'délai non précisé'}</small></div></Link>)}</div>}
        </Card>
      </section>
    </div>
  )
}
