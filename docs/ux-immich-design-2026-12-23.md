# Roamory — Souvenirs d'abord, Immich comme source (23 décembre 2026)

## Décision proposée
Roamory ne doit pas devenir un second Google Photos ni un gestionnaire de fichiers. Immich reste l'autorité des photos; Roamory produit des souvenirs (voyages, récits, lieux, chapitres, corrections explicites et carte). Le test qui tranche: retrouver un voyage ancien et son récit en <3 interactions; corriger un regroupement sans toucher au média. Trois directions: **Souvenirs d'abord** (retenue, entrée claire), atlas d'abord (utile pour explorer, moins rapide pour retrouver une date), organisateur d'abord (écartée: duplication et risque). Le mock est une proposition, pas le remplacement de l'application.

## Inventaire action par action
Audit du code local à partir de f11225c, sans données réelles; keep = conserver, merge = regrouper, move = déplacer, remove = retirer de l'interface principale. Les actions réelles restent intactes dans cette branche.

| Écran / action actuelle | Décision | Pourquoi et sécurité |
|---|---|---|
| Sidebar Trips | Keep → Souvenirs | Point d'entrée par voyage, pas par fichier. |
| Sidebar World Map | Keep → Atlas | Exploration géographique, alternative au récit. |
| Sidebar All Photos | Move | Immich couvre l'exploration générale; garder fallback local paginé et futur lien validé vers Immich. |
| Sidebar Import Photos | Merge → Sources | Connexion/lecture/refresh distincts; ne pas afficher de transfert de photos. |
| Sidebar Organize | Remove | Simulation d'arborescence virtuelle seulement; possibilité export preview avancé, jamais déplacer les fichiers. |
| Sidebar Change History | Move → À revoir / Historique | Corrections et annulation au même endroit. |
| Header Settings (…) | Remove | Bouton sans action. Sources est une action claire. |
| Compteurs files/GPS/runs/review edits et privacy badge | Move | Diagnostics dans Sources ou À revoir; état de la source reste visible. |
| Explore your world | Merge | Double Atlas. Garder lien contextualisé sur le récit principal. |
| Trips segments Highlights, lieu prédéfini, Local, Needs review, All trips | Merge | Souvenirs + filtres génériques + À revoir; lieu codé en dur non portable, quality n'est pas une importance émotionnelle. |
| Année, recherche par lieu | Keep | Corriger compteur hors filtre et vérifier focus de recherche lors rerender. |
| Clic carte voyage / Review | Keep / move | Ouvrir récit; revue dédiée, pas au même niveau. |
| Story Close | Keep | Retour évident vers Souvenirs. |
| Edit story; titre, sous-titre, note, cover; Save/Cancel | Keep | Métadonnées virtuelles Roamory uniquement, valeurs originales préservées. |
| Review trip detection | Move | Correction factuelle, séparée de la narration. |
| See on World Map | Keep + fix futur | Appel actuel selectWorldTrip au lieu de focusTripOnGlobe: risque de route périmée; prototype sélection cohérente. |
| Gallery, chapitres, How recognized, evidence/date/confidence | Keep / move | Galerie navigable éventuellement via Immich; chapitres visibles, granularité preuve en contexte, confiance non calibrée. |
| Map Journey picker; marker, drag, zoom | Keep | Navigation géographique et sélection de voyage. |
| Map spin/reset | Move | Contrôles secondaires, pas CTA principal. |
| Map play/pause/resume; full route; sample slider; place stops | Keep imbriqué | Option de relecture d'un trajet, jamais trace GPS réellement suivie. |
| Open trip story | Keep | Navigation retour cohérente. |
| All Photos Previous/Next (haut/bas), clic asset, Close | Move | Browse source/fallback local borné à 240; ne pas réimplémenter Immich. |
| All Photos favorite; hide from stories | Keep conditionnel | Favori = préférence locale distincte du favori Immich; hide = exclusion du récit, jamais suppression media. |
| Import folder, Choose folder, consent read-only, Build/update index, progress | Merge → Sources | Lecture locale; référence et cache seulement; pas d'upload. |
| Import From/To; Find trips | Move → suggestions/revue | Détection à intervalle choisi, sans action physique. |
| Improve highlights; Import favorites | Move / remove | Diagnostic avancé et migration locale; favori Immich lu si autorisé, pas synchronisé. |
| Organize dry-run | Remove (UI principale) | Arborescence proposée uniquement; aucun mkdir/copie/rename/delete de photo. |
| History run selector, compare selector, Compare, Undo | Move → À revoir | Conserver audit et annulation contextuelle des annotations. |
| Review Name, place search/result, country/region/city | Keep | Corriger le voyage virtuel et preuve; jamais modifier les EXIF. |
| Review Exclude; Merge sibling; Split datetime + preview | Keep séparé | Confirmer effet sur récit et permettre annulation; pas d'action média. |
| Review Save, Cancel/Close | Keep | saveEvent enchaîne rename/location/exclude/merge/split, risque de succès partiel; futur test transactionnel, pas de correction masquée. |
| Review unchecked exclusion | Keep contrôle explicite | Annulation actuelle par historique; prévoir réinclure sans perte d'information. |

La route corrigée, pagination bornée, curation et redaction privacy de f11225c sont des changements précédents testés, non des fonctionnalités du mock. Le prototype teste la navigation proposée et n'écrit rien au serveur. L'endpoint setup/status expose volontairement des chemins au navigateur local actuellement; ne pas étendre au réseau sans revue.

## Architecture et contrat d'intégration
1. **Immich** gère originaux, comptes, synchronisation mobile, albums et recherche. Il demeure la source unique; ni import, ni copie de fichier original, ni DB partagée avec Roamory. Une bibliothèque externe Immich référence des fichiers préexistants montés en lecture seule (:ro), avec un propriétaire choisi. Ne pas scanner le dossier d'uploads géré par Immich. Un partage réseau commun n'est pas un backup; montage réseau + surveillance automatique peut manquer des événements, scan périodique à vérifier. Si une sauvegarde est l'unique copie, arrêter le projet avant migration.
2. **Roamory** lit via adaptateur serveur local: découverte version, recherche metadata, asset details et thumbnails seulement; pas de permission update/upload/delete/share/admin/download. Token scoped gardé côté backend dans un magasin OS protégé; jamais frontend, URL, logs, Git, réponse brute persistée. TLS approuvé; accès LAN privé; aucune ouverture Internet. Autoriser chaque compte explicitement, aucune présomption sur les photos d'un partenaire. Le cache de références/annotations est indépendant. Identité composite (instance + compte opaque, UUID asset); UUID peut changer si fichier déplacé/reimporté, ne pas recoller sur nom/path ni checksum différent (Immich SHA1 vs Roamory SHA256).
3. Exact allowlist sémantique: POST /api/search/metadata (lecture), GET /api/assets/{uuid} et GET /api/assets/{uuid}/thumbnail?size=thumbnail. Le thumbnail fullsize peut rediriger sur original; refuser redirect et download, ne pas autoriser d'autres POST. Le prototype Python ne réalise aucun HTTP. Pagination côté client à confirmer pour la version déployée (nextPage vs nextCursor); seul un scan complet confirmé peut signaler un manque. Conserver une référence absente en indisponible, pas de suppression automatique; hors ligne afficher date de fraîcheur. Ne pas stocker chemin, nom de fichier, people, token ou champs bruts. Un mini-preview affiché à la demande via backend même origine, aucune copie d'original; politique de rétention cache à décider.
4. Alternative si une bibliothèque préexistante est déjà source commune: montage read-only des deux applications vers ce dossier immutable; cette alternative ne couvre pas les uploads mobiles gérés par Immich. Préférer API pour une seule autorité.
5. Avant le pilote: serveur de test non confirmé actif, version/permissions à valider, accès compte autorisé, test restore Media+DB (backup DB seul insuffisant; bibliothèque externe incluse séparément), copie indépendante 3-2-1 avant toute migration.

### Sources officielles consultées
- [Bibliothèques externes](https://docs.immich.app/features/libraries/) et [guide mount :ro](https://docs.immich.app/guides/external-library/).
- [System settings, surveillance réseau](https://docs.immich.app/administration/system-settings/), [backup/restore](https://docs.immich.app/administration/backup-and-restore/), [sauvegarde mobile](https://docs.immich.app/features/mobile-app/), [partner sharing](https://docs.immich.app/features/partner-sharing/), [search](https://docs.immich.app/features/searching/).
- [API officielle](https://docs.immich.app/api/), [search controller](https://github.com/immich-app/immich/blob/main/server/src/controllers/search.controller.ts), [search DTO](https://github.com/immich-app/immich/blob/main/server/src/dtos/search.dto.ts), [asset controller](https://github.com/immich-app/immich/blob/main/server/src/controllers/asset.controller.ts), [media controller](https://github.com/immich-app/immich/blob/main/server/src/controllers/asset-media.controller.ts), [scopes](https://github.com/immich-app/immich/blob/main/server/src/enum.ts), [asset DTO](https://github.com/immich-app/immich/blob/main/server/src/dtos/asset-response.dto.ts). Main évolue; épingler le serveur réellement déployé et revérifier avant toute intégration.

## Plus petit test décisif
- Hors ligne aujourd'hui: JSON factice paginé, retry idempotent, référence composite, exclusion des champs sensibles, absence seulement après énumération complète, allowlist restrictive, UUID invalide/syntaxe d'URL étrangère refusée. 5 tests Python passés. Aucun accès Immich.
- Prototype navigateur: ouvrir experiments/memory-ui/index.html directement, sans serveur ni dépendances. Trois voyages et illustrations fictives, carte Natural Earth simplifiée à partir de la ressource déjà dans Roamory; recherche/année, récit, édition volatile, atlas, file à revoir/undo, Sources. 9 contrôles Edge passés, aucun réseau ni erreur; mobile bibliothèque et atlas sans overflow. Pas d'install.
- Après accord: version d'Immich et autorisation du compte, test d'une bibliothèque factice indépendante de 5 assets avec scopes limités; rejouer pagination/inactivité/thumbnail refusé/redirection; vérifier 0 création/modification/suppression d'asset, 0 copie originale et refus d'un accès hors compte. Ensuite seulement évaluer un vrai voyage sous autorisation et sauvegarde indépendante.
- Mesures produit: retrouver un voyage ancien, ouvrir carte ou récit en <=3 clics, modifier un regroupement avec aperçu et undo, identifier source indisponible. Ne développer replay 3D plus riche que si utilisateur le choisit après comparaison.

## Méthode
Matt Pocock (grill-me, grill-with-docs, improve-codebase-architecture, tdd) consultés comme méthodes, pas installés. Questions tranchées par valeur, preuve et petits tests; contrat module profond indépendant du transport et de l'UI, TDD par interfaces; documentation avant intégration. Réutilisation Natural Earth et design patterns existants, pas de dépendance additionnelle. Aucun média personnel lu ni transfert réseau de données.
