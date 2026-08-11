# AquaSilure Frontend

Interface web AquaSilure pour la supervision d’exploitations piscicoles connectées. Elle consomme le backend FastAPI AquaSilure sous le préfixe `/api/v1`.

## Stack

- React 19 + TypeScript + Vite
- React Router 7 avec chargement différé des pages
- Axios avec JWT access/refresh
- Recharts pour la visualisation
- Lucide pour les icônes
- CSS design system AquaSilure (navy, bleu pétrole, aqua et turquoise issus du logo)

La charte et les règles de composants sont documentées dans [`DESIGN_SYSTEM.md`](./DESIGN_SYSTEM.md).

## Démarrage local

```bash
cd frontend
cp .env.example .env
npm ci
npm run dev
```

Par défaut, l’API est appelée avec l’URL relative :

```env
VITE_API_BASE_URL=/api/v1
```

Cela permet au proxy Vite de relayer les requêtes vers `http://127.0.0.1:8000` durant le développement. Ne remplacez cette valeur par une URL absolue que pour un environnement de déploiement explicitement configuré.

## Vérifications qualité

```bash
npm run lint
npm run build
```

## Modules disponibles

| Route | Module | Public visé |
|---|---|---|
| `/` | Cockpit global : IBT, alertes, activité, stations | Membres d’exploitation |
| `/exploitations`, `/exploitations/:id` | Exploitations, sites et bassins | Membres d’exploitation |
| `/sites` | Structuration Exploitation → Site → Bassin | Propriétaire / gestionnaire |
| `/bassins`, `/bassins/:id` | Liste et supervision bassin | Membres d’exploitation |
| `/stations/:id`, `/capteurs/:id` | Supervision métier des équipements et mesures | Lecture métier / technicien |
| `/alertes` | Traitement des alertes | Rôles autorisés backend |
| `/recommandations` | Recommandations issues des analyses IBT | Membres d’exploitation |
| `/nourrissages` | Planification et historique d’alimentation | Rôles autorisés backend |
| `/rapports` | Synthèse IBT, alertes et export CSV | Membres d’exploitation |
| `/parametres` | Objectifs de qualité d’eau par bassin | Propriétaire / gestionnaire |
| `/membres` | Invitations et adhésions d’exploitation | Propriétaire |
| `/notifications` | Notifications utilisateur | Utilisateur connecté |
| `/profil` | Profil et changement de mot de passe | Utilisateur connecté |
| `/preferences` | Thème, unités, langue, densité et rappels locaux | Utilisateur connecté |
| `/support` | État API/base et ressources de support | Utilisateur connecté |
| `/tech` | Parc IoT multi-exploitations | Technicien AquaSilure |
| `/tech/stations/:id` | Configuration station, capteurs, clé API et logs | Technicien AquaSilure |
| `/tech/maintenance` | Calibrations et interventions contextualisées | Technicien AquaSilure |

## Principes de sécurité UX

- L’interface ne demande pas d’ID interne brut : l’utilisateur choisit toujours une ressource identifiable.
- Les actions critiques restent contrôlées par le backend : le masquage frontend n’est jamais une mesure de sécurité.
- Les clés API de station ne sont affichées que lors de leur génération par l’API.
- La configuration matérielle et les journaux techniques sont réservés à la surface technicien.

## Comptes de démonstration

Après l’exécution du seed backend :

```text
admin@aquasilure.cm / Admin123!
tech@aquasilure.cm / Tech1234!
```

> Les données de démonstration et mots de passe ne doivent jamais être utilisés hors environnement local.
