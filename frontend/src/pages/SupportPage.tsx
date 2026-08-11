import { useCallback, useEffect, useState } from 'react'
import { Activity, BookOpen, CircleHelp, Database, ExternalLink, LifeBuoy, RefreshCw, Wrench } from 'lucide-react'
import { healthApi } from '../api/services'
import { getErrorMessage } from '../api/client'
import { Badge, Button, Card, LoadingBlock, PageHeader } from '../components/ui'

export function SupportPage() {
  const [health, setHealth] = useState<{ status: string; service: string; env: string; version: string } | null>(null)
  const [ready, setReady] = useState<{ status: string; database: string } | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const check = useCallback(async () => {
    setLoading(true)
    try {
      const [status, database] = await Promise.all([healthApi.health(), healthApi.ready()])
      setHealth(status)
      setReady(database)
      setError('')
    } catch (err) {
      setError(getErrorMessage(err))
      setHealth(null)
      setReady(null)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { void check() }, [check])

  return (
    <div className="page">
      <PageHeader
        title="Assistance AquaSilure"
        subtitle="Utilisez cette page lorsqu’une station, une mesure ou la plateforme ne réagit pas comme prévu."
        actions={<Button variant="ghost" onClick={() => void check()}><RefreshCw size={16} /> Refaire le diagnostic</Button>}
      />
      <Card className="support-intro" title="Par où commencer ?">
        <ol>
          <li><strong>Vérifiez le système</strong> : API et base de données doivent être disponibles.</li>
          <li><strong>Identifiez la ressource</strong> : station, bassin ou capteur concerné.</li>
          <li><strong>Consultez le bon écran</strong> : supervision métier ou diagnostic technique.</li>
          <li><strong>Contactez le support</strong> avec l’heure, la ressource et le comportement observé.</li>
        </ol>
      </Card>
      {error && <div className="auth-error">Le diagnostic automatique n’a pas pu joindre les services : {error}</div>}
      <div className="grid grid-12">
        <Card className="span-5" title={<span className="title-with-icon"><Activity size={16} /> 1. État du système</span>}>
          {loading ? <LoadingBlock rows={4} /> : <div className="support-status">
            <div><span>Application AquaSilure</span><Badge variant={health?.status === 'ok' ? 'success' : 'danger'}>{health?.status === 'ok' ? 'Fonctionnelle' : 'Indisponible'}</Badge></div>
            <div><span>Base de données</span><Badge variant={ready?.status === 'ready' ? 'success' : 'danger'}>{ready?.status === 'ready' ? 'Accessible' : 'À vérifier'}</Badge></div>
            <div><span>Version installée</span><strong>{health?.version || '—'}</strong></div>
            <div><span>Environnement</span><strong>{health?.env || '—'}</strong></div>
          </div>}
        </Card>
        <Card className="span-7" title={<span className="title-with-icon"><LifeBuoy size={16} /> 2. Obtenir de l’aide</span>}>
          <div className="support-actions">
            <a href="mailto:support@aquasilure.cm?subject=Assistance%20AquaSilure"><CircleHelp size={18} /><span><strong>Signaler un problème au support</strong><small>Indiquez le bassin ou la station, l’heure du problème et une capture d’écran si possible.</small></span><ExternalLink size={15} /></a>
            <a href="/docs" target="_blank" rel="noreferrer"><BookOpen size={18} /><span><strong>Ouvrir la documentation technique</strong><small>Pour les techniciens : authentification station, mesures IoT et diagnostics API.</small></span><ExternalLink size={15} /></a>
          </div>
        </Card>
      </div>
      <div className="grid grid-3">
        <Card title={<span className="title-with-icon"><Wrench size={16} /> Si une station est hors ligne</span>}><p className="muted">Contrôlez l’alimentation, le réseau Wi-Fi et la dernière communication. Le technicien peut ensuite ouvrir les journaux de la station.</p></Card>
        <Card title={<span className="title-with-icon"><Database size={16} /> Si une mesure semble incohérente</span>}><p className="muted">Ouvrez le capteur concerné, vérifiez son historique, les anomalies détectées et la dernière calibration avant toute décision de production.</p></Card>
        <Card title="Si une alerte est critique"><p className="muted">Ouvrez l’alerte, prenez-la en compte, suivez l’action recommandée puis documentez la résolution dans l’intervention de maintenance.</p></Card>
      </div>
    </div>
  )
}
