# Q-MVP — matrice d’acceptation consolidée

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

## Acquisition externe — critères ouverts

L’objectif MVP de préparation du pilote conserve un canal minimal sécurisé,
avec préférence REST JSON et réutilisation des composants existants. Aucun
canal livré ou activé dans ces missions. Aucun élargissement de Measurements
ou affaiblissement READ_ONLY_WORKSPACE. Les critères suivants restent ouverts,
sans déduire leur satisfaction des imports de recettes synthétiques.

| ID | Critère à vérifier et précondition | Statut | Preuve disponible / complément nécessaire | Blocage GO |
| --- | --- | --- | --- | --- |
| X01 | Identité de source et révocation | NON EXÉCUTÉ | Contrats d’identité réutilisables ; admission de source à qualifier | M/C/P pour acquisition |
| X02 | Entreprise et capteurs explicitement autorisés | NON EXÉCUTÉ | Chaîne de parenté existante ; portée de source à qualifier | M/C/P |
| X03 | Contrat JSON strict et reçu de mesure | NON EXÉCUTÉ | Schémas historiques disponibles ; contrat d’admission à qualifier | M/C/P |
| X04 | Dates, retards, unités et incompatibilités | NON EXÉCUTÉ | Fuseau obligatoire existant ; politique source et rejets à figer | M/C/P |
| X05 | Valeurs invalides et non finies | NON EXÉCUTÉ | Limites CRUD documentées ; garanties du canal à qualifier | M/C/P |
| X06 | Doublons, répétition et concurrence | NON EXÉCUTÉ | Pas de garantie globale d’idempotence d’acquisition acquise | M/C/P |
| X07 | Rejets, traçabilité et absence de faux succès | NON EXÉCUTÉ | Pratiques transactionnelles existantes ; reçus/corrélations à qualifier | M/C/P |
| X08 | Exploitation d’une mesure réellement admise | NON EXÉCUTÉ | Lectures et calculs existants ; chaîne depuis le canal à vérifier sans automatisation fictive | M/C/P, D si montrée |
| X09 | Middleware et permissions métier préservés | NON EXÉCUTÉ | Refus des écritures génériques déjà couvert ; non-régression du futur canal à qualifier | M/C/P |

## Décisions GO et réserves

GO technique limité au socle testé et GO fonctionnel des parcours humains
vérifiés, avec réserve de performance. GO global du MVP cible non acquis,
X01–X09 restant ouverts. Ouverture client et pilote persistant non autorisés
par cette consolidation. M12 reste un prérequis de pilote.

Failure Risk — GO méthodologique / NO-GO opérationnel. Health Score — GO
descriptif uniquement. RUL — GO méthodologique / NO-GO prédictif et industriel.
Fraîcheur opérationnelle — NOT_QUALIFIED. Qualification industrielle différée.

Admission sécurisée des données industrielles externes ouverte, restauration
effective obligatoire avant pilote persistant, limites historiques PostgreSQL
et concurrence, couverture humaine multi-comptes et accessibilité non exhaustive,
et restauration Google non qualifiée restent conservées.

[Rapport consolidé et campagnes](q-mvp-qualification-transversale.md).
Q-MVP-04 non commencé, Q-MVP-03 et Phase 14 non globalement clôturés.
