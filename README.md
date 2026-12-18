# STT-1500 — Probabilités : site du cours

Site Quarto (type `website`) du cours STT-1500 :
calendrier, présentations, exercices avec solutions et travaux pratiques.

## Travailler sur le site

```
quarto preview     # aperçu en direct
quarto render      # site complet dans _site/
```

À chaque poussée sur `main`, et chaque heure, GitHub Actions génère le
site et le publie sur GitHub Pages (`.github/workflows/publish.yml`).
Dans les réglages du dépôt GitHub : Settings → Pages → Source : GitHub
Actions.

## Structure

```
_quarto.yml               barre latérale, thème, pied de page
_variables.yml            renseignements réutilisés dans les pages
index.qmd                 accueil et accès rapides
calendrier.qmd            calendrier de la session (coquille)
presentations/             « Présentation de la matière » : une page par module
presentations/pdf/         PDF des diapositives (copiés par copier-pdf.sh)
exercices/                une série d'exercices par module, avec solutions
exercices/_metadata.yml   réglages communs des séries d'exercices
_extensions/fiche/        format « fiche » : PDF paysage pour tablette, sans solutions
travaux-pratiques/index.qmd  liste automatique des travaux pratiques (TP)
ressources.qmd            outils et liens
filtres/solutions.lua     publication à date et heure fixes
_publication.yml          calendrier de publication (non publié sur le site)
_outils/                  script du calendrier (ignoré par Quarto)
styles/                   couleurs et polices
```

Les encadrés « À compléter » marquent les parties de la coquille à remplir.

## Présentations

Les PDF des diapositives sont copiés depuis les dossiers Beamer par

```
sh presentations/copier-pdf.sh [dossier source]   # défaut : Beamer/
```

Après une recompilation des Beamer, relancer ce script puis pousser.

## Exercices

Une page par module dans `exercices/` (en-tête : `title`, `description`,
`numero`). Chaque solution est dans un bloc `::: {.corrige}` ; sans date,
elle est publiée d'emblée, dans un encadré repliable.

## Travaux pratiques

Une page `NN-sujet.qmd` par séance de travaux pratiques (TP) dans
`travaux-pratiques/` (en-tête :
`title`, `description`, `numero`) : elle apparaît dans la liste. Chaque
solution va dans un bloc `::: {.corrige}`. Pour la fiche PDF, ajouter
le `format:` décrit à la section « Fiches PDF pour tablette ».


## Calendrier de publication

`_publication.yml` (racine, non publié sur le site) fixe le moment où
chaque document devient visible : diapositives, exercices et solutions
de chaque module ; énoncé et solutions de chaque TP (par défaut,
le jour même à 8 h et à 10 h 30). Le filtre
`filtres/solutions.lua` le lit, et GitHub Actions régénère le site deux
fois par heure (hh:01 et hh:31).

Sur le site en ligne, un module dont les diapositives ne sont pas encore
publiées n'apparaît ni dans le menu ni dans le tableau de « Présentation
de la matière ». De même, une série d'exercices pas encore publiée
n'apparaît ni dans le menu ni dans le tableau des exercices :
`_outils/retenir_modules.py`, lancé par GitHub Actions avant `quarto
render`, retire ces pages, leurs PDF et leurs entrées de menu de la
copie de travail de GitHub (le dépôt n'est pas modifié).

Ces dates ne s'appliquent que sur GitHub. En local, `quarto preview` et
`quarto render` affichent tous les documents, avec un bandeau « aperçu »
sur ce qui n'est pas encore publié.

Attention : le dépôt étant public, ce fichier et les sources des
solutions restent lisibles sur GitHub.

Pour voir en local le site tel qu'il sera publié :

```
PUBLICATION=dates quarto preview                 # dates appliquées, maintenant
MAINTENANT="2027-01-25 10:45" quarto preview     # simuler un moment
```

## Calendrier

`calendrier.qmd` est généré par `_outils/generer_calendrier.py` :
modifier les dates en tête du script, puis lancer
`python3 _outils/generer_calendrier.py`.

## Fiches PDF pour tablette

Chaque série d'exercices et chaque TP peut produire un PDF
paysage (format 4:3, une question par page, sans solutions) pour
l'annotation sur tablette : une page par « ### Exercice » dans les
séries, une page par section « ## » (Déroulement, Problème 1…) dans les
travaux pratiques. Dans l'en-tête de la page :

```
format:
  html: default
  fiche-typst: default
```

Le bouton « Version PDF pour tablette (sans solutions) » est ajouté
automatiquement sous l'introduction de la page (`filtres/lien-fiche.lua`).

Le PDF est régénéré à chaque `quarto render` (localement et sur GitHub
Actions) : il suit toujours les exercices. Mise en page :
`_extensions/fiche/typst-template.typ` ; découpage et retrait des
solutions : `_extensions/fiche/fiche.lua`. Les polices (Fira Sans,
STIX Two, licence OFL) sont incluses dans `_extensions/fiche/polices/`.

## Calendrier

La page `calendrier.qmd` et le fichier `stt-1500.ics` (abonnement des
étudiants) sont générés à chaque rendu par
`_outils/generer_calendrier.py`, à partir de `_seances.yml` (horaire,
examens, congés, sujets et travaux à préparer de chaque séance) et des
dates des TP de `_publication.yml`. Modifier `_seances.yml`, jamais
`calendrier.qmd`. Les travaux à préparer s'affichent au plus 7 jours
avant la séance (`delai_a_faire`), ou à partir de `afficher_des`.
