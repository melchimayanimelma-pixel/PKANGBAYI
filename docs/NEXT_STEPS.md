# Prochaines étapes — PKANGBAYI

Ordre de travail prévu ; l'ordre peut évoluer si une vérification juridique l'impose.

1. **Authentifier les sources légales** : contrôler les exemplaires du Journal officiel de la loi 23/028 et de l'arrêté 116/2019, puis vérifier les textes d'application et la compatibilité article par article.
2. **Compléter la matrice juridique** : confirmer le contenu de l'article 27 de la loi 23/028, la composition et les compétences de la Commission de suivi de l'application des peines, les procédures de permission/libération conditionnelle, et la formulation du dernier tiret de l'article 9 de l'arrêté 2019.
3. **Répartition des 27 registres** : établir pour chaque registre le service propriétaire, les personnes habilitées à saisir/consulter/valider et le modèle papier officiel.
4. **Modèle de données** : première proposition créée dans `docs/DATA_MODEL.md` pour identité/homonymes, dossier pénal, affaires, titres, décisions, écrou, pièces, alertes et audit. Faire relire et valider les champs et règles par le greffe avant migration SQLite.
5. **Socle technique** : structure Python/PySide6, configuration, journalisation, migrations SQLite et tests.
6. **Sécurité** : connexion, comptes, rôles, permissions fines, verrouillage et audit append-only.
7. **Premier module vertical** : service d'inscription au registre créé dans `app/services/admission.py`. Il exige un titre humainement confirmé et un document source vérifié, contrôle l'établissement/le dossier/la personne, attribue le numéro dans une transaction et journalise l'inscription. Les permissions sont maintenant lues dans les tables locales comptes/rôles/permissions. Le service de documents et titres est ajouté dans `app/services/title_workflow.py` : dépôt de métadonnées, vérification par une autre personne, création du titre à vérifier, puis confirmation humaine séparée. Tests ajoutés ; résultat CI du dernier commit en attente.
8. **Échéances** : alertes sur la validité du titre et préparation de l'avis au magistrat selon l'article 27 de la loi 23/028 ; aucune décision automatique.
9. **Mouvements** : transferts, permissions, hospitalisation, sorties et libération uniquement après validation des circuits juridiques.
10. **Documents et rapports** : modèles officiels imprimables et rapports autorisés.
11. **Sauvegarde/restauration** : USB chiffré, contrôle d'intégrité et test de restauration complet.
12. **Import Access** : lecture seule, prévisualisation et correspondance des champs.
13. **Validation Windows** : tests, installateur, installation propre, mise à niveau et restauration.

## État immédiat
- CI Windows du service d'admission (run 43) : réussie.
- CI Windows incluant le flux documents/titres et les permissions issues des rôles (run 44) : en attente de résultat au moment de cette mise à jour.
- Le stockage physique/chiffré des fichiers et l'authentification/login avec session persistante restent à implémenter ; les services actuels exigent des comptes actifs et des permissions en base, mais ne constituent pas encore un système complet de connexion.
- CI Windows : dernière exécution vérifiée réussie, mais un seul test de structure documentaire.
- Matrice juridique : version de travail 0.2, 26 exigences ; article 27 précisé avec les destinataires des copies et le rapport du directeur.\n- Modèle de données : première proposition dans `docs/DATA_MODEL.md`, non encore implémentée ni validée.
- Socle SQLite initial : créé, avec 5 tests locaux réussis ; CI Windows du dernier commit à confirmer.\n- Service métier d'inscription initial : créé, tests ajoutés ; CI Windows à confirmer. Interface et authentification réelle : non commencées.
- Installateur Windows : non construit.
- Prochaine action : vérifier la CI Windows du run 44, puis implémenter le stockage privé réel des documents et le login/session ; ensuite développer la correction append-only du registre. Comparer les champs au registre papier officiel avant toute interface finale.

## Règle
Ne pas automatiser une décision judiciaire ou administrative. Ne pas traiter une source secondaire comme un exemplaire authentique. Ne pas utiliser de données réelles de détenus pendant le développement.


## Exigence matérielle confirmée par l'utilisateur
- PKANGBAYI doit fonctionner sans scanner biométrique ni appareil photo.
- Le contrôle documentaire doit être possible par examen manuel des pièces papier et saisie des références/constatations par un agent autorisé.
- SHA-256 désigne uniquement l'empreinte cryptographique du fichier pour vérifier son intégrité ; ce n'est pas une empreinte digitale humaine.
- Toute capture photo ou biométrie future est facultative et ne peut devenir une condition bloquante du workflow.


## Mise à jour du périmètre et de l'état — 27 décembre 2026
- Périmètre métier : greffier uniquement. Aucun compte directeur ou surveillant, aucune fonction qui attribue au greffe les décisions du directeur ou de l'autorité judiciaire.
- Réalisé dans le code : authentification Argon2id, renouvellement obligatoire du mot de passe initial, rôles greffier/greffier principal, ajout et export contrôlé des pièces documentaires chiffrées dans les dossiers individuels.
- À faire ensuite : (1) intégrer la procédure de récupération de clé compatible avec les sauvegardes USB et la restauration ; (2) compléter l'écran dossier individuel avec consultation détaillée des données et historique ; (3) lier les titres de détention et actes judiciaires aux pièces ; (4) protéger les dossiers médicaux par exclusion stricte du greffe ; (5) valider sur Windows 10 version 1607.
- CI/build : les deux workflows récents échouent avant toute étape de job (`steps: []`). Ce résultat ne valide ni n'invalide le code ; la compilation et les tests restent à confirmer. Aucun nouvel installateur disponible.
