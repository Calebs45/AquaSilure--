import { useCallback, useEffect, useMemo, useState } from 'react'
import { Brain, CheckCircle2, CircleDashed, ThumbsDown } from 'lucide-react'
import { analyseApi, bassinApi, exploitationApi, recommandationApi } from '../api/services'
import { getErrorMessage } from '../api/client'
import type { Analyse, Bassin, ExploitationWithRole, Recommandation } from '../types/api'
import { Badge, Button, Card, EmptyState, LoadingBlock, PageHeader } from '../components/ui'
import { formatDateTime } from '../lib/format'

type RecoRow = Recommandation & { bassinNom: string; analyseDate: string }

function priorityVariant(priority: string) {
  if (priority === 'CRITIQUE') return 'danger' as const
  if (priority === 'ELEVEE') return 'warning' as const
  if (priority === 'MOYENNE') return 'info' as const
  return 'muted' as const
}

export function RecommendationsPage() {
  const [exploitations, setExploitations] = useState<ExploitationWithRole[]>([])
  const [bassins, setBassins] = useState<Bassin[]>([])
  const [idExploitation, setIdExploitation] = useState<number | null>(null)
  const [idBassin, setIdBassin] = useState<number | null>(null)
  const [rows, setRows] = useState<RecoRow[]>([])
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState<number | null>(null)
  const [error, setError] = useState('')

  const selectedBassin = useMemo(() => bassins.find((item) => item.id_bassin === idBassin), [bassins, idBassin])

  const load = useCallback(async (nextExp?: number | null, nextBassin?: number | null) => {
    setLoading(true)
    try {
      const expList = await exploitationApi.listMine()
      const activeExp = nextExp ?? idExploitation ?? expList[0]?.id_exploitation ?? null
      const basinList = activeExp ? await bassinApi.list(activeExp) : []
      const activeBassin = nextBassin ?? idBassin ?? basinList[0]?.id_bassin ?? null
      const analyses: Analyse[] = activeBassin ? await analyseApi.list(activeBassin) : []
      const basinName = basinList.find((item) => item.id_bassin === activeBassin)?.nom || 'Bassin'
      setExploitations(expList)
      setIdExploitation(activeExp)
      setBassins(basinList)
      setIdBassin(activeBassin)
      setRows(analyses.flatMap((analysis) => analysis.recommandations.map((reco) => ({ ...reco, bassinNom: basinName, analyseDate: analysis.date_analyse }))))
      setError('')
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }, [idBassin, idExploitation])

  useEffect(() => { void load() }, [load])

  async function update(item: RecoRow, statut: 'VUE' | 'APPLIQUEE' | 'REJETEE') {
    setBusy(item.id_recommandation)
    try {
      await recommandationApi.update(item.id_recommandation, statut)
      await load(idExploitation, idBassin)
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setBusy(null)
    }
  }

  return (
    <div className="page">
      <PageHeader title="Recommandations" subtitle="Actions proposées par l’analyse IBT, à qualifier et tracer." />
      {error && <p className="error-text">{error}</p>}
      <Card title="Contexte d’analyse">
        <div className="selector-grid">
          <label className="field"><span className="label">Exploitation</span><select className="input" value={idExploitation ?? ''} onChange={(event) => void load(Number(event.target.value), null)}>{exploitations.map((exp) => <option key={exp.id_exploitation} value={exp.id_exploitation}>{exp.nom}</option>)}</select></label>
          <label className="field"><span className="label">Bassin</span><select className="input" value={idBassin ?? ''} onChange={(event) => void load(idExploitation, Number(event.target.value))}>{bassins.map((bassin) => <option key={bassin.id_bassin} value={bassin.id_bassin}>{bassin.nom}</option>)}</select></label>
          <div className="context-note"><Brain size={18} /><span>{selectedBassin ? `Analyse et recommandations du ${selectedBassin.nom}.` : 'Choisissez un bassin.'}</span></div>
        </div>
      </Card>
      <Card title="File de recommandations">
        {loading ? <LoadingBlock rows={6} /> : rows.length === 0 ? <EmptyState title="Aucune recommandation sur ce bassin" hint="Les recommandations apparaissent après une analyse de lot IoT." /> : (
          <div className="recommendation-list">
            {rows.map((item) => (
              <article className="recommendation-row" key={item.id_recommandation}>
                <div className={`priority-rail priority-${item.priorite.toLowerCase()}`} />
                <div className="recommendation-content">
                  <div className="recommendation-meta"><Badge variant={priorityVariant(item.priorite)}>{item.priorite}</Badge><Badge variant="violet">{item.categorie}</Badge><span>{item.bassinNom} · analyse du {formatDateTime(item.analyseDate)}</span></div>
                  <strong>{item.message}</strong>
                  <p>{item.benefice_attendu || 'Action proposée par le moteur de décision.'}</p>
                  <div className="recommendation-foot"><span>Confiance {item.confiance != null ? `${item.confiance}%` : '—'} · délai {item.delai_recommande || '—'}</span><Badge variant={item.statut === 'APPLIQUEE' ? 'success' : item.statut === 'REJETEE' ? 'danger' : 'info'}>{item.statut}</Badge></div>
                </div>
                <div className="recommendation-actions">
                  <Button className="btn-sm" variant="ghost" onClick={() => void update(item, 'VUE')} disabled={busy === item.id_recommandation}><CircleDashed size={14} /> Vue</Button>
                  <Button className="btn-sm" onClick={() => void update(item, 'APPLIQUEE')} disabled={busy === item.id_recommandation}><CheckCircle2 size={14} /> Appliquée</Button>
                  <Button className="btn-sm" variant="danger" onClick={() => void update(item, 'REJETEE')} disabled={busy === item.id_recommandation}><ThumbsDown size={14} /></Button>
                </div>
              </article>
            ))}
          </div>
        )}
      </Card>
    </div>
  )
}
