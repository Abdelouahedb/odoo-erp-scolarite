# ERP Scolarité ENSIASD (Odoo 19)

Projet de fin de module ERP : remplacer les fichiers Excel de la scolarité par Odoo,
avec un module personnalisé qui génère des résumés de cours par IA.

- Remise : dimanche 20 décembre 2026, 23:59 (Classroom, devoir Projets-ERP)
- Livrable : rapport PDF de 25 pages max + lien vers ce dépôt

## Lancer Odoo en local

```
docker compose up -d
```

Puis ouvrir http://localhost:8069, créer la base `scolarite`, activer le mode développeur,
Applications > Mettre à jour la liste > installer « Résumé de cours IA ».

## Arborescence

| Dossier | Contenu |
| --- | --- |
| `addons/scolarite_ai_summary/` | Module Odoo personnalisé (résumé de cours IA) |
| `data/raw/` | Les 7 fichiers Excel « sales » (avec doublons, formats incohérents, vides) |
| `data/clean/` | Fichiers nettoyés, prêts à importer |
| `data/rejects/` | Journal des lignes rejetées et corrigées (pour le rapport) |
| `scripts/` | `generate_excel.py` (crée les données), `clean_data.py` (nettoyage + mapping) |
| `docs/` | Rapport, captures d'écran, évaluation des résumés |

## Équipe

| Membre | Rôle |
| --- | --- |
| À compléter | Données et migration |
| À compléter | Module IA |
| À compléter | Paramétrage, droits, tests |
