import { BellRing, Globe2, LayoutTemplate, MonitorCog, MoonStar, RotateCcw, SunMedium } from 'lucide-react'
import { usePreferences } from '../hooks/usePreferences'
import { Badge, Button, Card, PageHeader } from '../components/ui'

export function SettingsPage() {
  const { preferences, updatePreferences, resetPreferences } = usePreferences()

  return (
    <div className="page">
      <PageHeader title="Préférences de l’espace de travail" subtitle="Personnalisez l’affichage, les unités et les rappels sur cet appareil." actions={<Button variant="ghost" onClick={resetPreferences}><RotateCcw size={16} /> Réinitialiser</Button>} />
      <div className="settings-local-note"><MonitorCog size={18} /><span>Ces préférences sont actuellement enregistrées localement dans ce navigateur. La synchronisation serveur sera disponible lorsque l’API de préférences sera ajoutée au backend.</span></div>
      <div className="grid grid-12">
        <Card className="span-6" title={<span className="title-with-icon"><LayoutTemplate size={16} /> Affichage</span>}>
          <div className="setting-stack">
            <div className="setting-row"><div><strong>Thème de l’interface</strong><span>Choisissez une ambiance adaptée à votre environnement de travail.</span></div><div className="segmented-control"><button className={preferences.theme === 'dark' ? 'active' : ''} onClick={() => updatePreferences({ theme: 'dark' })}><MoonStar size={15} /> Sombre</button><button className={preferences.theme === 'light' ? 'active' : ''} onClick={() => updatePreferences({ theme: 'light' })}><SunMedium size={15} /> Clair</button></div></div>
            <div className="setting-row"><div><strong>Densité des tableaux</strong><span>Réduire les espacements pour afficher davantage de lignes.</span></div><label className="switch"><input type="checkbox" checked={preferences.compactTables} onChange={(event) => updatePreferences({ compactTables: event.target.checked })} /><span /></label></div>
          </div>
        </Card>
        <Card className="span-6" title={<span className="title-with-icon"><Globe2 size={16} /> Région et unités</span>}>
          <div className="settings-form"><label className="field"><span className="label">Langue</span><select className="input" value={preferences.language} onChange={(event) => updatePreferences({ language: event.target.value as 'fr' | 'en' })}><option value="fr">Français</option><option value="en">English</option></select></label><label className="field"><span className="label">Fuseau horaire</span><select className="input" value={preferences.timezone} onChange={(event) => updatePreferences({ timezone: event.target.value })}><option value="Africa/Douala">Afrique/Douala (UTC+1)</option><option value="UTC">UTC</option><option value="Europe/Paris">Europe/Paris</option></select></label><label className="field"><span className="label">Système d’unités</span><select className="input" value={preferences.units} onChange={(event) => updatePreferences({ units: event.target.value as 'METRIC' | 'IMPERIAL' })}><option value="METRIC">Métrique</option><option value="IMPERIAL">Impérial</option></select></label></div>
        </Card>
        <Card className="span-12" title={<span className="title-with-icon"><BellRing size={16} /> Préférences de rappel</span>}><div className="setting-stack setting-stack-wide"><div className="setting-row"><div><strong>Alertes critiques</strong><span>Recevoir un signalement immédiat pour les situations nécessitant une intervention.</span></div><label className="switch"><input type="checkbox" checked={preferences.notifyCritical} onChange={(event) => updatePreferences({ notifyCritical: event.target.checked })} /><span /></label></div><div className="setting-row"><div><strong>Maintenance et calibration</strong><span>Recevoir les rappels d’échéance de calibration et de maintenance.</span></div><label className="switch"><input type="checkbox" checked={preferences.notifyMaintenance} onChange={(event) => updatePreferences({ notifyMaintenance: event.target.checked })} /><span /></label></div></div><div className="soft-divider" /><Badge variant="info">La réception e-mail/SMS/push dépendra des canaux configurés côté backend.</Badge></Card>
      </div>
    </div>
  )
}
