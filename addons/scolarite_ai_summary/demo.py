"""Synthetic PDF for the isolated student demo."""
from io import BytesIO
from threading import Lock
from time import monotonic
from reportlab.pdfgen.canvas import Canvas
from . import engine, gemini

DB = 'ensiasd_final_rehearsal_01'
_lock = Lock()
_answer = None
_retry_at = 0

def pdf():
    buf = BytesIO()
    doc = Canvas(buf, invariant=1)
    doc.setTitle('Gestion des stocks dans un ERP')
    doc.setFont('Helvetica-Bold', 19)
    doc.drawString(48, 760, 'Gestion des stocks dans un ERP')
    doc.setFont('Helvetica', 11)
    for i, line in enumerate([
        'Un ERP centralise les données des achats, des ventes et des stocks dans une base commune.',
        'La validation de la réception augmente le stock physique du produit dans le dépôt.',
        'Une réservation réduit la quantité disponible sans modifier le stock physique.',
        'La validation de la livraison diminue le stock physique et libère la réservation associée.',
        'Un dépôt contient 40 unités et une commande réserve 12 unités pour un client.',
        'La quantité disponible passe donc à 28 unités avant la livraison de la commande.',
        'Le seuil de réapprovisionnement permet de détecter un risque de rupture de stock.',
        'Une règle peut proposer un achat lorsque le stock prévu descend sous le seuil défini.',
    ]):
        doc.drawString(48, 700-i*34, line)
    doc.save()
    return buf.getvalue()

def summary():
    global _answer, _retry_at
    with _lock:
        if _answer:
            return _answer, True
        if monotonic() < _retry_at:
            raise ValueError('Veuillez patienter une minute avant de réessayer.')
        _retry_at = monotonic() + 60
        points = engine.summarize(engine.extract(pdf()))['points']
        _answer = gemini.generate(points)
        return _answer, False
