# Audit de finalisation — PKANGBAYI

Date de l'audit : 31 décembre 2026
Branche examinée : `develop`
HEAD examiné : `8aeaec2a8847bc1926aaea1d1d0c8c61eea80bf3`

Ce document consigne uniquement les éléments vérifiés dans le dépôt et les exécutions GitHub Actions. Il ne constitue pas une certification juridique ou de sécurité.

## 1. État technique observé

Le dépôt contient une application Python/PySide2 avec SQLite, des migrations SQL, des services métier, des interfaces Qt, des tests Pytest et deux workflows Windows.

Modules/services présents :
- authentification et gestion des comptes ;
- inscription des personnes et création du dossier pénal initial ;
- admission et numérotation du registre d'écrou ;
- enregistrement et vérification humaine des documents et titres de détention ;
- stockage documentaire chiffré AES-GCM avec clé protégée par Windows DPAPI ;
- tableau de bord, répertoire des personnes, registre d'écrou, alertes et journal de traçabilité.

## 2. Lacunes visibles confirmées

- La navigation de l'interface désactive les entrées « Dossiers pénaux », « Titres de détention », « Documents » et « Paramètres » ; seuls certains écrans sont accessibles.
- Le tableau de bord expose quatre indicateurs et six événements récents, mais cela ne prouve pas que tous les processus métier sont disponibles.
- Le flux de titres et de vérification documentaire existe côté service, mais aucun module UI autonome complet correspondant n'est visible dans l'arborescence actuelle.
- Aucun paquet ou répertoire de service d'importation Excel/CSV/Access n'apparaît dans l'arborescence examinée.
- Aucun module dédié à la sauvegarde/restauration n'apparaît dans l'arborescence examinée.
- Les rapports, impressions réglementaires, correspondances, transferts et archives ne sont pas représentés par des modules opérationnels complets dans l'arborescence actuelle.
- Le service de stockage documentaire utilise DPAPI pour protéger la clé locale. La récupération de clé sur un autre profil Windows ou un autre ordinateur n'est pas démontrée ; la restauration inter-profil reste donc un risque bloquant à traiter.
- Le README et certains documents de continuité contiennent des états anciens ou contradictoires avec le code et les builds actuels. Ils doivent être harmonisés.

## 3. Vérifications GitHub Actions

Commit testé : `8aeaec2a8847bc1926aaea1d1d0c8c61eea80bf3`.

- CI Windows : run `52915745951`, conclusion `success`.
- Build Windows : run `52915745980`, conclusion `success`.
- Pytest dans le journal CI : `29 passed in 10.49s`.
- PyInstaller Windows avec PySide2 : étape réussie.
- Installateur Inno Setup : étape réussie.
- Test automatisé de l'installation et du chargement Qt : `OK Qt 5.15.2 QApplication QWidget`.
- Release publiée : `pkangbayi-build-0.1.1-87`, avec `PKANGBAYI-Setup-0.1.1.exe`.

Ces tests valident le socle automatisé et le démarrage Qt dans le runner. Ils ne valident pas toutes les fonctionnalités métier, la restauration des données, l'importation Excel/Access ni le fonctionnement sur chaque poste Windows 10 1607.

## 4. Ordre de finalisation proposé

1. Corriger les états documentaires contradictoires et établir une matrice de couverture fonctionnelle.
2. Compléter les écrans de dossiers pénaux, titres, documents, paramètres et navigation.
3. Concevoir une sauvegarde/restauration complète avec une stratégie de récupération de clé portable, puis tester une restauration réelle dans un environnement isolé.
4. Développer un assistant d'importation commun : Excel `.xlsx`, CSV, Access `.mdb` et `.accdb` en lecture seule ; aperçu, correspondance des colonnes, validation, doublons, transactions et rapport.
5. Compléter les workflows de registre, échéances, audit, impressions et exports.
6. Ajouter des tests d'intégration et des tests UI couvrant les flux de bout en bout.
7. Construire et vérifier un nouvel installateur après les changements.

## 5. Règles de protection

- Ne jamais utiliser de véritables données de détenus dans les tests.
- Ne jamais modifier les fichiers Excel ou Access sources.
- Ne jamais écraser silencieusement les données locales lors d'un import.
- Ne jamais déclencher automatiquement une libération ni une autre décision judiciaire/administrative.
- Ne pas supprimer ou écraser une base de données ou une sauvegarde existante.
- Toute fonction non testée doit rester explicitement marquée comme non vérifiée.
