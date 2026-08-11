import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ArrowRight, FlaskConical, Plus, Radio, Waves } from 'lucide-react'
import { bassinApi, exploitationApi } from '../api/services'
import { getErrorMessage } from '../api/client'
import type { Bassin, ExploitationWithRole } from '../types/api'
import { Badge, Button, Card, EmptyState, LoadingBlock, PageHeader } from '../components/ui'

function lifecycleLabel(value?: string) {
  const labels: Record<string, string> = {
    DRAFT: 'Brouillon',
    CONFIGURATION_REQUIRED: 'Configuration requise',
    READY_FOR_INSTALLATION: 'Prêt pour installation',
    INSTALLATION_PENDING: 'Installation en attente',
    INSTALLING: 'Installation en cours',
    ONLINE: 'En ligne',
    OFFLINE: 'Hors ligne',
    MAINTENANCE: 'Maintenance',
    SUSPENDED: 'Suspendu',
  }
  return labels[value || ''] || value || 'Configuration requise'
}

function lifecycleVariant(value?: string) {
  if (value === 'ONLINE') return 'success' as const
  if (value === 'READY_FOR_INSTALLATION') return 'info' as const
  if (value === 'OFFLINE' || value === 'SUSPENDED') return 'danger' as const
  return 'warning' as const
}

export function BassinsPage() {
  const navigate = useNavigate()
  const [bassins, setBassins] = useState<(Bassin & { exploitation_nom?: string })[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const exps: ExploitationWithRole[] = await exploitationApi.listMine()
      const groups = await Promise.all(exps.map(async (exp) => ({ exp, bassins: await bassinApi.list(exp.id_exploitation) })))
      setBassins(groups.flatMap(({ exp, bassins: items }) => items.map((bassin) => ({ ...bassin, exploitation_nom: exp.nom }))))
      setError('')
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { void load() }, [load])

  return (
    <div className="page">
      <PageHeader title="Bassins" subtitle="Chaque bassin suit un cycle clair : configuration biologique, installation IoT, supervision et décisions d’élevage." actions={<Link to="/bassins/nouveau"><Button><Plus size={16} /> Créer un bassin</Button></Link>} />
      {error && <p className="error-text">{error}</p>}
      {loading ? <Card><LoadingBlock /></Card> : bassins.length === 0 ? <Card><EmptyState title="Aucun bassin" hint="Créez une exploitation, choisissez une espèce puis configurez votre premier bassin." /></Card> : (
        <div className="basin-catalog-grid">
          {bassins.map((bassin) => <article className="basin-catalog-card basin-card-clickable" key={bassin.id_bassin} role="button" tabIndex={0} onClick={() => navigate(`/bassins/${bassin.id_bassin}`)} onKeyDown={(event) => { if (event.key === 'Enter' || event.key === ' ') navigate(`/bassins/${bassin.id_bassin}`) }}>
            <div className="basin-catalog-head"><div className="kpi-ico"><Waves size={18} color="var(--brand-300)" /></div><Badge variant={lifecycleVariant(bassin.statut_operationnel)}>{lifecycleLabel(bassin.statut_operationnel)}</Badge></div>
            <div><strong>{bassin.nom}</strong><span>{bassin.exploitation_nom} · {bassin.code_bassin || 'Code non renseigné'}</span></div>
            <Badge variant="muted">{bassin.espece}</Badge>
            <div className="basin-catalog-state"><FlaskConical size={15} /><span>{bassin.statut_operationnel === 'READY_FOR_INSTALLATION' ? 'Configuration active — vous pouvez générer un code d’installation.' : bassin.statut_operationnel === 'ONLINE' ? 'Station et mesures disponibles.' : 'Ouvrez le bassin pour poursuivre la configuration.'}</span></div>
            <div className="basin-catalog-actions"><Link onClick={(event) => event.stopPropagation()} to={`/bassins/${bassin.id_bassin}`}>Superviser <ArrowRight size={14} /></Link><Link onClick={(event) => event.stopPropagation()} to="/configurations-bassin"><FlaskConical size={14} /> Configuration</Link>{bassin.statut_operationnel === 'ONLINE' && <Link onClick={(event) => event.stopPropagation()} to="/stations"><Radio size={14} /> Station</Link>}</div>
          </article>)}
        </div>
      )}
    </div>
  )
}
