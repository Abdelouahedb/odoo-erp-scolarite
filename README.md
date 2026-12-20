# Gestion de la scolarité à l’ENSIASD Taroudant

Projet de fin de module ERP, filière MGSI, année 2026–2027. Réalisé par Nada Nassraoui, Abdelouahed Boudrari et Mustapha Ablade.

Les enseignants saisissent les notes dans Odoo 19 et les étudiants consultent leurs résultats après validation. Depuis le même portail, ils peuvent réviser un cours à partir de passages du PDF ou demander une fiche avec questions corrigées à Gemini.

## Découvrir le projet

| Parcours | Fonctionnement | Code |
| --- | --- | --- |
| Scolarité | Inscriptions, cours, horaires, examens et validation des notes | [ensiasd_scolarite](addons/ensiasd_scolarite) |
| Portail étudiant | Relevé individuel sur `/my/notes` et fiches sur `/my/resumes` | [Notes](addons/ensiasd_scolarite/portal.py) · [Fiches](addons/scolarite_ai_summary/portal.py) |
| Révision | Sélection locale par TextRank, génération facultative avec Gemini et références aux pages | [scolarite_ai_summary](addons/scolarite_ai_summary) |
| Migration | Nettoyage des classeurs, contrôles et import par l’ORM Odoo | [Guide de migration](docs/migration.md) |

## Installation et démonstration

Suivre le [guide d’installation](docs/installation.md) pour une base neuve ou une copie de la démonstration Windows. Les données nominatives, la base et les clés sont exclues du dépôt. Installer les modules seuls ne crée donc pas les dossiers étudiants.

Pour suivre le parcours de démonstration sur la base restaurée, ouvrir **Scolarité ENSIASD → Modules → MGSI-M234**. Vérifier les 17 dossiers du groupe, puis utiliser un compte étudiant pour consulter le relevé et les extraits du cours ERP.

## Vérifier les résultats

Le [journal des deux imports](docs/import.json) indique 34 étudiants, 9 professeurs, 10 modules, 40 créneaux et 20 évaluations. Sur 170 notes, 157 sont vérifiées, 8 à confirmer, 4 en attente et une correspond à une absence. Le second passage n’a créé aucun enregistrement.

Depuis la racine du dépôt, avec Python 3.10 ou plus récent, lancer le contrôle hors ligne sans clé ni serveur Odoo.

~~~console
python scripts/verifier.py
~~~

Pour exécuter les tests des PDF et du programme d’installation dans un environnement Python isolé, utiliser les commandes suivantes.

~~~console
python -m pip install -r requirements-test.txt
python -m unittest discover -s scripts -p "test_*.py" -v
~~~

Les réponses HTTP sont simulées. Les [essais des droits](scripts/Migration/test_roles.py) nécessitent le shell Odoo et le lot pédagogique. Ils sont décrits dans le [guide de migration](docs/migration.md).
