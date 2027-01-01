# Registre des mouvements, incidents et archives

Ce module ajoute un registre de traçabilité des opérations documentées du greffe.

## Périmètre
- **Mouvement/transfert** : conserve la date, la référence de l'acte, l'origine, la destination et la description fournie. Il ne change jamais l'établissement, le lieu de détention, le titre, l'inscription au registre ou la situation juridique.
- **Incident** : conserve une description factuelle et sa date de survenance. Le logiciel ne qualifie pas juridiquement les faits et ne déclenche aucune mesure.
- **Archive/classement** : conserve la référence et l'emplacement de classement. Cette inscription ne supprime ni ne déplace automatiquement les documents et ne clôture aucun dossier.

Toutes les opérations exigent une permission en base, un dossier individuel existant, une date avec fuseau horaire, une description et un motif de traçabilité. Elles sont enregistrées dans une transaction SQLite et journalisées dans le journal append-only.

## Limites
Les champs sont des renseignements saisis par le greffe et ne remplacent pas l'acte officiel, les registres papier, les décisions des autorités ou la validation juridique des procédures de transfert et d'archivage. Le module n'est pas une certification de conformité juridique.
