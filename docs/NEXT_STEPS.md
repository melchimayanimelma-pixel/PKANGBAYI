# Prochaines étapes — PKANGBAYI

Mise à jour : 1er janvier 2027. Branche de travail : `develop`.

## État confirmé
- Application Windows PySide2/SQLite, authentification locale Argon2 et comptes greffier / greffier principal.
- Répertoire des personnes, dossiers individuels, registre d'écrou et admission contrôlée.
- Écrans de consultation des dossiers pénaux, titres et documents ; contrôle documentaire et vérification des titres séparée.
- Paramètres de l'établissement.
- Assistant d'importation Excel/CSV/Access et historique pour les personnes/dossiers individuels, plus un écran distinct d'importation des références d'affaires judiciaires avec rattachement par référence exacte.
- Service et interface de sauvegarde/restauration chiffrées.
- CI Windows du commit `991e34951188742c7e1fd8f3db02bb42a2ff6b8e` : 53 tests passés ; build et installateur Windows Qt5 réussis. Les commits suivants doivent être revalidés.

## Priorités restantes
1. Valider la CI et le build Windows du HEAD actuel.
2. Tester des fichiers fictifs .xlsx/.xls/.csv et .mdb/.accdb avec les pilotes requis ; étendre ensuite l'import aux décisions et données historiques de registre, sans inférer de statut juridique.
3. Tester la restauration DPAPI réelle sur un autre compte Windows et un autre poste, avec clé USB, coupure et gros volume.
4. Compléter les consultations documentaires et le contrôle des permissions sur tous les écrans.
5. Développer les rapports et impressions réglementaires après confrontation aux formulaires officiels.
6. Développer correspondances, transferts et archives seulement après validation de leur périmètre juridique.
7. Ajouter des tests UI et de bout en bout pour chaque flux.
8. Vérifier installation propre, mise à niveau et compatibilité sur un poste Windows 10 version 1607.
9. Publier une release finale uniquement après validation réelle.

## Limites explicites
- L'import Access nécessite le pilote Microsoft Access ODBC/ACE installé sur le poste ; ce pilote n'est pas fourni par l'installateur actuel.
- L'import ne crée jamais de titres confirmés ou d'admissions à partir de simples lignes Excel/Access. Les affaires historiques importées restent `imported_unverified`.
- Les tests de restauration utilisent des clés injectées et ne remplacent pas un test DPAPI réel sur un autre profil Windows.
- Les modules qui ne sont pas encore testés sur un vrai poste restent non certifiés.

## Règles
Ne jamais utiliser de vraies données de détenus dans les tests. Ne jamais modifier les fichiers sources. Ne jamais automatiser une décision judiciaire ou administrative. Ne jamais supprimer des données ou sauvegardes sans procédure vérifiée.


## Nouvelle priorité — compatibilité Windows multiversion
- Ne plus présenter Windows 10 version 1607 comme unique cible.
- Valider la suite automatisée sur les runners Windows Server 2022 et 2025.
- Organiser les essais sur des versions clientes représentatives de Windows 10 (1607, 1809, 22H2) et Windows 11 ; consigner les builds réellement testés.
- Garder Windows 7 et Windows 8.1 hors des versions officiellement prises en charge tant que leur compatibilité et la sécurité des dépendances ne sont pas démontrées.
- Réviser le workflow de packaging et les notes de release pour ne pas annoncer une compatibilité physique non testée.


## Nouvelle étape — registre des mouvements, incidents et archives
- Un registre factuel commun est maintenant ajouté au code : transferts/mouvements, incidents et classements/archives.
- Chaque inscription exige un dossier existant, une date horodatée avec fuseau, une description et un motif d'audit ; les transferts exigent origine et destination ; le classement exige un emplacement.
- Les permissions sont contrôlées par les services. Le journal append-only reçoit une empreinte de l'opération.
- Le mouvement n'entraîne aucune modification automatique de l'établissement, du registre, du titre ou du statut de la personne. L'archive ne supprime aucun fichier.
- Tests automatisés dédiés ajoutés ; leur résultat doit être confirmé sur le nouveau HEAD.
- Priorités suivantes : tests réels Excel/Access avec ACE disponible et absent, sauvegarde/restauration DPAPI inter-profil, rapports/impressions, et tests UI bout en bout.


## Protection du registre
- Les opérations du greffe sont protégées contre UPDATE et DELETE par des déclencheurs SQLite ; une correction doit être un nouvel événement explicatif, pas une réécriture de l'historique.
