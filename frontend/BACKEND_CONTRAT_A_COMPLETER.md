# Contrat backend à compléter pour finaliser la vision AquaSilure

Le frontend couvre les routes actuellement exposées par l’API métier et technique. Les éléments ci-dessous ne peuvent pas être implémentés complètement côté interface tant que le backend ne propose pas le contrat correspondant.

| Vision produit | Contrat backend manquant | Proposition |
|---|---|---|
| Administrateur plateforme | `ADMIN_AQUASILURE`, listes et activation globale de comptes | `/admin/users`, `/admin/users/{id}/activate`, `/admin/users/{id}/deactivate` |
| Préférences synchronisées | Stockage utilisateur pour thème, unités, langue, fuseau et canaux | `GET/PUT /users/me/preferences` |
| Recherche globale scalable | Index unifié exploitation/site/bassin/station/capteur/alerte | `GET /search?q=&types=` avec résultats autorisés par RBAC |
| Recherche d’alertes complète | Filtres serveur multi-bassins/exploitations et pagination | `GET /alertes/search?...` |
| Commentaires et assignation d’alertes | Entité commentaire, responsable, échéance, historique | `/alertes/{id}/comments`, `/alertes/{id}/assign` |
| Centre de notifications navigable | Ressource cible et URL/action dans chaque notification | `resource_type`, `resource_id`, `action_url` sur notification |
| Rapports avancés | Agrégats exploitation/site, rapports planifiés, PDF | `/rapports/exploitation/{id}`, `/rapports/site/{id}`, génération export |
| Dashboard Site / Exploitation complet | DTO de supervision hiérarchique dédié | `/supervision/exploitations/{id}`, `/supervision/sites/{id}` |
| Temps réel natif | Canal SSE ou WebSocket pour mesures, alertes, notifications | `/events` ou `/ws` authentifié |
| Cycle de vie capteur | Installation, remplacement atomique, interventions listées | `/tech/capteurs/{id}/replace`, `GET /maintenance/interventions?capteur=` |
| Support intégré | Tickets, pièces jointes, statut et échanges | `/support/tickets` |

## Principe

Le frontend ne doit pas simuler des décisions ou des droits non appliqués par le backend. Les préférences locales et la recherche par index client servent d’amélioration immédiate ; elles doivent être remplacées progressivement par les routes ci-dessus lors de l’évolution de l’API.
