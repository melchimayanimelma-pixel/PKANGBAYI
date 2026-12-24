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

## Références juridiques déjà identifiées — à contrôler avant implémentation
1. Loi n° 23/028 du 15 juin 2023 déterminant les principes fondamentaux relatifs au régime pénitentiaire.
2. Arrêté ministériel n° 116/CAB/ME/MIN/J&GS/2019 du 17 avril 2019 portant règlement d'ordre intérieur des établissements pénitentiaires modèle type.
3. La compatibilité de chaque disposition de 2019 avec la loi de 2023 doit être vérifiée. L'article 29 de la loi de 2023 abroge les dispositions antérieures contraires ; ne pas supposer que tout le texte de 2019 reste applicable.
4. Le Journal officiel est la référence d'autorité. Toute règle juridique codée doit avoir une source, un article, un statut de vérification et une validation.
5. Les registres papier éventuellement obligatoires ne sont pas réputés remplacés par l'application sans confirmation officielle.

## Répartition des responsabilités
- Le greffe suit les dossiers pénaux et judiciaires, tient les informations et registres relevant de ses attributions, prépare les actes et suit les échéances.
- La direction conserve les pouvoirs et responsabilités qui lui sont attribués par les textes.
- Magistrats, commissions, santé, surveillance, économat et autres services conservent leurs compétences propres.
- Toute attribution ambiguë doit rester « à confirmer » dans la matrice juridique.

## État du dépôt
- Dépôt privé créé et accès vérifié.
- Branche `main` initialisée avec README.
- Branche `develop` créée à partir de `main`.
- Le présent ensemble constitue le socle documentaire initial ; aucune fonctionnalité métier n'est encore déclarée terminée.
- Aucun installateur Windows n'est encore produit ni validé.

## Règles de travail
1. Lire ce document, puis PROJECT_SPEC, LEGAL_MATRIX, ARCHITECTURE, DEVELOPMENT_LOG et NEXT_STEPS.
2. Inspecter le code existant avant de le remplacer ; préserver toute fonctionnalité validée.
3. Travailler sur `develop`, réserver `main` aux versions stables.
4. Après chaque étape importante, mettre à jour les documents de continuité dans le même changement.
5. Ne jamais déclarer une compilation, un test, une sauvegarde ou une restauration réussis sans résultat vérifiable.
6. Ne jamais utiliser de vraies données de détenus dans les tests.
7. Tout changement juridique doit citer la source et être marqué comme vérifié, à vérifier ou à valider par une autorité compétente.

## État courant et reprise
- Dernière étape : création du dépôt et branche `develop`, puis ajout du socle documentaire initial.
- Fonctionnalités métier achevées : aucune à ce stade.
- Tests exécutés : aucun test applicatif à ce stade.
- Blocages : vérifier les sources juridiques officielles et définir les responsabilités exactes avant de coder les workflows sensibles.
- Prochaine action : consolider la matrice juridique à partir des textes officiels, puis inspecter les anciens prototypes PrisonTech disponibles avant de sélectionner le code réutilisable.

## Instructions pour une nouvelle conversation
Demander à l'assistant de consulter le dépôt GitHub PKANGBAYI, lire d'abord `docs/CONTINUITY.md`, puis les autres documents de `docs/`. Reprendre exactement à la section « État courant et reprise ». Ne pas redemander à l'utilisateur les décisions déjà consignées. Vérifier le dernier commit et l'état réel du code avant toute modification.
