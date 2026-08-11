import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import {
  Activity,
  AlertTriangle,
  Brain,
  Copy,
  Droplets,
  Gauge,
  RefreshCw,
  Radio,
  Sparkles,
  Thermometer,
  Waves,
} from 'lucide-react'
import { alerteApi, invitationApi, supervisionApi } from '../api/services'
import { getErrorMessage } from '../api/client'
import type { BassinSupervision, SeriePoint } from '../types/api'
import {
  Badge,
  Button,
  Card,
  EmptyState,
  LoadingBlock,
  PageHeader,
  ScoreRing,
} from '../components/ui'
import {
  formatDateTime,
  formatNumber,
  formatRelative,
  formatSigned,
  graviteVariant,
  seuilVariant,
} from '../lib/format'

const POLL_MS = 15000

const PARAM_ICON: Record<string, typeof Thermometer> = {
  TEMPERATURE: Thermometer,
  PH: Droplets,
  TURBIDITE: Waves,
  OXYGENE_DISSOUS: Gauge,
  NIVEAU_EAU: Droplets,
  NIVEAU_ALIMENT: Activity,
}

export function BassinSupervisionPage() {
  const { id } = useParams()
  const idBassin = Number(id)
  const [data, setData] = useState<BassinSupervision | null>(null)
  const [series, setSeries] = useState<SeriePoint[]>([])
  const [param, setParam] = useState('')
  const [hours, setHours] = useState(24)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [inviteCode, setInviteCode] = useState('')
  const [busy, setBusy] = useState(false)
  const [copied, setCopied] = useState(false)
  const [tick, setTick] = useState(0)

  const load = useCallback(async () => {
    if (!idBassin) return
    try {
      const sup = await supervisionApi.bassin(idBassin)
      setData(sup)
      const type = param || sup.mesures[0]?.type_capteur || ''
      if (type) {
        const s = await supervisionApi.bassinSeries(idBassin, {
          type_capteur: type,
          hours,
        })
        setSeries(s)
        if (!param) setParam(type)
      } else {
        setSeries([])
      }
      setError('')
      setTick((t) => t + 1)
    } catch (e) {
      setError(getErrorMessage(e))
    } finally {
      setLoading(false)
    }
  }, [idBassin, param, hours])

  useEffect(() => {
    load()
    const t = window.setInterval(load, POLL_MS)
    return () => window.clearInterval(t)
  }, [load])

  const chartData = useMemo(
    () =>
      series.map((p) => ({
        t: new Date(p.date_mesure).toLocaleTimeString('fr-FR', {
          hour: '2-digit',
          minute: '2-digit',
        }),
        valeur: p.valeur,
      })),
    [series],
  )

  async function handleAlerte(idAlerte: number, statut: string) {
    setBusy(true)
    try {
      await alerteApi.updateStatut(idAlerte, statut)
      await load()
    } catch (e) {
      setError(getErrorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  async function createInvite() {
    setBusy(true)
    try {
      const inv = await invitationApi.create(idBassin)
      setInviteCode(inv.code_activation)
    } catch (e) {
      setError(getErrorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  if (loading && !data) {
    return (
      <div className="page">
        <PageHeader title="Dashboard Bassin" subtitle="Chargement du centre de supervision…" />
        <Card><LoadingBlock rows={8} /></Card>
      </div>
    )
  }

  if (!data) {
    return (
      <div className="page">
        <PageHeader title="Dashboard Bassin" />
        <Card><p className="error-text">{error || 'Bassin introuvable'}</p></Card>
      </div>
    )
  }

  const onlineStations = data.stations_resume.filter((s) => s.en_ligne).length

  return (
    <div className="page fade-in">
      <PageHeader
        title={
          <>
            <span className="bassin-hero-ico"><Waves size={18} /></span>
            {data.nom}
            {data.code_bassin && (
              <span className="badge badge-muted mono" style={{ fontWeight: 600 }}>
                {data.code_bassin}
              </span>
            )}
            <span className="live-pill">
              <span className="dot dot-online" /> Live · poll #{tick}
            </span>
          </>
        }
        breadcrumbs={[
          { label: 'Accueil', to: '/' },
          { label: data.nom_exploitation || 'Exploitation', to: '/exploitations' },
          ...(data.nom_site ? [{ label: data.nom_site, to: '/sites' }] : []),
          { label: data.nom },
        ]}
        subtitle={
          <span>
            {[data.nom_exploitation, data.nom_site, data.espece].filter(Boolean).join(' · ')}
            {' · '}
            Mesure {formatRelative(data.derniere_mesure_at)}
            {' · '}
            Sync {formatRelative(data.derniere_sync_station_at)}
          </span>
        }
        actions={
          <>
            <Button variant="ghost" onClick={() => load()} disabled={busy}>
              <RefreshCw size={16} className={busy ? 'spin' : undefined} /> Actualiser
            </Button>
            <Button variant="ghost" onClick={createInvite} loading={busy}>
              <Radio size={16} /> Code station
            </Button>
          </>
        }
      />

      {error && <p className="error-text">{error}</p>}

      {inviteCode && (
        <Card className="invite-banner">
          <div style={{ display: 'flex', justifyContent: 'space-between', gap: 12, flexWrap: 'wrap', alignItems: 'center' }}>
            <div>
              <div className="muted" style={{ fontSize: '0.82rem' }}>Code d’activation ESP32</div>
              <div className="mono" style={{ fontSize: '1.55rem', fontWeight: 800, color: 'var(--cyan-2)', letterSpacing: '0.06em' }}>
                {inviteCode}
              </div>
              <div className="dim" style={{ fontSize: '0.82rem' }}>
                Communiquez ce code au technicien ou saisissez-le dans l’assistant d’appairage de la station · valable temporairement
              </div>
            </div>
            <Button
              variant="ghost"
              onClick={async () => {
                await navigator.clipboard.writeText(inviteCode)
                setCopied(true)
                setTimeout(() => setCopied(false), 1500)
              }}
            >
              <Copy size={15} /> {copied ? 'Copié' : 'Copier'}
            </Button>
          </div>
        </Card>
      )}

      {/* Hero status strip */}
      <div className="grid grid-6">
        <div className="card" style={{ gridColumn: 'span 2', background: 'linear-gradient(160deg, rgba(45,212,191,.12), rgba(7,21,33,.95))' }}>
          <div className="muted" style={{ fontSize: '.82rem', marginBottom: 6 }}>État opérationnel</div>
          <div style={{ fontSize: '1.75rem', fontWeight: 800, letterSpacing: '-0.04em', marginBottom: 10 }}>
            {data.etat_general}
          </div>
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            <Badge variant={data.statut_operationnel === 'ONLINE' ? 'success' : data.statut_operationnel === 'READY_FOR_INSTALLATION' ? 'info' : 'warning'}>{data.statut_operationnel || data.statut}</Badge>
            {data.type_bassin && <Badge variant="muted">{data.type_bassin}</Badge>}
            <Badge variant="info">{onlineStations}/{data.stations_resume.length} stations</Badge>
          </div>
          <div className="soft-divider" />
          <div className="dim" style={{ fontSize: '.84rem', display: 'grid', gap: 4 }}>
            <div>Volume · {formatNumber(data.volume_m3 as number)} m³</div>
            <div>Superficie · {formatNumber(data.superficie_m2 as number)} m²</div>
            <div>Poissons · {data.nombre_poissons ?? '—'} / {data.capacite_poissons ?? '—'}</div>
            <div>Mise en service · {data.date_mise_en_service || '—'}</div>
          </div>
        </div>

        <div className="card" style={{ gridColumn: 'span 2' }}>
          <div style={{ display: 'flex', gap: 16, alignItems: 'center' }}>
            <ScoreRing score={data.health?.score ?? 0} label="Health" size={122} />
            <div>
              <div className="muted" style={{ fontSize: '.82rem' }}>Health Score bassin</div>
              <div style={{ fontSize: '1.4rem', fontWeight: 780 }}>{data.health?.label}</div>
              <div className="dim" style={{ fontSize: '.8rem', marginTop: 6, lineHeight: 1.4 }}>
                Synthèse IBT, disponibilité capteurs/stations et pression d’alertes
              </div>
            </div>
          </div>
        </div>

        <div className="card" style={{ gridColumn: 'span 2' }}>
          <div style={{ display: 'flex', gap: 16, alignItems: 'center' }}>
            <ScoreRing score={data.ibt ?? 0} label="IBT" size={122} />
            <div>
              <div className="muted" style={{ fontSize: '.82rem' }}>Indice de bien-être</div>
              <div style={{ fontSize: '1.4rem', fontWeight: 780 }}>
                {data.ibt != null ? `${formatNumber(data.ibt)} / 100` : '—'}
              </div>
              <div style={{ marginTop: 8 }}>
                <Badge variant={seuilVariant(data.ibt_etat || '')}>
                  {data.ibt_etat?.replaceAll('_', ' ') || 'N/A'}
                </Badge>
              </div>
              <div className="dim" style={{ fontSize: '.8rem', marginTop: 6 }}>
                Analysé {formatRelative(data.ibt_date)}
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Live measures */}
      <Card
        title={
          <span style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}>
            <Activity size={16} /> Mesures temps réel
          </span>
        }
        action={<span className="dim" style={{ fontSize: '.78rem' }}>Cliquez une carte pour le graphique</span>}
      >
        {data.mesures.length === 0 ? (
          <EmptyState title="Aucune mesure" hint="Appairez une station et envoyez un lot IoT." />
        ) : (
          <div className="grid grid-4">
            {data.mesures.map((m) => {
              const Icon = PARAM_ICON[m.type_capteur] || Activity
              const active = param === m.type_capteur
              return (
                <button
                  key={m.type_capteur}
                  type="button"
                  className={`measure-tile ${active ? 'active' : ''}`}
                  onClick={() => setParam(m.type_capteur)}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', gap: 8, marginBottom: 8 }}>
                    <span className="muted" style={{ fontSize: '.82rem', display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                      <Icon size={14} /> {m.libelle}
                    </span>
                    <Badge variant={seuilVariant(m.statut_seuil)}>{m.statut_seuil}</Badge>
                  </div>
                  <div style={{ fontSize: '1.7rem', fontWeight: 800, letterSpacing: '-0.04em' }}>
                    {formatNumber(m.valeur)}{' '}
                    <span style={{ fontSize: '.85rem', color: 'var(--text-3)', fontWeight: 600 }}>{m.unite}</span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: 10 }}>
                    <span className="dim" style={{ fontSize: '.78rem' }}>{formatRelative(m.date_mesure)}</span>
                    <span
                      style={{
                        fontSize: '.82rem',
                        fontWeight: 700,
                        color:
                          (m.variation ?? 0) > 0
                            ? 'var(--amber)'
                            : (m.variation ?? 0) < 0
                              ? 'var(--blue)'
                              : 'var(--text-3)',
                      }}
                    >
                      {formatSigned(m.variation)}
                    </span>
                  </div>
                </button>
              )
            })}
          </div>
        )}
      </Card>

      <div className="grid grid-12">
        <Card
          className="span-7"
          title={`Historique · ${param || 'paramètre'}`}
          action={
            <div style={{ display: 'flex', gap: 6 }}>
              {[24, 168, 720].map((h) => (
                <Button
                  key={h}
                  variant={hours === h ? 'primary' : 'ghost'}
                  className="btn-sm"
                  onClick={() => setHours(h)}
                >
                  {h === 24 ? '24h' : h === 168 ? '7j' : '30j'}
                </Button>
              ))}
            </div>
          }
        >
          {chartData.length === 0 ? (
            <EmptyState title="Pas de série" hint="Sélectionnez un paramètre ou attendez des mesures." />
          ) : (
            <div style={{ width: '100%', height: 300 }}>
              <ResponsiveContainer>
                <AreaChart data={chartData}>
                  <defs>
                    <linearGradient id="bassinFill" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="#2dd4bf" stopOpacity={0.42} />
                      <stop offset="100%" stopColor="#2dd4bf" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid stroke="rgba(255,255,255,0.05)" vertical={false} />
                  <XAxis dataKey="t" stroke="#5b7380" fontSize={11} tickLine={false} />
                  <YAxis stroke="#5b7380" fontSize={11} tickLine={false} width={42} />
                  <Tooltip
                    contentStyle={{
                      background: '#0b2434',
                      border: '1px solid rgba(94,234,212,.2)',
                      borderRadius: 12,
                    }}
                  />
                  <Area
                    type="monotone"
                    dataKey="valeur"
                    stroke="#2dd4bf"
                    fill="url(#bassinFill)"
                    strokeWidth={2.5}
                    name={param || 'valeur'}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>

        <Card
          className="span-5"
          title={
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}>
              <Brain size={16} /> Analyse & recommandations IA
            </span>
          }
        >
          <div className="ai-panel">
            {data.analyse_ia ? (
              <p style={{ lineHeight: 1.55, marginBottom: 14, color: 'var(--text-2)' }}>{data.analyse_ia}</p>
            ) : (
              <EmptyState title="Pas encore d'analyse" hint="Disponible après ingestion IoT + moteur IBT." />
            )}
            <div style={{ display: 'grid', gap: 10 }}>
              {data.recommandations.map((r) => (
                <div key={r.id_recommandation} className="reco-card">
                  <div className={`prio-bar ${
                    r.priorite === 'CRITIQUE' || r.priorite === 'ELEVEE'
                      ? 'prio-critique'
                      : r.priorite === 'MOYENNE'
                        ? 'prio-moyenne'
                        : 'prio-info'
                  }`} />
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', marginBottom: 6 }}>
                      <Badge
                        variant={
                          r.priorite === 'CRITIQUE' || r.priorite === 'ELEVEE'
                            ? 'danger'
                            : r.priorite === 'MOYENNE'
                              ? 'warning'
                              : 'muted'
                        }
                      >
                        {r.priorite}
                      </Badge>
                      <Badge variant="violet">{r.categorie}</Badge>
                      {r.confiance != null && (
                        <Badge variant="success">Confiance {formatNumber(r.confiance, 0)}%</Badge>
                      )}
                    </div>
                    <div style={{ fontWeight: 650, marginBottom: 4 }}>{r.message}</div>
                    <div className="dim" style={{ fontSize: '.8rem' }}>
                      {r.delai_recommande && <>Délai : {r.delai_recommande}</>}
                      {r.benefice_attendu && <> · {r.benefice_attendu}</>}
                    </div>
                  </div>
                </div>
              ))}
              {data.recommandations.length === 0 && (
                <div className="muted" style={{ fontSize: '.9rem' }}>
                  <Sparkles size={14} style={{ verticalAlign: 'middle' }} /> Aucune recommandation active.
                </div>
              )}
            </div>
          </div>
        </Card>
      </div>

      <div className="grid grid-12">
        <Card className="span-6" title="État des capteurs">
          {data.capteurs.length === 0 ? (
            <EmptyState title="Aucun capteur" />
          ) : (
            <table className="table">
              <thead>
                <tr>
                  <th>Capteur</th>
                  <th>Valeur</th>
                  <th>Health</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {data.capteurs.map((c) => (
                  <tr key={c.id_capteur}>
                    <td>
                      <div style={{ fontWeight: 650 }}>{c.libelle}</div>
                      <div className="dim" style={{ fontSize: '.78rem' }}>{c.statut}</div>
                    </td>
                    <td>
                      <strong>{formatNumber(c.derniere_mesure)}</strong>
                      <div className="dim" style={{ fontSize: '.75rem' }}>{formatRelative(c.date_derniere_mesure)}</div>
                    </td>
                    <td>
                      <Badge variant={seuilVariant(c.health.label)}>
                        {formatNumber(c.health.score, 0)} · {c.health.label}
                      </Badge>
                    </td>
                    <td>
                      <Link to={`/capteurs/${c.id_capteur}`} style={{ color: 'var(--cyan-2)', fontSize: '.85rem', fontWeight: 650 }}>
                        Détail
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Card>

        <Card
          className="span-6"
          title={
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}>
              <AlertTriangle size={16} /> Alertes du bassin
            </span>
          }
        >
          {data.alertes.length === 0 ? (
            <EmptyState title="Aucune alerte ouverte" hint="Situation nominale." />
          ) : (
            <div style={{ display: 'grid', gap: 10 }}>
              {data.alertes.map((a) => (
                <div key={a.id_alerte} className="alert-card">
                  <div className={`prio-bar ${
                    a.gravite === 'CRITIQUE' ? 'prio-critique' : a.gravite === 'AVERTISSEMENT' ? 'prio-elevee' : 'prio-info'
                  }`} />
                  <div style={{ flex: 1 }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', gap: 8 }}>
                      <strong>{a.titre}</strong>
                      <Badge variant={graviteVariant(a.gravite)}>{a.gravite}</Badge>
                    </div>
                    <div className="muted" style={{ fontSize: '.85rem', margin: '4px 0 8px' }}>
                      {a.message}
                      {a.valeur_detectee != null && <> · val. {formatNumber(a.valeur_detectee)}</>}
                      {' · '}
                      {formatDateTime(a.date_creation)}
                    </div>
                    <div style={{ display: 'flex', gap: 8 }}>
                      {a.statut === 'OUVERTE' && (
                        <Button
                          variant="ghost"
                          className="btn-sm"
                          disabled={busy}
                          onClick={() => handleAlerte(a.id_alerte, 'PRISE_EN_COMPTE')}
                        >
                          Prendre en compte
                        </Button>
                      )}
                      {a.statut !== 'RESOLUE' && (
                        <Button
                          variant="ghost"
                          className="btn-sm"
                          disabled={busy}
                          onClick={() => handleAlerte(a.id_alerte, 'RESOLUE')}
                        >
                          Résoudre
                        </Button>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>

      <div className="grid grid-12">
        <Card
          className="span-5"
          title={
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}>
              <Radio size={16} /> Stations associées
            </span>
          }
        >
          {data.stations_resume.length === 0 ? (
            <EmptyState title="Aucune station" hint="Générez un code d'activation pour appairer un ESP32." />
          ) : (
            <div style={{ display: 'grid', gap: 10 }}>
              {data.stations_resume.map((s) => (
                <Link key={s.id_station} to={`/stations/${s.id_station}`} className="station-row">
                  <div>
                    <div style={{ fontWeight: 700 }}>{s.nom}</div>
                    <div className="dim" style={{ fontSize: '.8rem' }}>
                      {s.firmware || 'firmware —'} · {formatRelative(s.derniere_activite)}
                    </div>
                  </div>
                  <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6, fontSize: '.85rem' }}>
                    <span className={`dot ${s.en_ligne ? 'dot-online' : 'dot-offline'}`} />
                    {s.statut}
                  </span>
                </Link>
              ))}
            </div>
          )}
        </Card>

        <Card className="span-7" title="Timeline du bassin">
          {data.timeline.length === 0 ? (
            <EmptyState title="Aucun événement" />
          ) : (
            <div className="timeline">
              {data.timeline.map((e, idx) => (
                <div key={`${e.id_evenement ?? idx}-${e.date_evenement}`} className="timeline-item">
                  <div className="timeline-rail">
                    <span className={`dot ${
                      e.niveau === 'CRITIQUE' || e.niveau === 'ERREUR'
                        ? 'dot-offline'
                        : e.niveau === 'AVERTISSEMENT'
                          ? 'dot-warn'
                          : 'dot-online'
                    }`} />
                  </div>
                  <div>
                    <div className="dim mono" style={{ fontSize: '.72rem' }}>{formatDateTime(e.date_evenement)}</div>
                    <div style={{ fontWeight: 700 }}>{e.titre}</div>
                    <div className="muted" style={{ fontSize: '.85rem' }}>
                      {e.type_evenement} · {e.niveau}
                      {e.message ? ` — ${e.message}` : ''}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>

      <style>{`
        .bassin-hero-ico {
          width: 34px; height: 34px; border-radius: 11px;
          display: inline-grid; place-items: center;
          background: rgba(45,212,191,.12);
          border: 1px solid rgba(45,212,191,.22);
          color: var(--cyan-2);
        }
        .live-pill {
          display: inline-flex; align-items: center; gap: 6px;
          padding: .22rem .55rem; border-radius: 999px;
          border: 1px solid rgba(52,211,153,.25);
          background: rgba(52,211,153,.08);
          color: #6ee7b7; font-size: .72rem; font-weight: 700;
        }
        .invite-banner {
          border-color: rgba(45,212,191,.28) !important;
          background: linear-gradient(120deg, rgba(45,212,191,.1), rgba(14,165,233,.06), rgba(7,21,33,.95)) !important;
        }
        .reco-card, .alert-card {
          display: flex; gap: 10px; align-items: stretch;
          padding: .85rem; border-radius: 14px;
          border: 1px solid var(--line-soft);
          background: rgba(255,255,255,.02);
        }
        .station-row {
          display: flex; justify-content: space-between; gap: 12px; align-items: center;
          padding: .85rem; border-radius: 14px;
          border: 1px solid var(--line-soft);
          background: rgba(255,255,255,.02);
          transition: .15s ease;
        }
        .station-row:hover {
          border-color: rgba(45,212,191,.35);
          transform: translateY(-1px);
        }
        .timeline { display: grid; gap: 0; max-height: 380px; overflow: auto; }
        .timeline-item {
          display: grid; grid-template-columns: 22px 1fr; gap: 10px;
          padding: .65rem 0; position: relative;
        }
        .timeline-rail {
          display: flex; justify-content: center; position: relative;
        }
        .timeline-rail::before {
          content: ""; position: absolute; top: 12px; bottom: -12px; width: 1px;
          background: var(--line-soft);
        }
        .timeline-item:last-child .timeline-rail::before { display: none; }
        .ai-panel {
          background: radial-gradient(circle at 10% 0%, rgba(167,139,250,.08), transparent 45%);
        }
      `}</style>
    </div>
  )
}
