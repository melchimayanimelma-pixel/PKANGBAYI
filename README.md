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

## Compatibilité Windows

PKANGBAYI vise les éditions 64 bits de Windows 10 (à partir de la version 1607) et Windows 11. La compatibilité avec chaque version doit être confirmée par les essais décrits dans [la matrice de compatibilité Windows](docs/WINDOWS_COMPATIBILITY.md). Les tests CI sur Windows Server 2022 et 2025 ne remplacent pas les essais sur les éditions clientes Windows 10/11. Windows 7 et Windows 8.1 ne sont pas annoncés comme compatibles à ce stade.

## Environnement technique

Python 3.10, PySide2/Qt5, SQLite, SQLAlchemy, Argon2, Cryptography, openpyxl, xlrd, pyodbc, Pytest, PyInstaller et Inno Setup. Le programme est distribué en x64 ; les besoins en pilotes Access ODBC/ACE sont distincts de la compatibilité générale de l'application.

## Confidentialité

Ne jamais ajouter de vrais dossiers de détenus, identifiants, documents personnels ou données médicales au dépôt GitHub. Utiliser exclusivement des exemples fictifs.
