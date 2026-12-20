"""Contrôles hors ligne du code livré et des compteurs de migration."""

import ast
import hashlib
import json
import re
from pathlib import Path
from xml.etree import ElementTree

root = Path(__file__).resolve().parents[1]


def check(condition, message):
    if not condition:
        raise ValueError(message)


for folder in ("addons", "scripts", "windows"):
    for p in (root / folder).rglob("*.py"):
        ast.parse(p.read_text(encoding="utf-8-sig"), filename=str(p))
for p in (root / "addons").rglob("*.xml"):
    ElementTree.parse(p)
inventory = json.loads((root / "windows/Fix_Odoo/files.json").read_text())
for doc in root.rglob("*.md"):
    if doc.relative_to(root).parts[0] not in {"README.md", "docs", "addons"}:
        continue
    for link in re.findall(r"\]\(([^)]+)\)", doc.read_text(encoding="utf-8-sig")):
        if not link.startswith(("https://", "http://", "#")):
            check(
                (doc.parent / link.split("#")[0]).exists(),
                f"Lien absent dans {doc.name} : {link}",
            )
for manifest in (root / "addons").glob("*/__manifest__.py"):
    metadata = ast.literal_eval(manifest.read_text(encoding="utf-8-sig"))
    for filename in ["__manifest__.py", "__init__.py", *metadata.get("data", [])]:
        check(
            f"{manifest.parent.name}/{filename}" in inventory,
            f"Fichier absent du lot : {filename}",
        )
for name, digest in inventory.items():
    check(
        hashlib.sha256((root / "addons" / name).read_bytes()).hexdigest() == digest,
        name,
    )
first, second = (row[1] for row in json.loads((root / "docs/import.json").read_text()))
check(
    first["grades"]
    == second["grades"]
    == {"checked": 157, "pending": 4, "review": 8, "absent": 1},
    "états des notes",
)
check(first["totals"] == second["totals"] and not second["created"], "second passage")
check(
    first["grades"]
    == second["grades"]
    == {"checked": 157, "pending": 4, "review": 8, "absent": 1},
    "états des notes",
)
check(first["totals"]["grade"] == sum(second["grades"].values()) == 170, "notes")
check(
    first["created"]["partner"] == 32 and first["totals"]["student"] == 34, "effectifs"
)
print(
    "OK - Python, XML, %d fichiers des modules et deux passages de migration"
    % len(inventory)
)
