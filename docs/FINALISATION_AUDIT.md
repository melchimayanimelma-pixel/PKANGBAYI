# Audit de finalisation — PKANGBAYI

Mise à jour : 31 décembre 2026
Branche : `develop`
HEAD observé lors de la mise à jour : `e219fc95c49f45d872f37aabbadc4ed6284bbaf6`

Ce rapport distingue le code présent des fonctions effectivement testées. Il ne constitue pas une certification juridique ou de sécurité.

## 1. Socle et fonctions présentes

- Application Windows Python/PySide2 avec SQLite, migrations numérotées, tests Pytest et workflows Windows.
- Authentification Argon2, comptes limités aux rôles greffier et greffier principal.
- Tableau de bord, répertoire des personnes, création de dossier individuel et registre d'écrou.
- Flux métier d'admission contrôlé : titre confirmé, document source vérifié, autorité d'admission consignée, transaction et audit.
- Services de documents chiffrés AES-GCM avec clé protégée par DPAPI.
- Écrans de gestion des titres, vérification des documents, dossiers pénaux, index documentaire et paramètres d'établissement.
- Échéances/alertes et journal de traçabilité.

## 2. Importation Excel / CSV / Access — état réel

Présent dans le code :
- assistant de sélection et prévisualisation ;
- lecture .xlsx avec openpyxl, .xls avec xlrd, CSV avec csv ;
- lecture Access .mdb/.accdb en mode lecture seule via pyodbc ;
- sélection de feuille/table, suggestions de correspondance, validation de champs ;
- import transactionnel des personnes et de leurs dossiers individuels ;
- détection des doublons exacts (nom, prénoms, date de naissance) ;
- numéros de dossier import générés si la référence source manque ;
- journal des lots et écran d'historique.

Limites non résolues :
- le pilote Microsoft Access ODBC/ACE doit être installé sur le poste et être de la même architecture que l'application ; il n'est pas livré par PKANGBAYI ;
- l'importation des affaires judiciaires, décisions, titres, documents source et anciennes inscriptions au registre n'est pas encore implémentée ;
- les fichiers source contenant des erreurs doivent être corrigés avant confirmation ; l'import n'accepte pas encore un lot partiellement valide avec un rapport ligne par ligne complet ;
- les tests CI valident les règles d'import et la base, mais pas encore une vraie base Access/Excel métier fournie par un établissement.

L'import d'une personne ne vaut jamais validation de sa situation judiciaire ou admission légale. Aucun titre, statut confirmé ou numéro d'écrou n'est créé automatiquement.

## 3. Sauvegarde / restauration — état réel

Présent dans le code :
- snapshot SQLite cohérent via l'API backup ;
- sauvegarde des fichiers chiffrés du coffre et de la clé de données ;
- chiffrement du paquet avec AES-256-GCM et clé dérivée Argon2id ;
- manifeste SHA-256, validation du contenu et contrôle SQLite ;
- re-protection DPAPI de la clé documentaire pour le compte Windows courant ;
- restauration avec staging et tentative de retour à l'état précédent en cas d'échec ;
- interface USB avec création d'une copie de sécurité avant restauration.

Limites non résolues :
- les tests automatisés injectent un fournisseur/protecteur de clé ; ils ne démontrent pas encore la restauration réelle DPAPI sous un second compte Windows ou après réinstallation ;
- un test physique sur clé USB, coupure/interruption, volume volumineux et récupération sur un autre profil Windows reste à réaliser ;
- l'application doit être fermée avant une restauration externe ; la procédure de restauration intégrée demande de fermer puis relancer PKANGBAYI après succès.

Ne perds jamais le mot de passe de sauvegarde : il n'est pas récupérable par l'application.

## 4. Vérifications CI disponibles

- Commit `88cdc1fa5a31ce485892572f1a1ee857d8f753da` : CI Windows réussie, 36 tests passés ; build/installateur Windows réussi et test Qt.
- Commit `14bab1b198feb484484990c9f42470b5c79bc8cb` : CI Windows réussie, 37 tests passés.
- Après ce commit, des modifications ont été apportées à la restauration WAL, au contrôle d'accès des titres, à l'historique des imports et à l'interface. Les workflows correspondants doivent encore être confirmés avant de publier un nouvel installateur.

Le dernier installateur précédemment publié ne contient pas les nouvelles fonctions ajoutées depuis. Ne pas le présenter comme la version finale.

## 5. Travaux encore nécessaires avant déclaration de finalisation

1. Obtenir une validation complète des workflows sur le HEAD actuel et corriger chaque échec.
2. Tester l'importation avec de vrais fichiers de test fictifs .xlsx, .xls, CSV, .mdb et .accdb, y compris la présence/absence du pilote ACE.
3. Étendre l'importation aux affaires judiciaires, décisions et données historiques de registre, sans confirmer automatiquement les titres et sans fabriquer les documents source.
4. Tester sauvegarde/restauration réelle Windows DPAPI sur un autre compte/profil et un autre ordinateur autorisé ; tester coupure, intégrité, volumes importants et retour arrière.
5. Compléter l'ouverture/consultation des documents, politique d'archivage et suppression contrôlée conforme aux règles de conservation.
6. Compléter les rapports, impressions réglementaires, correspondances, transferts et archives après validation juridique.
7. Ajouter tests UI/flux de bout en bout et tests de permissions pour tous les écrans.
8. Tester installation propre, mise à niveau, données préexistantes et fonctionnement réel sur Windows 10 version 1607.
9. Publier une nouvelle release seulement après validation du build et des tests de restauration.

## 6. Règles de protection

- Ne jamais utiliser de véritables données de détenus dans les tests.
- Ne jamais modifier les fichiers Excel ou Access sources.
- Ne jamais écraser silencieusement des données locales lors d'un import.
- Ne jamais déclencher automatiquement une libération ou une autre décision judiciaire/administrative.
- Ne jamais supprimer une base ou sauvegarde existante sans procédure vérifiée.
- Toute fonction non testée doit rester explicitement marquée comme non vérifiée.
