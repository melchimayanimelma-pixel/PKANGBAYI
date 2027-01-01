# Importation historique des affaires judiciaires

## Objectif

Importer des références d'affaires anciennes depuis Excel, CSV ou Microsoft Access sans transformer une ligne d'archive en décision juridique, titre de détention ou preuve d'admission.

## Préparation de la source

1. Faire une copie de travail du fichier source. PKANGBAYI ouvre les bases Access en lecture seule et ne doit jamais modifier le fichier d'origine.
2. Vérifier que chaque ligne concerne une affaire judiciaire et un dossier individuel identifié dans l'établissement sélectionné.
3. Préparer au minimum les colonnes suivantes :
   - référence de l'affaire ;
   - juridiction ;
   - référence exacte du dossier individuel / numéro local ;
   - qualité procédurale telle que consignée dans l'archive ;
   - date de rattachement procédural.
4. Ne pas remplacer les références manquantes par des noms supposés. Le rapprochement automatique par nom est volontairement interdit.

## Déroulement dans PKANGBAYI

1. Ouvrir « Importer affaires judiciaires » dans l'espace du greffe.
2. Choisir le fichier, puis la feuille Excel ou la table Access appropriée.
3. Lire et prévisualiser les premières lignes.
4. Contrôler chaque correspondance de colonne proposée. Les suggestions ne valent pas validation.
5. Choisir l'établissement de destination et saisir le motif de migration.
6. Confirmer après examen de la source et de la prévisualisation.

Le service vérifie ensuite chaque référence individuelle à l'identique dans l'établissement choisi. Une référence inconnue provoque l'annulation de toute la transaction. Les rattachements déjà présents sont signalés comme doublons. Les métadonnées d'une affaire déjà existante ne sont pas écrasées.

## Ce qui est conservé

Le journal du lot conserve les champs interprétés, les valeurs source brutes, y compris les colonnes non mappées, la personne et le dossier effectivement rapprochés, les identifiants de l'affaire et du rattachement, ainsi que le résultat de la ligne.

## Limites juridiques impératives

- Une affaire créée depuis une archive reçoit l'état technique `imported_unverified`.
- L'import ne confirme pas l'exactitude de l'archive ni l'identité juridique de la personne.
- Aucun titre de détention, aucune décision, admission, inscription au registre d'écrou ou libération n'est créé.
- La qualité procédurale et les dates importées doivent être confrontées aux pièces originales par le greffe.
- Toute validation ultérieure doit suivre les flux de vérification documentaire et les responsabilités légales du greffe. Le logiciel ne remplace pas l'autorité judiciaire ou administrative compétente.

## Dépendances et essais

- Excel .xlsx : dépendance openpyxl.
- Excel .xls : dépendance xlrd.
- CSV : lecteur CSV Python.
- Access .mdb/.accdb : pilote Microsoft Access ODBC/ACE installé sur Windows, d'architecture compatible avec l'application.
- Les tests automatisés utilisent des données entièrement fictives. Ils couvrent les permissions, le rattachement exact, les doublons, la conservation de la source, l'absence de création de mesures juridiques et le rollback transactionnel.
- Un essai d'acceptation avec des fichiers fictifs représentatifs de chaque format, sur le poste cible, reste obligatoire avant utilisation opérationnelle.
