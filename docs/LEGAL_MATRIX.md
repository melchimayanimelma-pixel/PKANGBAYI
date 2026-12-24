# Matrice juridique — PKANGBAYI

## Méthode
Aucune règle métier sensible ne doit être codée sur la base d'un résumé non vérifié. Pour chaque exigence : texte, article, citation exacte ou paraphrase contrôlée, acteur responsable, fonctionnalité, statut, question ouverte et date de vérification.

Statuts :
- **À vérifier** : source officielle ou formulation exacte à retrouver.
- **Vérifié dans une source secondaire** : texte consulté, mais Journal officiel non encore contrôlé.
- **À valider** : interprétation ou répartition pratique à confirmer par juriste/autorité pénitentiaire.
- **Validé** : source officielle et interprétation confirmées.

## Sources principales
| Source | Portée | Statut |
|---|---|---|
| Loi n° 23/028 du 15 juin 2023 déterminant les principes fondamentaux relatifs au régime pénitentiaire | Cadre légal supérieur récent | Texte identifié ; contrôle du Journal officiel requis |
| Arrêté ministériel n° 116/CAB/ME/MIN/J&GS/2019 du 17 avril 2019, règlement d'ordre intérieur modèle type | Organisation et fonctionnement des établissements | Texte identifié ; compatibilité avec la loi 2023 à vérifier article par article |

## Exigences préliminaires issues de l'arrêté de 2019 — non encore validées comme droit actuellement applicable
| Référence | Sujet rapporté | Implication logicielle envisagée | Responsable / réserve | Statut |
|---|---|---|---|---|
| Art. 4 | Services de l'établissement, dont greffe, direction, santé, surveillance, économat/comptabilité | Cloisonnement des modules et responsabilités | Ne pas confondre présence d'un service et compétence exclusive | À vérifier |
| Arts. 6–7 | Attributions et responsabilité de la direction | Workflow de validation/visa selon acte | Direction, non substituée par logiciel | À vérifier |
| Art. 9 | Tâches attribuées au greffe : suivi des dossiers judiciaires et pénitentiaires, application/suivi des peines, transferts, préparation de propositions et régularisation | Dossier pénal, échéances, transferts, préparation de dossiers | Vérifier chaque terme exact et les textes ultérieurs | À vérifier |
| Arts. 30–31 | Admission sur titre légal ; dossier pénal individuel et registre d'écrou | Contrôle documentaire d'admission et dossier | Autorité d'admission/direction à distinguer du travail d'enregistrement | À vérifier |
| Art. 32 | Liste de 27 registres institutionnels | Catalogue numérique/édition des registres | Ne pas attribuer tous les registres au greffe | À vérifier |
| Art. 33 | Champs du registre d'écrou | Modèle de données et fiche imprimable | Vérifier conformité et maintien éventuel du registre papier | À vérifier |
| Art. 34 | Dossier pénal suit le détenu lors du transfert ; conservation/archivage | Chaîne de transfert et archivage | Durées et modalités à confirmer | À vérifier |
| Art. 35 | Mise à jour du dossier (comportement, travail, activités, sanctions, réinsertion) | Journal d'événements et pièces | Droits d'accès selon service | À vérifier |
| Arts. 37–40 | Information, biens déposés, examen médical, placement/hébergement | Checklists d'admission et séparation des fonctions | Données médicales réservées au personnel médical ; placement à valider par autorité | À vérifier |
| Arts. 51–60 | Service médical et dossiers de santé | Module médical séparé ou interface minimale | Pas d'accès libre du greffe aux dossiers médicaux | À vérifier |
| Art. 61 | Signalement d'incidents graves | Registre/notification interne traçable | Circuit d'alerte et destinataires à confirmer | À vérifier |
| Arts. 98–104 | Calculs et exécution des peines | Calculateur indicatif avec historique | Règles exactes, imputations et exceptions à vérifier avant codage | À vérifier |
| Arts. 114–116 | Formalités de libération selon les cas | Checklist de sortie et contrôle humain | Ne jamais décider automatiquement la libération | À vérifier |

## Loi n° 23/028 de 2023
- Article 29 : dispositions antérieures contraires abrogées (formulation exacte à contrôler sur le texte officiel).
- Article 30 : entrée en vigueur 30 jours après publication (date de publication officielle à confirmer).
- Toute disposition de l'arrêté de 2019 doit être examinée à la lumière de cette loi et des textes d'application postérieurs.
- Les numéros d'articles et le contenu des dispositions relatives aux mesures d'aménagement, commissions et réinsertion ne doivent pas être intégrés au logiciel avant vérification du texte intégral.

## Principes de conformité
1. Le logiciel enregistre et suit les décisions ; il ne les crée pas.
2. Le calcul d'une échéance ou d'une peine est indicatif jusqu'à validation par un agent habilité et, si nécessaire, l'autorité compétente.
3. Toute libération doit tenir compte de toutes les causes/titres de détention applicables ; l'alerte ne vaut pas autorisation.
4. Les responsabilités des 27 registres doivent être établies individuellement.
5. Les documents médicaux sont cloisonnés.
6. La version papier reste requise tant que son remplacement numérique n'est pas officiellement autorisé.

## Questions juridiques ouvertes
- Obtenir les exemplaires officiels authentifiés des deux textes et des textes d'application.
- Confirmer les dispositions de 2019 maintenues après la loi 2023.
- Confirmer les rôles précis du greffe, de la direction et des autres services dans chaque registre.
- Confirmer les formulaires et signatures obligatoires pour admission, transfert et libération.
- Confirmer les règles de conservation, d'archivage, de consultation et de protection des données.
- Faire valider les calculs de peine et les cas complexes avant mise en production.
