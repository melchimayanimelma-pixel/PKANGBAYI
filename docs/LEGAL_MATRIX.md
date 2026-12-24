# PKANGBAYI — MATRICE JURIDIQUE ET FONCTIONNELLE DU GREFFE

**Version de travail : 0.2 — 24 décembre 2026**  
**Périmètre :** établissement pénitentiaire en RDC, priorité au greffe d'une prison centrale.  
**Avertissement :** document de conception. Ce n'est ni un avis juridique ni une certification de conformité. Les textes doivent être rapprochés des exemplaires authentiques du Journal officiel et des textes d'application avant toute automatisation sensible.

## 1. Méthode et statuts

Chaque ligne distingue le fondement, l'acteur décisionnaire ou responsable, le rôle du greffe, la fonctionnalité logicielle et le niveau de vérification.

- **Vérifié — source reproduite** : disposition lue dans une reproduction consultable du texte, sans contrôle matériel de l'exemplaire authentique du Journal officiel.
- **À valider juridiquement** : interprétation, articulation entre textes ou circuit de signature à confirmer.
- **Non attribué au greffe** : compétence d'un autre service/autorité ; PKANGBAYI ne doit pas la transférer au greffe.
- **Bloqué avant automatisation** : règle insuffisamment certaine pour produire une décision automatique.

## 2. Sources de travail

1. **Loi n° 23/028 du 15 juin 2023** déterminant les principes fondamentaux relatifs au régime pénitentiaire. NATLEX/OIT indique une entrée en vigueur au 7 août 2023. Une reproduction consultée indique une publication au Journal officiel, première partie, numéro spécial du 8 juillet 2023, et comporte 30 articles. L'exemplaire authentique complet doit être contrôlé avant validation finale.
2. **Arrêté ministériel n° 116/CAB/ME/MIN/J&GS/2019 du 17 avril 2019**, règlement d'ordre intérieur des établissements pénitentiaires « modèle type », publié au J.O.RDC du 15 mai 2019, n° 10, col. 57. Reproduction PDF consultable.
3. **Journal officiel de la RDC** : source d'autorité pour authentifier les textes, publications et modifications.

Sources consultées :
- NATLEX/OIT, notice loi 23/028 : https://natlex.ilo.org/dyn/natlex2/r/natlex/fe/details?p3_isn=118092
- Reproduction loi 23/028 : https://lexotheque.com/loi/loi-23-028
- Arrêté 116/2019, reproduction PDF : https://www.droitcongolais.info/files/355.04.19-Arrete-du-17-avril-2019_reglement-penitencier.pdf
- Présidence RDC, Journal officiel : https://presidence.cd/services/3/journal_officiel

## 3. Principes juridiques de conception

1. La loi 23/028 est postérieure à l'arrêté de 2019. Son article 29 abroge les dispositions antérieures contraires. Il faut un contrôle de compatibilité disposition par disposition : l'arrêté de 2019 n'est ni globalement annulé ni présumé inchangé.
2. L'article 27 de la loi 23/028 prévoit la libération à l'expiration de la validité du titre justifiant l'inscription au registre d'écrou et impose une notification préalable au magistrat instructeur pour le prévenu. Les articles 114 à 116 de l'arrêté de 2019 doivent être articulés avec cette règle plus récente.
3. La loi confie la libération au directeur. Le logiciel signale, documente et prépare ; il ne libère personne et ne signe aucun acte.
4. La tenue d'un dossier par le greffe ne lui confère pas le pouvoir de décider du placement, d'une sanction, d'une permission ou d'une libération.
5. La liste des registres de l'article 32 concerne l'établissement ; elle ne prouve pas que le greffe en est le propriétaire.
6. Les dossiers médicaux sont établis par le médecin. Le greffe ne doit pas avoir un accès général aux informations médicales.
7. Aucun remplacement des registres papier par une version numérique seule n'est présumé autorisé.

## 4. Matrice des tâches et responsabilités

| ID | Fondement | Tâche / obligation | Acteur décisionnaire ou responsable | Rôle légitime du greffe | Fonction PKANGBAYI | Statut / réserve |
|---|---|---|---|---|---|---|
| LEG-01 | Loi 23/028, art. 2-3 | Distinguer prévenu, condamné, détenu et mesure privative de liberté ; l'exécution est assurée par l'administration pénitentiaire | Autorité judiciaire pour la décision ; administration pénitentiaire pour l'exécution | Qualifier le statut à partir des actes reçus et maintenir l'historique | Catégories pénales distinctes, statut daté, pièce justificative obligatoire | Vérifié — source reproduite ; contrôle JO requis |
| LEG-02 | Loi 23/028, art. 5-10 | Organisation de l'administration pénitentiaire et statut du personnel | Direction générale, directions régionales, direction de l'établissement | Travailler dans la chaîne hiérarchique et tracer les transmissions | Référentiel établissement/services/agents et circuits de validation | À valider pour organigramme détaillé et textes d'application |
| LEG-03 | Arrêté 116/2019, art. 4-5 | Distinguer direction, administratif, greffe, économat, comptabilité, surveillance, santé, réinsertion/travail et technique | Direction de l'établissement | Assurer les tâches propres au greffe et collaborer avec les autres services | Modules cloisonnés et affectation d'un service propriétaire à chaque registre | Vérifié — source reproduite |
| LEG-04 | Arrêté 116/2019, art. 6-8 | Direction générale, administration, sécurité, exécution des actes et rapports ; rôle du directeur adjoint | Directeur ; adjoint dans les conditions du texte | Préparer et transmettre les éléments relevant du greffe ; ne pas se substituer à la direction | Visa/validation direction, délégation temporaire tracée, historique des signatures | Vérifié — source reproduite |
| LEG-05 | Arrêté 116/2019, art. 9, points 1-6 | Suivi journalier des dossiers judiciaires et pénitentiaires ; application/suivi des peines ; transferts ; préparation des propositions de libération conditionnelle et demandes de grâce ; régularisation des détentions préventives | Greffe sous l'autorité de la direction ; décision finale par l'autorité légalement compétente | Tenir les dossiers à jour, préparer les dossiers et suivre les échéances | Dossier individuel, agenda des titres, suivi des peines, transfert, préparation des dossiers conditionnels/grâce, registre de régularisation | Vérifié — source reproduite ; circuits à valider |
| LEG-06 | Arrêté 116/2019, art. 9, dernier tiret | Formulation reproduite : « rapporter à l'autorité supérieure le secrétariat, la comptabilité, l'économat » | Non déterminé | Ne pas attribuer cette phrase au greffe à ce stade | Aucune fonctionnalité de comptabilité/économat attribuée au greffe sur ce fondement | Bloqué : formulation ambiguë ; vérifier l'original et la ponctuation du JO |
| LEG-07 | Loi 23/028, art. 27 ; arrêté 116/2019, art. 30 | Aucune admission sans titre légal de détention prescrit par la loi | Autorité judiciaire émet le titre ; direction assure l'admission | Contrôler la présence, l'identité apparente, la nature, la date, l'émetteur et la validité ; signaler une pièce absente ou expirée | Assistant d'admission avec liste des titres ; pièces jointes ; contrôle de complétude ; aucune validation ordinaire sans titre | Vérifié — source reproduite ; liste à confronter aux textes procéduraux à jour |
| LEG-08 | Arrêté 116/2019, art. 31-33 | Dossier pénal individuel et fiche/registre d'écrou pour chaque détenu ; contenu du registre | Directeur ; fonctionnaire chargé du greffe sous son autorité | Créer et tenir le dossier et la fiche ; saisir les données prescrites | Registre d'écrou séquentiel, fiche imprimable, champs obligatoires, signatures/empreintes consignées | Vérifié — source reproduite ; forme papier à confirmer |
| LEG-09 | Arrêté 116/2019, art. 32 | Liste de 27 registres de l'établissement | Direction, avec répartition interne des services | Tenir les registres confiés au greffe | Catalogue des 27 registres, chacun avec propriétaire, lecteurs et valideur configurables | Vérifié — liste reproduite ; attribution à établir |
| LEG-10 | Arrêté 116/2019, art. 34 | Dossier pénal suit le détenu en transfert ; nouveau numéro d'écrou au lieu d'accueil ; fiche d'écrou conservée dans l'établissement d'origine | Greffes des établissements concernés sous autorité des directions | Préparer le dossier, lister les pièces, enregistrer sortie et accusé de réception | Workflow de transfert avec origine/destination, numéro local, bordereau, pièces, réception et historique | Vérifié — source reproduite ; modalités de transport à valider |
| LEG-11 | Arrêté 116/2019, art. 35 | Mise à jour du dossier : comportement, travail, activités, décisions administratives, sanctions et réinsertion | Services compétents produisent les informations ; direction supervise | Intégrer les décisions et rapports officiellement transmis | Chronologie et pièces ; champs séparés par service et droits d'accès | Vérifié — source reproduite ; le greffe ne modifie pas les rapports d'autres services |
| LEG-12 | Arrêté 116/2019, art. 36 | Le directeur tient ou fait tenir les registres et imprimés prescrits | Directeur | Tenir ceux qui lui sont confiés et signaler les manquants | Paramétrage des registres, pagination, clôture, impression et journal des corrections | Vérifié — source reproduite |
| LEG-13 | Arrêté 116/2019, art. 37 | Informer la personne admise des lois/règlements, droits et devoirs | Administration pénitentiaire/direction ; exécution matérielle à préciser | Enregistrer date, langue, support et preuve si le greffe est chargé de la formalité | Checklist d'information et reçu signé, sans présumer que le greffe est seul responsable | Vérifié — source reproduite ; responsable opérationnel à confirmer |
| LEG-14 | Arrêté 116/2019, art. 38 | Biens déposés consignés en présence du détenu ; signature/empreinte et copie du PV | Directeur reçoit et consigne ; service dépositaire à identifier | Référencer le PV si confié ; ne pas gérer biens/caisse sans mandat | Registre des biens, reçu, inventaire, remise contre décharge, accès séparé | Vérifié — source reproduite ; propriétaire à confirmer |
| LEG-15 | Arrêté 116/2019, art. 39, 51-62 ; loi 23/028, art. 32-33 | Examen médical à l'admission, dossier médical individuel et soins assurés par personnel médical | Médecin/service de santé | Recevoir uniquement les informations administratives strictement nécessaires | Cloisonnement médical ; interface limitée aux statuts opérationnels autorisés ; journal des accès | Vérifié — sources reproduites ; confidentialité à approfondir |
| LEG-16 | Arrêté 116/2019, art. 40 ; loi 23/028, art. 34-36 | Séparation prévenus/condamnés, hommes/femmes/mineurs et prise en compte de situations particulières | Direction pour l'affectation ; surveillance applique | Maintenir le statut et transmettre les données ; ne pas décider seul du quartier/cellule | Alertes de conflit de catégorie et affichage du placement validé par la direction | Vérifié — source reproduite ; vulnérabilités à compléter |
| LEG-17 | Arrêté 116/2019, art. 59-61 | Décès et incidents graves : inscription aux registres et information des autorités | Directeur informe ; médecin constate le décès ; services compétents rapportent les faits | Mettre à jour le dossier après réception des actes officiels et tracer les notifications | Workflow décès/incident, certificat/rapport, horodatage et preuve de transmission | Vérifié — source reproduite ; destinataires/délais à confirmer selon cas |
| LEG-18 | Arrêté 116/2019, art. 70-81 | Correspondance, visites, permis de visite et confidentialité avocat-client | Directeur pour certaines restrictions/permis ; autorité judiciaire pour permis des prévenus ; personnel désigné pour contrôle | Enregistrer les décisions et mouvements selon habilitation ; protéger les échanges confidentiels | Registres correspondance/visites ; restrictions sur décision tracée ; catégorie confidentielle avocat/autorité | Vérifié — source reproduite ; articulation loi 2023 à valider |
| LEG-19 | Arrêté 116/2019, art. 82-97 | Travail pénitentiaire, sélection, pécules et registre associé | Direction/commission/services de travail ; comité compétent pour revenus | Participation du représentant du greffe à la commission (art. 94) ; mise à jour du dossier sur pièces officielles | Participation/avis tracé ; procès-verbal ; renvoi au service financier pour pécules | Vérifié — source reproduite ; règles financières à valider |
| LEG-20 | Arrêté 116/2019, art. 98-104 | Calcul de durée de peine et prise en compte de détention préventive | Autorités judiciaires fixent peine/décisions ; greffe suit l'exécution | Relever dates et décisions ; calcul de contrôle ; documenter hypothèses et corrections | Calculateur explicable, événements, double contrôle et validation humaine | Bloqué avant automatisation : compatibilité avec loi 2023 et droit pénal/procédure à vérifier |
| LEG-21 | Loi 23/028, art. 27 | Nul ne peut être détenu sans titre légal établi par l'autorité judiciaire compétente. Le directeur libère à l'expiration de la validité du titre justifiant l'écrou. Pour le prévenu, le directeur avise le magistrat instructeur deux jours avant l'expiration, par courrier avec accusé de réception ; copie au chef de l'office dont dépend le magistrat et à l'autorité pénitentiaire. À l'arrivée du terme, le directeur procède à la libération et en rend compte à sa hiérarchie et au chef de l'office du magistrat instructeur. | Autorité judiciaire pour le titre ; directeur pour l'avis, la libération et le rapport ; magistrat instructeur et autorités destinataires pour information | Tenir les dates et pièces, préparer l'avis et ses copies, suivre l'accusé de réception, alerter le directeur et conserver la preuve ; aucune décision ou libération par le greffe/logiciel | Échéance calculée à partir de la validité enregistrée ; alertes anticipées ; projet de courrier multi-destinataires ; suivi de remise/AR ; journal des validations et de l'acte du directeur | Vérifié — texte retrouvé dans une reproduction du Journal officiel du 8 juillet 2023 ; contrôle matériel de l'exemplaire officiel et des règles de computation du délai encore requis |
| LEG-22 | Arrêté 116/2019, art. 105-113 ; loi 23/028, art. 37-42 | Permissions de sortie et aménagements | Selon loi 2023 : Commission de suivi de l'application des peines ou responsable de l'administration pénitentiaire dans les cas prévus | Vérifier les pièces, préparer le dossier, enregistrer départ/retour et conditions | Demande, décision, horaires, conditions, escorte, retour et incidents | À valider : la loi 2023 prime en cas de contradiction ; reprendre exactement les compétences |
| LEG-23 | Loi 23/028, art. 37-44 ; arrêté 116/2019, art. 9 | Placement extérieur, semi-liberté, corvée extérieure, permission, libération conditionnelle | Commission et autorités désignées par la loi ; direction/services concernés | Préparer les pièces, vérifier les données factuelles et suivre la décision | Dossier, commission, PV, décision, conditions et échéances | À valider : composition, quorum, critères et procédure dans le texte officiel complet |
| LEG-24 | Arrêté 116/2019, art. 114-116 ; loi 23/028, art. 27 | Formalités de sortie, billet d'élargissement, signature du registre et restitution des biens | Directeur signe et exécute la libération ; service dépositaire restitue les biens | Préparer le dossier, contrôler les pièces et autres titres signalés, enregistrer après ordre | Checklist, visa directeur, billet, date/heure réelle, signature, reçu des biens, archivage | À valider : ne pas coder l'arrêté isolément de l'art. 27 de la loi 2023 |
| LEG-25 | Arrêté 116/2019, art. 117 et suivants | Discipline et sanctions | Autorités disciplinaires prévues par le règlement et direction | Consigner la décision régulièrement prononcée et reçue ; ne pas prononcer de sanction | Registre, pièce justificative, auteur, date, durée et recours si applicable | À valider : procédure complète et garanties à extraire |
| LEG-26 | Arrêté 116/2019, art. 27-29 | Autorisation d'accès et registre des visiteurs/personnes entrant ou sortant | Directeur et service d'accueil/surveillance | Consultation limitée si nécessaire à un dossier | Registre des visiteurs distinct du registre d'écrou | Vérifié — source reproduite ; service propriétaire à confirmer |

## 4 bis. Précision importante sur l'article 27 de la loi 23/028\n\nLe texte reproduit au Journal officiel du 8 juillet 2023 précise les destinataires de la copie de l'avis préalable : le chef de l'office dont dépend le magistrat instructeur et l'autorité pénitentiaire. Il prévoit également que le directeur procède à la libération dès l'arrivée du terme et en fait rapport à sa hiérarchie et au chef de l'office du magistrat instructeur. Le greffe prépare et trace les éléments ; le directeur demeure l'acteur légal explicitement désigné. Les règles de computation des deux jours, la forme de l'accusé de réception et les modalités pratiques restent à confirmer.\n\n## 5. Règles logicielles impératives

- Aucune admission ordinaire sans pièce de détention ; absence de titre = alerte bloquante, pas de contournement libre.
- Séparer statut pénal, titre juridique et localisation physique.
- Distinguer date du titre, date de notification, date d'écrou, début de peine, échéance du titre et fin théorique de peine.
- Aucune suppression silencieuse d'un titre, d'une décision, d'une sortie ou d'une modification ; toute correction est une nouvelle écriture justifiée.
- Une alerte ou un calcul n'est jamais un ordre ni une autorisation de libération.
- Transfert traçable, numéro local à l'arrivée et conservation de la fiche d'écrou d'origine conformément à l'art. 34, sous réserve de validation.
- Permissions distinctes pour greffe, direction, surveillance, santé, économat/comptabilité et administration technique.
- Données médicales non exposées au greffe par défaut.
- Prévoir impression, pagination, signatures, accusés et pièces ; ne pas présumer que le numérique remplace le papier.
- Mode hors ligne strict : aucune transmission automatique ; sauvegardes USB chiffrées et auditées.

## 6. Points à résoudre avant le premier module opérationnel

1. Authentifier les exemplaires du Journal officiel de la loi 23/028 et de l'arrêté 116/2019.
2. Vérifier mot à mot l'article 27 de la loi 23/028, notamment destinataires des copies et délai d'avis.
3. Établir la compatibilité de chaque disposition de l'arrêté de 2019 avec la loi de 2023.
4. Clarifier le dernier tiret de l'article 9 de l'arrêté 2019 ; ne pas l'attribuer au greffe sans preuve.
5. Vérifier les textes d'application sur la Commission de suivi, les permissions, la semi-liberté, le placement extérieur et la libération conditionnelle.
6. Attribuer chacun des 27 registres de l'article 32 à son service propriétaire.
7. Valider les modèles physiques du registre d'écrou, fiche d'écrou, dossier pénal, billet d'élargissement et bordereaux de transfert.
8. Faire valider les calculs de peine et les cas complexes par un juriste et les autorités compétentes.
9. Déterminer les règles de conservation, d'archivage, de consultation et de protection des données.
10. Confirmer si les registres numériques peuvent remplacer ou seulement compléter les registres papier.

## 7. Prochaine étape technique

Définir le modèle de données du premier module vertical : (1) identité avec homonymes ; (2) dossier pénal individuel ; (3) titres et décisions ; (4) registre d'écrou et numéro séquentiel ; (5) alertes d'échéance du titre ; (6) audit et pièces ; (7) impression des fiches et registres.

Aucun test ne doit utiliser des données réelles de personnes détenues.
