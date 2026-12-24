# Architecture technique — PKANGBAYI

## Architecture cible initiale
Application de bureau Windows autonome :
- UI : Python + PySide6.
- Services métier : couche Python séparée de l'interface.
- Persistance : SQLite local avec migrations versionnées.
- Documents : stockage local organisé, références en base ; sauvegarde cohérente de la base et des fichiers.
- Sécurité : Argon2id pour mots de passe ; chiffrement authentifié AES-256-GCM pour archives de sauvegarde.
- Rapports : PDF/DOCX/XLSX selon modèles validés.
- Tests : Pytest, tests de services, base temporaire et données fictives.
- Livraison : GitHub Actions sur Windows, puis installateur Inno Setup.

## Principes de conception
- Aucune dépendance Internet au démarrage ou pendant l'exploitation.
- Pas de synchronisation distante, télémétrie ni transmission automatique.
- Toutes les dates stockées avec une représentation non ambiguë ; affichage localisé en français.
- Identifiants techniques stables et numérotation métier contrôlée.
- Transactions atomiques pour opérations sensibles.
- Historique des changements et auteur de chaque opération.
- Permissions vérifiées dans les services, pas seulement en masquant les boutons.
- Cloisonnement des dossiers médicaux.
- Sauvegarde/restauration de la base et des documents comme un ensemble cohérent.
- Import Access strictement en lecture seule avec aperçu et journal d'import.

## Organisation de code envisagée
```
app/
  main.py
  ui/
  domain/
  services/
  repositories/
  database/
  security/
  reporting/
  importers/
  backup/
tests/
docs/
.github/workflows/
```

## Schéma de données — à concevoir et migrer progressivement
Établissement, utilisateurs, rôles, permissions, personnes détenues, dossiers pénaux, écrous, titres de détention, décisions judiciaires, peines, mouvements, transferts, libérations, pièces, correspondances, registres, journaux d'audit, paramètres et sauvegardes. Les données médicales doivent être isolées.

## Import Microsoft Access
- Ouvrir les fichiers sources en lecture seule.
- Ne jamais écrire dans le fichier original.
- Détecter les tables/champs et présenter une correspondance avant import.
- Importer d'abord dans une zone temporaire ; contrôler doublons, formats et cohérence.
- Exiger validation explicite avant intégration.
- Conserver un rapport d'import et l'origine de chaque donnée.

## Sauvegarde et restauration
- Sauvegarder la base et le répertoire documentaire dans une archive cohérente.
- Chiffrer avec une clé dérivée/protégée selon un protocole documenté ; ne jamais stocker le secret à côté de l'archive.
- Vérifier intégrité et possibilité de déchiffrement.
- Tester la restauration sur un environnement isolé.
- Prévoir un manifeste, version de schéma, date, taille et résultat de contrôle.
- Une sauvegarde non restaurée en test n'est pas considérée comme validée.

## CI Windows
Le pipeline doit installer Python, les dépendances, exécuter les tests, puis construire un artefact. La création de l'installateur viendra après stabilisation des modules. Le pipeline initial ne prouve pas à lui seul la conformité légale ou la sécurité complète.
