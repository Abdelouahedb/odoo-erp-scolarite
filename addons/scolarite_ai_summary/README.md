# scolarite_ai_summary

Module Odoo 19 : résumé de cours par IA. Squelette à écrire (étape 4 du guide).

Prévu :
- modèle `scolarite.course.material` (cours, module, fichier PDF, texte extrait, résumé, état)
- bouton « Générer le résumé » (professeur) qui appelle le modèle d'IA
- vue lecture seule du résumé pour le groupe Étudiant
- `security/ir.model.access.csv` + groupes admin / professeur / étudiant
