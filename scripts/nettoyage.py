"""Préparation hors ligne ENSIASD. Python 3 + openpyxl."""

import csv
import hashlib
import html
import itertools
import re
import sys
import zipfile
from collections import Counter
from datetime import datetime
from pathlib import Path

from openpyxl import load_workbook

src = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / "Downloads/ERP"
out = Path(__file__).resolve().parent
dest = out / "Preparation"
dest.mkdir(exist_ok=True)
files = [next(src.glob(str(k) + "_*.xlsx")) for k in range(8)]


def fingerprint():
    return [hashlib.sha256(f.read_bytes()).hexdigest() for f in files]


initial = fingerprint()


def read(f):
    book = load_workbook(f, read_only=True, data_only=True)
    rows = list(book.active.values)
    book.close()
    return rows


X = list(map(read, files))
assert [len(a) - 1 for a in X] == [64, 36, 9, 11, 41, 10, 11, 171], (
    "Lot différent : revoir les règles de passation"
)
J = {(int(f[0]), l): (i, t) for i, f, l, col, t, d in X[0][1:]}
assert len(J) == 64 and J[1, 16][0] == 9 and X[1][15][3] == "08/06/2002"


def save(name, rows):
    with (dest / name).open("w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f, delimiter=";").writerows(rows)


def fil(v):
    s = (v or "").lower()
    return (
        "MGSI"
        if s.startswith(("management", "mgsi"))
        else "SDBDIA"
        if s.startswith(("sciences", "sdbdia"))
        else v
    )


def clock(v):
    return datetime.strptime(
        v.replace("h", ":") + ("00" if v.endswith("h") else ""), "%H:%M"
    ).strftime("%H:%M")


def date(v):
    v = (
        v.replace(" févr. ", "/02/")
        .replace(" nov. ", "/11/")
        .replace(" janv. ", "/01/")
        .replace("-", "/")
    )
    fmt = (
        "%Y/%m/%d"
        if len(v.split("/")[0]) == 4
        else "%d/%m/%y"
        if len(v.split("/")[-1]) == 2
        else "%d/%m/%Y"
    )
    return datetime.strptime(v, fmt).date()


def phone(v):
    n = re.sub(r"\D", "", v or "")
    n = re.sub(r"^(00212|212|0)", "", n)
    return "+212" + n if re.fullmatch("[567][0-9]{8}", n) else None


modules = {a[0] for a in X[3][1:]}
students = {a[0]: fil(a[-1]) for a in X[1][1:]}
rooms = (
    {f"Salle {n}" for n in range(1, 16)}
    | {f"Salle {n} INFO" for n in range(1, 7)}
    | {f"Amphi {n}" for n in range(1, 4)}
)
log = [["Fichier", "Ligne", "Champ", "Avant", "Après", "Journal"]]
review = [["Fichier", "Ligne", "État", "Décision à prendre", "Journal"]]
trace = [["N°", "Fichier", "Ligne", "Anomalie", "État", "Détail"]]
summary = []
for k in range(1, 8):
    name = files[k].stem
    records = {}
    keys = {}
    for l, raw in enumerate(X[k][1:], 2):
        r = [v.strip() if isinstance(v, str) else v for v in raw]
        issues = []
        if k in (1, 2):
            r[1] = r[1].upper()
            i = 4 if k == 1 else 3
            if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", r[i] or ""):
                issues.append("Courriel absent ou invalide")
            p = phone(r[i + 1])
            if p:
                r[i + 1] = p
            else:
                issues.append("Téléphone incomplet")
            if k == 1:
                r[6] = fil(r[6])
                if not r[6]:
                    issues.append(
                        "Filière à confirmer. Les cinq notes suggèrent SDBDIA"
                    )
                if l == 16:
                    issues.append(
                        "Date ambiguë. Confirmer le format américain indiqué au journal"
                    )
                else:
                    try:
                        r[3] = date(r[3]).isoformat()
                    except ValueError:
                        issues.append("Date impossible")
            else:
                if not r[5]:
                    issues.append("Confirmer le rôle de surveillance sans cours")
                for m in (r[5] or "").split(", "):
                    if m and m not in modules:
                        issues.append("Affectation inconnue " + m)
        elif k == 3:
            r[2] = fil(r[2])
            r[4] = int(str(r[4]).rstrip("h"))
            if not r[3]:
                issues.append("Semestre manquant")
        elif k == 4:
            r[2] = r[2].capitalize()
            r[3], r[4] = clock(r[3]), clock(r[4])
            if r[3] >= r[4]:
                issues.append("Fin avant début")
            if "Ouasam" in r[0] or "LAASAM" in r[0]:
                issues.append("Vérifier le nom du professeur")
            r[5] = next((s for s in rooms if s.lower() == str(r[5]).lower()), r[5])
            if r[5] not in rooms:
                issues.append("Salle inconnue ou absente")
        elif k in (5, 6):
            r[0] = fil(r[0])
            r[1] = r[1].replace(" ", "-")
            if not r[1].startswith(r[0] + "-"):
                issues.append("Filière incompatible")
            d = date(r[2])
            if d.weekday() == 6:
                issues.append("Confirmer le dimanche")
            r[2], r[3] = d.isoformat(), clock(r[3])
            if r[4] not in rooms:
                issues.append("Salle à compléter")
            if not r[5] or "BOUJERFAOUY" in r[5]:
                issues.append("Surveillants à vérifier")
        else:
            r[1] = r[1].upper()
            if r[0] not in students:
                issues.append("CNE inconnu")
            elif not students[r[0]]:
                issues.append("Filière manquante dans Étudiants L25")
            elif r[1] in modules and not r[1].startswith(students[r[0]] + "-"):
                issues.append("Filière incompatible")
            for j in (2, 3, 4):
                if isinstance(r[j], str) and re.fullmatch(r"\d+,\d+", r[j]):
                    r[j] = float(r[j].replace(",", "."))
            if not all(isinstance(v, (float, int)) for v in r[2:]):
                issues.append("Note absente ou non numérique")
            elif not all(0 <= v <= 20 for v in r[2:]):
                issues.append("Note hors barème")
            else:
                expected = 0.4 * r[2] + 0.6 * r[3]
                if abs(expected - r[4]) > 0.005:
                    issues.append(
                        f"Calcul 40/60 : {expected:.2f} attendu, {r[4]} saisi. Vérifier la source"
                    )
        if k >= 4 and r[1] not in modules:
            issues.append("Module inconnu " + r[1])
        key = r[0] if k <= 3 else tuple(r[:2]) if k == 7 else tuple(r)
        copy = False
        if key in keys:
            prev = keys[key]
            copy = raw == X[k][prev - 1]
            issues.append(
                ("Copie exacte de L" if copy else "Identité à rapprocher de L")
                + str(prev)
            )
            if not copy:
                records[prev][1].append("Vérifier avec L" + str(l))
        else:
            keys[key] = l
        records[l] = (r, issues, copy)
    if k == 4:
        for i, j in itertools.combinations(records, 2):
            a, b = records[i][0], records[j][0]
            if (
                a[2] == b[2]
                and a[5] == b[5]
                and a[5]
                and max(a[3], b[3]) < min(a[4], b[4])
            ):
                for u, v in ((i, j), (j, i)):
                    records[u][1].append("Conflit de salle avec L" + str(v))
    table = [["Ligne Excel", "État", "Motif", *X[k][0]]]
    for l, (r, issues, copy) in records.items():
        state = "Copie" if copy else "À vérifier" if issues else "Préparée"
        n, t = J.get((k, l), ("", ""))
        reason = " · ".join(issues)
        fields = []
        for col, a, b in zip(X[k][0], X[k][l - 1], r):
            if a != b:
                fields.append(col)
                log.append([name, l, col, a, b, n])
        if issues:
            review.append([name, l, state, reason, n])
        if n:
            trace.append([n, name, l, t, state, reason or ", ".join(fields)])
        table.append([l, state, reason, *r])
    save(name + ".csv", table)
    counts = Counter(a[1] for a in table[1:])
    summary.append(
        [name, len(records), counts["Préparée"], counts["À vérifier"], counts["Copie"]]
    )
assert len(trace) == 65 and initial == fingerprint() and summary[-1][2:] == [154, 16, 1]
for file, rows in [("Corrections", log), ("Arbitrages", review), ("Journal_64", trace)]:
    save(file + ".csv", rows)
totals = ["Total", *[sum(col) for col in list(zip(*summary))[1:]]]
print(summary, totals, len(log) - 1)


def grid(rows):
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


doc = """<!doctype html><html lang=fr><meta charset=utf-8><title>Préparation Excel · ENSIASD</title>
<style>body{font:16px/1.45 system-ui;color:#173550;margin:4% auto;max-width:1060px;padding:12px}table{border-collapse:collapse;width:100%}td{padding:8px;border-bottom:1px solid #ddd}tr:nth-child(even){background:#edf6f5}tr:first-child{background:#134260;color:white}h2,summary{color:#09675d}summary{cursor:pointer;padding:14px;font-weight:bold}details{margin:12px 0;border:1px solid #d4dedd}</style>
<b>ENSIASD · MIGRATION 5.2</b><h1>Préparation des données Excel</h1>
<p>Les sept CSV conservent toutes les lignes et leur numéro d’origine. Filtrer sur « Préparée » pour la revue. Ce statut indique que les contrôles Excel passent. Le rapprochement Odoo reste nécessaire avant import.</p>"""
doc += grid(
    [
        ["Classeur", "Lignes", "Préparées", "À vérifier", "Copies exactes"],
        *summary,
        totals,
    ]
)
doc += "<h2>Exemples de normalisation</h2>" + grid(
    [log[0]]
    + [
        r
        for r in log[1:]
        if r[-1] in (28, 32, 43, 45, 57, 62)
        and r[2]
        in ("Volume horaire", "Heure début", "Heure", "Module", "Note contrôle")
    ]
)
doc += "<p>Notes L102 reste en attente après conversion. Les calculs 40/60 sont des contrôles, aucune note finale n’a été remplacée. Les dates à deux chiffres sont interprétées dans les années 2000. Les téléphones valides suivent le format +212. Les fichiers CSV utilisent le point décimal et le séparateur point-virgule.</p>"
doc += "<p>Avant import, rapprocher les comptes et les cours existants, vérifier les dates des évaluations et le décalage horaire. Les CSV contiennent des données personnelles. Conserver le dossier localement.</p>"
for title, rows in [
    ("Décisions à prendre et copies isolées", review),
    ("Suivi des 64 signalements", trace),
    ("Historique des transformations", log),
]:
    doc += (
        f"<details><summary>{title} ({len(rows) - 1})</summary>"
        + grid(rows)
        + "</details>"
    )
(out / "Bilan-nettoyage.html").write_text(doc + "</html>", encoding="utf8")
with zipfile.ZipFile(out / "Preparation-ERP.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for f in [
        Path(__file__),
        out / "Bilan-nettoyage.html",
        *sorted(dest.glob("*.csv")),
    ]:
        z.write(f, f.relative_to(out))
