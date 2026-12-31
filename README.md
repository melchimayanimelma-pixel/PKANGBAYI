# PKANGBAYI

**Logiciel de gestion pénitentiaire — République démocratique du Congo**

PKANGBAYI est une application de bureau Windows hors ligne destinée au travail du greffe pénitentiaire.

## Principes non négociables

- Fonctionnement local 100 % hors ligne.
- Comptes limités au greffier principal et au greffier.
- Base de données locale persistante et journalisation des opérations sensibles.
- Documents stockés sous forme chiffrée.
- Sauvegardes complètes chiffrées et restauration avec ré-enveloppement de la clé documentaire pour le profil Windows courant.
- Importation historique depuis Excel (.xlsx/.xls), CSV et Access (.mdb/.accdb) en lecture seule.
- Aucune décision judiciaire ou administrative automatisée.
- Données fictives uniquement dans les tests.

## État de la finalisation

Le dépôt contient maintenant :
- tableau de bord, répertoire des personnes et dossiers individuels ;
- registre d'écrou avec flux d'admission soumis à un titre confirmé et à un document vérifié ;
- écrans de consultation des dossiers pénaux, titres et documents ;
- contrôle humain des pièces et des titres, avec séparation des tâches ;
- paramètres d'identité de l'établissement ;
- assistant d'importation avec aperçu, correspondance des colonnes, contrôle des doublons et historique ;
- service de sauvegarde/restauration chiffrée de la base et du coffre documentaire.

**La finalisation n'est pas encore déclarée terminée.** L'importation opérationnelle porte actuellement sur les personnes et les dossiers individuels ; l'importation complète des affaires, décisions, titres et anciennes inscriptions au registre reste à développer. L'import Access dépend du pilote Microsoft Access ODBC/ACE présent sur le poste. La restauration a des tests automatisés avec fournisseurs de clés simulés ; un test réel DPAPI sur un autre profil Windows reste obligatoire. Les workflows du dernier commit doivent encore être vérifiés.

## Rapport d'audit et continuité

- [Audit de finalisation](docs/FINALISATION_AUDIT.md)
- [Prochaines étapes](docs/NEXT_STEPS.md)
- [Cahier des charges](docs/PROJECT_SPEC.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Matrice juridique](docs/LEGAL_MATRIX.md)

## Environnement technique

Python 3.10, PySide2/Qt5, SQLite, SQLAlchemy, Argon2, Cryptography, openpyxl, xlrd, pyodbc, Pytest, PyInstaller et Inno Setup. La cible annoncée est Windows 10 version 1607 ; une validation sur des postes représentatifs reste nécessaire.

## Confidentialité

Ne jamais ajouter de vrais dossiers de détenus, identifiants, documents personnels ou données médicales au dépôt GitHub. Utiliser exclusivement des exemples fictifs.
