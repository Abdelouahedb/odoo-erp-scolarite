# Gestion de la scolarité de l’ENSIASD avec Odoo 19

Ce dépôt contient les deux modules déployés, les scripts de migration, les contrôles et les utilitaires Windows. Le projet porte sur deux filières, 34 étudiants et dix cours du semestre 3. Les données de démonstration, les copies PostgreSQL et les clés restent hors du dépôt.

## Installation

La démonstration utilise Odoo 19.0.20260920 sous Windows et PostgreSQL 17. Le fichier Docker Compose initial reste un environnement alternatif non validé. Le chiffrement DPAPI de Gemini nécessite Windows.

1. Sauvegarder la base et odoo.conf. Ajouter le chemin absolu du dossier addons du dépôt à addons_path, en conservant les chemins existants.
2. Vérifier dans le Python d’Odoo les bibliothèques pdfminer.six, PyPDF2, requests et, sous Windows, pywin32. Redémarrer Odoo.
3. Pour une base neuve, actualiser la liste des applications en mode développeur, retirer le filtre Applications puis installer ensiasd_scolarite et scolarite_ai_summary. Les données ne sont pas créées par cette installation.
4. Pour la sauvegarde pédagogique, les deux modules sont déjà déclarés installés. Restaurer une copie isolée après avoir chargé le code. Le lanceur windows/Fix_Odoo/Installer.cmd peut configurer le service Windows standard odoo-server-19.0 pour cette copie. Extraire tout le dépôt avant de le lancer. Il peut installer des dépendances manquantes et redémarre le service pour toutes les bases.
5. Pour une démonstration autorisée, exécuter windows/GeminiV3/Configurer-Gemini-V3.cmd avec une clé personnelle. La saisie est masquée. Le fichier chiffré reste sur le poste. Sans clé, utiliser les extraits locaux. Vérifier les limites dans [la documentation IA](addons/scolarite_ai_summary/README.md).

## Reproduire les contrôles

Depuis la racine, lancer avec Python 3.10 ou supérieur la commande suivante. Ce contrôle fonctionne hors ligne, sans PostgreSQL ni clé.

    python scripts/verifier.py

Le [journal de migration réduit aux compteurs](docs/import.json) contient les deux exécutions du 19 décembre 2026. La première a créé 170 notes. La seconde n’a créé aucun enregistrement. Les 157 notes vérifiées sont publiables. Huit restent à confirmer, quatre sont en attente et une correspond à une absence.

## Migration du lot pédagogique

Les scripts ciblent les sept classeurs du projet et leur journal numérotés de 0 à 7. Les fichiers originaux et les corrections nominatives doivent être obtenus séparément auprès de l’équipe autorisée. Installer openpyxl pour cette étape.

    python scripts/nettoyage.py "chemin/vers/les/classeurs"

Copier scripts/corrections.example.json vers scripts/corrections.local.json puis renseigner les neuf champs privés. Dans l’ordre, les décisions concernent les courriels étudiants L7, L14 et L18, le courriel professeur L9, les enseignants des horaires L8 et L30, les surveillants du contrôle L10 et de l’examen L8, puis le CNE de la note L22. Les valeurs déduites demandent validation.

    python scripts/finaliser.py

Le dossier scripts/Nettoyage-final contient le bilan et les CSV. Les sept empreintes doivent correspondre à scripts/Migration/empreintes.txt. Les scripts Odoo supposent que les contacts, salles, comptes, enseignants responsables et cours eLearning du jeu initial existent. Une base vierge ne convient pas.

Sur la copie neutralisée ensiasd_final_rehearsal_01, définir ENS_DIR sur le chemin absolu de scripts/Migration, laisser ENS_MODE et ENS_ROLES non définis et lancer le shell Odoo avec cette base. Pour simuler la migration sans validation de la transaction, exécuter dans le shell :

    import os, runpy
    runpy.run_path(os.path.join(os.environ["ENS_DIR"], "import_test.py"), init_globals={"env": env})

Sur une copie déjà migrée, utiliser test_roles.py de la même façon. Les modifications de notes effectuées par les tests sont annulées. Le scénario vérifie notamment les accès de huit enseignants et de deux étudiants, les notes hors limites et la validation après modification. Les résultats ne démontrent pas une mise en production ni la disponibilité permanente du service Gemini.

## Tests de la fonction de résumé

Avec Python d’Odoo, exécuter `python scripts/test_resume.py -v`. Cinq tests couvrent un fichier invalide, une page sans texte, une clé absente, un quota dépassé et une référence de page incorrecte. Les réponses HTTP sont simulées. Aucun appel à Gemini ni aucune clé réelle ne sont nécessaires.
