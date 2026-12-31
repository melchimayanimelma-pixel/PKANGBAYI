# Prochaines étapes — PKANGBAYI

Mise à jour : 31 décembre 2026. Branche de travail : `develop`.

## État confirmé
- Application Windows PySide2/SQLite, authentification locale Argon2 et comptes greffier / greffier principal.
- Répertoire des personnes, dossiers individuels, registre d'écrou et admission contrôlée.
- Écrans de consultation des dossiers pénaux, titres et documents ; contrôle documentaire et vérification des titres séparée.
- Paramètres de l'établissement.
- Assistant d'importation Excel/CSV/Access et historique, actuellement limité à l'import des personnes et dossiers individuels.
- Service et interface de sauvegarde/restauration chiffrées.
- CI Windows du commit `14bab1b198feb484484990c9f42470b5c79bc8cb` : 37 tests passés. Les modifications ultérieures doivent être revalidées.

## Priorités restantes
1. Valider la CI et le build Windows du HEAD actuel.
2. Réaliser des tests d'import sur .xlsx/.xls/.csv et .mdb/.accdb, y compris pilote Access ACE ; étendre l'import aux affaires, décisions et données historiques de registre.
3. Tester la restauration DPAPI réelle sur un autre compte Windows et un autre poste, avec clé USB, coupure et gros volume.
4. Compléter les consultations documentaires et le contrôle des permissions sur tous les écrans.
5. Développer les rapports et impressions réglementaires après confrontation aux formulaires officiels.
6. Développer correspondances, transferts et archives seulement après validation de leur périmètre juridique.
7. Ajouter des tests UI et de bout en bout pour chaque flux.
8. Vérifier installation propre, mise à niveau et compatibilité sur un poste Windows 10 version 1607.
9. Publier une release finale uniquement après validation réelle.

## Limites explicites
- L'import Access nécessite le pilote Microsoft Access ODBC/ACE installé sur le poste ; ce pilote n'est pas fourni par l'installateur actuel.
- L'import actuel ne crée jamais de titres confirmés ou d'admissions à partir de simples lignes Excel/Access.
- Les tests de restauration utilisent des clés injectées et ne remplacent pas un test DPAPI réel sur un autre profil Windows.
- Les modules qui ne sont pas encore testés sur un vrai poste restent non certifiés.

## Règles
Ne jamais utiliser de vraies données de détenus dans les tests. Ne jamais modifier les fichiers sources. Ne jamais automatiser une décision judiciaire ou administrative. Ne jamais supprimer des données ou sauvegardes sans procédure vérifiée.
