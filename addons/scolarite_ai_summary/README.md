# Fiches de révision dans Odoo

Le professeur ouvre Scolarité ENSIASD puis Modules et vérifie les extraits du PDF. L’étudiant retrouve ses fiches dans /my/resumes. Le module contrôle l’inscription au cours et la filière. Les pages /my/notes sont fournies par ensiasd_scolarite.

engine.py lit les PDF texte de 12 Mo et 150 pages maximum. TF-IDF et TextRank retiennent jusqu’à six passages. gemini.py vérifie les extraits et en transmet au maximum 3 500 caractères à Gemini 3.1 Flash-Lite sur demande. N’utiliser que des contenus autorisés. Une référence de page valide ne garantit pas une interprétation exacte.

Les générations sont limitées aux bases Projet_erp et ensiasd_final_rehearsal_01. La liste REVIEWED_PDFS dans models.py associe les identifiants des supports et des cours à leurs empreintes. Sur un autre jeu de données, vérifier les documents et les correspondances avant d’adapter cette liste. La base restaurée et les PDF ne sont pas distribués ici.

Le bouton administrateur Tester l’API utilise un exemple fictif et consomme une requête. Son résultat reste valable cinq minutes. En cas de quota épuisé, consulter les extraits ou les fiches déjà enregistrées. Le déploiement sur un autre poste nécessite un nouveau test.
