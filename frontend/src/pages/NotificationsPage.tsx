import { useEffect, useState } from 'react'
import { notificationApi } from '../api/services'
import { getErrorMessage } from '../api/client'
import type { NotificationItem } from '../types/api'
import { Badge, Button, Card, EmptyState, LoadingBlock, PageHeader } from '../components/ui'
import { formatDateTime } from '../lib/format'

export function NotificationsPage() {
  const [items, setItems] = useState<NotificationItem[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  async function load() {
    setLoading(true)
    try {
      setItems(await notificationApi.list(false))
      setError('')
    } catch (e) {
      setError(getErrorMessage(e))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  async function markRead(id: number) {
    await notificationApi.markRead(id)
    await load()
  }

  return (
    <div className="page">
      <PageHeader title="Notifications" subtitle="Alertes système, invitations et événements" />
      {error && <p className="error-text">{error}</p>}
      {loading ? (
        <Card><LoadingBlock /></Card>
      ) : items.length === 0 ? (
        <Card><EmptyState title="Aucune notification" /></Card>
      ) : (
        <Card>
          <div style={{ display: 'grid', gap: 12 }}>
            {items.map((n) => (
              <div
                key={n.id_notification}
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  gap: 12,
                  paddingBottom: 12,
                  borderBottom: '1px solid var(--border)',
                  opacity: n.est_lue ? 0.7 : 1,
                }}
              >
                <div>
                  <div style={{ display: 'flex', gap: 8, alignItems: 'center', marginBottom: 4 }}>
                    <strong>{n.titre}</strong>
                    {!n.est_lue && <Badge variant="info">Nouveau</Badge>}
                  </div>
                  <div className="muted">{n.message}</div>
                  <div className="dim" style={{ fontSize: '0.8rem', marginTop: 4 }}>
                    {n.type_notification} · {formatDateTime(n.date_creation)}
                  </div>
                </div>
                {!n.est_lue && (
                  <Button variant="ghost" onClick={() => markRead(n.id_notification)}>
                    Marquer lu
                  </Button>
                )}
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  )
}
