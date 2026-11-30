# HexaTransit : traductions

Textes traduits de l'application HexaTransit. Les traductions se font sur
**https://translate.hexatransit.fr** (Weblate) ; Weblate ouvre des PR vers `main`.

| Dossier | Contenu |
|---|---|
| `app/en.json` | Textes de l'app, **source** (copie générée depuis le dépôt de l'app : ne pas modifier ici) |
| `app/<code>.json` | Traductions de l'app, écrites par Weblate |
| `widgets/values-en/strings.xml` | Textes des widgets Android, **source** (copie depuis le dépôt de l'app) |
| `widgets/values-<code>/strings.xml` | Traductions des widgets, écrites par Weblate |
| `meta/comments.json` | Explications des textes de l'app (en anglais), copiées depuis le dépôt de l'app et chargées dans Weblate |
| `tools/l10n.py` | Vérification et construction du site publié |

Format de `app/*.json` : `{ "<texte français>": "<traduction>" }` (la clé est le texte français).

## Fusion des PR de Weblate
Le workflow `check` vérifie chaque PR (`python3 tools/l10n.py check` : paramètres `{nom}` de l'app,
paramètres `%1$s`, apostrophes et XML des widgets). Les PR de Weblate (branche `weblate` de ce dépôt) sont
ensuite **fusionnées automatiquement** si la vérification passe : les traductions y sont déjà approuvées
dans Weblate. Une PR en échec reste ouverte : corriger la traduction dans Weblate, qui met la PR à jour.

## Publication
À chaque fusion sur `main`, le workflow `publish` vérifie les fichiers puis publie sur GitHub Pages :
- `languages.json` : liste des langues (nom, drapeau, progression, empreinte) ;
- `app/<code>.json` : textes traduits de chaque langue assez avancée (10 % minimum).

L'application télécharge ces fichiers au lancement. Les traductions du widget Android sont copiées dans
l'application à sa compilation (voir le dépôt de l'app).

## Ajouter une langue
Dans Weblate, ajouter la langue aux **deux composants** (`app` et `android-widgets`). Si le code de langue est
inconnu de `tools/l10n.py` (table `LANGUAGES`), le workflow ne la publie pas et l'indique dans son journal : ajouter
alors une ligne à la table.

## À ne pas faire
- Ne pas modifier `app/en.json`, `meta/comments.json` ni `widgets/values-en/strings.xml` ici : ils sont écrasés par la synchronisation.
- Ne pas reformater les fichiers `<code>.json` à la main.
