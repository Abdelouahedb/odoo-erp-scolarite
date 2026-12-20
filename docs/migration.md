# Migration des sept classeurs

Exécuter les commandes depuis la racine du dépôt. Les scripts ciblent les sept classeurs du projet et leur journal numérotés de 0 à 7. Les fichiers originaux et les corrections nominatives doivent être obtenus séparément auprès de l’équipe autorisée. Installer openpyxl pour cette étape.

    python scripts/nettoyage.py "chemin/vers/les/classeurs"

Copier scripts/corrections.example.json vers scripts/corrections.local.json puis renseigner les neuf champs privés. Dans l’ordre, les décisions concernent les courriels étudiants L7, L14 et L18, le courriel professeur L9, les enseignants des horaires L8 et L30, les surveillants du contrôle L10 et de l’examen L8, puis le CNE de la note L22. Les valeurs déduites demandent validation.

    python scripts/finaliser.py

Le dossier scripts/Nettoyage-final contient le bilan et les CSV. Les sept empreintes doivent correspondre à scripts/Migration/empreintes.txt. Les scripts Odoo supposent que les contacts, salles, comptes, enseignants responsables et cours eLearning du jeu initial existent. Une base vierge ne convient pas.

Sur la copie neutralisée ensiasd_final_rehearsal_01, définir ENS_DIR sur le chemin absolu de scripts/Migration, laisser ENS_MODE et ENS_ROLES non définis et lancer le shell Odoo avec cette base. Pour simuler la migration sans validation de la transaction, exécuter dans le shell :

    import os, runpy
    runpy.run_path(os.path.join(os.environ["ENS_DIR"], "import_test.py"), init_globals={"env": env})

Sur une copie déjà migrée, utiliser test_roles.py de la même façon. Les modifications de notes effectuées par les tests sont annulées. Le scénario vérifie notamment les accès de huit enseignants et de deux étudiants, les notes hors limites et la validation après modification. Les résultats ne démontrent pas une mise en production ni la disponibilité permanente du service Gemini.
