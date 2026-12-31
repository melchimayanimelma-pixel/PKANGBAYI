# Cahier des charges fonctionnel — PKANGBAYI

## 1. Finalité
Outil Windows hors ligne d'appui aux fonctions du greffe pénitentiaire en RDC, sans empiéter sur les compétences du directeur, des magistrats ou d'autres autorités.

## 2. Principes
- Fonctionnement local 100 % hors ligne.
- Comptes limités au greffier principal et au greffier.
- Confidentialité, intégrité, traçabilité et disponibilité.
- Historique des modifications et journal des consultations sensibles.
- Aucun acte automatique décidant une détention, une libération, une peine ou une mesure.
- Les alertes sont des aides au contrôle humain, jamais des décisions.
- Données historiques importées considérées comme non vérifiées jusqu'au contrôle humain.

## 3. Modules
1. Tableau de bord : statistiques calculées depuis la base locale et activités récentes.
2. Personnes détenues : identité, homonymes, références, recherche et historique.
3. Dossier pénal individuel : affaires, décisions, titres, pièces et événements.
4. Registre d'écrou : admissions contrôlées, numéro séquentiel non réutilisable, corrections tracées et impressions.
5. Titres de détention : saisie, pièces justificatives, vérification humaine distincte et échéances.
6. Documents : stockage chiffré, nom original, contrôle d'intégrité, consultation et export contrôlés.
7. Alertes : échéances et dossiers à examiner, sans décision automatique.
8. Journal de traçabilité append-only.
9. Comptes du greffe : rôles greffier/greffier principal et permissions par action.
10. Paramètres : identité de l'établissement et paramètres opérationnels.
11. Sauvegarde/restauration : base et documents chiffrés vers USB, intégrité et restauration après réinstallation ou changement de profil Windows.
12. Importation de données historiques depuis Excel (.xlsx/.xls), CSV et Microsoft Access (.mdb/.accdb) en lecture seule.
13. Rapports et impressions réglementaires après validation des modèles officiels.
14. Archives, correspondances et transferts uniquement dans le périmètre légal confirmé.

## 4. Importation de données
L'assistant doit proposer sélection du fichier, feuille/table, aperçu, correspondance des colonnes, normalisation, validation, détection des doublons, confirmation explicite et rapport. Les fichiers sources restent inchangés. Les conflits ne sont jamais écrasés silencieusement. Les données importées ne valent pas vérification juridique. Les titres et admissions exigent leurs actes sources et le circuit de contrôle humain.

## 5. Sécurité
- Authentification individuelle et Argon2.
- Permissions vérifiées dans les services métier.
- Documents chiffrés.
- Sauvegardes Argon2id + AES-GCM, vérification SHA-256 et récupération contrôlée de la clé documentaire.
- Aucune dépendance à un serveur ou une API distante.
- Pas d'accès du greffe aux dossiers médicaux détaillés.

## 6. Critères d'acceptation
Chaque module doit disposer de tests, de contrôles de permissions, de données fictives et d'une documentation. L'installateur n'est final que lorsque la compilation Windows, l'installation propre, les tests métier et la restauration réelle ont réussi.
