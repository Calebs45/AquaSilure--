import { useCallback, useEffect, useMemo, useState } from 'react'
import type { FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { MapPinned, Plus, Waves } from 'lucide-react'
import { bassinApi, exploitationApi, siteApi } from '../api/services'
import { getErrorMessage } from '../api/client'
import type { Bassin, ExploitationWithRole, Site } from '../types/api'
import { Badge, Button, Card, EmptyState, LoadingBlock, PageHeader } from '../components/ui'

type SiteRow = Site & {
  exploitation_nom?: string
  bassins_count?: number
}

export function SitesPage() {
  const [exps, setExps] = useState<ExploitationWithRole[]>([])
  const [sites, setSites] = useState<SiteRow[]>([])
  const [bassins, setBassins] = useState<Bassin[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [showForm, setShowForm] = useState(false)
  const [saving, setSaving] = useState(false)
  const [form, setForm] = useState({
    id_exploitation: '' as number | '',
    nom: '',
    code_site: '',
    localisation: '',
  })

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const expList = await exploitationApi.listMine()
      setExps(expList)
      const allSites: SiteRow[] = []
      const allBassins: Bassin[] = []
      for (const e of expList) {
        const [sList, bList] = await Promise.all([
          siteApi.list(e.id_exploitation).catch(() => [] as Site[]),
          bassinApi.list(e.id_exploitation).catch(() => [] as Bassin[]),
        ])
        allBassins.push(...bList)
        for (const s of sList) {
          allSites.push({
            ...s,
            exploitation_nom: e.nom,
            bassins_count: bList.filter((b) => b.id_site === s.id_site).length,
          })
        }
      }
      setSites(allSites)
      setBassins(allBassins)
      if (!form.id_exploitation && expList[0]) {
        setForm((f) => ({ ...f, id_exploitation: expList[0].id_exploitation }))
      }
      setError('')
    } catch (e) {
      setError(getErrorMessage(e))
    } finally {
      setLoading(false)
    }
  }, [form.id_exploitation])

  useEffect(() => {
    void load()
  }, [load])

  const orphanBassins = useMemo(
    () => bassins.filter((b) => !b.id_site),
    [bassins],
  )

  async function onCreate(e: FormEvent) {
    e.preventDefault()
    if (!form.id_exploitation || !form.nom.trim()) return
    setSaving(true)
    try {
      await siteApi.create({
        id_exploitation: Number(form.id_exploitation),
        nom: form.nom.trim(),
        code_site: form.code_site || undefined,
        localisation: form.localisation || undefined,
      })
      setForm((f) => ({ ...f, nom: '', code_site: '', localisation: '' }))
      setShowForm(false)
      await load()
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="page fade-in">
      <PageHeader
        title="Sites"
        subtitle="Niveau intermédiaire · Exploitation → Site → Bassins"
        actions={
          <Button onClick={() => setShowForm((v) => !v)}>
            <Plus size={16} /> Nouveau site
          </Button>
        }
      />

      {error && <p className="error-text">{error}</p>}

      {showForm && (
        <Card title="Créer un site">
          <form onSubmit={onCreate} className="grid grid-2">
            <div className="field">
              <label className="label">Exploitation</label>
              <select
                className="input"
                value={form.id_exploitation}
                onChange={(e) =>
                  setForm({ ...form, id_exploitation: e.target.value ? Number(e.target.value) : '' })
                }
                required
              >
                <option value="">— Choisir —</option>
                {exps.map((e) => (
                  <option key={e.id_exploitation} value={e.id_exploitation}>
                    {e.nom}
                  </option>
                ))}
              </select>
            </div>
            <div className="field">
              <label className="label">Nom du site</label>
              <input
                className="input"
                value={form.nom}
                onChange={(e) => setForm({ ...form, nom: e.target.value })}
                placeholder="Ex: Site de Yabassi"
                required
              />
            </div>
            <div className="field">
              <label className="label">Code site</label>
              <input
                className="input"
                value={form.code_site}
                onChange={(e) => setForm({ ...form, code_site: e.target.value })}
                placeholder="Ex: SITE-01"
              />
            </div>
            <div className="field">
              <label className="label">Localisation</label>
              <input
                className="input"
                value={form.localisation}
                onChange={(e) => setForm({ ...form, localisation: e.target.value })}
                placeholder="Quartier, GPS textuel…"
              />
            </div>
            <div style={{ gridColumn: '1 / -1' }}>
              <Button type="submit" loading={saving}>Créer le site</Button>
            </div>
          </form>
        </Card>
      )}

      {loading ? (
        <Card><LoadingBlock rows={6} /></Card>
      ) : (
        <>
          <div className="grid grid-3">
            <div className="card kpi tone-blue">
              <div className="kpi-label">Sites</div>
              <div className="kpi-value">{sites.length}</div>
              <div className="kpi-foot"><span>Surveillés</span></div>
            </div>
            <div className="card kpi tone-cyan">
              <div className="kpi-label">Bassins rattachés</div>
              <div className="kpi-value">{bassins.filter((b) => b.id_site).length}</div>
              <div className="kpi-foot"><span>Avec site</span></div>
            </div>
            <div className="card kpi tone-amber">
              <div className="kpi-label">Bassins sans site</div>
              <div className="kpi-value">{orphanBassins.length}</div>
              <div className="kpi-foot"><span>À organiser</span></div>
            </div>
          </div>

          <Card title="Tous les sites">
            {sites.length === 0 ? (
              <EmptyState
                title="Aucun site"
                hint="Les sites sont optionnels mais recommandés pour structurer les exploitations multi-zones."
              />
            ) : (
              <div className="grid grid-3">
                {sites.map((s) => (
                  <div
                    key={s.id_site}
                    className="card"
                    style={{
                      background: 'linear-gradient(160deg, rgba(14,165,233,.1), rgba(7,21,33,.95))',
                      boxShadow: 'none',
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', gap: 10, marginBottom: 10 }}>
                      <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
                        <div className="kpi-ico"><MapPinned size={18} color="#7dd3fc" /></div>
                        <div>
                          <div style={{ fontWeight: 750 }}>{s.nom}</div>
                          <div className="dim" style={{ fontSize: '.8rem' }}>
                            {s.exploitation_nom} · {s.code_site || 'Code non renseigné'}
                          </div>
                        </div>
                      </div>
                      <Badge variant={s.est_actif ? 'success' : 'muted'}>
                        {s.est_actif ? 'Actif' : 'Inactif'}
                      </Badge>
                    </div>
                    <div className="muted" style={{ fontSize: '.88rem', marginBottom: 12 }}>
                      {s.localisation || 'Localisation non renseignée'}
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <span className="badge badge-info">
                        <Waves size={12} /> {s.bassins_count ?? 0} bassin(s)
                      </span>
                      <Link
                        to={`/exploitations/${s.id_exploitation}`}
                        style={{ color: 'var(--cyan-2)', fontSize: '.85rem', fontWeight: 650 }}
                      >
                        Voir exploitation
                      </Link>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Card>

          {orphanBassins.length > 0 && (
            <Card title="Bassins sans site">
              <div className="grid grid-3">
                {orphanBassins.map((b) => (
                  <Link key={b.id_bassin} to={`/bassins/${b.id_bassin}`} className="card" style={{ boxShadow: 'none', background: 'var(--bg-2)' }}>
                    <div style={{ fontWeight: 700 }}>{b.nom}</div>
                    <div className="dim" style={{ fontSize: '.82rem', marginTop: 4 }}>
                      {b.code_bassin || 'Code non renseigné'} · {b.espece}
                    </div>
                  </Link>
                ))}
              </div>
            </Card>
          )}
        </>
      )}
    </div>
  )
}
