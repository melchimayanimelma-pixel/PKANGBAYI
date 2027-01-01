# Compatibilité Windows — PKANGBAYI

Mise à jour : 1er janvier 2027  
Branche de référence : `develop`  
Commit de départ de cette matrice : `561a0335405ccee9b5c958ac24534d2a40a13ac8`

## Objectif

PKANGBAYI doit prendre en charge plusieurs générations de Windows, et non être limité à Windows 10 version 1607. La cible principale est Windows 10 x64 à partir de la version 1607, ainsi que Windows 11 x64.

Une cible déclarée n'est pas automatiquement une compatibilité démontrée. Les statuts ci-dessous distinguent l'objectif, les vérifications CI et les essais physiques.

## Matrice de prise en charge

| Système | Statut actuel | Conditions de validation |
|---|---|---|
| Windows 10 1607 x64 | Cible historique prioritaire ; validation physique restante | Installation, démarrage, authentification, base SQLite, documents chiffrés, import, sauvegarde/restauration et mise à niveau sur un poste réel |
| Windows 10 1803 / 1809 / 1903 x64 | Cible | Même suite de tests sur environnements représentatifs |
| Windows 10 2004 / 20H2 / 21H1 / 21H2 / 22H2 x64 | Cible | Même suite de tests ; ne pas extrapoler à partir d'un seul build |
| Windows 11 x64 | Cible | Installation, démarrage, authentification, stockage, import, sauvegarde/restauration et mise à niveau |
| Windows 8.1 x64 | À évaluer ; non annoncé compatible | Audit des prérequis Python, Qt, runtime VC++ et cryptographie, puis tests dédiés |
| Windows 7 x64 | À évaluer ; non annoncé compatible | Ne pas activer sans preuve de compatibilité et évaluation de sécurité des dépendances |

Les architectures ARM64 et 32 bits ne sont pas incluses dans la cible actuelle.

## Ce que la CI vérifie

Le workflow `.github/workflows/ci.yml` exécute les tests sur :
- `windows-2022` ;
- `windows-2025`.

Ces runners sont des environnements Windows Server hébergés par GitHub. Ils servent à détecter des régressions entre environnements Windows récents ; ils ne sont pas des preuves de fonctionnement sur chaque édition cliente de Windows 10, notamment 1607, ni sur toutes les versions de Windows 11.

Le workflow de packaging construit l'application x64, crée l'installateur Inno Setup, l'installe silencieusement sur son runner et vérifie le démarrage de Qt. Cette vérification valide le paquet dans cet environnement uniquement.

## Tests requis pour déclarer une version compatible

Pour chaque version cliente de Windows annoncée comme prise en charge, vérifier sur une machine ou une image VM représentative :

1. Installation propre et désinstallation.
2. Démarrage après installation et après redémarrage Windows.
3. Création du premier compte greffier principal et authentification.
4. Création, consultation et modification d'un dossier fictif.
5. Accès aux documents et chiffrement/déchiffrement.
6. Import de fichiers fictifs Excel, CSV et Access (Access dépend du pilote ACE/ODBC compatible avec l'architecture).
7. Sauvegarde chiffrée vers USB et vérification d'intégrité.
8. Restauration sur le même profil Windows, puis test séparé sur un autre profil/ordinateur autorisé.
9. Mise à niveau depuis la version précédente sans perte des données locales.
10. Vérification des journaux et des erreurs Windows.

Consigner pour chaque essai : édition, version/build, architecture, matériel ou VM, version de l'installateur, commit, résultat et anomalies.

## Contraintes techniques

- Conserver Python 3.10 et PySide2/Qt5 tant que les tests confirment leur adéquation aux cibles.
- Éviter les API Windows récentes sans solution de repli.
- Vérifier les DLL Qt, le runtime Microsoft Visual C++ et les dépendances cryptographiques.
- Garder les données utilisateur hors du répertoire d'installation afin que les mises à niveau ne les écrasent pas.
- Ne pas exiger de connexion Internet pour les fonctions métier.
- Le pilote Microsoft Access/ACE peut être nécessaire à l'import Access ; son absence doit produire un message explicite, sans bloquer les autres fonctions.
- Ne jamais présenter Windows 7, Windows 8.1 ou une version cliente de Windows comme testée si aucun essai correspondant n'a été effectué.

## État de validation au commit de départ

- CI historique : tests réussis sur un runner `windows-latest`.
- Packaging historique : installateur construit et installé silencieusement sur un runner Windows, avec test de chargement `QApplication` / `QWidget`.
- Non démontré par ces résultats : essais physiques sur Windows 10 1607, chaque version intermédiaire de Windows 10, Windows 11, restauration DPAPI sur un autre profil et restauration USB après remplacement d'ordinateur.

La compatibilité annoncée doit être mise à jour uniquement à partir de résultats reproductibles.
