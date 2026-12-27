# Q-MVP — matrice d’acceptation consolidée

## Qualification X01–X09 — campagne Phase 16 clôturée, qualification PARTIELLE

Référence `3d7d9f98e24d4c96372f0572d51036045068dc53`, branche de qualification
`codex/qualification-acquisition-x01-x09`. [Rapport initial/final et traçabilité](qualification-acquisition-x01-x09.md).
Les preuves API/CSV sont réutilisées séparément ; **35 nouveaux cas ciblés réussis**
(15 sans base, 20 PostgreSQL isolés), sans relance des suites historiques.
Aucun code de production, donnée DEV existante, déploiement ou migration modifié.

Degrés de démonstration validés par Matar NDIAYE : **SATISFAIT pour X03, X05, X08 ; PARTIEL pour
X01, X02, X04, X06, X07, X09**. SATISFAIT concerne l'exigence actuelle des canaux
livrés et ne constitue ni clôture favorable globale ni qualification physique/industrielle.
Les exigences, préconditions et réserves ne sont pas abaissées. La qualification
globale reste **PARTIELLE, sans GO global d'acquisition**. La campagne Phase 16
est clôturée ; consolidation Git et publication autorisées, sans nouvelle exécution.
Les statuts de la table d'acquisition ci-dessous sont des conclusions techniques
validées dans leur périmètre ; Q-MVP-03, Phase 14 et tous les critères M restent inchangés.

## ING-01.1, FIX-01 et FIX-02 — clôture sur le périmètre testé, 23 décembre 2026

**ING-01.1, FIX-01 et FIX-02 sont officiellement validés humainement le
23 décembre 2026 dans DEV, sur leur périmètre testé.**
[Bilan officiel et consolidation](ing-01-1-consolidation.md).

Les sept scénarios couvrent deux mesures, reçus/provenance, rejeu identique,
conflits, erreurs métier, capteurs non autorisés, doublons et deux profils CSV.
Les onze corrections FIX-01 sont validées dans cette portée. FIX-02 valide
visuellement l’espacement local de 8 px entre le sélecteur et Créer une source,
avec le token du design system, sans changement backend ou fonctionnel.
La source initialement absente n’était pas encore créée par l’utilisateur ;
aucun bug de création de source n’est confirmé.

Preuves techniques antérieures conservées : 67 backend, 25 PostgreSQL de socle
et 3 nouveaux tests PostgreSQL, 118 Angular ; 23 tests Acquisition revérifiés
sans cumul. Ces résultats ne sont pas de nouveaux tests de consolidation.
Bundle DEV conservé : main-4NV7QXJT.js, module chunk-GOYXKJ5L.js.
Aucun test, build, redémarrage, accès SQL ou Computer Use supplémentaire pour
consolider. ADMIN et les données DEV ne sont pas modifiés.

Trois commits cohérents : backend/migration/tests, frontend/correctifs/tests,
documentation/clôture ; intégration main exclusivement --ff-only, publication
GitHub sans force-push, branche codex/ing-01-1-csv conservée.
ING-01.2-A/B et ses correctifs restent clos dans leur périmètre antérieur ;
Q-MVP-04 reste clos documentairement uniquement. Aucune nouvelle fonctionnalité.

Q-MVP-03, Phase 14 et les états X01–X09 restent inchangés et ouverts dans
leur qualification globale. Réserves ML, industrielles, performance, sécurité
opérationnelle, accessibilité, responsive, concurrence et restauration/M12
maintenues. Les sections de livraison ci-dessous constituent l’historique.

## Historique — complément technique ING-01.1 avant validation

Le [CSV intégré](ing-01-1-secure-csv-import.md) apporte des preuves ciblées :
64 tests backend, 25 PostgreSQL isolés et 93 Angular réussis, sans cumul des
campagnes répétées. Parsing strict, mapping/limites (X03–X05), contexte/session/
source et confirmations (X01–X02/X09), doublons/conflits/concurrence/rollback
(X06–X07), reçu et lecture/provenance communes (X08) couverts dans les scénarios
testés. Aucune recette CSV humaine acquise à ce stade, aucun fichier admis
automatiquement dans DEV. **Tous les critères X01–X09 restent ouverts** pour
leur qualification globale ; la clôture ING-01.2 et ses preuves sont préservées.
Q-MVP-03, Phase 14 et les réserves ML/industrie/sécurité/restauration sont maintenus.

## Clôture fonctionnelle ING-01.2 — 23 décembre 2026

ING-01.2-A/B, FIX-01 et FIX-02 : **CLOS sur les scénarios humains validés** par
Matar NDIAYE avec son mentor ChatGPT les 22 et 23 décembre 2026.
[Preuves, mesures 42/43, lots et état final des sources](ing-01-2-consolidation.md).
La clôture de fonctionnalité ne clôture aucun critère global X01–X09, Q-MVP-03,
Phase 14 ou M12. La table d'acquisition ci-dessous distingue désormais les
preuves ciblées et la qualification encore ouverte. Aucun test supplémentaire
pendant la consolidation ; aucune qualification exhaustive des profils,
de l'accessibilité ou du responsive.

## Actualisation ING-01.2-A/B et FIX-01 — 22 décembre 2026

Matar NDIAYE déclare les parcours ING-01.2-A/B validés humainement : source
ING012 TEST ANGULAR, lot `9c88cbe5-5cf5-4501-bf68-9d077254acbf`, mesure 43
entreprise 2/capteur 5, 201/200/200/409, révocation puis 401/admitted=0 et
preuves conservées. [Détail et recette FIX-01](ing-01-2-fix-01-ui-traceability.md).
FIX-01 implémente les 27 améliorations, dont une provenance GET isolée par
entreprise. 74 backend, 19 PostgreSQL isolés et 174 Angular réussis, build réussi,
sans cumul avec les campagnes antérieures. Sa recette humaine reste à faire.
Aucun statut global X01–X09, Q-MVP-03, Phase 14 ou M12 n'est clôturé ; réserves
ML, industrielles, performance et restauration maintenues. Les compléments
antérieurs ci-dessous décrivent leur état avant ces preuves humaines.

## Complément antérieur ING-01.2-B

Le backend ING-01.2 est validé humainement selon l’instruction de cette mission.
La [gestion Angular ING-01.2-B](ing-01-2-b-source-management.md) dispose de preuves
techniques ciblées (74 backend, 17 PostgreSQL isolés, 93 Angular et build réussi),
sans recette humaine de l’interface acquise. Les campagnes historiques ne sont
pas cumulées. Aucun statut global X01–X09, Q-MVP-03, Phase 14 ou M12 n’est clôturé
par cette extension ; réserves ML, industrielles et de restauration conservées.

## Complément technique ING-01.2 — recette attendue

La [livraison ING-01.2](ing-01-2-automated-ingestion.md) apporte 74 tests ciblés
et 11 tests PostgreSQL isolés réussis, dont la chaîne d’admission/lecture,
isolation, autorisations, idempotence, collisions, concurrence et rollback.
Ces preuves sont limitées aux scénarios testés ; aucune recette humaine
d’acquisition ni qualification industrielle n’est déclarée acquise.
**X01–X09 restent ouverts** ; l'état NON EXÉCUTÉ du cadrage initial est conservé
dans Q-MVP-04, distinct des preuves verticales ultérieures détaillées dans la
table actualisée ci-dessous. Q-MVP-03, Phase 14, M12 et toutes les réserves sont conservés.
Le texte du cadrage validé ci-dessous est préservé.

## Portée

Matrice issue du cadrage Q-MVP-01 validé, actualisée avec Q-MVP-02 et les
recettes humaines Q-MVP-03/FIX-01/FIX-02 acceptées sur les scénarios vérifiés.
La preuve technique isolée, la recette humaine et la qualification industrielle
restent distinctes. SATISFAIT vaut uniquement dans le périmètre indiqué.
M = MVP logiciel cible, D = démonstration commerciale, C = ouverture client,
P = pilote industriel avec données persistantes.

| ID | Critère et préconditions | Statut consolidé | Preuves et résultat attendu acquis | Complément ou réserve | Blocage GO |
| --- | --- | --- | --- | --- | --- |
| M01 | Identifier entreprises, profils et objets | PARTIEL | Fixtures A/B isolées, G301 en lecture, administrateur à 9 droits et Lecteur à 0 droit vérifiés humainement | Inventaire DEV exhaustif et second tenant positivement exploitable non attestés | C/P, selon périmètre M/D |
| M02 | Parcours transversal avec références cohérentes | PARTIEL | SATISFAIT pour la lecture sur G301 observation/alertes/R102/Maintenance/efficacité/AN/PI ; test transverse sans DML | Exécution complète des commandes de bout en bout non effectuée dans cette recette | M/C/P pour cette portée complète |
| M03 | Isolation A/B avec profils distincts | PARTIEL | Refus isolés A/B et refus humain interentreprises avec écran 403 et session conservée | Couverture humaine positive sur deux tenants et multi-comptes non exhaustive | C/P |
| M04 | Permissions minimales et refus serveur | SATISFAIT | Cas techniques de droits manquants, administrateur à 9 droits et Lecteur à 0 droit observés ; aucun grant ajouté | Portée des scénarios testés, sans revendication d’exhaustivité | M/C/P en cas de défaut |
| M05 | Session valide/invalide et déconnexion | SATISFAIT | F5, accès direct et protection après logout validés ; expiration/révocation couvertes techniquement | Restauration Google non qualifiée | M/C/P sur local-auth ; autre profil à qualifier |
| M06 | Contrats, références, filtres et lecture seule | SATISFAIT | Cohérence des références et contexte conservé ; GET sans DML dans le test transverse ; contrats historiques conservés | Portée des campagnes isolées, sans réaudit global | M/C/P en cas de défaut |
| M07 | Intégrité des commandes métier | PARTIEL | Refus, conflits et faux succès couverts ; preuves PostgreSQL historiques réutilisées | Limites de concurrence PostgreSQL conservées ; pas de nouvelle chaîne complète de commandes | C/P pour les cas non qualifiés |
| M08 | États vides, dégradés et insuffisants | SATISFAIT | Période sans données validée humainement, erreur/vide/délai borné testés, résultat insuffisant préservé | Scénarios d’indisponibilité et accessibilité non exhaustifs humainement | M/D/C/P en cas de défaut sur périmètre retenu |
| M09 | Qualification ML et abstentions visibles | SATISFAIT | Écrans et limites descriptives acceptés ; aucune amélioration physique déduite d’une clôture | Qualification industrielle différée | M/D/C/P si présentation trompeuse |
| M10 | Séparation ADMIN et droits industriels | SATISFAIT | Tests et preuves ADMIN/RBAC antérieurs ; autorité plateforme sans appartenance industrielle implicite | Aucun nouveau parcours ADMIN humain dans Q-MVP-03 | C/P en cas de défaut |
| M11 | Démonstration reproductible et utilisable | PARTIEL | Parcours et écran d’attente acceptés ; réduction humaine de 40–45 à 5–6 s environ | Objectif 3 s NON SATISFAIT ; sélecteur PI intégral non chronométré ; accessibilité non exhaustive | D avec réserve explicite, pas de GO commercial exhaustif |
| M12 | Restauration effective sur cible isolée | DIFFÉRÉ | Procédures et sauvegardes historiques disponibles | Répétition effective à autoriser dans une mission spécifique | P obligatoire, C si données persistantes confiées |

La lecture d’une intervention terminée ou d’une évaluation existante ne prouve
pas que ses commandes ont été exécutées pendant Q-MVP-03.

## Acquisition externe — conclusions techniques validées, réserves maintenues

Les canaux REST JSON ING-01.2 et CSV ING-01.1 sont livrés et validés humainement
sur leurs périmètres synthétiques. Écritures génériques et READ_ONLY_WORKSPACE
restent préservés. La mission de qualification réutilise ces preuves et complète
les lacunes techniques identifiées ; le bilan technique et documentaire est validé
par Matar NDIAYE. Campagne clôturée, qualification globale PARTIELLE maintenue,
sans clôture favorable. Consolidation Git et publication autorisées. Voir le rapport pour les preuves initiales,
commits, tests, justifications individuelles et compléments humains attendus.

| ID | Critère à vérifier et précondition | Statut | Preuve disponible / complément nécessaire | Blocage GO |
| --- | --- | --- | --- | --- |
| X01 | Identité de source et révocation | PARTIEL | Rotation/révocation API et source CSV_ONLY réutilisées ; retrait réel de droit/session CSV après aperçu démontré ; cycle opérationnel réel à qualifier | M/C/P pour acquisition |
| X02 | Entreprise et capteurs explicitement autorisés | PARTIEL | Admissions positives et refus étrangers démontrés séparément API/CSV dans deux tenants isolés ; 27/12/2026 : cinq sources d'INDUSTRIE DEMO B consultées humainement ; A/B non exécutable (une seule entreprise disponible), profils non exhaustifs | M/C/P |
| X03 | Contrat JSON strict et reçu de mesure | SATISFAIT | Contrats/reçus API et CSV actuels, bornes et refus de transport ; compléments propres à l'enveloppe CSV et quotas ; producteurs industriels futurs non qualifiés | M/C/P |
| X04 | Dates, retards, unités et incompatibilités | PARTIEL | UTC/précision/offset/calendrier et fenêtres CSV explicitement exercés, unités contrôlées ; horloges/unités industrielles non qualifiées | M/C/P |
| X05 | Valeurs invalides et non finies | SATISFAIT | Refus API et CSV démontrés séparément, qualités dégradées conservées ; aucun seuil ou validité physique inventé | M/C/P |
| X06 | Doublons, répétition et concurrence | PARTIEL | Rejeux, historique identique/dupliqué, réordonnancement CSV après admission et verrous mixtes API/CSV observés ; capacité et garanties opérationnelles globales à qualifier | M/C/P |
| X07 | Rejets, traçabilité et absence de faux succès | PARTIEL | Rollback et pertes avant/après commit API/CSV distingués, 503/admitted=null puis récupération unique ; absence de journal durable des refus et traçabilité opérationnelle exhaustive non démontrée | M/C/P |
| X08 | Exploitation d’une mesure réellement admise | SATISFAIT | Mesures API 42/43 et deux mesures CSV consultées humainement ; lectures et provenance isolées réelles, deuxième tenant positif par canal ; sans qualification physique ou ML implicite | M/C/P, D si montrée |
| X09 | Middleware et permissions métier préservés | PARTIEL | Assemblage, refus génériques, séparation des canaux et recontrôles réutilisés ; nouveaux refus session/droit retiré et reçus étrangers ; recette complémentaire interrompue, preuves API/CSV réutilisées ; profils consultation sans gestion et sans lecture industrielle non attestés humainement, comptes appropriés non établis ; sécurité opérationnelle non exhaustive | M/C/P |

## Décisions GO et réserves

GO technique limité au socle testé et GO fonctionnel des parcours humains
vérifiés, avec réserve de performance. GO global du MVP cible non acquis,
qualification globale X01–X09 restant partielle. Ouverture client et pilote persistant non autorisés
par cette consolidation. M12 reste un prérequis de pilote.

Failure Risk — GO méthodologique / NO-GO opérationnel. Health Score — GO
descriptif uniquement. RUL — GO méthodologique / NO-GO prédictif et industriel.
Fraîcheur opérationnelle — NOT_QUALIFIED. Qualification industrielle différée.

Admission sécurisée des données industrielles externes ouverte, restauration
effective obligatoire avant pilote persistant, limites historiques PostgreSQL
et concurrence, couverture humaine multi-comptes et accessibilité non exhaustive,
et restauration Google non qualifiée restent conservées.

[Rapport consolidé et campagnes](q-mvp-qualification-transversale.md).
Q-MVP-04 : [cadrage validé humainement et clôturé sur son seul périmètre
documentaire](q-mvp-04-ingestion-framing.md) le 22 décembre 2026 par Matar NDIAYE,
avec son mentor ChatGPT. ING-01.1/01.2 et leurs correctifs sont clos sur leurs
périmètres humains validés. Prochaine étape proposée à autoriser : cadrage
documentaire du pilote borné et plan de levée des réserves MVP, avec préconditions
A/B/profils, preuves attendues et restauration M12 avant pilote persistant.
Les scénarios interentreprises sont non exécutables actuellement ; aucun compte
ou grant à créer dans cette mission. ING-01.3 dépend des besoins confirmés du
pilote et n'est pas commencé. Q-MVP-03 et Phase 14 restent ouverts ; M12 et toutes
les réserves sont conservés. Aucun GO global ni clôture favorable de qualification.
Ni le cadrage du pilote ni ING-01.3 ne sont commencés.
