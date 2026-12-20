# Installation sur Odoo 19

Le projet a été testé sur Windows avec Odoo 19.0.20260920 et PostgreSQL 17. Sauvegarder la base, le filestore et la configuration avant toute intervention. Utiliser un environnement de démonstration isolé.

## Avec la sauvegarde du trinôme

1. Extraire le dépôt entier. Le programme vérifie les fichiers du dossier `addons` avant de les copier.
2. Sur une installation standard où le service `odoo-server-19.0` fonctionne, lancer [Installer.cmd](../windows/Fix_Odoo/Installer.cmd) en administrateur. Il peut installer des dépendances PDF manquantes, sauvegarde `odoo.conf` et redémarre le service pour toutes les bases. Fermer les travaux en cours au préalable.
3. Si la base existe déjà, la conserver. Sinon, restaurer la sauvegarde pédagogique fournie séparément sur une installation isolée sous le nom `Projet_erp`. Ne jamais remplacer une base du même nom.
4. Vérifier que **Scolarité ENSIASD → Étudiants** affiche les dossiers. La sauvegarde contient déjà les modules installés et les résultats de migration. Ne pas relancer l’import.

Le démarrage du service ne suffit pas à prouver que la base est utilisable. Vérifier également la liste des cours et le relevé d’un compte portail. Si nécessaire, restaurer la sauvegarde de configuration créée par le programme puis redémarrer le service.

## Avec une base neuve

Ajouter le chemin absolu du dossier `addons` du dépôt à la ligne `addons_path` de la configuration Odoo, sans supprimer les chemins existants. Vérifier la présence de pdfminer.six, PyPDF2 et requests dans le Python du serveur. Redémarrer Odoo, actualiser la liste des applications en mode développeur puis retirer le filtre Applications. Installer successivement `ensiasd_scolarite` et `scolarite_ai_summary`.

Cette option permet d’examiner les modèles et les vues. Les contrôles de migration attendent des salles, des responsables et des cours déjà configurés et ne conviennent pas à une base vide.

## Activer Gemini sur Windows

Les extraits locaux fonctionnent sans clé. Pour générer de nouvelles fiches sur la démonstration, vérifier que pywin32 est installé et lancer [Configurer-Gemini-V3.cmd](../windows/GeminiV3/Configurer-Gemini-V3.cmd). La clé personnelle est saisie dans un champ masqué et conservée hors du dépôt sous forme chiffrée. Tester l’API depuis une fiche de module avec le rôle administrateur. Ce test consomme une requête.

Consulter les [restrictions sur les bases et les PDF approuvés](../addons/scolarite_ai_summary/README.md). Ne transmettre que des extraits autorisés. Les références de page ne garantissent pas la fidélité d’une synthèse.

## Incidents courants

| Symptôme | Vérification |
| --- | --- |
| Odoo signale `KeyError: ens.student` | Vérifier le fichier de configuration utilisé par le service et le chemin des deux modules. Redémarrer le service après correction. |
| La saisie Gemini reste à zéro caractère | Copier la clé sur le poste cible puis la coller dans le champ masqué. Ne pas l’envoyer par messagerie. |
| Le cours ne propose aucun résumé | Vérifier la publication du support, la filière, l’inscription et la correspondance de l’empreinte du PDF. |
| Quota Gemini dépassé | Consulter les passages locaux ou une fiche déjà enregistrée. |

## Environnement Docker facultatif

Le fichier Compose initial est conservé pour les essais locaux. Ce profil PostgreSQL 16 reste distinct de la démonstration Windows. Copier `.env.example` vers `.env` et définir POSTGRES_PASSWORD avant le premier démarrage. Le port 8069 doit être libre. L’accès est limité à la machine locale. Ce profil n’a pas été validé avec la sauvegarde et ne prend pas en charge la configuration DPAPI de Windows.
