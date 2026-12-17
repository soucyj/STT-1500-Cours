#!/bin/sh
# Copie les PDF des présentations Beamer dans presentations/pdf/ et
# inscrit la date de compilation de chaque PDF dans l'en-tête (champ
# « version ») de la page du module : c'est la colonne « Dernière
# version » de presentations/index.qmd.
# Usage : sh presentations/copier-pdf.sh [dossier source]
#   dossier source : contient 01-Introduction/, 02-Denombrement/, etc.
#   (par défaut : Beamer/ à la racine du dépôt)
set -e
racine=$(cd "$(dirname "$0")/.." && pwd)
src=${1:-"$racine/Beamer"}
dst="$racine/presentations/pdf"
mkdir -p "$dst"

# Date de compilation du PDF (AAAA-MM-JJ), la même que \today sur la
# page titre. À défaut de pdfinfo (poppler), date du fichier.
date_pdf() {
  if command -v pdfinfo >/dev/null 2>&1; then
    pdfinfo -isodates "$1" | awk '/^CreationDate:/ { print substr($2, 1, 10) }'
  else
    date -r "$1" +%Y-%m-%d
  fi
}

copier() {
  cp "$src/$1" "$dst/$2"
  v=$(date_pdf "$dst/$2")
  page="$racine/presentations/${2%.pdf}.qmd"
  if grep -q '^version:' "$page"; then
    V="$v" perl -pi -e 's/^version:.*/version: "$ENV{V}"/' "$page"
  else
    V="$v" perl -pi -e 's/^(numero:.*)$/$1\nversion: "$ENV{V}"/' "$page"
  fi
  echo "$2  (version du $v)"
}
copier 01-Introduction/01-Introduction.pdf                       01-introduction.pdf
copier 02-Denombrement/02-Denombrement.pdf                       02-denombrement.pdf
copier 03-ProbConditionnelleIndep/03-ProbConditionelleIndep.pdf  03-conditionnelle-independance.pdf
copier 04-Fondements/04-Fondements.pdf                           04-fondements.pdf
copier 05-ProbGeometriques/05-ProbGeometriques.pdf               05-probabilites-geometriques.pdf
copier 06-VADiscrete/06-VADiscrete.pdf                           06-va-discretes.pdf
copier 07-VAContinue/07-VAContinue.pdf                           07-va-continues.pdf
copier 08-EsperanceP1/08-EsperanceP1.pdf                         08-esperance-1.pdf
copier 09-EsperanceP2/09-EsperanceP2.pdf                         09-esperance-2.pdf
copier 10-VecteursAleatoires/10-VecteursAleatoires.pdf           10-vecteurs-aleatoires-1.pdf
copier 11-VecteursAleatoiresP2/11-VecteursAleatoiresP2.pdf       11-vecteurs-aleatoires-2.pdf
copier 12-NormaleEtGamma/12-NormaleGamma.pdf                     12-normale-gamma.pdf
