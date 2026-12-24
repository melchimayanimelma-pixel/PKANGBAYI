# Flux des pièces et titres de détention — PKANGBAYI

## Règles du premier service

- Un document est enregistré avec son nom d'origine, son chemin relatif privé, sa taille et son empreinte SHA-256 ; son état initial est **non vérifié**.
- L'enregistrement de métadonnées suppose que le fichier a déjà été placé dans le stockage privé de l'application. Cette fonction ne copie ni ne chiffre elle-même le fichier.
- Le déposant ne peut pas vérifier son propre document.
- Un titre est créé à l'état **à vérifier** et doit référencer un document attaché à la même personne et déjà vérifié.
- Le créateur du titre ne peut pas le confirmer lui-même.
- La confirmation humaine est une étape de contrôle documentaire, pas une décision du logiciel sur la validité juridique de l'acte.
- Les opérations exigent des permissions calculées depuis les tables locales comptes/rôles/permissions, et non une liste transmise par l'interface.
- Chaque opération sensible écrit un événement d'audit append-only.

## Permissions à provisionner

- `document.register`
- `document.verify`
- `detention_title.register`
- `detention_title.verify`

## Limites connues

Le dépôt et la vérification cryptographique du fichier sur disque, le chiffrement au repos, la gestion de session/login, l'interface Windows et la procédure de correction d'un titre ne sont pas encore implémentés. Avant usage réel, le service de stockage devra recalculer SHA-256 à chaque lecture/restauration et empêcher les chemins sortant du répertoire privé. Aucun document ni donnée réelle de détenu ne doit être utilisé pour les tests.


## Contrôle manuel — aucun équipement biométrique obligatoire

Le contrôle d'un document ou d'un titre doit être réalisable sans scanner d'empreintes digitales et sans appareil photo. L'agent habilité peut consulter la pièce papier présentée/reçue, comparer manuellement les mentions (identité, référence, dates, juridiction/autorité émettrice, cachets et signatures visibles), vérifier la cohérence avec le dossier, puis enregistrer sa conclusion et son motif dans PKANGBAYI. Les pièces peuvent être saisies par leurs références et leur nom d'origine.

**Important :** le champ SHA-256 du service est une empreinte numérique du fichier (contrôle d'intégrité informatique), et non une empreinte digitale humaine. Il peut être calculé automatiquement par le logiciel et ne nécessite aucun scanner biométrique. Il ne prouve pas à lui seul l'authenticité juridique du document.

La signature ou l'empreinte manuscrite éventuellement exigée par un registre papier demeure une formalité physique de l'établissement ; elle ne suppose pas de capteur relié à l'ordinateur. Aucune caméra ni biométrie n'est un prérequis au fonctionnement.
