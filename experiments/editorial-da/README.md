# Roamory — Direction « Carnet de voyage »

Prototype visuel autonome pour une fixture de 13 références entièrement fictives. Les deux illustrations sont dessinées en SVG; aucune photo, position GPS réelle, donnée de compte ou fichier utilisateur n’est inclus.

## Parcours et limites

La page présente deux voyages fictifs et leurs références, puis demande une confirmation explicite. Les éléments incertains restent à part. L’option d’inclusion sans GPS est désactivée par défaut et explique son effet. Le plan d’aperçu liste seulement les références confirmées; la simulation ne lit, copie, déplace ni crée aucun fichier.

La variante distillée garde le même scénario et ajoute des détails repliables natifs pour l’explication du groupe, la raison de la suggestion et les exclusions. Le contrôle annonce explicitement la conséquence d’un choix; les confirmations restent visibles tant qu’elles sont applicables.

## Vérification

Le script `smoke_distill.py` compare les deux variantes enregistrées dans ce dossier et génère des pages de test sans dépendre de l’historique Git. Le checkpoint source documente 15 assertions pour la variante distillée. Le script de préparation passe, mais l’exécution Edge est bloquée ici parce que la politique du navigateur refuse les fixtures locales; aucun résultat 15/15 n’est revendiqué pour ce portage. Cela ne constitue pas un test clavier physique ni une preuve de conformité WCAG.

Les références visuelles s’inspirent de parcours publics Apple Photos, Immich et Polarsteps; aucune intégration ou lecture de service n’est effectuée.

## Fichiers

- `before.html` — variante initiale de la maquette
- `index.html` — variante distillée
- `smoke_distill.py` — préparation des pages de test locales
- `README.md` — contexte et limites

Cette expérience reste une alternative séparée du prototype d’import et de planification Roamory. Aucun média personnel n’est transféré dans Git.
