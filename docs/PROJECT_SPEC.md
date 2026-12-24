# Cahier des charges fonctionnel — PKANGBAYI

## 1. Finalité
Outil professionnel d'appui à la gestion pénitentiaire en RDC, avec priorité au travail du greffier. Le périmètre exact est déterminé par les textes en vigueur et la répartition réelle des compétences dans l'établissement.

## 2. Principes
- Hors ligne par conception, données stockées localement.
- Confidentialité, intégrité, traçabilité et disponibilité.
- Comptes individuels, moindre privilège, séparation des fonctions.
- Historique des modifications et journal des consultations sensibles.
- Aucun acte automatique ayant pour effet de décider une détention, une libération, une peine ou une mesure.
- Toute alerte est une aide au contrôle humain, jamais une décision.
- Modèles de documents paramétrables et soumis à validation.

## 3. Modules fonctionnels envisagés
1. Tableau de bord : effectifs, prévenus/condamnés, mouvements, échéances, dossiers incomplets et alertes.
2. Registre d'écrou : admissions, identité, numéro séquentiel, titre de détention, dates, pièces justificatives et édition des fiches.
3. Dossier pénal individuel : situation judiciaire, pièces, décisions, mouvements, observations et historique.
4. Suivi judiciaire : juridictions, dossiers, mandats, ordonnances, jugements, arrêts, recours et échéances.
5. Calcul indicatif des peines : dates, durée, détention préventive imputable, concours/successions à valider, reliquat et justification de chaque correction.
6. Transferts : autorisation, origine/destination, documents, départ, réception et historique des écrous.
7. Libérations : contrôle des titres, vérification d'autres causes de détention, formalités, restitution des biens et preuve de sortie ; validation par l'autorité compétente.
8. Mesures et aménagements : permissions, semi-liberté, placement extérieur, libération conditionnelle, grâce/pardon, uniquement selon base légale vérifiée.
9. Registres réglementaires : catalogue des registres prévus par les textes ; attribution du service responsable à confirmer registre par registre.
10. Correspondance : courrier entrant/sortant, expéditeur, destinataire, dates, objet, dossier, pièces et accusés de réception.
11. Archives : clôture, conservation, recherche, consultation et historique.
12. Rapports : statistiques journalières/mensuelles et états imprimables, avec contrôles d'accès.
13. Gestion des utilisateurs et rôles : comptes, permissions, sessions et révocation.
14. Sauvegarde/restauration : export complet chiffré vers USB, vérification d'intégrité et procédure de restauration.
15. Import Access : lecture seule, prévisualisation, mapping, validation et journal d'import.
16. Paramètres : établissement, identité visuelle, numérotation, imprimante, modèles, sauvegardes et références légales.

## 4. Documents à prévoir
Fiche individuelle, fiche d'écrou, extraits de registres, situation pénale, feuille de calcul indicatif, bordereau de transfert, accusé de réception, états de mouvements, courrier type, dossier de mesure, formalités de sortie, reçu de restitution des biens, rapports périodiques et bordereau d'archive. Chaque modèle doit être confronté aux formulaires officiels applicables.

## 5. Rôles candidats (à confirmer localement)
Direction, direction adjointe, chef de greffe, greffier, agent de greffe, surveillance, service médical, économat/comptabilité, archives et administrateur technique. Les rôles ne donnent pas automatiquement accès à toutes les données : chaque permission est définie séparément.

## 6. Sécurité et protection
- Authentification individuelle et hachage robuste des mots de passe.
- Verrouillage après inactivité et limitation des tentatives.
- Permissions par action : consulter, créer, modifier, valider, imprimer, exporter, administrer.
- Journal d'audit append-only autant que possible ; corrections par opérations traçables, jamais par effacement silencieux.
- Chiffrement des sauvegardes et contrôle d'intégrité.
- Cloisonnement strict des dossiers médicaux.
- Pas de synchronisation cloud ni d'accès distant dans la version initiale.
- Politique de conservation et d'archivage à confirmer juridiquement.

## 7. Hors périmètre initial
- Décisions automatiques judiciaires ou administratives.
- Remplacement des registres physiques sans base légale expresse.
- Interconnexion réseau multi-établissements.
- Transmission de données sur Internet.
- Dossier médical détaillé accessible au greffe.

## 8. Critères d'acceptation
Chaque module doit disposer de tests, de contrôles de permissions, de données fictives, d'une documentation utilisateur et d'une procédure de sauvegarde/restauration si des données sont concernées. L'installateur ne sera annoncé comme prêt qu'après compilation Windows, tests automatisés, installation propre et test de restauration réussis.
