"""Contrôles hors ligne du code livré et des compteurs de migration."""
from pathlib import Path
from xml.etree import ElementTree
import ast, json, hashlib
root = Path(__file__).resolve().parents[1]
def check(condition, message):
    if not condition:
        raise ValueError(message)
for folder in ('addons', 'scripts', 'windows'):
    for p in (root/folder).rglob('*.py'):
        ast.parse(p.read_text(encoding='utf-8-sig'), filename=str(p))
for p in (root/'addons').rglob('*.xml'):
    ElementTree.parse(p)
inventory = json.loads((root/'windows/Fix_Odoo/files.json').read_text())
for name, digest in inventory.items():
    check(hashlib.sha256((root/'addons'/name).read_bytes()).hexdigest()==digest, name)
first, second = (row[1] for row in json.loads((root/'docs/import.json').read_text()))
check(first['totals']==second['totals'] and not second['created'], 'second passage')
check(first['totals']['grade']==sum(second['grades'].values())==170, 'notes')
check(first['created']['partner']==32 and first['totals']['student']==34, 'effectifs')
print('OK - Python, XML, %d fichiers des modules et deux passages de migration' % len(inventory))
