# AquaSilure — Design System frontend

## Intention

AquaSilure est une console de supervision piscicole, pas un dashboard SaaS générique. Son interface doit permettre de distinguer rapidement l’état de la production, la fiabilité des capteurs et les actions prioritaires, sans fatiguer l’utilisateur pendant une utilisation prolongée.

## Références de conception utilisées

- **UI UX Pro Max** : logique de tableau de bord de monitoring temps réel, informations scannables, états explicites, animations discrètes, responsive et WCAG AA ;
- **UI Skills** : hiérarchie calme, composants lisibles, élévation légère, focus clavier visible, états vides qui orientent l’action ;
- **Frontend Design** : langage visuel spécifique à l’aquaculture IoT, décisions volontairement ancrées dans le logo, une signature discrète plutôt qu’une accumulation d’effets.

Ces ressources ont servi de références de méthode et d’architecture UI. Aucun code externe n’a été copié.

## Signature AquaSilure

Le logo associe poisson, circuits, ondes IoT et eau. L’interface utilise donc une lecture claire des états : eau/turquoise pour la marque et les mesures, vert pour les éléments nominaux, orange pour la vigilance et rose pour le critique.

La signature visuelle est la présence très discrète de lignes aqua, de surfaces aqueuses et de cartes données bien séparées — pas un glassmorphism excessif.

## Mode sombre — cockpit aquatique

| Rôle | Token | Valeur cible |
|---|---|---|
| Fond principal | `--bg-0` | `#0B263B` |
| Surface | `--bg-3` | `#163A53` |
| Carte | `--panel-solid` | `#173D57` |
| Marque | `--brand-500` | `#11B8C2` |
| Accent clair | `--brand-300` | `#3DE1C5` |
| Texte | `--text` | `#FFFFFF` |
| Texte secondaire | `--text-3` | `#97AEC3` |

Le sombre est volontairement bleu marine éclairci, afin de conserver une lisibilité prolongée sur les graphiques et les valeurs de capteurs.

## Mode clair — tableau de bord aquatique

Le mode clair s’inspire d’un espace de travail opérationnel : fond gris bleuté, cartes blanches, légères ombres froides et navigation vert aquatique.

| Rôle | Valeur cible |
|---|---|
| Fond application | `#F1F4F9` |
| Sidebar | `#E4F4F1` → `#EAF3F7` |
| Topbar et cartes | `#FFFFFF` |
| Bordures | `#DBE5EE` |
| Texte principal | `#18253D` |
| Texte secondaire | `#5C7088` |
| Action AquaSilure | `#27B7BF` |
| Navigation active | `#43B856` → `#2FA76C` |
| Succès | vert doux | 
| Attention | ambre doux |
| Critique | rose contrôlé |

Le vert est réservé à la navigation active et aux situations nominales ; le turquoise reste la signature des actions et de la donnée aquatique.

## Règles UI

1. Aucun ID interne n’est demandé à l’utilisateur : il sélectionne toujours une exploitation, un bassin, une station ou un capteur identifiable.
2. Les cartes de production montrent toujours une donnée utile : dernière mesure, état, IBT, nombre d’alertes ou activité station.
3. La couleur aqua identifie une action principale ou une donnée eau/capteur, jamais un état critique.
4. Les états d’alerte sont sémantiques : vert = nominal, orange = à traiter, rose = critique.
5. Les boutons, cartes et liens possèdent un état focus visible et une transition courte ; `prefers-reduced-motion` est respecté.
6. Les données techniques (GPIO, clés, logs bruts) restent sur les écrans technicien.
7. Les écrans métier préfèrent la progression Exploitation → Site → Bassin → Station → Capteur.
8. Les pages chargent par route afin de conserver un premier chargement raisonnable malgré les graphiques.

## Points de contrôle avant ajout d’un écran

- Le rôle autorisé est-il défini et contrôlé par le backend ?
- La page possède-t-elle un état chargement, vide, erreur et réussite ?
- Les entités sont-elles sélectionnées avec leurs noms/codes métiers plutôt qu’avec un ID ?
- Les couleurs sont-elles des tokens CSS, sans hexadécimal isolé dans le composant ?
- La page reste-t-elle utilisable à 375 px, 768 px, 1024 px et 1440 px ?
