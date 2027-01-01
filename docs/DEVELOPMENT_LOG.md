# Journal de développement — PKANGBAYI

## Initialisation du dépôt
- Date : 2026-12-24.
- Dépôt privé : melchimayanimelma-pixel/PKANGBAYI.
- Branche stable : main.
- Branche de travail : develop, créée à partir de main.
- README initial enrichi : objectifs, principes hors ligne, confidentialité et liens vers la documentation.
- Documentation ajoutée : CONTINUITY, PROJECT_SPEC, LEGAL_MATRIX, ARCHITECTURE, DEVELOPMENT_LOG et NEXT_STEPS.
- Dépendances initiales déclarées dans requirements.txt.
- Pipeline GitHub Actions Windows ajouté : installation des dépendances et exécution de Pytest.
- Premier test de structure documentaire ajouté.

## Validation CI Windows — 24 décembre 2026
- Branche : develop.
- Commit testé : b503311896445361755673cdb34f709013655847.
- Exécution GitHub Actions : 51546304800.
- Résultat : succès.
- Environnement : Windows Server 2025, Python 3.12.
- Dépendances : installation réussie (PySide6, SQLAlchemy, argon2-cffi, cryptography, pytest, pytest-qt).
- Commande : `python -m pytest -q tests`.
- Résultat Pytest : `1 passed in 0.02s`.
- Portée : test de structure documentaire uniquement ; aucune logique métier n'est couverte.
- Correction préalable : le workflow a été ajusté pour lancer explicitement le dossier `tests` après une exécution précédente ayant retourné `no tests ran`.

## Inspection des prototypes historiques — 24 décembre 2026
- `PrisonTech_Desktop_v2.zip` : contient une interface PySide6, initialisation SQLite, comptes locaux, hachage Argon2id, permissions par rôle, journal d'audit et lecture Access via ODBC en lecture seule.
- `PrisonTech_Starter.zip` : prototype plus ancien, moins complet.
- Réutilisation possible après refactorisation : initialisation de l'application, base de l'authentification Argon2id, lecteur Access en lecture seule, éléments d'interface.
- À ne pas considérer comme validé : permissions fines, modèle détenu/dossier, sécurité globale, audit inviolable, chiffrement des pièces, sauvegarde/restauration, workflows juridiques et installateur.
- Aucun prototype ne doit être utilisé avec des données réelles.

## Convention pour chaque entrée
Pour chaque étape, consigner :
- Date UTC.
- Branche et commit SHA.
- Objectif et décisions.
- Fichiers ajoutés/modifiés.
- Tests exécutés et résultats réels.
- Problèmes rencontrés et solutions.
- Risques ou points juridiques à valider.
- Étape suivante.

## État global
- Dépôt et CI : initialisés ; dernier test structurel réussi.
- Modules applicatifs métier : non commencés.
- Installateur Windows : non construit.
- Prochaine étape : matrice juridique des responsabilités du greffe, puis modèle de données et premier module vertical registre d'écrou/dossier individuel.


## Matrice juridique du greffe — 24 décembre 2026
- Fichier mis à jour : `docs/LEGAL_MATRIX.md`, version de travail 0.2.
- 26 exigences (LEG-01 à LEG-26) organisées par fondement, acteur décisionnaire/responsable, rôle du greffe, fonctionnalité et statut.
- Sources examinées : reproduction de la loi 23/028 de 2023, notice NATLEX/OIT et reproduction PDF de l'arrêté 116/2019.
- Point critique intégré : article 27 de la loi 23/028 sur la validité du titre d'écrou et l'avis préalable du directeur au magistrat instructeur pour un prévenu.
- Compatibilité loi 2023 / arrêté 2019 explicitement laissée à vérification ; calculs de peine et décisions de libération bloqués avant validation juridique.
- Ambiguïté du dernier tiret de l'article 9 de l'arrêté 2019 isolée ; comptabilité/économat non attribués au greffe.
- Limite : sources secondaires/reproductions consultées, pas encore de contrôle matériel des exemplaires authentiques du Journal officiel ; aucun avis juridique ni validation de conformité.
- Prochaine étape : authentification des textes et définition du modèle de données du registre d'écrou/dossier individuel, sans commencer l'automatisation des règles sensibles.


## Modèle de données initial — 24 décembre 2026
- Ajout de `docs/DATA_MODEL.md` (conception 0.1) : entités Personne, Affaire, Décision, Titre de détention, Dossier pénal, Écrou, Document, Événement, Alerte, Utilisateur et Audit.
- Principes : séparation des concepts juridiques, séquence d'écrou atomique et non réutilisable, corrections par traces, source documentaire obligatoire, contrôles d'accès dans les services.
- Ajustement de `docs/LEGAL_MATRIX.md` : LEG-21 décrit les destinataires des copies de l'avis de l'article 27 et le rapport du directeur à l'arrivée du terme.
- Mise à jour de `docs/NEXT_STEPS.md` : prochaine étape = obtenir les modèles papier et faire valider le modèle avant migrations SQLite.
- Pas de code applicatif, migration, test métier ou installateur produit à cette étape.


## Socle SQLite initial et tests — 24 décembre 2026
- Fichiers ajoutés : app/database/migrations/0001_initial.sql, app/database/connection.py, app/database/__init__.py, app/__init__.py, tests/test_database_schema.py.
- Tables : établissements, personnes, identifiants, dossiers pénaux, affaires, liaisons personne-affaire, décisions, documents, titres de détention, séquences, écrous, événements, comptes, rôles, permissions, audit et alertes.
- Numérotation : réservation du prochain numéro par transaction SQLite BEGIN IMMEDIATE ; contrainte unique établissement/numéro ; aucun numéro consommé réattribué par le service.
- Audit : déclencheurs empêchant modification et suppression des lignes d'audit.
- Tests exécutés localement : 5 réussis (création du schéma, idempotence, intégrité référentielle, séquence, audit append-only).
- Limite : exécution locale Linux/Python 3.13, pas encore de résultat CI Windows visible ; tests de services métier non écrits.
- Pas d'interface, d'installateur, de sauvegarde chiffrée ni de module admission prêt à l'emploi.


## Précision juridique — article 9 de l'arrêté 116/2019
- La matrice LEG-06 a été corrigée : le dernier tiret est bien situé dans la liste des tâches du greffe dans la reproduction ; le sens exact de « rapporter » reste incertain. Il ne justifie pas de confier au greffe la gestion du secrétariat, de la comptabilité ou de l'économat.
- Source textuelle consultée : reproduction PDF de l'arrêté, article 9.


## Service initial d'admission — 24 décembre 2026
- Création du service `app/services/admission.py` et de ses tests.
- Contrôles : utilisateur et établissement actifs ; correspondance personne/dossier ; titre associé à la personne et marqué confirmé ; pièce source vérifiée ; date d'admission dans la période de validité ; absence d'écrou actif en doublon.
- Transaction atomique : numéro, inscription, événement et audit ; rollback en cas d'erreur.
- Instantané de l'inscription stocké dans le registre.
- Tests prévus : succès, titre non vérifié, permissions manquantes, titre expiré, doublon, rollback.
- Réserve : les permissions sont passées au service par le code appelant ; il faut construire l'authentification et l'autorisation réelles avant toute mise en production.
- CI Windows non confirmée pour ces commits ; aucune validation sur Windows annoncée.


## Flux de documents et titres de détention — 24 décembre 2026

- Ajout de `app/services/security.py` : permissions dérivées des tables locales de rôles et permissions, vérification du compte actif.
- Le service d'admission a été modifié pour ne plus recevoir une liste de permissions depuis l'interface. L'inscription n'est plus enregistrée comme « vérifiée » par son propre auteur.
- Ajout de `app/services/title_workflow.py` : métadonnées de documents, contrôle de chemin relatif, empreinte SHA-256, vérification indépendante des documents, création de titre à vérifier et confirmation par un autre utilisateur.
- Ajout de tests dans `tests/test_title_workflow.py` : séparation déposant/vérificateur, séparation créateur/confirmateur, chemin traversal, et interdiction d'utiliser une pièce non vérifiée.
- Documentation ajoutée : `docs/TITLE_WORKFLOW.md` ; feuille de route et continuité mises à jour.
- CI Windows run 43 : succès pour les tests d'admission. CI Windows run 44 : en cours lors de la mise à jour ; ne pas annoncer les tests de titres réussis avant son résultat.
- Limites : pas de stockage physique/chiffré des fichiers, pas encore de session d'authentification complète, pas d'interface, pas d'installateur. Services de développement uniquement, données fictives.


## Exigence matérielle — contrôle manuel sans biométrie — 24 décembre 2026
- Décision utilisateur : aucun scanner d'empreintes digitales ni appareil photo disponible ; ils ne doivent pas être des prérequis.
- Les contrôles documentaires et titres doivent être faisables manuellement à partir des pièces papier, avec comparaison des mentions et saisie des résultats.
- Clarification : SHA-256 est une empreinte cryptographique informatique du fichier, non une empreinte digitale humaine.
- Une éventuelle capture photo/biométrie demeure facultative ; les signatures ou empreintes demandées sur papier restent des gestes physiques indépendants de l'application.


## Authentification du greffe et pièces chiffrées — 27 décembre 2026
- Correction du périmètre : les comptes directeur et surveillant ont été retirés des rôles proposés. Seuls greffier et greffier principal subsistent.
- Le compte initial est désormais « greffier principal » ; les nouveaux comptes du greffe doivent changer leur mot de passe temporaire avant d'entrer dans l'application.
- Nouveau service `app/services/secure_document_storage.py` : AES-256-GCM, clé de 256 bits protégée avec DPAPI Windows, stockage opaque, taille maximale, contrôle SHA-256 après déchiffrement, prévention des chemins traversants et journal d'accès.
- L'interface des dossiers individuels permet d'ajouter une pièce, consulter la liste et exporter volontairement une copie déchiffrée. Les copies exportées doivent être protégées par l'utilisateur.
- Tests ajoutés : `tests/test_secure_document_storage.py` et test de changement obligatoire de mot de passe.
- Les runs CI/build les plus récents se terminent avec des jobs sans étapes exécutées (`steps: []`). Le code n'a donc pas encore été validé par les runners Windows ; aucun APK/EXE ne doit être annoncé comme prêt.
- Point de vigilance avant le module de sauvegarde : une clé DPAPI liée au profil Windows n'est pas automatiquement récupérable sur un autre compte Windows ou après réinstallation. Prévoir un mécanisme de récupération chiffré et testé.


## Importation judiciaire historique et renforcement des tests — 1er janvier 2027

- Ajout du service `validate_judicial_case_rows` / `import_judicial_case_rows` et de l'écran `app/ui/judicial_case_import_dialog.py`.
- Ajout de la permission `judicial_case.import` pour les rôles greffier et greffier principal.
- Rattachement par référence exacte de dossier individuel ; aucune recherche approximative par nom.
- Conservation des colonnes source non mappées et de l'historique de chaque ligne ; doublons ignorés ; rollback de l'ensemble du lot si une référence est inconnue.
- Les affaires importées restent `imported_unverified` et aucun titre, décision, écrou, admission ou libération n'est créé.
- Corrections des alias de date de rattachement et des attentes de migration dans les tests de schéma.
- CI Windows du commit `991e34951188742c7e1fd8f3db02bb42a2ff6b8e` : 53 tests passés ; build Windows Qt5 et installation silencieuse sur runner réussis.
- Cinq tests de régression supplémentaires ont ensuite été ajoutés : refus sans permission, rollback après une ligne tardive invalide, non-écrasement d'une affaire existante, isolation stricte entre établissements et réimport idempotent. Leur résultat doit être confirmé par la CI du HEAD courant.
- Documentation ajoutée : `docs/IMPORT_AFFAIRES_JUDICIAIRES.md`; audit et feuille de route actualisés.
- Limites : pas encore d'essai physique sur Windows 10 version 1607, de validation juridique des archives, ni de test avec un fichier Access réel représentatif.


## Registre des opérations du greffe — 1er janvier 2027

- Ajout de la migration 0005 et des permissions greffe_operation.view, .transfer, .incident, .archive.
- Ajout du service app/services/greffe_operations.py, de l'interface app/ui/greffe_operations_dialog.py et de l'entrée de navigation.
- Le registre stocke les événements de mouvement/transfert, incident et classement/archives avec dossier, personne, date, référence, description et auteur.
- Les services valident les permissions et la cohérence du dossier, utilisent BEGIN IMMEDIATE, et journalisent chaque création.
- Les transferts n'altèrent aucun état de détention ou établissement ; les archives n'effacent ni ne déplacent automatiquement des documents.
- Tests ajoutés dans tests/test_greffe_operations.py ; version de schéma attendue portée à 5.
- Résultats CI à attendre avant de considérer le lot validé.


## Immutabilité du registre des opérations — 1er janvier 2027
- Migration 0006 : les enregistrements de mouvements, incidents et classements sont append-only au niveau SQLite.
- Ajout d'un test qui vérifie le refus des opérations UPDATE et DELETE.
- Version de schéma portée à 6 ; CI du commit à confirmer.
