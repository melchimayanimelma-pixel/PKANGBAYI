# PKANGBAYI — Modèle de domaine et de données du registre d'écrou

**Version de conception : 0.1 — 24 décembre 2026**  
**Statut :** proposition technique à relire par le greffe et à valider juridiquement avant toute utilisation réelle. Ce document ne constitue pas une base de données déployée.

## 1. Objectif et périmètre du premier module

Le premier module couvre : identité de la personne détenue ; dossier pénal individuel ; affaires judiciaires ; titres légaux et décisions reçues ; inscription au registre d'écrou ; pièces justificatives ; alertes de validité ; traçabilité ; impression d'une fiche et d'un extrait du registre.

Les transferts, libérations, calculs de peine, sanctions, visites, dossiers médicaux et mesures d'aménagement restent des domaines futurs, hors du premier périmètre opérationnel.

## 2. Principes de modélisation

- Personne, affaire, titre, écrou et emplacement sont des notions distinctes.
- Une personne peut être liée à plusieurs affaires ; une affaire peut concerner plusieurs personnes.
- Plusieurs titres successifs ou simultanés sont possibles. Un titre expiré n'est jamais effacé.
- Un écrou représente une inscription dans un établissement donné. Un transfert futur créera un nouvel écrou local sans réécrire l'historique d'origine.
- Le statut prévenu/condamné est daté et justifié par une décision, jamais une étiquette libre.
- Dates d'émission, de réception, d'admission, d'inscription et de début d'exécution restent distinctes.
- Les numéros d'écrou ne sont jamais réutilisés.
- Toute correction crée une nouvelle trace avec motif, auteur et date.
- Les permissions sont vérifiées dans les services métier, pas seulement dans l'interface.
- Aucun dossier médical détaillé n'est inclus dans le périmètre greffe.
- Base et documents sont sauvegardés/restaurés comme un ensemble cohérent.
- Le numérique ne remplace pas les registres papier sans fondement officiel confirmé.

## 3. Entités principales

### 3.1 Établissement (facility)
Identifiant UUID ; nom officiel ; type ; province/territoire/commune ; adresse ; code officiel uniquement s'il existe ; fuseau horaire ; état actif. L'application ne doit pas inventer un code administratif.

### 3.2 Personne (person)
Identifiant UUID ; nom ; postnoms/prénoms ; autres noms et alias ; date de naissance nullable avec précision (exacte, estimée, inconnue) ; lieu de naissance ; sexe tel que consigné ; nationalité ; profession ; résidence ; commune d'origine ; notes strictement nécessaires ; auteur et horodatages de création/modification.

Les noms ne sont pas uniques. Les homonymes sont permis. Les rapprochements sont des suggestions à confirmer par un agent habilité ; aucune fusion automatique.

### 3.3 Identifiants de personne (person_identifiers)
Identifiant ; personne ; type et valeur de la pièce ; autorité émettrice ; dates d'émission/expiration ; référence au document ; état de vérification ; agent et date de vérification. Les identifiants sont masqués dans les écrans et exports non autorisés.

### 3.4 Dossier pénal individuel (penal_file)
Identifiant ; personne ; établissement ; référence locale ; date d'ouverture ; état (actif/archivé) ; date et motif d'archivage ; créateur. Le dossier ne constitue pas à lui seul la preuve de légalité de la détention : les titres et décisions associés la constituent.

### 3.5 Affaire judiciaire (judicial_case)
Identifiant ; numéro d'affaire ; juridiction ; niveau ; office ; référence magistrat/parquet ; qualification telle que reçue ; état ; dates d'ouverture/clôture. Le logiciel transcrit les actes reçus et ne qualifie pas lui-même les faits.

### 3.6 Liaison personne-affaire (person_case)
Identifiant ; personne ; affaire ; rôle procédural ; période de validité ; décision justificative. Permet plusieurs affaires et statuts successifs sans écraser l'historique.

### 3.7 Décision judiciaire (judicial_decision)
Identifiant ; affaire ; type ; autorité/office émetteur ; référence ; date de décision ; date de réception ; prise d'effet ; fin éventuelle ; résumé neutre ; document source ; auteur de saisie ; agent/date de vérification. Le résumé n'est pas une interprétation juridique.

### 3.8 Titre légal de détention (detention_title)
Identifiant ; personne ; affaire ; décision liée ; type de titre paramétré selon les textes procéduraux applicables ; référence ; autorité et office émetteurs ; dates d'émission/réception/début/fin de validité ; statut (reçu, à vérifier, confirmé, remplacé, expiré, contesté, annulé par acte) ; motif ; document source obligatoire ; agents de saisie et de vérification.

Un titre n'est confirmé qu'après contrôle humain par un utilisateur autorisé. L'application ne déduit pas sa validité de la seule présence d'une date. Annulation/remplacement exige un acte justificatif et une trace.

### 3.9 Inscription au registre d'écrou (committal_record)
Identifiant ; établissement ; personne ; dossier individuel ; titre associé ; numéro séquentiel lisible ; dates/heure d'admission et d'inscription ; autorité d'admission ; agent ; état (brouillon, inscrit, rectifié, clôturé) ; référence du volume et de la page papier ; instantané des champs inscrits ; auteur ; référence à l'inscription corrigée le cas échéant.

Le numéro est attribué dans une transaction SQLite atomique. Contrainte unique sur établissement + numéro. Aucune remise à zéro annuelle n'est présumée : par défaut, séquence continue par établissement jusqu'à validation du modèle officiel.

### 3.10 Événement de dossier (case_event)
Identifiant ; dossier ; personne ; type ; date réelle ; date de saisie ; document source ; description neutre ; auteur ; vérificateur ; référence à l'événement rectifié. Événements initiaux : dossier ouvert, titre reçu/vérifié, admission, inscription, décision reçue, correction et alerte traitée.

### 3.11 Document (document)
Identifiant ; entité propriétaire ; catégorie ; nom original ; chemin relatif privé ; type MIME ; taille ; empreinte SHA-256 ; dates de réception et du document ; niveau de confidentialité ; auteur ; état de vérification. Le nom original est conservé ; le nom physique est généré sans identité lisible. L'accès passe par un service contrôlant les permissions. Le contenu n'est jamais recopié dans les journaux.

### 3.12 Comptes, rôles et permissions
Tables conceptuelles : user_account, role, permission, user_role, role_permission. Permissions distinctes : consulter, créer, modifier, vérifier un titre, inscrire, corriger, imprimer, exporter, gérer les comptes et consulter les journaux. Le nom du rôle ne donne pas implicitement tous les droits. Les opérations sensibles peuvent exiger un second utilisateur.

### 3.13 Journal d'audit append-only (audit_event)
Identifiant ; horodatage UTC ; utilisateur ; action ; entité ; motif ; empreintes avant/après ; session ; version de l'application ; empreinte de l'événement précédent et empreinte courante. Consultations de pièces et exports sensibles sont journalisés. Aucun contenu de pièce ni mot de passe dans les journaux. Le chaînage cryptographique détecte certaines altérations mais ne rend pas seul une base locale inviolable.

### 3.14 Séquence (number_sequence)
Établissement ; nom de séquence ; prochaine valeur ; date de mise à jour. Mise à jour atomique, journalisée ; aucun numéro consommé n'est réattribué.

### 3.15 Alerte juridique (legal_alert)
Identifiant ; personne ; titre ; type ; date de déclenchement ; état ; agent assigné ; date d'accusé de prise en charge ; note de résolution ; document associé. Une alerte n'est jamais une décision ou un ordre de libération. Les rappels sont configurables ; les paramètres du délai légal sont gelés jusqu'à validation juridique.

## 4. Relations

- Personne 1—N dossiers pénaux et 1—N titres.
- Personne N—N affaires via person_case.
- Affaire 1—N décisions.
- Dossier pénal 1—N inscriptions d'écrou au fil des établissements.
- Inscription d'écrou N—1 titre légal.
- Dossier pénal 1—N événements.
- Les pièces sont rattachées à une entité typée.
- Utilisateur 1—N événements d'audit.

## 5. Contraintes d'intégrité à tester

1. Numéro unique dans l'établissement et jamais réutilisé.
2. Pas d'inscription finalisée sans personne, dossier, établissement et titre associé.
3. Sans document source, le titre reste « à vérifier » et ne permet pas de finaliser le flux normal.
4. Un titre expiré n'est pas réactivé silencieusement ; un nouvel acte ou une correction motivée est requis.
5. Réception antérieure à émission : refus ou justification obligatoire.
6. Dates d'admission et d'inscription distinctes et conservées.
7. Toute correction comporte motif, utilisateur, horodatage et référence à l'élément corrigé.
8. Événements non supprimables ; correction par contre-écriture.
9. Empreinte SHA-256 des documents contrôlée à la lecture et à la restauration.
10. Si séparation des fonctions activée, un utilisateur ne valide pas son propre titre.
11. Vérification des permissions côté service métier.
12. Aucune donnée médicale détaillée dans les tables du greffe.
13. Horodatages stockés en UTC ; dates civiles sans heure stockées comme dates sans conversion de fuseau.
14. Alertes recalculables à partir des titres, avec historique des traitements.

## 6. Écrans du premier module

1. Recherche de personne : nom, alias, numéro d'écrou, référence d'affaire ; signalement d'homonymie.
2. Nouvelle admission : identité, affaire, titre, autorité, dates, pièces et vérification.
3. Vérification du titre : aperçu, comparaison des champs, décision de l'agent et motif.
4. Inscription au registre : aperçu, attribution du numéro, confirmation par agent habilité, impression.
5. Dossier individuel : Identité, Situation judiciaire, Titres, Écrous, Documents, Chronologie.
6. Échéances : titres proches du terme, avis à préparer et accusés à enregistrer.
7. Registre : recherche, filtres, pagination, extrait imprimable et corrections tracées.

## 7. Hors périmètre et blocages juridiques

- Pas de calcul définitif de peine ni d'estimation automatique de libération.
- Pas de décision ou d'exécution automatique de libération.
- Pas de fusion automatique d'homonymes.
- Pas de transfert avant validation du circuit.
- Pas de remplacement des registres papier sans confirmation officielle.
- La liste des types de titres doit être vérifiée au regard du Code de procédure pénale et de ses modifications, notamment l'ordonnance-loi n° 23/023 du 11 septembre 2023.
- Champs, formats et séquences doivent être comparés au modèle papier officiel effectivement utilisé.
- Conservation, accès, exports et archivage restent à valider juridiquement et localement.

## 8. Références de conception

- Loi n° 23/028 du 15 juin 2023, notamment articles 27, 29 et 30 ; publication au Journal officiel du 8 juillet 2023. Authentification matérielle à finaliser.
- Arrêté ministériel n° 116/CAB/ME/MIN/J&GS/2019 du 17 avril 2019, notamment articles 30 à 34 ; reproduction indiquant J.O.RDC du 15 mai 2019, n° 10, col. 57.
- Ordonnance-loi n° 23/023 du 11 septembre 2023 modifiant le Code de procédure pénale : à intégrer à la vérification des types de titres.

Aucune règle de calcul de peine, de délai de recours ou de libération ne doit être codée sur la seule base de ce document.
