"""Phase 2 : exécuter dans le dossier contenant Preparation/. Python 3.10+."""

import csv
import hashlib
import html
import itertools
import zipfile
from collections import Counter
from datetime import date
from decimal import Decimal as D
from pathlib import Path

base = Path(__file__).resolve().parent
import json

corrections = json.loads(
    (base / "corrections.local.json").read_text(encoding="utf-8-sig")
)
if not all(corrections.get("decision_" + str(i)) for i in range(1, 10)):
    raise ValueError("Renseigner les neuf corrections locales avant la finalisation")
src = base / "Preparation"
out = base / "Nettoyage-final"
out.mkdir(exist_ok=True)


def read(p):
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.reader(f, delimiter=";"))


def write(name, data):
    with (out / name).open("w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f, delimiter=";").writerows(data)


def check(ok):
    if not ok:
        raise ValueError("Contrôle échoué : vérifier le lot et les décisions.")


files = sorted(src.glob("[1-7]_*.csv"))
check(
    len(files) == 7
    and hashlib.sha256(b"".join(p.read_bytes() for p in files)).hexdigest()
    == "7cbca8ae64c6cfd6c954ad48a9cccdd0bf719cb3752d5437ae72f87977c91211"
)
# Les indices de colonnes commencent à zéro après les trois champs de suivi.
rules = {}


def rule(k, l, s, why, **v):
    rules[k, l] = (s, why, {int(i[1:]): b for i, b in v.items()})


F, H, P = "Fiable", "Démo", "Incomplet"
rule(
    1, 7, H, "Courriel déduit, ne pas envoyer de message", c4=corrections["decision_1"]
)
rule(1, 8, F, "Fiche de référence selon le journal n°19")
rule(1, 14, F, "Double arobase supprimée", c4=corrections["decision_2"])
rule(1, 16, F, "Format américain documenté au journal n°9", c3="2002-08-06")
rule(
    1, 18, H, "Courriel déduit, ne pas envoyer de message", c4=corrections["decision_3"]
)
rule(1, 25, H, "Filière déduite des cinq modules suivis", c6="SDBDIA")
rule(1, 29, P, "Date impossible, valeur à demander", c3="")
rule(1, 32, P, "Téléphone trop court, valeur à demander", c5="")
rule(1, 36, F, "Même CNE que L8, variante orthographique")
rule(
    2, 4, F, "Retrait de la seule référence inexistante", c5="SDBDIA-M236, SDBDIA-M237"
)
rule(2, 9, F, "Identifiant documenté dans la passation", c3=corrections["decision_4"])
rule(2, 10, F, "Contact de surveillance sans cours ni nouveau compte")
rule(3, 10, H, "Semestre commun aux autres modules", c3="S3")
rule(4, 2, F, "Séance conservée après retrait de L42")
rule(4, 8, F, "Nom du référentiel professeur", c0=corrections["decision_5"])
rule(4, 16, H, "Créneau de 105 min avant le TD de L17", c3="14:30", c4="16:15")
rule(4, 22, H, "Même salle que le TD suivant", c5="Salle 12")
rule(4, 30, F, "Nom du référentiel professeur", c0=corrections["decision_6"])
rule(4, 35, H, "Même salle informatique que le groupe 1", c5="Salle 2 INFO")
rule(4, 42, H, "Conflit avec L2 et autre CM déjà prévu L4")
rule(5, 3, H, "Mardi entre les contrôles du 16 et du 18", c2="2026-11-17")
rule(
    5,
    10,
    H,
    "Surveillance proposée, disponibilité à confirmer",
    c5=corrections["decision_7"],
)
rule(6, 8, F, "Nom du référentiel professeur", c5=corrections["decision_8"])
rule(6, 10, H, "Amphi proposé, capacité à confirmer", c4="Amphi 1")
rule(6, 11, F, "Filière du module M237", c0="SDBDIA")
rule(7, 7, P, "Contrôle hors barème", c2="", c4="")
rule(7, 14, P, "Examen manquant", c4="")
rule(
    7,
    22,
    H,
    "CNE candidat par séquence et module manquant, attribution à confirmer",
    c0=corrections["decision_9"],
)
for l in (32, 79, 102):
    rule(7, l, F, "Finale recalculée à partir des deux composantes")
rule(7, 42, P, "Examen négatif", c3="", c4="")
rule(7, 57, P, "Contrôle manquant")
rule(7, 68, H, "Module candidat par séquence, à confirmer", c1="MGSI-M233")
rule(7, 92, H, "Absence enregistrée sans attribuer de zéro", c3="", c4="")
rule(
    7,
    112,
    H,
    "Module candidat uniquement, le journal cite Transformation Digitale",
    c1="SDBDIA-M231",
)
for l in range(117, 122):
    rule(7, l, H, "Calcul vérifié, dépend de la filière proposée Étudiants L25")
check(Counter(a for a, b, c in rules.values()) == {F: 15, H: 20, P: 6})


def final(r):
    return str((D(r[2]) * D("0.4") + D(r[3]) * D("0.6")).quantize(D("0.01")))


journal = [
    [
        "Fichier",
        "Ligne",
        "Base",
        "Décision",
        "Justification",
        "Changements depuis la préparation",
    ]
]
excluded = [["Fichier", "Ligne", "Motif", "Valeurs préparées"]]
data = {}
summary = [
    ["Fichier", "Entrée", "Retenues", "Écartées", "Démo retenues", "Incomplètes"]
]
done = set()
for k, p in enumerate(files, 1):
    head, *rows = read(p)
    data[k] = {}
    result = [
        ["Ligne Excel", "Origine décision", "Justification", *head[3:]]
        + (["État évaluation"] if k == 7 else [])
    ]
    for line, status, msg, *r in rows:
        l = int(line)
        check(((k, l) in rules) == (status == "À vérifier"))
        s, reason, changes = rules.get((k, l), ("Normalisée", "", {}))
        omit = status == "Copie" or (k, l) in [(1, 36), (4, 42)]
        if (k, l) in rules:
            done.add((k, l))
            if k == 7 and l in [32, 79, 102]:
                changes[4] = final(r)
            details = []
            for i, b in changes.items():
                details.append(f"{head[3 + i]} : {r[i] or 'vide'} → {b or 'vide'}")
                r[i] = b
            journal.append(
                [
                    p.stem,
                    line,
                    s,
                    "Écartée" if omit else "Retenue",
                    reason,
                    " / ".join(details) or "Valeurs conservées",
                ]
            )
        if omit:
            excluded.append([p.stem, line, reason or msg, " | ".join(r)])
            continue
        if k == 7:
            r.append(
                "Absent"
                if l == 92
                else "En attente"
                if s == P
                else "À confirmer"
                if s == H
                else "Calcul vérifié"
            )
        data[k][l] = r
        result.append([line, s, reason, *r])
    write(p.name, result)
    summary.append(
        [
            p.stem,
            len(rows),
            len(data[k]),
            len(rows) - len(data[k]),
            *[sum(a[1] == v for a in result[1:]) for v in (H, P)],
        ]
    )
check(done == set(rules) and len(excluded) == 7)
check([len(a) for a in data.values()] == [34, 9, 10, 40, 10, 10, 170])
students = {r[0]: r[6] for r in data[1].values()}
modules = {r[0]: r[2] for r in data[3].values()}
check(len(students) == 34 and len(modules) == 10)
notes = list(data[7].values())
check(
    {tuple(r[:2]) for r in notes}
    == {(i, m) for i, f in students.items() for m, g in modules.items() if f == g}
)
for r in notes:
    check(all(not v or 0 <= D(v) <= 20 for v in r[2:5]))
    check((not r[4] and not all(r[2:4])) or (r[4] and D(final(r)) == D(r[4])))
check(sum(bool(r[4]) for r in notes) == 165)
slots = data[4]
check(all(a[3] < a[4] for a in slots.values()))
for a, b in itertools.combinations(slots.values(), 2):
    if a[2] == b[2] and max(a[3], b[3]) < min(a[4], b[4]):
        check(a[5] != b[5] and a[0] != b[0])
alerts = [
    ["Épreuve", "Date", "Heure", "Horaire hebdomadaire", "Disponibilité à vérifier"]
]
for k in (5, 6):
    for l, r in data[k].items():
        check(modules[r[1]] == r[0])
        for i, a in slots.items():
            if (
                date.fromisoformat(r[2]).weekday()
                != [
                    "Lundi",
                    "Mardi",
                    "Mercredi",
                    "Jeudi",
                    "Vendredi",
                    "Samedi",
                    "Dimanche",
                ].index(a[2])
                or not a[3] <= r[3] < a[4]
            ):
                continue
            risks = [
                v
                for v, ok in (
                    (a[5], a[5] == r[4]),
                    (a[0], a[0] in r[5]),
                    (r[0], a[1].startswith(r[0] + "-")),
                )
                if ok
            ]
            if risks:
                alerts.append(
                    [
                        files[k - 1].stem + " L" + str(l),
                        r[2],
                        r[3],
                        "L" + str(i) + " " + a[1],
                        ", ".join(risks),
                    ]
                )
summary.append(["Total", *[sum(r[i] for r in summary[1:]) for i in range(1, 6)]])
for n, t in [
    ("Decisions_41", journal),
    ("Exclusions", excluded),
    ("Vigilance", alerts),
    ("Synthese", summary),
]:
    write(n + ".csv", t)


def table(rows):
    return (
        "<table>"
        + "".join(
            "<tr>"
            + "".join("<td>" + html.escape(str(v)) + "</td>" for v in row)
            + "</tr>"
            for row in rows
        )
        + "</table>"
    )


doc = (
    """<!doctype html><html lang=fr><meta charset=utf-8><title>ENSIASD • Nettoyage final</title>
<style>body{font:16px/1.55 system-ui;color:#153047;max-width:1140px;margin:3% auto;padding:16px}table{border-collapse:collapse;width:100%;font-size:14px}td{padding:9px;border-bottom:1px solid #dae3eb}tr:nth-child(even){background:#edf5f3}tr:first-child{background:#14455a;color:white}summary,h2{color:#08675c;font-weight:bold}summary{cursor:pointer;padding:16px}details{overflow:auto;border:1px solid #d6e1e6;margin:12px 0}header{background:#10334c;color:white;padding:24px;border-radius:14px}</style>
<header>ENSIASD TAROUDANT · ÉTAPE 5.2<h1>283 lignes retenues sur 289</h1>41 décisions traitées • 4 copies exactes et 2 autres lignes isolées • aucune écriture Odoo</header>
<p>Lot de démonstration. Les hypothèses sont marquées Démo. Les six lignes incomplètes conservent les champs fiables. Ne pas envoyer d’invitations aux adresses déduites, publier les notes provisoires ou importer ces fichiers sans rapprochement.</p>"""
    + table(summary)
    + """
<h2>Notes</h2>170 couples étudiant-module distincts. 157 calculs vérifiés sans hypothèse sur le couple, 8 finales provisoires et 5 finales vides (dont une absence). Les lignes 22, 68 et 112 restent des propositions d’attribution. Les lignes 117 à 121 dépendent de la filière proposée pour l’étudiante L25.
<h2>Calendrier</h2>Aucun chevauchement de salle ou de professeur entre les 40 créneaux hebdomadaires. Le tableau vérifie le début des épreuves si les cours ont lieu cette semaine-là. Les durées des épreuves et les semaines enseignées ne sont pas précisées. Vérifier aussi le fuseau et les événements Odoo avant import."""
    + table(alerts)
)
for title, t in [("Les 41 décisions", journal), ("Les six lignes isolées", excluded)]:
    doc += "<details><summary>" + title + "</summary>" + table(t) + "</details>"
doc += "<p>Reproduction locale avec Python et openpyxl. Exécuter nettoyage.py sur les originaux, puis finaliser.py. CSV UTF-8, séparateur point-virgule, décimales avec point. Conserver ce dossier privé.</p></html>"
(out / "Bilan.html").write_text(doc, encoding="utf8")
with zipfile.ZipFile(base / "Nettoyage-final.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for f in [
        Path(__file__),
        base / "nettoyage.py",
        *sorted(src.glob("*.csv")),
        *sorted(out.glob("*.csv")),
        out / "Bilan.html",
    ]:
        z.write(f, f.relative_to(base))
print(summary[-1], Counter(r[-1] for r in notes), alerts)
