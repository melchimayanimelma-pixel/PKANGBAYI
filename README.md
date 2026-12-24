# PKANGBAYI

**Logiciel de gestion pénitentiaire — République démocratique du Congo**

PKANGBAYI est un projet de logiciel de bureau Windows destiné à soutenir la gestion pénitentiaire, avec une priorité initiale donnée aux fonctions du greffe. La conception est fondée sur les textes juridiques applicables en RDC et sur une séparation stricte des responsabilités.

## Principes
- Fonctionnement local 100 % hors ligne.
- Comptes individuels et permissions par rôle.
- Traçabilité des consultations et modifications sensibles.
- Sauvegardes USB chiffrées et restauration vérifiée.
- Import Microsoft Access en lecture seule.
- Aucune décision judiciaire ou administrative automatisée.
- Données fictives uniquement dans les tests.

## État du projet
Le dépôt contient le cahier des charges initial, la matrice juridique de travail, l'architecture cible, les consignes de continuité et un premier pipeline CI Windows. **Aucun module métier ni installateur n'est encore déclaré prêt pour utilisation.**

## Démarrage du développement
Consulter en premier :
1. [Continuité du projet](docs/CONTINUITY.md)
2. [Cahier des charges](docs/PROJECT_SPEC.md)
3. [Matrice juridique](docs/LEGAL_MATRIX.md)
4. [Architecture](docs/ARCHITECTURE.md)
5. [Journal de développement](docs/DEVELOPMENT_LOG.md)
6. [Prochaines étapes](docs/NEXT_STEPS.md)

## Environnement prévu
Python 3.12, PySide6, SQLite, Pytest et GitHub Actions Windows. Voir `requirements.txt`.

## Confidentialité
Ne jamais ajouter de vrais dossiers de détenus, identifiants, documents personnels ou données médicales au dépôt GitHub. Utiliser exclusivement des exemples fictifs.
