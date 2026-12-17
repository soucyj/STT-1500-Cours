"""Retire du site les modules dont les diapositives ne sont pas publiées.

Lancé par GitHub Actions (.github/workflows/publish.yml) juste avant
« quarto render ». Pour chaque module dont la date « diapositives » de
_publication.yml n'est pas encore arrivée, il supprime de la copie de
travail de GitHub :
  - la page presentations/NN-….qmd (et donc sa ligne dans le tableau de
    « Présentation de la matière ») ;
  - son PDF presentations/pdf/NN-….pdf ;
  - son entrée dans la barre latérale (_quarto.yml).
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
    print("retenir_presentations.py : rien à faire hors de GitHub Actions "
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
dates = {
    f"{int(n):02d}": normaliser(d)
    for n, d in re.findall(
        r'^\s*"?(\d+)"?\s*:\s*\{[^}\n]*diapositives:\s*"([^"]+)"', modules, re.M)
}

chemin_config = os.path.join(racine, "_quarto.yml")
with open(chemin_config, encoding="utf-8") as f:
    config = f.read()

for n, date in sorted(dates.items()):
    if date <= maintenant:
        continue
    for page in glob.glob(os.path.join(racine, "presentations", f"{n}-*.qmd")):
        nom = os.path.basename(page)
        os.remove(page)
        pdf = os.path.join(racine, "presentations", "pdf", nom[:-4] + ".pdf")
        if os.path.exists(pdf):
            os.remove(pdf)
        config = re.sub(
            rf"^[ \t]*- href: presentations/{re.escape(nom)}\n[ \t]+text:.*\n",
            "", config, flags=re.M)
        print(f"Module {n} retenu jusqu'au {date} : {nom}")

# Plus aucun module publié : la section devient un simple lien
config = re.sub(
    r"^([ \t]*)- section: (Présentation de la matière)\n"
    r"[ \t]+href: (presentations/index\.qmd)\n[ \t]+contents:\n(?!\1[ \t]+- )",
    r"\1- href: \3\n\1  text: \2\n", config, flags=re.M)

with open(chemin_config, "w", encoding="utf-8") as f:
    f.write(config)
