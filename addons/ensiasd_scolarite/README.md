# Gestion pédagogique

Le cours relie une filière, un enseignant et un espace eLearning. Le modèle des notes impose une seule ligne par paire étudiant et cours. Le calcul utilise 40 % pour le contrôle et 60 % pour l’examen.

| Modèle | Fonction |
| --- | --- |
| `ens.track` | Filière et rattachement des modules |
| `ens.student` | Inscription, CNE et contact du portail |
| `ens.teacher` | Matricule et contact de l’enseignant |
| `ens.course` | Cours, responsable, semestre et contenu pédagogique |
| `ens.schedule` | Séance, salle et horaires |
| `ens.assessment` | Contrôle ou examen et surveillance |
| `ens.grade` | Notes, moyenne et état de validation |

La modification des composantes par le professeur impose une nouvelle vérification. Seules les notes vérifiées apparaissent sur `/my/notes`. Une absence ne vaut pas zéro.

Consulter les [modèles](models.py), les [règles d’accès](roles.xml), le [portail](portal.py) et les [tests des rôles](../../scripts/Migration/test_roles.py).
