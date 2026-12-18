"""Génère calendrier.qmd et stt-1500.ics à partir de _seances.yml.

Lancé automatiquement avant chaque génération du site (pre-render dans
_quarto.yml) ; on peut aussi le lancer à la main :
    python3 _outils/generer_calendrier.py

Données : _seances.yml (horaire, examens, congés, séances) et
_publication.yml (dates des travaux pratiques et des séries d'exercices).

Travaux à préparer : affichés au plus `delai_a_faire` jours avant la
séance (ou à partir de `afficher_des`). Comme pour le reste du site, ces
dates ne s'appliquent que sur GitHub Actions ; en local, tout est
affiché avec un bandeau « aperçu ». Pour appliquer les dates en local :
    PUBLICATION=dates quarto preview
    MAINTENANT="2027-01-20 09:00" quarto preview
"""

import calendar
import datetime as dt
import html
import os
import re
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

RACINE = Path(__file__).resolve().parent.parent
QUEBEC = ZoneInfo("America/Toronto")

NOMS_MOIS = ["janvier", "février", "mars", "avril", "mai", "juin",
             "juillet", "août", "septembre", "octobre", "novembre",
             "décembre"]
NOMS_JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi",
              "samedi", "dimanche"]
ENTETES = ["L", "M", "M", "J", "V", "S", "D"]


# ── Moment présent et règles de publication (comme filtres/solutions.lua) ─
def maintenant():
    texte = os.getenv("MAINTENANT", "").strip()
    if texte:
        if len(texte) == 10:
            texte += " 00:00"
        return dt.datetime.strptime(texte, "%Y-%m-%d %H:%M")
    return dt.datetime.now(QUEBEC).replace(tzinfo=None)


MAINTENANT = maintenant()
APPLIQUER_DATES = (os.getenv("GITHUB_ACTIONS") == "true"
                   or os.getenv("PUBLICATION") == "dates"
                   or os.getenv("MAINTENANT", "").strip() != "")


def jour(texte):
    return dt.date.fromisoformat(str(texte).strip())


def moment(texte):
    texte = str(texte).strip()
    if len(texte) == 10:
        texte += " 00:00"
    return dt.datetime.strptime(texte, "%Y-%m-%d %H:%M")


def date_fr(d, avec_jour=True):
    num = "1er" if d.day == 1 else str(d.day)
    texte = f"{num} {NOMS_MOIS[d.month - 1]}"
    return f"{NOMS_JOURS[d.weekday()]} {texte}" if avec_jour else texte


def heure_fr(h):
    hh, mm = h.split(":")
    return f"{int(hh)} h" + (f" {mm}" if mm != "00" else "")


def e(texte):
    return html.escape(str(texte), quote=True)


# ── Lecture des données ─────────────────────────────────────────────────
def lire(nom):
    with open(RACINE / nom, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


DONNEES = lire("_seances.yml")
PUBLICATION = lire("_publication.yml")

SESSION = DONNEES["session"]
SITE = DONNEES.get("site", "").rstrip("/") + "/"
DEBUT = jour(DONNEES["debut"])
FIN_COURS = jour(DONNEES["fin_cours"])
DELAI = int(DONNEES.get("delai_a_faire", 7))
HORAIRE = {NOMS_JOURS.index(k): v or {} for k, v in (DONNEES.get("horaire") or {}).items()}
EXAMENS = {jour(d): v or {} for d, v in (DONNEES.get("examens") or {}).items()}
SEANCES = {jour(d): v or {} for d, v in (DONNEES.get("seances") or {}).items()}

CONGES = {}
for c in DONNEES.get("conges") or []:
    d = jour(c["du"])
    while d <= jour(c["au"]):
        CONGES[d] = c["nom"]
        d += dt.timedelta(days=1)

TP = {jour(v["date"]): int(n)
      for n, v in (PUBLICATION.get("travaux_pratiques") or {}).items()}


def page_de(dossier, numero):
    """Chemin de la page NN-….qmd d'un dossier, en .html (ou None)."""
    for p in sorted((RACINE / dossier).glob(f"{int(numero):02d}-*.qmd")):
        return f"{dossier}/{p.stem}.html"
    for p in sorted((RACINE / dossier).glob(f"{int(numero):02d}*.qmd")):
        return f"{dossier}/{p.stem}.html"
    return None


def serie_publiee(module):
    modules = PUBLICATION.get("modules") or {}
    info = modules.get(f"{int(module):02d}") or modules.get(str(int(module))) or {}
    date = info.get("exercices")
    return not APPLIQUER_DATES or not date or moment(date) <= MAINTENANT


# ── Journées ────────────────────────────────────────────────────────────
def nature(d):
    """'examen', 'conge', 'tp', 'cours' ou ''."""
    if d in EXAMENS:
        return "examen"
    if d in CONGES:
        return "conge"
    if d in TP:
        return "tp"
    if DEBUT <= d <= FIN_COURS and d.weekday() in HORAIRE:
        return "cours"
    return ""


def titre(d):
    n = nature(d)
    if n == "examen":
        return EXAMENS[d].get("nom", "Examen")
    if n == "tp":
        return f"Travaux pratiques {TP[d]}"
    if n == "cours":
        return "Cours"
    return CONGES.get(d, "")


def plage(d):
    """(début, fin, local) : chaînes, éventuellement vides."""
    if nature(d) == "examen":
        x = EXAMENS[d]
        debut, _, fin = (x.get("heure") or "").partition("-")
        return debut.strip(), fin.strip(), (x.get("local") or "").strip()
    h = HORAIRE.get(d.weekday(), {})
    return ((h.get("debut") or "").strip(), (h.get("fin") or "").strip(),
            (h.get("local") or "").strip())


def notes(d):
    """Notes de la séance, plus la note commune aux examens."""
    res = []
    if nature(d) == "examen" and DONNEES.get("note_examens"):
        res.append(str(DONNEES["note_examens"]))
    if SEANCES.get(d, {}).get("note"):
        res.append(str(SEANCES[d]["note"]))
    return res


def a_faire(d):
    """(liste, visible, date d'affichage) des travaux à préparer."""
    s = SEANCES.get(d, {})
    taches = [str(t) for t in (s.get("a_faire") or [])]
    debut = dt.datetime.combine(d - dt.timedelta(days=DELAI), dt.time())
    if s.get("afficher_des"):
        debut = min(debut, moment(s["afficher_des"]))
    return taches, debut <= MAINTENANT, debut


SEMAINE = [d for d in (DEBUT + dt.timedelta(days=k)
                       for k in range((max(EXAMENS | {FIN_COURS: 0}) - DEBUT).days + 1))
           if nature(d) in ("cours", "tp", "examen")]


# ── Page calendrier.qmd ─────────────────────────────────────────────────
def mois_html(annee, mois):
    lignes = ['<div class="cal-mois">',
              f'<h3>{NOMS_MOIS[mois - 1].capitalize()} {annee}</h3>',
              '<div class="cal-grille">']
    lignes += [f'<div class="cal-entete">{x}</div>' for x in ENTETES]
    for semaine in calendar.Calendar(firstweekday=0).monthdatescalendar(annee, mois):
        for d in semaine:
            if d.month != mois:
                lignes.append('<div class="cal-jour hors"></div>')
                continue
            n, t = nature(d), titre(d)
            court = ("Exam." + t[len("Examen"):] if n == "examen"
                     else f"TP {TP[d]}" if n == "tp" else "")
            fin = " fin-semaine" if d.weekday() >= 5 else ""
            info = e(date_fr(d) + (f" : {t}" if t else ""))
            lab = (f'<span class="cal-etiquette">{e(court).replace(" ", "&nbsp;")}</span>'
                   if court else "")
            contenu = f'<span class="cal-num">{d.day}</span>{lab}'
            if d in SEMAINE:
                lignes.append(f'<a class="cal-jour {n}{fin}" href="#j-{d}" '
                              f'title="{info}">{contenu}</a>')
            else:
                lignes.append(f'<div class="cal-jour {n}{fin}" title="{info}">'
                              f'{contenu}</div>')
    lignes += ['</div>', '</div>']
    return "\n".join(lignes)


def seance_html(d):
    n, s = nature(d), SEANCES.get(d, {})
    debut, fin, local = plage(d)
    quand = (f"{heure_fr(debut)} à {heure_fr(fin)}" if debut and fin
             else heure_fr(debut) if debut else "")
    if n == "examen" and not local:
        local = "local communiqué par courriel"
    details = " · ".join(x for x in (quand, local) if x)

    morceaux = [f'<div class="seance {n}" id="j-{d}" data-date="{d}">',
                f'<div class="seance-date">{e(date_fr(d).capitalize())}</div>',
                '<div class="seance-corps">',
                f'<div class="seance-titre"><span class="seance-type {n}">{e(titre(d))}</span>'
                + (f' <span class="seance-sujet">{e(s["sujet"])}</span>' if s.get("sujet") else "")
                + "</div>"]
    if details:
        morceaux.append(f'<div class="seance-details">{e(details)}</div>')
    for note in notes(d):
        morceaux.append(f'<div class="seance-note">{e(note)}</div>')

    liens = []
    if s.get("module") and serie_publiee(s["module"]):
        cible = page_de("exercices", s["module"])
        if cible:
            liens.append(f'<a href="{cible}">Série d\'exercices {int(s["module"]):02d}</a>')
    if n == "tp":
        cible = page_de("travaux-pratiques", TP[d])
        if cible:
            liens.append(f'<a href="{cible}">Travaux pratiques {TP[d]}</a>')
    if liens:
        morceaux.append(f'<div class="seance-liens">{" · ".join(liens)}</div>')

    taches, visible, des = a_faire(d)
    if taches and (visible or not APPLIQUER_DATES):
        apercu = ("" if visible else
                  f' <span class="corrige-apercu">aperçu — affiché le {date_fr(des.date(), False)}</span>')
        morceaux.append(f'<div class="seance-a-faire"><strong>À préparer</strong>{apercu}<ul>'
                        + "".join(f"<li>{e(t)}</li>" for t in taches) + "</ul></div>")
    morceaux += ["</div>", "</div>"]
    return "\n".join(morceaux)


def liste_html():
    blocs, lundi = [], None
    for d in SEMAINE:
        l = d - dt.timedelta(days=d.weekday())
        if l != lundi:
            if lundi is not None:
                blocs.append("</div>")
            lundi = l
            blocs.append(f'<div class="semaine"><h3 class="anchored">Semaine du '
                         f'{date_fr(l, False)}</h3>')
        blocs.append(seance_html(d))
    blocs.append("</div>")
    return "\n".join(blocs)


def mois_de_la_session():
    fin = max(EXAMENS | {FIN_COURS: 0})
    a, m, res = DEBUT.year, DEBUT.month, []
    while (a, m) <= (fin.year, fin.month):
        res.append((a, m))
        a, m = (a + 1, 1) if m == 12 else (a, m + 1)
    return res


def page():
    jours = " et les ".join(NOMS_JOURS[k] + "s" for k in sorted(HORAIRE))
    examens = "\n".join(f"| {x.get('nom', 'Examen')} | {date_fr(d)} |"
                        for d, x in sorted(EXAMENS.items()))
    grilles = "\n".join(mois_html(a, m) for a, m in mois_de_la_session())
    abonnement = SITE.replace("https://", "webcal://").replace("http://", "webcal://") + "stt-1500.ics"
    return f'''---
title: "Calendrier"
subtitle: "{SESSION}"
toc: false
---

<!-- Page générée par _outils/generer_calendrier.py à partir de
     _seances.yml : modifier _seances.yml plutôt que cette page. -->

::: {{.callout-important}}
En cas de disparité entre ce calendrier et le site du cours sur Brio, ce
sont les dates indiquées sur Brio qui prévalent.
:::

Les cours ont lieu les {jours}, du {date_fr(DEBUT)} au
{date_fr(FIN_COURS)}. Il n'y a pas de cours durant la semaine du 1er mars
(semaine de lecture) ni le lundi 29 mars (lundi de Pâques). Touchez une
journée pour voir la séance et les travaux à préparer.

```{{=html}}
<div class="cal-abonnement">
<a class="btn btn-primary btn-sm" href="{abonnement}">Ajouter à mon calendrier (iPhone, Mac)</a>
<a class="btn btn-outline-primary btn-sm" href="stt-1500.ics" download>Télécharger le fichier .ics</a>
</div>
```

::: {{.callout-note collapse="true"}}
## S'abonner au calendrier du cours

Les séances, les travaux pratiques et les examens s'ajoutent à votre
calendrier, avec les travaux à préparer. Il s'agit d'un abonnement : les
modifications apparaissent d'elles-mêmes, avec un certain délai (de
quelques heures à une journée, selon l'application).

- **iPhone, iPad ou Mac :** touchez « Ajouter à mon calendrier », puis
  confirmez l'abonnement.
- **Google Agenda (Android) :** sur un ordinateur, ouvrez Google Agenda,
  cliquez sur « + » à côté de « Autres agendas », puis « À partir de
  l'URL », et collez l'adresse `{SITE}stt-1500.ics`. L'agenda apparaît
  ensuite sur votre téléphone.
- **Outlook :** « Ajouter un calendrier », puis « S'abonner à partir du
  web », avec la même adresse.

Pour une annonce de dernière minute, Brio et le courriel restent la
référence.
:::

## Prochaines séances

```{{=html}}
<div id="prochaines" class="seances"></div>
```

## Toute la session

```{{=html}}
<div class="cal-legende">
<span><i class="cours"></i>Cours</span>
<span><i class="tp"></i>Travaux pratiques (TP)</span>
<span><i class="examen"></i>Examen</span>
<span><i class="conge"></i>Fins de semaine, semaine de lecture et congés de Pâques</span>
</div>
<div class="calendrier">
{grilles}
</div>
<div id="toutes" class="seances">
{liste_html()}
</div>
<script>
(function () {{
  // Les trois prochaines séances (à partir d'aujourd'hui), copiées en haut
  var d = new Date(), z = function (n) {{ return (n < 10 ? "0" : "") + n; }};
  var auj = d.getFullYear() + "-" + z(d.getMonth() + 1) + "-" + z(d.getDate());
  var cible = document.getElementById("prochaines");
  var toutes = document.querySelectorAll("#toutes .seance");
  var n = 0;
  for (var i = 0; i < toutes.length && n < 3; i++) {{
    if (toutes[i].getAttribute("data-date") >= auj) {{
      var c = toutes[i].cloneNode(true);
      c.removeAttribute("id");
      cible.appendChild(c);
      n++;
    }}
  }}
  if (n === 0) {{
    cible.innerHTML = "<p>La session est terminée. Bon été !</p>";
  }}
}})();
</script>
```

## Dates importantes

| Évaluation | Date |
|:--|:--|
{examens}

Travaux pratiques : {", ".join(date_fr(d) for d in sorted(TP))}.
'''


# ── Fichier iCalendar stt-1500.ics ──────────────────────────────────────
def ics_texte(t):
    return (str(t).replace("\\", "\\\\").replace(";", "\\;")
            .replace(",", "\\,").replace("\n", "\\n"))


def plier(ligne):
    """Coupe une ligne à 75 octets (RFC 5545)."""
    octets, morceaux = ligne.encode("utf-8"), []
    while len(octets) > 75:
        coupe = 75 if not morceaux else 74
        while (octets[coupe] & 0xC0) == 0x80:   # ne pas couper un caractère
            coupe -= 1
        morceaux.append(octets[:coupe])
        octets = octets[coupe:]
    morceaux.append(octets)
    return "\r\n ".join(m.decode("utf-8") for m in morceaux)


def utc(d, h):
    hh, mm = map(int, h.split(":"))
    local = dt.datetime(d.year, d.month, d.day, hh, mm, tzinfo=QUEBEC)
    return local.astimezone(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def ics():
    estampille = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    domaine = re.sub(r"^https?://", "", SITE).strip("/") or "stt-1500"
    lignes = ["BEGIN:VCALENDAR", "VERSION:2.0",
              "PRODID:-//STT-1500//Calendrier du cours//FR",
              "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
              f"X-WR-CALNAME:STT-1500 ({SESSION})",
              "X-WR-TIMEZONE:America/Toronto",
              "REFRESH-INTERVAL;VALUE=DURATION:PT6H",
              "X-PUBLISHED-TTL:PT6H"]
    for d in SEMAINE:
        n, s = nature(d), SEANCES.get(d, {})
        debut, fin, local = plage(d)
        resume = "STT-1500 : " + titre(d) + (f" — {s['sujet']}" if s.get("sujet") else "")
        desc = []
        desc += notes(d)
        taches, visible, _ = a_faire(d)
        if taches and (visible or not APPLIQUER_DATES):
            desc.append("À préparer :\n" + "\n".join(f"• {t}" for t in taches))
        if n == "examen" and not local:
            desc.append("Le local sera communiqué par courriel (il n'est pas le même pour tous).")
        desc.append(f"{SITE}calendrier.html#j-{d}")
        lignes += ["BEGIN:VEVENT", f"UID:{d}-{n}@{domaine}", f"DTSTAMP:{estampille}"]
        if debut and fin:
            lignes += [f"DTSTART:{utc(d, debut)}", f"DTEND:{utc(d, fin)}"]
        else:
            lignes += [f"DTSTART;VALUE=DATE:{d:%Y%m%d}",
                       f"DTEND;VALUE=DATE:{d + dt.timedelta(days=1):%Y%m%d}"]
        lignes.append(f"SUMMARY:{ics_texte(resume)}")
        if local:
            lignes.append(f"LOCATION:{ics_texte(local)}")
        lignes += [f"DESCRIPTION:{ics_texte((chr(10) * 2).join(desc))}",
                   f"URL:{SITE}calendrier.html#j-{d}", "END:VEVENT"]
    lignes.append("END:VCALENDAR")
    return "\r\n".join(plier(l) for l in lignes) + "\r\n"


if __name__ == "__main__":
    (RACINE / "calendrier.qmd").write_text(page(), encoding="utf-8")
    with open(RACINE / "stt-1500.ics", "w", encoding="utf-8", newline="") as f:
        f.write(ics())
    print("Calendrier généré : calendrier.qmd et stt-1500.ics")
