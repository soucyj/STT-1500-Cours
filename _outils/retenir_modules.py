"""Retire du site les modules dont la date de publication n'est pas arrivée.

Lancé par GitHub Actions (.github/workflows/publish.yml) juste avant
« quarto render ». Il supprime de la copie de travail de GitHub (le dépôt
n'est pas modifié) :
  - pour chaque module dont la date « diapositives » de _publication.yml
    n'est pas arrivée : la page presentations/NN-….qmd (et donc sa ligne
    dans le tableau de « Présentation de la matière »), son PDF
    presentations/pdf/NN-….pdf et son entrée dans la barre latérale ;
  - pour chaque module dont la date « exercices » n'est pas arrivée : la
    page exercices/NN-….qmd (donc aussi sa fiche PDF et sa ligne dans le
    tableau des exercices) et son entrée dans la barre latérale.
Le site étant régénéré deux fois par heure, chaque module apparaît au
plus une demi-heure après sa date.

Le script SUPPRIME des fichiers : il ne fait rien en local, sauf avec
--oui (à n'utiliser que dans une copie jetable du dépôt).
Pour simuler un moment : MAINTENANT="2027-02-01 09:00".
"""
import datetime
import glob
import os
import re
import sys

racine = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if os.getenv("GITHUB_ACTIONS") != "true" and "--oui" not in sys.argv:
    print("retenir_modules.py : rien à faire hors de GitHub Actions "
          "(ajouter --oui dans une copie jetable du dépôt).")
    sys.exit(0)


def normaliser(texte):
    """« AAAA-MM-JJ » ou « AAAA-MM-JJ H:MM » → « AAAA-MM-JJ HH:MM »."""
    m = re.fullmatch(r"\s*(\d{4}-\d\d-\d\d)(?:[ T]+(\d\d?):(\d\d))?\s*", texte)
    if not m:
        sys.exit(f"Date invalide dans _publication.yml : « {texte} »")
    jour, h, mi = m.groups()
    return f"{jour} {int(h or 0):02d}:{mi or '00'}"


maintenant = normaliser(os.getenv("MAINTENANT")
                        or datetime.datetime.now().strftime("%Y-%m-%d %H:%M"))

with open(os.path.join(racine, "_publication.yml"), encoding="utf-8") as f:
    publication = f.read()
modules = publication.split("\nmodules:", 1)[1]


def dates_de(cle):
    return {
        f"{int(n):02d}": normaliser(d)
        for n, d in re.findall(
            rf'^\s*"?(\d+)"?\s*:\s*\{{[^}}\n]*{cle}:\s*"([^"]+)"',
            modules, re.M)
    }


chemin_config = os.path.join(racine, "_quarto.yml")
with open(chemin_config, encoding="utf-8") as f:
    config = f.read()


def retirer(dossier, cle, avec_pdf):
    global config
    for n, date in sorted(dates_de(cle).items()):
        if date <= maintenant:
            continue
        for page in glob.glob(os.path.join(racine, dossier, f"{n}-*.qmd")):
            nom = os.path.basename(page)
            os.remove(page)
            pdf = os.path.join(racine, dossier, "pdf", nom[:-4] + ".pdf")
            if avec_pdf and os.path.exists(pdf):
                os.remove(pdf)
            config = re.sub(
                rf"^[ \t]*- href: {dossier}/{re.escape(nom)}\n[ \t]+text:.*\n",
                "", config, flags=re.M)
            print(f"{dossier} : module {n} retenu jusqu'au {date} ({nom})")


retirer("presentations", "diapositives", avec_pdf=True)
retirer("exercices", "exercices", avec_pdf=False)

# Plus aucun module publié : la section devient un simple lien
config = re.sub(
    r"^([ \t]*)- section: (Présentation de la matière)\n"
    r"[ \t]+href: (presentations/index\.qmd)\n[ \t]+contents:\n(?!\1[ \t]+- )",
    r"\1- href: \3\n\1  text: \2\n", config, flags=re.M)

with open(chemin_config, "w", encoding="utf-8") as f:
    f.write(config)
