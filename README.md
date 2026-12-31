# PKANGBAYI

**Logiciel de gestion pénitentiaire — République démocratique du Congo**

PKANGBAYI est une application de bureau Windows destinée à soutenir les fonctions du greffe pénitentiaire, dans le respect de la répartition légale des compétences.

## Principes non négociables

- Fonctionnement local 100 % hors ligne.
- Comptes limités au greffier principal et au greffier.
- Données locales persistantes et traçabilité des opérations sensibles.
- Documents stockés sous forme chiffrée.
- Sauvegardes USB chiffrées et restauration complète à valider.
- Importation de données historiques depuis Excel/CSV et Microsoft Access, sans modification des fichiers sources.
- Aucune décision judiciaire ou administrative automatisée.
- Données fictives uniquement dans les tests.

## État du projet

Le socle applicatif Windows, l'authentification, le registre d'écrou initial, les services de personnes, de documents et de titres, ainsi que plusieurs écrans de consultation sont présents.

La compilation Windows et les tests automatisés du commit de référence `8aeaec2a8847bc1926aaea1d1d0c8c61eea80bf3` ont réussi le 31 décembre 2026 : 29 tests passent ; l'installateur a été créé et son démarrage Qt testé dans GitHub Actions.

**PKANGBAYI reste en phase de finalisation fonctionnelle.** L'importation Excel/Access, la sauvegarde/restauration complète, plusieurs interfaces métier et les tests de bout en bout doivent encore être développés et vérifiés. Le succès de la compilation ne vaut pas validation de toutes les fonctions.

Consulter le [rapport d'audit de finalisation](docs/FINALISATION_AUDIT.md) pour l'état détaillé et l'ordre des travaux.

## Documentation du projet

1. [Continuité du projet](docs/CONTINUITY.md)
2. [Cahier des charges](docs/PROJECT_SPEC.md)
3. [Matrice juridique](docs/LEGAL_MATRIX.md)
4. [Architecture](docs/ARCHITECTURE.md)
5. [Journal de développement](docs/DEVELOPMENT_LOG.md)
6. [Prochaines étapes](docs/NEXT_STEPS.md)
7. [Audit de finalisation](docs/FINALISATION_AUDIT.md)

## Environnement technique actuel

Python 3.10, PySide2/Qt5, SQLite, SQLAlchemy, Argon2, Cryptography, Pytest, PyInstaller et Inno Setup. La cible de compatibilité annoncée est Windows 10 version 1607 ; elle doit être vérifiée sur des postes représentatifs.

## Confidentialité

Ne jamais ajouter de vrais dossiers de détenus, identifiants, documents personnels ou données médicales au dépôt GitHub. Utiliser exclusivement des exemples fictifs.
