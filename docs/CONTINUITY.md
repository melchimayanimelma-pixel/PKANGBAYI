# PKANGBAYI — CONTINUITÉ DU PROJET

> Document de reprise obligatoire. À lire en premier au début de chaque nouvelle conversation ou session de développement.

## Identité
- Nom officiel : PKANGBAYI.
- Dépôt : https://github.com/melchimayanimelma-pixel/PKANGBAYI
- Compte propriétaire : melchimayanimelma-pixel
- Branche stable : `main`.
- Branche de développement : `develop`.
- Produit : logiciel de gestion pénitentiaire pour la République démocratique du Congo.

## Objectif et contraintes non négociables
- Application Windows uniquement dans la première version.
- Fonctionnement opérationnel 100 % hors ligne ; aucune transmission automatique de données.
- Un ordinateur principal, plusieurs comptes et rôles utilisateurs.
- Sauvegarde et restauration complètes sur clé USB, avec chiffrement.
- Importation en lecture seule des bases Microsoft Access (.mdb/.accdb), sans altérer les originaux.
- Interface moderne, professionnelle, en français.
- Données fictives uniquement pour les tests.
- Respect strict des rôles légaux : le logiciel assiste, enregistre et alerte ; il ne prend jamais une décision judiciaire ou administrative à la place de l'autorité compétente.
- Données médicales séparées et accès réservé au personnel médical habilité.

## Architecture technique retenue (base de départ)
- Python ; interface PySide6.
- SQLite local ; couche d'accès aux données structurée.
- Authentification avec hachage Argon2id.
- Sauvegardes chiffrées (AES-256-GCM) et restauration vérifiée.
- Génération de PDF, DOCX et XLSX selon les modèles validés.
- Tests automatisés Pytest.
- Compilation et tests Windows via GitHub Actions ; installateur Windows (Inno Setup) après validation.
- Ces choix sont initiaux et doivent être documentés avant tout changement.

## Références juridiques identifiées — à contrôler avant implémentation
1. Loi n° 23/028 du 15 juin 2023 déterminant les principes fondamentaux relatifs au régime pénitentiaire.
2. Arrêté ministériel n° 116/CAB/ME/MIN/J&GS/2019 du 17 avril 2019 portant règlement d'ordre intérieur des établissements pénitentiaires modèle type.
3. La compatibilité de chaque disposition de 2019 avec la loi de 2023 doit être vérifiée. L'article 29 de la loi de 2023 abroge les dispositions antérieures contraires ; ne pas supposer que tout le texte de 2019 reste applicable.
4. Le Journal officiel est la référence d'autorité. Toute règle juridique codée doit avoir une source, un article, un statut de vérification et une validation.
5. Les registres papier éventuellement obligatoires ne sont pas réputés remplacés par l'application sans confirmation officielle.
6. Sources de travail repérées : reproduction du Journal officiel de l'arrêté 116/2019 sur Droit Congolais ; notice NATLEX de l'OIT pour la loi 23/028 ; reproduction du texte de la loi indiquant 30 articles et sa référence au Journal officiel. Il faut encore obtenir/contrôler les exemplaires officiels complets et la compatibilité article par article.

## Répartition des responsabilités
- L'article 9 de l'arrêté 116/2019 attribue au greffe le suivi journalier des dossiers judiciaires et pénitentiaires, l'application/suivi des peines, l'organisation des transferts, la préparation des fiches de proposition de libération conditionnelle et des demandes de grâce, ainsi que le suivi de la régularisation des détentions préventives. Cette attribution reste à contrôler au regard de la loi 23/028 et des textes d'application.
- Le directeur conserve les pouvoirs et responsabilités qui lui sont attribués par les textes, notamment ceux décrits aux articles 6 à 8 de l'arrêté 116/2019 sous réserve de compatibilité.
- Magistrats, commissions, santé, surveillance, économat et autres services conservent leurs compétences propres.
- Toute attribution ambiguë doit rester « à confirmer » dans la matrice juridique.
- Le logiciel peut préparer, enregistrer, notifier et tracer ; il ne peut ni décider d'une libération, ni créer un titre de détention, ni modifier une décision judiciaire.

## État du dépôt au 24 décembre 2026
- Dépôt privé accessible ; branche `develop` créée depuis `main`.
- Documentation initiale, README, dépendances, pipeline CI Windows et premier test de structure publiés sur `develop`.
- CI Windows, exécution n° 7 (commit `b503311896445361755673cdb34f709013655847`) : succès ; dépendances installées ; Pytest indique `1 passed in 0.02s`.
- Le test actuel ne valide que la structure documentaire ; il ne valide aucune fonction métier.
- Prototype historique `PrisonTech_Desktop_v2.zip` inspecté : UI PySide6, SQLite, comptes, Argon2id, journal d'audit, permissions simples et lecteur Access en lecture seule. C'est un prototype de départ uniquement.
- Limites constatées dans le prototype : rôles/permissions trop rudimentaires, rôle principal avec accès universel, modèle de données détenu/dossier très incomplet, absence de sauvegarde/restauration chiffrée, absence de workflows métier complets et de tests fonctionnels ; ne pas utiliser avec des données réelles.
- `PrisonTech_Starter.zip` contient une base plus ancienne et plus réduite ; privilégier l'étude de Desktop_v2, sans copier aveuglément.
- Aucun module métier n'est encore déclaré terminé.
- Aucun installateur Windows n'est encore produit ni validé.

## Commits et CI
- Dernier commit connu sur `develop` avant cette mise à jour documentaire : `b503311896445361755673cdb34f709013655847`.
- Exécution CI n° 7 : https://github.com/melchimayanimelma-pixel/PKANGBAYI/actions/runs/51546304800
- Consulter l'historique GitHub pour le HEAD courant après cette mise à jour.

## Règles de travail
1. Lire ce document, puis PROJECT_SPEC, LEGAL_MATRIX, ARCHITECTURE, DEVELOPMENT_LOG et NEXT_STEPS.
2. Inspecter le code existant avant de le remplacer ; préserver toute fonctionnalité validée.
3. Travailler sur `develop`, réserver `main` aux versions stables.
4. Après chaque étape importante, mettre à jour les documents de continuité dans le même changement.
5. Ne jamais déclarer une compilation, un test, une sauvegarde ou une restauration réussis sans résultat vérifiable.
6. Ne jamais utiliser de vraies données de détenus dans les tests.
7. Tout changement juridique doit citer la source et être marqué comme vérifié, à vérifier ou à valider par une autorité compétente.

## État courant et reprise
- Étape terminée : CI Windows fonctionnelle avec un test de structure réussi ; prototypes historiques examinés.
- Prochaine étape prioritaire : compléter la matrice des tâches du greffe à partir des textes intégraux officiels, article par article, en distinguant les tâches propres au greffe, celles de la direction et celles des autres services ; vérifier les conflits éventuels avec la loi 23/028.
- Ensuite : définir le modèle de données et les workflows du registre d'écrou/dossier individuel, puis créer le squelette applicatif testable.
- Ne pas commencer par une interface complète ni automatiser les décisions juridiques avant cette validation.

## Instructions pour une nouvelle conversation
Consulter le dépôt GitHub PKANGBAYI, lire d'abord `docs/CONTINUITY.md`, puis les autres documents de `docs/`. Vérifier le dernier commit, les branches et les exécutions CI avant de modifier quoi que ce soit. Reprendre exactement à la section « État courant et reprise ». Ne pas redemander à l'utilisateur les décisions déjà consignées.


## Matrice juridique — avancement du 24 décembre 2026
- `docs/LEGAL_MATRIX.md` est désormais développée en version de travail 0.2 : 26 exigences (LEG-01 à LEG-26), acteurs, rôle du greffe, fonctionnalités proposées et statut juridique.
- Sources consultées : loi n° 23/028 du 15 juin 2023 (reproduction consultée ; NATLEX/OIT indique entrée en vigueur le 7 août 2023) et arrêté ministériel 116/CAB/ME/MIN/J&GS/2019 (reproduction PDF indiquant publication au J.O.RDC du 15 mai 2019, n° 10, col. 57).
- Point majeur : l'article 27 de la loi 23/028 prévoit la libération à l'expiration de la validité du titre justifiant l'écrou et un avis préalable du directeur au magistrat instructeur deux jours avant l'expiration pour un prévenu. L'automatisation doit rester une alerte/préparation, jamais une décision du logiciel.
- L'article 29 de la loi 23/028 abroge les dispositions antérieures contraires : chaque article de l'arrêté 2019 doit être contrôlé à la lumière de la loi 2023.
- L'article 9, dernier tiret, de l'arrêté 2019 est ambigu dans la reproduction (« rapporter à l'autorité supérieure le secrétariat, la comptabilité, l'économat ») ; ne pas attribuer ces tâches au greffe sans vérification de l'original.
- Les 27 registres de l'article 32 sont des registres institutionnels ; le service propriétaire de chacun reste à identifier.
- Les exemplaires authentiques du Journal officiel et les textes d'application restent à authentifier/contrôler. Aucun statut « validé » ne doit être revendiqué à ce stade.


## Modèle de données du registre d'écrou — 24 décembre 2026
- Nouveau document : `docs/DATA_MODEL.md`, proposition de conception 0.1.
- Sépare personne, affaire judiciaire, décision, titre de détention, dossier pénal individuel et inscription d'écrou.
- Définit pièces justificatives, séquence d'écrou non réutilisable, événements, alertes, permissions et audit append-only.
- Pose des invariants : aucun écrou finalisé sans titre associé/document source ; corrections traçables ; homonymes jamais fusionnés automatiquement ; pas de dossier médical détaillé dans le périmètre greffe.
- Ce document n'est pas encore une migration SQLite ni un module fonctionnel. Il doit être revu par un greffier et un juriste et comparé aux formulaires papier effectivement employés.
- Matrice juridique : précision ajoutée à LEG-21 sur l'article 27 de la loi 23/028 : copies de l'avis préalable au chef de l'office du magistrat instructeur et à l'autorité pénitentiaire ; rapport du directeur à sa hiérarchie et au chef de l'office à l'arrivée du terme.
- Source de vérification de l'article 27 : reproduction du Journal officiel du 8 juillet 2023 ; le contrôle matériel de l'exemplaire authentique reste à faire.
- HEAD de develop à vérifier après chaque commit. Aucun module applicatif n'est encore commencé.


## Socle SQLite initial — 24 décembre 2026
- Ajout de `app/database/migrations/0001_initial.sql` : tables initiales établissement, personnes, identifiants, dossiers, affaires, décisions, titres, écrous, documents, événements, comptes/rôles/permissions, séquences, alertes et audit.
- Ajout de `app/database/connection.py` : connexion SQLite avec clés étrangères, délai d'attente, WAL/synchronous FULL pour fichier local, initialisation versionnée et allocation transactionnelle des numéros d'écrou.
- Ajout de déclencheurs SQLite empêchant UPDATE/DELETE sur audit_events.
- Tests ajoutés : schéma, idempotence, clés étrangères, séquence d'écrou et immutabilité du journal.
- Résultat local vérifié dans un environnement Linux/Python 3.13 : 5 tests réussis. Ce résultat local ne remplace pas la validation CI Windows.
- CI : aucun résultat de workflow n'a été retourné pour le dernier commit lors de la vérification ; ne pas déclarer le contrôle Windows réussi tant qu'une exécution GitHub Actions n'est pas visible.
- Le socle est un prototype technique de développement, non une version exploitable en prison. Il manque notamment les services métier, l'interface, l'authentification réelle, les permissions appliquées, le stockage sécurisé des pièces, les sauvegardes et la validation juridique.


## Précision sur l'article 9 de l'arrêté 116/2019
- La reproduction consultée place effectivement le dernier tiret « rapporter à l'autorité supérieure le secrétariat, la comptabilité, l'économat » dans la liste introduite par « Le service du greffe est chargé de ».
- Correction de la matrice : rattachement textuel à la liste du greffe constaté ; interprétation du verbe « rapporter » non résolue. Cette phrase ne prouve pas que le greffe gère les services secrétariat, comptabilité ou économat.
- Ne pas construire de module comptable/économat dans le périmètre greffe sur ce seul fondement. Demander une clarification officielle.


## Service d'inscription au registre d'écrou — 24 décembre 2026
- Ajout de `app/services/admission.py` et `app/services/__init__.py`.
- `finalize_admission` contrôle permissions déclarées, utilisateur actif, établissement actif, correspondance personne/dossier/établissement, titre confirmé par un humain, pièce source vérifiée, période de validité et absence d'inscription active en doublon.
- Attribution du numéro et écritures du registre, événement de dossier et audit sont regroupés dans une transaction SQLite BEGIN IMMEDIATE ; échec = rollback.
- Instantané des champs inscrits conservé pour reproduire l'inscription initiale.
- Tests ajoutés pour admission réussie, titre non confirmé, permissions manquantes, titre expiré, doublon et rollback.
- Limite de sécurité importante : les permissions sont actuellement reçues comme argument du service. Elles doivent impérativement provenir d'une session authentifiée vérifiée côté serveur/service ; aucun écran ne doit pouvoir les fournir librement. L'authentification et l'autorisation de production ne sont pas encore implémentées.
- La fonction ne vérifie pas elle-même la validité juridique d'un titre ; elle exige l'état « confirmed » issu d'une vérification humaine. Aucun usage avec des personnes détenues réelles.
- CI Windows du commit récent non encore visible dans le connecteur ; tests locaux non exécutés dans cet environnement pour cette série.


## Mise à jour technique — services admission, documents et titres — 24 décembre 2026

**État plus récent que les sections historiques ci-dessus : cette section fait foi pour la reprise.**

- HEAD actuel connu sur `develop` : `07726b76f085c6c8385ae18e1836c9ee37f7dabb`.
- CI Windows run 43 (`51548974383`) : job terminé avec succès. Il a exécuté les tests du service d'admission.
- Ajout de `app/services/security.py` : résolution des permissions depuis `user_accounts`, `user_roles`, `role_permissions` et `permissions`. Les services ne doivent plus accepter une liste de permissions librement fournie par l'interface.
- Modification de `app/services/admission.py` : les permissions sont désormais résolues depuis les rôles locaux. Le champ `case_events.verified_by` n'est plus renseigné avec l'auteur de l'inscription ; enregistrer une opération ne signifie pas l'avoir vérifiée.
- Ajout de `app/services/title_workflow.py` :
  - `register_document` enregistre les métadonnées d'une pièce déjà placée dans le stockage privé, initialement non vérifiée ;
  - `verify_document` exige une permission distincte et interdit au déposant de vérifier sa propre pièce ;
  - `create_detention_title` crée un titre à l'état `to_verify` et exige une pièce vérifiée attachée à la même personne ;
  - `verify_detention_title` exige une permission distincte et interdit au créateur de confirmer son propre titre.
- Ajout de `docs/TITLE_WORKFLOW.md` et de `tests/test_title_workflow.py`.
- CI Windows run 44 (`51549438543`) déclenché après l'ajout des tests de flux documents/titres ; résultat encore en attente lors de la dernière vérification.
- Limites impératives : pas encore de login/session authentifiée complète ; les permissions DB sont vérifiées mais il faut encore lier les appels à une session créée après authentification Argon2id. `register_document` ne copie ni ne chiffre le fichier ; stockage physique sécurisé, recalcul du SHA-256 à la lecture/restauration, contrôle du chemin et sauvegarde chiffrée restent à construire. Aucun module n'est prêt pour des données réelles.
- Le statut « confirmé » représente une vérification humaine de la pièce et des mentions ; il ne signifie pas que le logiciel statue sur la validité juridique de l'acte.
- Prochaine reprise : vérifier le résultat du run 44, corriger les éventuels échecs, puis construire le stockage privé et le login/session avant l'interface. Continuer à utiliser uniquement des données fictives.


## Exigence matérielle utilisateur — 24 décembre 2026
L'utilisateur ne dispose pas d'un scanner d'empreintes digitales ni d'un appareil photo pour le contrôle des dossiers. Ne jamais rendre ces équipements obligatoires. Concevoir les workflows pour fonctionner avec vérification manuelle des pièces papier, comparaison des mentions et saisie des références/observations par un agent habilité. Distinguer explicitement l'empreinte SHA-256 d'un fichier (intégrité informatique) de l'empreinte digitale humaine. Toute photo/biométrie éventuelle reste optionnelle. Les signatures/empreintes requises par les registres papier sont traitées comme formalités physiques, sans capteur informatique.


## Périmètre corrigé et gestion documentaire — 27 décembre 2026
- Périmètre confirmé par l'utilisateur : PKANGBAYI est un outil métier réservé au greffier. Ne pas créer de profils directeur, surveillant ou autres métiers pénitentiaires. Les comptes applicatifs restent des comptes du greffe (greffier / greffier principal) ; le greffier principal peut gérer les accès et les vérifications distinctes.
- Authentification locale : Argon2id, journal de connexion, compte initial greffier principal, renouvellement obligatoire du mot de passe initial avant ouverture de la session.
- Gestion des comptes révisée : seuls les rôles greffier et greffier principal sont proposés. Aucun rôle directeur ou surveillant ne doit être ajouté.
- Ajout de `app/services/secure_document_storage.py` : chiffrement AES-256-GCM des fichiers, clé protégée par Windows DPAPI pour l'utilisateur Windows courant, chemins générés, contrôle de taille (100 Mo), contrôle d'intégrité SHA-256 après déchiffrement et journalisation de consultation/export.
- Interface des dossiers individuels : bouton « Documents du dossier sélectionné », ajout d'une pièce par catégorie, liste des pièces, export déchiffré volontaire vers l'emplacement choisi. Les documents médicaux ne sont pas proposés dans les catégories ; ne pas ouvrir les dossiers médicaux au greffe.
- Sauvegarde/restauration : la clé DPAPI liée au profil Windows doit faire l'objet d'une procédure de transfert/récupération protégée avant de déclarer les sauvegardes restaurables sur un autre profil ou une autre installation Windows.
- Tests ajoutés pour le renouvellement obligatoire du mot de passe et le stockage chiffré. Les exécutions GitHub Actions des commits récents échouent sans étapes exécutées (`steps: []`) ; ne pas interpréter cela comme un échec des tests source ni annoncer une compilation validée. Aucun nouvel installateur n'est disponible pour ces changements.
- Continuer uniquement avec des données fictives jusqu'à validation complète de sécurité, sauvegarde/restauration et installation Windows 1607.
