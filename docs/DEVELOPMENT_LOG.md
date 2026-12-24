# Journal de développement — PKANGBAYI

## Initialisation du dépôt
- Date : 2026-12-24.
- Dépôt privé : melchimayanimelma-pixel/PKANGBAYI.
- Branche stable : main.
- Branche de travail : develop, créée à partir de main.
- README initial enrichi : objectifs, principes hors ligne, confidentialité et liens vers la documentation.
- Documentation ajoutée : CONTINUITY, PROJECT_SPEC, LEGAL_MATRIX, ARCHITECTURE, DEVELOPMENT_LOG et NEXT_STEPS.
- Dépendances initiales déclarées dans requirements.txt.
- Pipeline GitHub Actions Windows ajouté : installation des dépendances et exécution de Pytest.
- Premier test de structure documentaire ajouté.

## Validation CI Windows — 24 décembre 2026
- Branche : develop.
- Commit testé : b503311896445361755673cdb34f709013655847.
- Exécution GitHub Actions : 51546304800.
- Résultat : succès.
- Environnement : Windows Server 2025, Python 3.12.
- Dépendances : installation réussie (PySide6, SQLAlchemy, argon2-cffi, cryptography, pytest, pytest-qt).
- Commande : `python -m pytest -q tests`.
- Résultat Pytest : `1 passed in 0.02s`.
- Portée : test de structure documentaire uniquement ; aucune logique métier n'est couverte.
- Correction préalable : le workflow a été ajusté pour lancer explicitement le dossier `tests` après une exécution précédente ayant retourné `no tests ran`.

## Inspection des prototypes historiques — 24 décembre 2026
- `PrisonTech_Desktop_v2.zip` : contient une interface PySide6, initialisation SQLite, comptes locaux, hachage Argon2id, permissions par rôle, journal d'audit et lecture Access via ODBC en lecture seule.
- `PrisonTech_Starter.zip` : prototype plus ancien, moins complet.
- Réutilisation possible après refactorisation : initialisation de l'application, base de l'authentification Argon2id, lecteur Access en lecture seule, éléments d'interface.
- À ne pas considérer comme validé : permissions fines, modèle détenu/dossier, sécurité globale, audit inviolable, chiffrement des pièces, sauvegarde/restauration, workflows juridiques et installateur.
- Aucun prototype ne doit être utilisé avec des données réelles.

## Convention pour chaque entrée
Pour chaque étape, consigner :
- Date UTC.
- Branche et commit SHA.
- Objectif et décisions.
- Fichiers ajoutés/modifiés.
- Tests exécutés et résultats réels.
- Problèmes rencontrés et solutions.
- Risques ou points juridiques à valider.
- Étape suivante.

## État global
- Dépôt et CI : initialisés ; dernier test structurel réussi.
- Modules applicatifs métier : non commencés.
- Installateur Windows : non construit.
- Prochaine étape : matrice juridique des responsabilités du greffe, puis modèle de données et premier module vertical registre d'écrou/dossier individuel.
