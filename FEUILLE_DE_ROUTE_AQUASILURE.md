# AquaSilure — Synthèse des éléments historiques et feuille de route d’exécution

**Contexte analysé :** échanges historiques transmis, erreur MySQL, spécification F9 (Dashboard Capteur), intention UX/UI premium, et état actuel du dépôt AquaSilure analysé le 6 août 2026.

> Les fichiers historiques nommés par UUID (`480a…sql`, `13e…sql`, archives ZIP, textes collés) ne sont pas présents dans l’espace de travail actuel. Je peux donc analyser les extraits inclus dans la conversation et le dépôt Git courant, mais je ne peux pas certifier le contenu exact de ces fichiers/archives sans leur dépôt effectif dans le projet.

---

## 1. Avis global

La vision produit est cohérente et ambitieuse : AquaSilure ne doit pas être un tableau de bord générique, mais une plateforme de supervision piscicole où chaque niveau répond à une question précise :

```text
Entreprise / plateforme
  → Exploitation
    → Site
      → Bassin
        → Station IoT
          → Capteur
```

Le dépôt actuel matérialise déjà une grande partie de cette vision : backend FastAPI structuré, RBAC par exploitation, service IoT, moteur IBT, dashboards de bassin/station/capteur, tables de calibration/intervention/événements et UI sombre de supervision.

Toutefois, il faut désormais passer d’une accumulation de fonctionnalités à une exécution contrôlée selon quatre principes :

1. **Un seul contrat de données** (DDL, migrations, ORM et documentation alignés) ;
2. **Une seule interface par rôle** (pisciculteur ≠ technicien ≠ administrateur) ;
3. **Une charte visuelle codifiée**, pas seulement des couleurs ajoutées au fil des pages ;
4. **Une validation réelle** : build frontend, MySQL, tests API et parcours métier de bout en bout.

---

## 2. État du dépôt actuel face à la vision

| Domaine | État actuel | Écart à combler |
|---|---|---|
| Back-end métier | Solide : services, repositories, RBAC, IoT, IBT, supervision | Tests d’intégration MySQL et contrat DDL à unifier |
| Hiérarchie de supervision | Bassin, station et capteur sont implémentés ; site existe côté API | Dashboard exploitation/site pas identifié comme routes UI dédiées dans le dépôt actuel |
| Capteur F9 | Socle déjà présent : health, séries 24h/7j/30j, calibrations, anomalies simples, timeline | Ne couvre pas encore toute la spécification F9 (diagnostics avancés, interventions listées, remplacement, export, longues périodes, logs filtrables) |
| Rôles | Client et technicien plateforme ; propriétaire/gestionnaire/observateur par exploitation | Le rôle plateforme **administrateur** annoncé dans la vision n’existe pas encore |
| UI actuelle | Déjà dark, soignée, avec cyan/bleu, cartes, animations et graphiques | Build cassé ; styles parfois dispersés en inline ; liens/écrans inachevés ; palette à aligner strictement au logo |
| Maintenance | APIs de calibration/intervention existent | Frontend bloqué car `maintenanceApi` est absent et la vraie page de maintenance n’est pas routée |
| Données et migrations | Schéma v1.3 complet disponible, extensions, Alembic | Plusieurs sources « vérité » et procédures différentes |

---

## 3. Analyse de l’erreur MySQL `1045 Access denied`

### Diagnostic

L’erreur transmise n’est pas une erreur FastAPI, SQLAlchemy ou `caching_sha2_password`. La cause directe est :

```text
(1045) Access denied for user 'aquasilure'@'localhost' (using password: YES)
```

L’application atteint bien MySQL, mais MySQL refuse l’identité demandée. Les causes probables sont :

1. mot de passe de `.env` différent du mot de passe créé dans MySQL ;
2. utilisateur `aquasilure` absent pour l’hôte `localhost` ou sans droits sur `aquasilure_db` ;
3. confusion entre une installation MySQL locale et MySQL Docker ;
4. changement de `MYSQL_PASSWORD` dans Compose après la première initialisation du volume : MySQL ne change pas automatiquement les comptes déjà créés ;
5. base ou utilisateur créés sous `127.0.0.1` mais l’application se connecte comme `localhost`, ou inversement.

Les lignes « caching sha2: Trying full auth » et la clé publique affichée dans le log sont des conséquences normales de l’authentification MySQL 8 ; elles ne sont pas la panne.

### Procédure correcte — choisir un seul mode d’exécution

#### Option A — Docker (recommandée pour le projet)

1. Dans `backend/docker-compose.yml`, conserver le même couple identifiant/mot de passe côté `db` et côté `api`.
2. Si les données locales de développement peuvent être supprimées, arrêter et réinitialiser le volume :

```bash
cd backend
docker compose down -v
docker compose up -d --build
```

3. Vérifier le service :

```bash
docker compose ps
docker compose logs db
docker compose logs api
```

4. Ne jamais mélanger une API démarrée localement avec une base Docker sans adapter précisément `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD` et `MYSQL_DATABASE`.

#### Option B — MySQL local Windows

1. Mettre dans `backend/.env` les valeurs réellement configurées dans MySQL. Ne jamais versionner ce fichier.
2. Tester d’abord la connexion hors de Python :

```bash
mysql -h 127.0.0.1 -P 3306 -u aquasilure -p aquasilure_db
```

3. Si ce test échoue, se connecter avec un compte MySQL administrateur et créer/mettre à jour le compte de développement. Remplacer `MOT_DE_PASSE_FORT_LOCAL` par **la même valeur** que dans `.env` :

```sql
CREATE DATABASE IF NOT EXISTS aquasilure_db
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'aquasilure'@'localhost'
  IDENTIFIED BY 'MOT_DE_PASSE_FORT_LOCAL';
ALTER USER 'aquasilure'@'localhost'
  IDENTIFIED BY 'MOT_DE_PASSE_FORT_LOCAL';
GRANT ALL PRIVILEGES ON aquasilure_db.* TO 'aquasilure'@'localhost';

CREATE USER IF NOT EXISTS 'aquasilure'@'127.0.0.1'
  IDENTIFIED BY 'MOT_DE_PASSE_FORT_LOCAL';
ALTER USER 'aquasilure'@'127.0.0.1'
  IDENTIFIED BY 'MOT_DE_PASSE_FORT_LOCAL';
GRANT ALL PRIVILEGES ON aquasilure_db.* TO 'aquasilure'@'127.0.0.1';

FLUSH PRIVILEGES;
```

4. Appliquer ensuite le **schéma v1.3 canonique**, pas un ancien script choisi au hasard.
5. Vérifier `GET /api/v1/ready` avant de tester l’inscription Swagger.

> En production, ne pas accorder `ALL PRIVILEGES`, ne pas utiliser de mot de passe visible dans les fichiers, et éviter les comptes `@'%'` si la topologie ne le justifie pas.

---

## 4. Comptes, activations et droits : clarification indispensable

Il faut distinguer deux niveaux qui ne doivent jamais être confondus.

| Niveau | Champ / objet | Effet | Qui peut le réactiver ? |
|---|---|---|---|
| Compte global | `utilisateurs.est_actif` | Bloque toute connexion à la plateforme | Un **administrateur plateforme actif** uniquement |
| Adhésion à une exploitation | `membres_exploitation.est_actif` | Retire l’accès à une exploitation précise, sans supprimer le compte | Le propriétaire de cette exploitation |

### État du code actuel

- L’activation/désactivation d’une **adhésion** est déjà correctement prévue par `MemberService`, avec protections contre l’auto-activation, l’auto-désactivation et la suppression du dernier propriétaire actif.
- La réinvitation d’un membre inactif réactive déjà son adhésion.
- En revanche, il n’existe pas actuellement d’API d’administration plateforme pour réactiver `utilisateurs.est_actif`.
- Le README mentionne des routes users activate/deactivate qui ne sont pas exposées par le routeur courant : cette incohérence doit être supprimée ou implémentée.
- La vision métier parle d’« administrateurs », mais l’énumération plateforme n’a actuellement que `CLIENT` et `TECHNICIEN_AQUASILURE`.

### Décision recommandée

Ajouter explicitement le rôle `ADMIN_AQUASILURE` au niveau plateforme, sans le confondre avec un propriétaire d’exploitation.

```text
ADMIN_AQUASILURE       : comptes globaux, support, sécurité, audit plateforme
TECHNICIEN_AQUASILURE  : matériel, stations, calibrations, diagnostics
CLIENT                 : accès métier uniquement via son adhésion d’exploitation

PROPRIETAIRE           : membres et paramètres de son exploitation
GESTIONNAIRE           : opérations métier de son exploitation
OBSERVATEUR            : lecture seulement
```

Créer ensuite des routes administrateur dédiées, par exemple :

```http
GET   /api/v1/admin/users?statut=DESACTIVE
PATCH /api/v1/admin/users/{id_utilisateur}/activate
PATCH /api/v1/admin/users/{id_utilisateur}/deactivate
```

Chaque action doit être auditée. Un compte global désactivé ne doit **pas** pouvoir se réactiver lui-même.

---

## 5. Les utilisateurs ne doivent pas saisir des identifiants techniques

L’observation historique est juste : Swagger affiche des IDs car c’est une interface de test d’API, mais une interface utilisateur ne doit pas demander « saisissez l’ID du capteur » ou « saisissez l’ID de la station ».

### Règle UX

- Les IDs restent des clés internes utilisées par l’URL, l’API et la base.
- Ils ne sont pas une mesure de sécurité ; c’est le RBAC backend qui protège les ressources.
- L’utilisateur sélectionne toujours une entité lisible : **nom, code métier, localisation, état, numéro de série si nécessaire**.

### À remplacer dans l’interface

| Mauvais modèle | Bon modèle |
|---|---|
| Champ `ID capteur : 3` | Liste des capteurs de la station, avec code `PH-01`, type, statut et dernière mesure |
| Champ `ID bassin : 7` | Sélecteur hiérarchique Exploitation → Site → Bassin |
| Champ `ID station : 1` | Carte/combobox « Station A1 · ESP32-DEMO-001 » |
| Champ `ID utilisateur : 14` | Recherche par nom/email puis sélection d’un membre |

La page `TechMaintenancePage` actuelle contient encore des champs numériques d’ID ; elle doit être refondue une fois le build réparé. Le technicien sélectionne d’abord une station, puis le capteur associé ; le bassin et l’exploitation sont déduits automatiquement par le backend.

---

## 6. Capteurs : la séparation Pisciculteur / Technicien est la bonne

La réponse de conception est : **le propriétaire ne configure pas les capteurs**. Il consulte les données utiles à la production. Le technicien gère l’équipement qui produit ces données.

### Matrice de droits recommandée

| Fonction capteur | Propriétaire / Gestionnaire | Observateur | Technicien AquaSilure | Admin plateforme |
|---|---:|---:|---:|---:|
| Mesure actuelle, courbe, qualité, état | Oui | Oui | Oui | Oui |
| Health score et diagnostic compréhensible | Oui | Oui | Oui | Oui |
| Historique de calibration en lecture | Oui | Oui | Oui | Oui |
| GPIO, MAC, configuration matérielle, logs bruts | Non | Non | Oui | Oui |
| Enregistrer une calibration | Non | Non | Oui | Oui |
| Changer modèle/statut/GPIO | Non | Non | Oui | Oui |
| Déclarer maintenance/remplacement | Non | Non | Oui | Oui |
| Désactiver/réactiver un capteur | Non | Non | Oui, audité | Oui, audité |

### État actuel

Les endpoints de maintenance et techniciens vérifient déjà le rôle de technicien, ce qui est positif. Mais la réponse de supervision capteur/station expose aussi `gpio` à tout utilisateur autorisé en lecture et l’UI l’affiche. Pour respecter réellement la séparation annoncée, il faut :

1. créer des DTO de lecture métier qui ne contiennent pas de données matérielles sensibles/inutiles ;
2. conserver des DTO/routes techniques distincts sous `/tech/*` ;
3. ne pas compter seulement sur le masquage frontend : le filtrage doit être appliqué par le backend.

---

## 7. Phase F9 — évaluation détaillée du Dashboard Capteur

La spécification F9 est bonne : elle définit le capteur comme un objet de métrologie, pas comme une simple valeur de mesure. Le dépôt actuel en couvre une première version, mais pas encore la cible complète.

| Exigence F9 | État actuel | À faire |
|---|---|---|
| Hiérarchie exploitation → site → bassin → station → capteur | Partielle : station et bassin retournés, exploitation/site absents du DTO capteur | Retourner/afficher le fil d’Ariane complet |
| Identité capteur | Code, type, modèle, fabricant, S/N présents | Ajouter date d’installation, durée de vie/fin de garantie, provenance et version si pertinente |
| État / health / dernière mesure | Présent | Ajouter dernière communication station, causes du score lisibles et statut seuil |
| Valeur actuelle, unité, tendance, plage | Valeur/unité présentes ; historique disponible | Ajouter variation, seuil nominal/avertissement/critique et statut explicite |
| Historique | 24h, 7j, 30j | Ajouter 6 mois, 1 an, échantillonnage, pagination/cursor, export CSV et zoom côté UI |
| Calibration | Table et historique présents | Ajouter technicien, notes, prochaine échéance, formulaire contextualisé et autorisé uniquement au technicien |
| Diagnostics | Valeur figée, calibration en retard, statut défaillant | Ajouter dérive, bruit, absence de communication, incohérence inter-capteurs et règles explicables |
| Performances | Nombre de mesures, invalides, taux valide | Ajouter disponibilité, erreurs, latence si télémétrie disponible, mesures rejetées et période comparable |
| Maintenance | Création d’intervention présente | Ajouter lecture paginée des interventions du capteur et journal de pièces/remarques |
| Traçabilité | Timeline événements partielle | Ajouter installation, mise en service, calibrations, incidents, remplacement et acteur associé |
| Logs | Timeline non filtrable | Ajouter API filtrable/recherchable/paginée ; accès technique seulement |
| Remplacement | Champ `id_capteur_remplace` existe, mais aucun workflow | Créer une transaction de remplacement et préserver la chaîne ancien → nouveau |

### Point essentiel : ne pas simuler l’IA

Les diagnostics F9 peuvent commencer par des règles explicables et validables : valeur figée, hors gamme, calibration échue, absence de mesures, bruit anormal. Il faut enregistrer l’algorithme/version et justifier chaque alerte. Une comparaison « avec les autres bassins similaires » ne doit être ajoutée qu’après collecte suffisante de données, définition de groupes comparables et validation métier.

---

## 8. Avis sur le brief UX/UI et le logo

Le brief UX/UI est de bonne qualité : l’intention de ne pas construire un template Bootstrap générique, d’avoir une hiérarchie forte, des états temps réel sobres et une identité aquaculture/IoT est pertinente.

### Lecture de la palette du logo réel

L’analyse des couleurs dominantes du logo fourni fait ressortir notamment :

| Rôle | Couleur extraite / recommandée |
|---|---|
| Navy profond | `#112554` / `#123861` |
| Bleu marin | `#144E6F` |
| Bleu pétrole | `#187188` |
| Turquoise | `#1397A7` |
| Aqua | `#11B8C2` |
| Fond clair logo | `#FFFFFF` |

La palette proposée dans le brief (`#071B2F`, `#0B2D4D`, `#174F73`, `#0D6E7F`, `#18B8C7`) est donc cohérente avec le logo. L’interface actuelle est déjà dans une direction voisine, mais elle emploie plusieurs couleurs de type Tailwind (`#2dd4bf`, `#38bdf8`, violet, rose) qui ne sont pas toutes issues de l’identité AquaSilure.

### Décision de design recommandée

1. Conserver le dark mode premium ; il correspond à une console IoT et valorise le logo blanc/navy/aqua.
2. Adopter des **tokens sémantiques** : aucune page ne doit introduire sa propre couleur hexadécimale.
3. Limiter les accents à aqua/turquoise pour les actions et l’état actif ; réserver orange/rouge aux états fonctionnels.
4. Utiliser le violet seulement si une convention « IA » est officiellement décidée ; ne pas le laisser devenir une couleur décorative arbitraire.
5. Garder le glass effect très léger : lisibilité et contraste avant l’effet visuel.
6. Ne pas promettre de « ripple » si aucune librairie/implémentation accessible ne le prend en charge ; une transition courte, focus visible et hover discret sont plus utiles.

### Système de tokens conseillé

```css
:root {
  --color-bg: #071b2f;
  --color-surface: #0d2235;
  --color-surface-raised: #11293f;
  --color-card: #16344d;
  --color-card-hover: #1d415f;
  --color-border: #28516c;

  --color-brand-700: #0d6e7f;
  --color-brand-600: #1397a7;
  --color-brand-500: #11b8c2;
  --color-brand-400: #2ad1d1;
  --color-brand-300: #3de1c5;

  --color-text: #ffffff;
  --color-text-muted: #97aec3;
  --color-text-subtle: #6d859b;

  --color-success: #18c964;
  --color-info: #29b6f6;
  --color-warning: #f5a524;
  --color-danger: #e85d7d;
}
```

Les composants utilisent ensuite `--color-success`, `--color-warning`, etc., jamais une couleur directement codée dans chaque page.

---

## 9. Ordre impératif des travaux

### Phase 0 — Reproductibilité et réparation bloquante

1. Résoudre la connexion MySQL `1045` avec une seule stratégie (Docker **ou** local).
2. Choisir un schéma v1.3 canonique unique et aligner Docker, README, seed et Alembic.
3. Corriger le build frontend : ajouter `maintenanceApi` et brancher réellement `TechMaintenancePage` sur `/tech/maintenance`.
4. Mettre `/api/v1` comme valeur par défaut de l’API frontend de développement pour exploiter le proxy Vite.
5. Valider : `pytest -q`, `npm run lint`, `npm run build`, `GET /api/v1/ready`.

**Critère de sortie :** application buildable, base connectée, inscription/login et dashboard accessibles.

### Phase 1 — Fondations UX/UI et navigation

1. Construire le fichier de design tokens issu du logo.
2. Remplacer les couleurs hexadécimales codées directement dans les pages par les tokens.
3. Uniformiser `AppShell`, topbar, sidebar, bouton, badge, card, table, état vide, skeleton, toast et modale.
4. Corriger tous les liens qui conduisent vers un écran sans rapport.
5. Ajouter des routes dédiées ou masquer les menus non livrés.
6. Rendre la navigation responsive et accessible : focus visible, contraste, libellés, clavier, tailles tactiles.

**Critère de sortie :** même grammaire visuelle sur toutes les pages ; aucun lien trompeur.

### Phase 2 — Rôles, sélection métier et gestion des comptes

1. Introduire `ADMIN_AQUASILURE` si l’administration plateforme fait partie du produit.
2. Ajouter l’administration globale des comptes avec activation/désactivation auditée.
3. Garder l’activation d’adhésion dans le périmètre du propriétaire d’exploitation.
4. Créer une page Membres avec recherche email/nom et menus d’action contextualisés — aucun champ d’ID brut.
5. Créer des sélecteurs hiérarchiques exploitation/site/bassin/station/capteur.
6. Séparer les DTO métier et techniques afin que GPIO/logs bruts ne soient jamais délivrés à un rôle propriétaire/observateur.

**Critère de sortie :** une matrice de droits testée et visible dans l’interface.

### Phase 3 — Terminer F9 de façon réaliste

1. Finaliser le contrat API du capteur : fil d’Ariane complet, valeur/seuil/tendance, diagnostics, performances et droits.
2. Ajouter lecture paginée des calibrations, interventions et événements capteur.
3. Concevoir le formulaire de calibration contextuel : capteur choisi depuis la page ou une liste de station, jamais par saisie d’ID.
4. Ajouter le workflow de remplacement transactionnel : nouveau capteur, ancien archivé/désactivé, lien historique, événement et audit.
5. Ajouter export CSV et séries longues avec agrégation journalière/horaire pour éviter de renvoyer des millions de points.
6. Ajouter diagnostics par règles explicables ; reporter le ML avancé à une phase données validée.

**Critère de sortie :** le technicien peut suivre le cycle de vie complet d’un capteur et le propriétaire peut consulter une vue simple et sûre.

### Phase 4 — Modules transversaux MVP

1. Centre d’alertes : filtres, assignation, prise en compte, résolution, historique.
2. Recommandations : liste, priorité, confiance, acceptation/rejet et traçabilité de l’action.
3. Rapports : période, bassin/site/exploitation, export et synthèse IBT.
4. Notifications : préférences, lecture, lien vers la ressource concernée.
5. Profil et support : informations utilisateur, mot de passe, journal d’activité et support.

### Phase 5 — Qualité et préproduction

1. Tests MySQL réels sur DDL, triggers, vues et migrations.
2. Tests API end-to-end : compte → exploitation → bassin → invitation → station → mesures → alertes → dashboards.
3. Tests frontend : routes protégées, rôles, formulaires, erreurs API, écran capteur, maintenance.
4. CI : lint, build, tests backend/frontend, audit de dépendances, analyse secrets.
5. Production : `DEBUG=false`, secret fort exigé, CORS restreint, HTTPS, sauvegardes MySQL, logs/monitoring, Redis pour révocation JWT et rate-limit distribué.

---

## 10. Ce qu’il ne faut pas faire

- Ne pas lancer aléatoirement plusieurs scripts SQL historiques sur la même base.
- Ne pas demander d’IDs internes dans l’interface finale.
- Ne pas rendre les boutons techniques visibles au propriétaire puis compter sur le frontend pour les bloquer.
- Ne pas implémenter une « IA » décorative ou opaque pour les diagnostics piscicoles/métrologiques.
- Ne pas commencer par refaire toutes les pages visuellement alors que le frontend ne compile pas.
- Ne pas confondre compte global et adhésion à une exploitation.
- Ne pas retirer les règles « dernier propriétaire actif » pour résoudre l’activation ; il faut corriger le niveau de compte concerné.

---

## Conclusion opérationnelle

La trajectoire optimale est claire : réparer d’abord la chaîne d’exécution, formaliser les rôles et le contrat de données, poser le design system inspiré directement du logo, puis terminer F9 et les modules transversaux. Cette méthode évite un produit visuellement séduisant mais fragile, et permet d’aboutir à une plateforme AquaSilure réellement professionnelle, maintenable et démontrable.
