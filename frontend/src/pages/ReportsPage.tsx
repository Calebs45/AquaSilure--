import { useCallback, useEffect, useMemo, useState } from 'react'
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Download, FileBarChart2, RefreshCw } from 'lucide-react'
import { bassinApi, exploitationApi, rapportApi } from '../api/services'
import { getErrorMessage } from '../api/client'
import type { Bassin, ExploitationWithRole, RapportBassin } from '../types/api'
import { Badge, Button, Card, EmptyState, KpiCard, LoadingBlock, PageHeader } from '../components/ui'
import { formatDateTime, formatNumber } from '../lib/format'

export function ReportsPage() {
  const [exploitations, setExploitations] = useState<ExploitationWithRole[]>([])
  const [bassins, setBassins] = useState<Bassin[]>([])
  const [idExploitation, setIdExploitation] = useState<number | null>(null)
  const [idBassin, setIdBassin] = useState<number | null>(null)
  const [days, setDays] = useState(7)
  const [report, setReport] = useState<RapportBassin | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = useCallback(async (nextExp?: number | null, nextBassin?: number | null, nextDays?: number) => {
    setLoading(true)
    try {
      const exps = await exploitationApi.listMine()
      const expId = nextExp ?? idExploitation ?? exps[0]?.id_exploitation ?? null
      const basinList = expId ? await bassinApi.list(expId) : []
      const basinId = nextBassin ?? idBassin ?? basinList[0]?.id_bassin ?? null
      const period = nextDays ?? days
      setExploitations(exps); setIdExploitation(expId); setBassins(basinList); setIdBassin(basinId); setReport(basinId ? await rapportApi.bassin(basinId, period) : null); setError('')
    } catch (err) { setError(getErrorMessage(err)) } finally { setLoading(false) }
  }, [days, idBassin, idExploitation])

  useEffect(() => { void load() }, [load])

  const chartData = useMemo(() => (report?.historique_ibt || []).slice().reverse().map((row) => ({ ...row, label: formatDateTime(row.date).slice(0, 11) })), [report])

  function exportCsv() {
    if (!report) return
    const lines = ['date;score_ibt;etat', ...report.historique_ibt.map((row) => `${row.date};${row.score_ibt};${row.etat}`)]
    const blob = new Blob([lines.join('\n')], { type: 'text/csv;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const anchor = document.createElement('a')
    anchor.href = url; anchor.download = `aquasilure-ibt-bassin-${report.id_bassin}-${report.periode_jours}j.csv`; anchor.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div className="page">
      <PageHeader title="Rapports" subtitle="Synthèses de production et d’état de santé des bassins." actions={<Button variant="ghost" onClick={() => void load()}><RefreshCw size={16} /> Actualiser</Button>} />
      {error && <p className="error-text">{error}</p>}
      <Card title="Périmètre du rapport"><div className="selector-grid selector-grid-wide"><label className="field"><span className="label">Exploitation</span><select className="input" value={idExploitation ?? ''} onChange={(event) => void load(Number(event.target.value), null)}>{exploitations.map((exp) => <option key={exp.id_exploitation} value={exp.id_exploitation}>{exp.nom}</option>)}</select></label><label className="field"><span className="label">Bassin</span><select className="input" value={idBassin ?? ''} onChange={(event) => void load(idExploitation, Number(event.target.value))}>{bassins.map((bassin) => <option key={bassin.id_bassin} value={bassin.id_bassin}>{bassin.nom}</option>)}</select></label><label className="field"><span className="label">Période</span><select className="input" value={days} onChange={(event) => { const value = Number(event.target.value); setDays(value); void load(idExploitation, idBassin, value) }}><option value={7}>7 jours</option><option value={30}>30 jours</option><option value={90}>90 jours</option></select></label><div className="form-action"><Button onClick={exportCsv} disabled={!report}><Download size={16} /> CSV</Button></div></div></Card>
      {loading ? <Card><LoadingBlock rows={7} /></Card> : !report ? <Card><EmptyState title="Rapport indisponible" /></Card> : <>
        <div className="grid grid-4"><KpiCard tone="cyan" label="IBT moyen" value={formatNumber(report.ibt_moyen, 0)} hint={`/ 100 · ${report.periode_jours} jours`} icon={<FileBarChart2 size={18} color="var(--brand-300)" />} /><KpiCard tone="blue" label="Analyses" value={report.nb_analyses} hint="Lots traités" /><KpiCard tone="amber" label="Alertes période" value={report.alertes_periode} hint={`${report.alertes_ouvertes} encore ouvertes`} /><KpiCard tone="green" label="Nourrissages" value={report.nourrissages_periode} hint="Enregistrements" /></div>
        <div className="grid grid-12"><Card className="span-8" title="Évolution de l’IBT"><div className="report-chart">{chartData.length === 0 ? <EmptyState title="Aucune analyse sur la période" /> : <ResponsiveContainer><AreaChart data={chartData}><defs><linearGradient id="reportIbt" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="var(--brand-400)" stopOpacity={.45} /><stop offset="1" stopColor="var(--brand-400)" stopOpacity={0} /></linearGradient></defs><CartesianGrid stroke="rgba(151,174,195,.13)" vertical={false} /><XAxis dataKey="label" stroke="var(--text-subtle)" fontSize={10} tickLine={false} /><YAxis domain={[0, 100]} stroke="var(--text-subtle)" fontSize={11} tickLine={false} width={32} /><Tooltip contentStyle={{ background: '#16344d', border: '1px solid #28516c', borderRadius: 12 }} /><Area type="monotone" dataKey="score_ibt" stroke="#11b8c2" strokeWidth={2.5} fill="url(#reportIbt)" /></AreaChart></ResponsiveContainer>}</div></Card><Card className="span-4" title="Plage observée"><div className="report-range"><span>Minimum <strong>{formatNumber(report.ibt_min, 1)}</strong></span><span>Moyenne <strong>{formatNumber(report.ibt_moyen, 1)}</strong></span><span>Maximum <strong>{formatNumber(report.ibt_max, 1)}</strong></span></div><Badge variant={report.alertes_ouvertes > 0 ? 'warning' : 'success'}>{report.alertes_ouvertes > 0 ? `${report.alertes_ouvertes} alerte(s) à traiter` : 'Aucune alerte active'}</Badge></Card></div>
      </>}
    </div>
  )
}
