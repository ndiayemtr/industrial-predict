# ING-REFUS-01-FIX-01 — Corrections UX et navigation RBAC

## Clôture officielle — ING-REFUS-01 et FIX-01

Matar NDIAYE valide définitivement ING-REFUS-01 et les treize corrections FIX-01
**sur les périmètres humainement testés**. Cette clôture remplace les attentes de
validation des sections de livraison ci-dessous dans cette seule portée.
La consolidation Git et la publication GitHub sont expressément autorisées.

Preuves humaines déclarées, sans nouvelle recette par Codex :

- Tableau, motifs courts et organisation des filtres validés ; réinitialisation fonctionnelle.
- Diagnostic détaillé structuré et libellés français validés.
- Persistance des refus après rechargement ; historique A/B isolé, **A = 1 refus, B = 2 refus**.
- **Import CSV par défaut pour l’administrateur B habilité**.
- **Import CSV entièrement masqué pour Lecture seule B**, Refus d’acquisition accessible à ce profil.
- Masquage de l’onglet interdit conservé après F5 ; menu Acquisition masqué pour Sans accès métier.

Le refus CSV pour `quality` manquante et la concordance de la référence de diagnostic
restent des preuves humaines initiales acquises. Ne sont **pas humainement vérifiés** :
refus API, refus de confirmation CSV, accès directs interentreprises, contenu du
sélecteur Source interentreprises et contenu déplié des informations techniques.
Aucune couverture humaine supplémentaire n’est déduite de la validation globale
ou des résultats automatisés, notamment pour les parcours clavier ou d’autres profils.

Preuves automatisées de livraison, conservées séparément et **non relancées** :

| Livraison | Résultats historiques |
| --- | --- |
| ING-REFUS-01 | **87 tests Python et 96 tests Angular** réussis |
| FIX-01 | **78 tests Angular ciblés** réussis |

Ces nombres ne sont pas additionnés en un total de tests distincts entre missions.
Les builds et contrôles techniques historiques ne sont pas des recettes humaines.

Consolidation en trois commits cohérents : backend/migration/tests/outillage,
frontend/FIX-01/tests, puis documentation/clôture. Intégration main exclusivement
`--ff-only`, publication sans force-push, branche `codex/ing-refus-01` conservée
localement et sur GitHub ; comparaison main local/origin/main/références GitHub.
Base de développement : `daa79c0b48d96d9be32e5bedcd995a1526093760`.

Commits de code consolidés :

- Backend, migration, outillage et tests : `05a6883a461b3d8c2d330763c23842d1ce0eb263`.
- Frontend, FIX-01 et tests : `a5aa0079f972dd97bb3a5d07a65d45ba94759024`.
- Documentation et clôture : le commit portant la présente section, tête finale
  de la branche ; le hash définitif et sa concordance distante sont communiqués
  dans le bilan de publication après intégration main et push réussis.


**DEV conservé** : bundle `main-A6TMULCF.js`, SHA-256
`d4e56f91bd9b859aded427475dd548a5906a29a84f62be9c82849b7824af10bd` ;
index `ac9b21c92e49ef2114821ed7f6b0078874bf0729cb72be2ac1717a663fbe0e28`.
Contrôle local des empreintes seulement pendant la consolidation : aucun nouveau
test, build, audit, redémarrage, déploiement ou appel PostgreSQL, même en lecture.
Les trois refus, huit comptes, 17 capteurs, 153 mesures, données métier et ADMIN
ne font l’objet d’aucune intervention ; les preuves de préservation des livraisons
restent conservées. Aucun nouveau contrôle SQL ou état de disponibilité n’est
revendiqué pour cette consolidation. Les écritures directes Measurements restent
interdites ; aucun nouveau droit, aucune purge automatique.

Toutes les réserves historiques restent intégralement maintenues : **X01–X09
PARTIELLE**, qualifications ML, politique de conservation des refus à valider,
limite de journalisation en cas de panne du stockage, M12/restauration,
qualifications industrielles et opérationnelles, Q-MVP-03/Phase 14,
sécurité/performance, pagination concurrente, accessibilité et budgets CSS.
Aucun GO global MVP, industriel ou commercial ne découle de cette clôture.

Prochaine mission prioritaire **proposée, à autoriser séparément** selon la roadmap :
**cadrage documentaire du premier pilote borné et plan de levée des réserves MVP**.
Inclure conservation des refus, restauration M12, interface/source réelle,
horloges/unités, volumes/reprise, responsabilités/habilitations et preuves attendues.
ING-01.3 reste conditionné aux besoins réels du pilote. Aucun cadrage ni développement
de cette prochaine mission n’est commencé pendant la consolidation.


## Historique du développement et de la livraison

Développement autorisé par Matar NDIAYE après la recette humaine initiale.
Branche conservée : `codex/ing-refus-01`, HEAD de référence inchangé
`daa79c0b48d96d9be32e5bedcd995a1526093760`. Aucun commit, merge ou push.
Livraison du correctif soumise à validation humaine définitive.

## Preuves humaines initiales acquises — historique

Déclaration de Matar NDIAYE, sans nouvelle reproduction par Codex : refus CSV réel
pour la colonne obligatoire `quality` manquante ; journalisation durable et
concordance de la référence de diagnostic ; persistance après F5 ; filtres source,
canal, motif et période ; consultation par Lecture seule ; masquage des modules
métier pour Sans accès métier ; historique isolé A/B avec **un refus A et deux B**.

Ne sont **pas déclarés humainement validés** : accès directs, refus API, refus de
confirmation CSV et contenu du sélecteur Source interentreprises. Les résultats
automatisés antérieurs ne sont pas transformés en preuves humaines.
Les attentes de recette de la livraison initiale sont remplacées uniquement sur
les scénarios expressément confirmés ci-dessus.

## Bilan des 13 corrections

| Nº | Correction livrée |
| --- | --- |
| 1 | Bouton Consulter sans retour à la ligne, sans découpage des mots. |
| 2 | Dates de début et de fin réunies dans une même rangée dédiée. |
| 3 | Bouton secondaire Réinitialiser : cinq filtres vidés, filtres appliqués effacés, retour page 1, détail fermé et requête serveur sans filtre. |
| 4 | Suppression du titre/caption redondant ; nom accessible du tableau conservé via aria-label. |
| 5 | Largeur minimale du canal et absence de coupure pour Aperçu CSV et les autres canaux. |
| 6 | Date de début (UTC) et Date de fin (UTC), avec aide Début inclus, fin exclue. Conventions UTC et requêtes inchangées. |
| 7 | Référence du diagnostic, date UTC, source et canal présentés dans des champs distincts d’une liste descriptive, à l’intérieur d’une carte Nebular. |
| 8 | Statut HTTP traduit en libellé métier ; code HTTP conservé dans Informations techniques dépliables. Les 5xx conservent le résultat d’admission non confirmé. |
| 9 | Diagnostic complet présenté dans un NbAlert danger, cohérent avec Nebular. |
| 10 | Cinq colonnes publiques traduites, avec identifiants exacts conservés : Référence du capteur (sensor_ref), Date d’observation (observed_at), Valeur (value), Unité (unit), Qualité (quality). Les diagnostics CSV du parcours existant restent compatibles. |
| 11 | Conservation séparée par un titre et une bordure ; échéance indicative et absence de purge automatique explicites. |
| 12 | Motifs courts dans le tableau et le filtre. Colonnes obligatoires manquantes exige CSV_HEADERS_INVALID et une liste valide, non vide, de colonnes publiques manquantes ; autres erreurs de colonnes : Colonnes CSV non conformes. Diagnostic complet au détail. |
| 13 | Onglets visibles selon session, permissions effectives et capacité serveur du contexte courant ; CSV masqué sans fonctionnalité autorisée, défaut CSV uniquement pour les utilisateurs habilités. Repli vers un onglet autorisé, navigation clavier filtrée, aucun onglet pendant restauration/chargement des capacités. |

Les onglets Sources, Historique et Refus utilisent les permissions de lecture
existantes `companies:read`, `assets:read`, `measurements:read`. Import CSV exige
aussi `memberships:manage`, `permissions:manage` et `can_manage=true` confirmé
par le serveur pour l’entreprise courante. Aucun droit déduit du seul rôle,
aucun octroi. Un lien explicite vers un onglet autorisé conserve sa destination ;
un onglet non autorisé n’est ni rendu ni sélectionné. Un changement de contexte
invalide les capacités antérieures ; la perte de droits ferme les actions et
masque les informations de jeton. Les guards et le backend restent inchangés.

## Tests ciblés et publication

**État historique avant clôture : correctif publié, validation humaine alors attendue.**
Aucune recette navigateur par Codex, aucun Computer Use, import réel ou rejeu des
scénarios humains acquis. Aucune connexion utilisateur supplémentaire dans le DEV.

| Vérification | Résultat |
| --- | --- |
| Composant Acquisition et guards directement concernés | 28 tests réussis |
| Journal Refus : filtres/réinitialisation, présentation, détail et contexte | 9 tests réussis |
| Diagnostics : projections, libellés courts et colonnes traduites | 16 tests réussis |
| Adaptateur Angular Import CSV, régression directement liée à la navigation | 25 tests réussis |
| Total distinct | **78 tests Angular réussis**, quatre fichiers ; réexécutions non additionnées |
| Build local-auth | Réussi ; initial 824,45 ko, Acquisition différée 108,23 ko |
| Fichiers servis | **97 contrôles HTTPS/SHA-256 conformes** : index et 96 fichiers JS/CSS |
| Disponibilité | Health, readiness locale et readiness plateforme HTTP 200 |
| Données | **29 tables identiques**, 17 capteurs, 153 mesures et toutes les lignes des comptes/habilitations conservées |
| Journal | **Trois refus identiques par UUID et empreinte** : un A, deux B ; aucune nouvelle trace créée |
| Protections et backend | ACL de tables et fonctions SQL identiques ; qualification existante du stockage réussie en lecture seule ; fichiers backend/app et migrations identiques |
| ADMIN | Worktree propre, HEAD `d87acb28b7f3df7e790213236fdd9033e3584f2a` inchangé |
| Processus | **PID FastAPI 20204 inchangé**, aucun redémarrage, PostgreSQL resté healthy |
| Git | Branche et HEAD inchangés ; `git diff --check` conforme ; aucun commit, merge ou push |

Nouveau bundle **main-A6TMULCF.js**, SHA-256
`d4e56f91bd9b859aded427475dd548a5906a29a84f62be9c82849b7824af10bd`.
DEV : `https://127.0.0.1:4443/connexion`, module `/data-acquisition`.
Publication par copie des ressources puis remplacement atomique de l’index ;
index précédent sauvegardé hors Git et anciens bundles conservés.
Aucun serveur ou environnement indépendant créé.

Les tests ont également vérifié l’absence de permissions comme un refus d’accès
et le maintien de l’effacement des jetons à la déconnexion, y compris quand les
droits de lecture avaient déjà disparu. Les assertions DOM/CSS ne constituent
pas une validation visuelle réelle des largeurs, retours à la ligne ou couleurs.
Les tests backend n’ont pas été relancés : aucun code backend, contrat d’acquisition,
contrôle d’accès direct, fonction SQL ou migration n’a été modifié dans ce correctif.
Aucune campagne historique, purge ou écriture métier n’a été exécutée.
Les protections existantes contre les écritures directes Measurements sont conservées,
sans prétendre à une nouvelle recette humaine ou HTTP de ces écritures.

Preuves locales hors Git : [avant](../frontend/dist/ing-refus-01-fix-01/before.json),
[après](../frontend/dist/ing-refus-01-fix-01/after.json),
[empreintes HTTPS](../frontend/dist/ing-refus-01-fix-01/static-verification.json).
Ces artefacts ne contiennent aucun mot de passe ou jeton. Les instantanés contiennent
uniquement des identifiants, empreintes et métadonnées techniques.
Le build local-auth ne certifie pas les budgets CSS du build combiné ; les budgets
n’ont pas été relevés et les réserves historiques correspondantes restent ouvertes.

## Procédure de recette initiale — référence historique, sans nouvelle exécution

1. Dans Refus d’acquisition, utiliser les traces déjà présentes : vérifier Consulter
   sur une ligne, Canal lisible, motif court, absence du titre redondant et dates
   regroupées avec les nouveaux libellés. La recette ne nécessite aucun nouveau refus.
2. Remplir plusieurs filtres, ouvrir un détail, puis Réinitialiser : contrôler
   les cinq valeurs vides, le détail fermé et le retour à la première page.
3. Sur le refus de quality manquante, vérifier les champs distincts, le statut
   métier, l’encadré d’erreur et Qualité (quality). Déplier Informations techniques
   pour voir le code HTTP. Vérifier la zone Conservation séparée.
4. À l’entrée d’Acquisition sans onglet explicite : CSV par défaut uniquement avec
   l’administrateur habilité ; avec Lecture seule, aucun onglet Import CSV et un
   onglet de lecture sélectionné. Vérifier le parcours clavier entre les seuls
   onglets visibles et l’absence d’apparition transitoire pendant la restauration.

Ne pas rejouer les refus, les filtres ou l’isolation déjà validés au-delà de ce
qui est nécessaire à l’affichage corrigé. Les accès directs et les scénarios
non confirmés restent distincts de cette recette UX.

## Réserves

Toutes les réserves historiques sont maintenues, notamment **X01–X09 PARTIELLE**,
qualifications ML/industrielles/opérationnelles, acquisition globale PARTIELLE,
Q-MVP-03/Phase 14, M12/restauration, sécurité/performance opérationnelles,
pagination concurrente, accessibilité/lecteur d’écran/zooms non qualifiés,
budgets CSS du build combiné et dettes Measurements.
Les écritures directes Measurements restent interdites, aucune purge automatique,
aucun GO global production ou MVP commercial. La recette visuelle du correctif
reste exclusivement humaine ; les assertions DOM/CSS ne la remplacent pas.
La clôture ci-dessus consigne les seuls scénarios effectivement déclarés validés.

## Fichiers du correctif

Frontend uniquement pour le code ; documentation séparée :

- [ingestion.component.ts](../frontend/src/app/features/ingestion/ingestion.component.ts)
- [ingestion.component.html](../frontend/src/app/features/ingestion/ingestion.component.html)
- [ingestion.spec.ts](../frontend/src/app/features/ingestion/ingestion.spec.ts)
- [ingestion-refusals.component.ts](../frontend/src/app/features/ingestion/ingestion-refusals.component.ts)
- [ingestion-refusals.component.html](../frontend/src/app/features/ingestion/ingestion-refusals.component.html) — template extrait
- [ingestion-refusals.scss](../frontend/src/app/features/ingestion/ingestion-refusals.scss)
- [ingestion-refusals.spec.ts](../frontend/src/app/features/ingestion/ingestion-refusals.spec.ts)
- [ingestion-diagnostics.ts](../frontend/src/app/features/ingestion/ingestion-diagnostics.ts)
- [ingestion-diagnostics.spec.ts](../frontend/src/app/features/ingestion/ingestion-diagnostics.spec.ts)
- [Bilan initial et preuves humaines](ing-refus-01.md)
- [Roadmap](roadmap.md)
- [Statut projet](project-status.md)
- Le présent bilan `docs/ing-refus-01-fix-01.md`.
