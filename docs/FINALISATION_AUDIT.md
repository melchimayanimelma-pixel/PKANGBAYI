# Audit de finalisation — PKANGBAYI

Mise à jour : 1er janvier 2027
Branche : `develop`
HEAD de référence lors de cette révision : `81b26cbbc1101e95c933f0ec20e4990ca42b0593`

Ce rapport distingue le code présent des fonctions effectivement testées. Il ne constitue pas une certification juridique ou de sécurité.

## 1. Socle et fonctions présentes

- Application Windows Python/PySide2 avec SQLite, migrations numérotées, tests Pytest et workflows Windows.
- Authentification Argon2, comptes limités aux rôles greffier et greffier principal.
- Tableau de bord, répertoire des personnes, création de dossier individuel et registre d'écrou.
- Flux métier d'admission contrôlé : titre confirmé, document source vérifié, autorité d'admission consignée, transaction et audit.
- Services de documents chiffrés AES-GCM avec clé protégée par DPAPI.
- Écrans de gestion des titres, vérification et consultation des documents, dossiers pénaux, index documentaire et paramètres d'établissement.
- Le chargement des métadonnées dans l'écran Documents est conditionné par les permissions `document.view` ou `document.verify`; la sélection des personnes à rattacher est chargée uniquement pour `document.register`.
- Les documents médicaux disposent de permissions distinctes d'enregistrement, consultation et vérification ; les services appliquent ces contrôles, pas seulement l'interface.
- Un écran dédié permet d'importer des références d'affaires judiciaires historiques.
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
- l'importation des affaires judiciaires historiques et leur rattachement exact aux dossiers individuels est implémentée ; les décisions, titres, documents source et anciennes inscriptions au registre restent à traiter séparément ;
- les fichiers source contenant des erreurs doivent être corrigés avant confirmation ; l'import n'accepte pas encore un lot partiellement valide avec un rapport ligne par ligne complet ;
- l'import judiciaire exige les champs obligatoires, lie uniquement par référence exacte du dossier individuel, conserve les colonnes source non mappées, détecte les doublons et annule tout le lot si une référence est inconnue ;
- les affaires importées sont marquées `imported_unverified` ; aucun titre, décision, admission, écrou ou libération n'est créé automatiquement ;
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

- Commit `991e34951188742c7e1fd8f3db02bb42a2ff6b8e` : workflow CI Windows réussi (run `52980519952`), avec **53 tests passés**.
- Même commit : workflow de compilation Windows Qt 5 réussi (run `52980519924`). Le workflow a exécuté les tests, construit l'application et l'installateur, installé silencieusement ce dernier sur le runner Windows, puis vérifié le chargement de `QApplication` et `QWidget` (`OK Qt 5.15.2 QApplication QWidget`).
- Installateur publié par ce workflow : version de développement `pkangbayi-build-0.1.1-140`, fichier `PKANGBAYI-Setup-0.1.1.exe` (taille à confirmer depuis la page de release). Cette vérification a été faite sur un runner Windows GitHub ; elle ne prouve pas à elle seule le fonctionnement sur un poste réel Windows 10 version 1607.
- Les workflows démontrent le succès des tests automatisés et du test d'installation/chargement Qt. Ils ne remplacent pas les essais fonctionnels métier, la validation juridique, ni les essais DPAPI/USB sur matériel réel.

Le dernier installateur est une version de développement, pas une version finale certifiée.

## 5. Travaux encore nécessaires avant déclaration de finalisation

1. Maintenir les workflows verts sur chaque nouveau HEAD et corriger chaque échec.
2. Tester l'importation avec de vrais fichiers de test fictifs .xlsx, .xls, CSV, .mdb et .accdb, y compris la présence/absence du pilote ACE.
3. Étendre l'importation aux décisions et données historiques de registre, avec pièces source et vérification humaine ; l'import des références d'affaires est déjà présent, mais ne confirme aucune donnée juridique.
4. Tester sauvegarde/restauration réelle Windows DPAPI sur un autre compte/profil et un autre ordinateur autorisé ; tester coupure, intégrité, volumes importants et retour arrière.
5. Compléter l'ouverture/consultation des documents, politique d'archivage et suppression contrôlée conforme aux règles de conservation.
6. Compléter les rapports, impressions réglementaires, correspondances, transferts et archives après validation juridique.
7. Étendre les tests UI/flux de bout en bout et les tests de permissions à tous les écrans. La CI actuelle ne prouve pas encore les interactions réelles de l'interface.
8. Tester installation propre, mise à niveau, données préexistantes et fonctionnement réel sur Windows 10 version 1607.
9. Publier une version de développement après validation du build ; ne déclarer une version finale qu'après les essais métier, juridiques, DPAPI/USB et Windows 10 version 1607.

## 6. Protection spécifique des documents médicaux

- Trois permissions distinctes sont ajoutées : `document.medical.register`, `document.medical.view` et `document.medical.verify`.
- Les rôles par défaut n'accordent ces permissions qu'au greffier principal. Le greffier conserve les permissions documentaires ordinaires, sans accès aux pièces médicales.
- Le contrôle est effectué dans les services d'enregistrement, de consultation et de vérification, et les métadonnées médicales sont masquées dans la liste des documents pour les comptes non autorisés.
- Les catégories de document sont maintenant choisies dans une liste contrôlée, avec une catégorie médicale dédiée. Les catégories médicales reconnues sont protégées automatiquement.
- Les anciennes bases existantes doivent recevoir les nouvelles permissions par une migration ; le test d'idempotence de l'initialisation des rôles couvre également ce scénario.
- Cette séparation est une mesure technique de confidentialité, pas une validation juridique définitive de la politique d'accès aux dossiers médicaux.

## 7. Règles de protection

- Ne jamais utiliser de véritables données de détenus dans les tests.
- Ne jamais modifier les fichiers Excel ou Access sources.
- Ne jamais écraser silencieusement des données locales lors d'un import.
- Ne jamais déclencher automatiquement une libération ou une autre décision judiciaire/administrative.
- Ne jamais supprimer une base ou sauvegarde existante sans procédure vérifiée.
- Toute fonction non testée doit rester explicitement marquée comme non vérifiée.


## 8. Importation des affaires judiciaires historiques — 1er janvier 2027

- Ajout de `app/ui/judicial_case_import_dialog.py` et intégration à l'espace du greffe, visible selon la permission `judicial_case.import`.
- Le lecteur accepte les mêmes sources tabulaires que l'import existant : Excel, CSV et Access en lecture seule, sous réserve des pilotes nécessaires.
- Le rattachement d'une ligne à une personne est effectué uniquement par référence exacte du dossier individuel dans l'établissement choisi. Aucun rapprochement approximatif par nom n'est effectué.
- Les champs obligatoires sont : référence de l'affaire, juridiction, référence exacte du dossier individuel, qualité procédurale et date de rattachement.
- Les valeurs source et colonnes non mappées sont conservées dans le journal du lot. Les affaires déjà existantes ne sont pas écrasées.
- Les doublons de rattachement sont ignorés. Une référence individuelle inconnue annule toute la transaction.
- Les nouvelles affaires portent l'état `imported_unverified`. Aucune décision, aucun titre, aucune admission, aucun écrou ni aucune libération ne sont inférés.
- Tests de régression ajoutés : refus sans permission, rollback intégral lorsqu'une ligne tardive est invalide, conservation des métadonnées d'une affaire existante, rattachement d'une même affaire à plusieurs dossiers, préservation de la source et absence de création de titres/décisions/écrous.
- Résultat CI au commit `991e34951188742c7e1fd8f3db02bb42a2ff6b8e` : 53 tests passés. Les trois tests ajoutés après ce commit doivent être confirmés par la prochaine exécution CI.
- Limite : pas de test d'acceptation avec une véritable base Access d'un établissement, ni validation juridique de la signification des champs historiques.


## 8. Importation des affaires judiciaires historiques — 1er janvier 2027

- Ajout de `app/ui/judicial_case_import_dialog.py` et intégration à l'espace du greffe, visible selon la permission `judicial_case.import`.
- Le lecteur accepte les mêmes sources tabulaires que l'import existant : Excel, CSV et Access en lecture seule, sous réserve des pilotes nécessaires.
- Le rattachement est effectué uniquement par référence exacte du dossier individuel dans l'établissement sélectionné. Aucun rapprochement approximatif par nom n'est effectué.
- Champs obligatoires : référence de l'affaire, juridiction, référence exacte du dossier individuel, qualité procédurale et date de rattachement.
- Les valeurs source et colonnes non mappées sont conservées dans le journal du lot. Les affaires déjà existantes ne sont pas écrasées.
- Les doublons de rattachement sont ignorés. Une référence individuelle inconnue annule toute la transaction.
- Les nouvelles affaires portent l'état `imported_unverified`. Aucune décision, aucun titre, aucune admission, aucun écrou ni aucune libération n'est inféré.
- Cinq tests de régression supplémentaires ont été ajoutés après la baseline de 53 tests : refus sans permission, rollback après une ligne tardive invalide, non-écrasement d'une affaire existante, isolation entre établissements et réimport idempotent. Leur résultat reste en attente de la CI du HEAD courant.
- Limite : pas de test d'acceptation avec une véritable base Access d'un établissement, ni validation juridique de la signification des champs historiques.


## 9. Mise à jour — matrice de compatibilité Windows multiversion

Le cahier des charges a été élargi : PKANGBAYI vise Windows 10 x64 (à partir de 1607) et Windows 11 x64, et ne doit plus être décrit comme limité à Windows 10 1607. Windows 7 et Windows 8.1 restent à évaluer et ne sont pas annoncés comme compatibles.

Le commit de départ `561a0335405ccee9b5c958ac24534d2a40a13ac8` disposait d'une CI sur `windows-latest` et d'un packaging testé sur un runner Windows. Ces résultats ne démontrent pas le fonctionnement sur toutes les versions clientes de Windows. Une matrice CI Windows Server 2022/2025 et une matrice d'essais clients sont ajoutées séparément. Voir `docs/WINDOWS_COMPATIBILITY.md`.

Le HEAD de ce rapport doit être actualisé après validation des workflows déclenchés par le commit qui introduit cette matrice.


## 10. Registre des mouvements, incidents et classements — 1er janvier 2027

- Ajout de la migration 0005_greffe_operations.sql : table greffe_operations, index et permissions dédiées pour consulter/enregistrer mouvements, incidents et classements.
- Ajout du service app/services/greffe_operations.py : validation des dates avec fuseau, contrôle des permissions en base, vérification du dossier individuel, transaction atomique et événement d'audit append-only.
- Ajout de l'interface app/ui/greffe_operations_dialog.py et accès depuis la navigation principale.
- Les mouvements/transferts sont enregistrés comme faits déclarés avec origine, destination, référence et description. Le service ne modifie pas l'établissement, le registre d'écrou, le titre ou le statut de détention.
- Les incidents sont consignés factuellement sans qualification juridique ni mesure automatique.
- Les archives sont enregistrées comme références de classement ; aucune suppression, clôture ou destruction de document n'est déclenchée.
- Les permissions sont accordées aux seuls rôles greffier et greffier principal. Les nouveaux comptes héritent des mêmes permissions via les définitions de rôles.
- Tests ajoutés pour le transfert sans changement de statut, l'incident, le classement sans suppression, les permissions, les dates et le rollback.
- Ces fonctions constituent un registre de traçabilité ; leur conformité aux formulaires et procédures officielles doit encore être validée par le responsable juridique de l'établissement.
- Le test physique sur poste Windows et la CI du commit introduisant ces changements restent à confirmer.


## 11. Protection append-only du registre des opérations

- Migration 0006 : ajout de déclencheurs SQLite qui interdisent la modification et la suppression directe des opérations de mouvement, incident et classement.
- Test de non-régression ajouté : toute tentative UPDATE/DELETE doit être rejetée par SQLite.
- Une correction future devra utiliser une procédure explicite d'annulation/correction par nouvel événement, et non modifier l'historique initial.
