# Qualification globale de l'acquisition X01–X09

## Référence, portée et méthode

Référence initiale vérifiée : main/HEAD `3d7d9f98e24d4c96372f0572d51036045068dc53`.
Worktree initial propre, branche main ; branche de travail ensuite créée :
`codex/qualification-acquisition-x01-x09`. ADMIN propre sur `codex/admin-01`,
HEAD `d87acb28b7f3df7e790213236fdd9033e3584f2a`.

Cette mission qualifie les exigences **existantes** de la
[matrice officielle](q-mvp-acceptance-matrix.md), éclairées par les conditions
du [cadrage Q-MVP-04](q-mvp-04-ingestion-framing.md). Elle ne transforme ni les
clôtures fonctionnelles API/CSV, ni des fixtures, en qualification industrielle.
L'état initial officiel des neuf lignes est **OUVERT — preuves ciblées**.
La nomenclature SATISFAIT / PARTIEL / DIFFÉRÉ de la matrice est utilisée pour
exprimer le degré de démonstration ; aucune clôture officielle n'est prononcée
sans validation humaine. Les exigences et leurs limites restent inchangées.

Pas de développement ING-01.3, recette navigateur par Codex, Computer Use, build,
publication DEV ou modification des données DEV existantes. Les compléments de test utilisent
le mécanisme PostgreSQL jetable existant, avec séquences locales et nettoyage,
sans nouvelle infrastructure. Aucune suite complète déjà concluante n'est relancée.

## Catalogue des preuves réutilisées

| Réf. | Preuve et portée | Référence applicable |
| --- | --- | --- |
| A | Admission API, identité technique/rotation/révocation, contrats et refus ; transactions/concurrence/reçus/lecture métier PostgreSQL | `tests/ingestion/test_contracts.py`, `test_routes.py`, `test_postgres.py` ; [rapport API](ing-01-2-automated-ingestion.md), [clôture A/B](ing-01-2-consolidation.md) ; commits `93cf6ba`, `4169cd4`, puis socle repris dans `eeb9cee` |
| B | Gestion professionnelle et provenance isolées, permissions minimales, bornage writer, préconditions et recontrôle avant commit | `test_management_postgres.py`, `tests/b2b_runtime/test_ingestion_assembly.py`, specs Acquisition/transport/provenance ; [rapport B](ing-01-2-b-source-management.md), [FIX-01](ing-01-2-fix-01-ui-traceability.md) ; `93cf6ba`, `90ee09c`, `eeb9cee`, `d841d04` |
| C | Parser CSV et profils, aperçu sans DML, liaison au contexte, admission/rejeu/concurrence/rollback, lecture et provenance CSV | `test_csv.py`, `test_csv_postgres.py`, specs `csv-import.spec.ts` ; [rapport CSV](ing-01-1-secure-csv-import.md) ; `eeb9cee1ee8025664c68c17df753d73180f49cb9`, `d841d0462738c52a3b49a1192047e6ee98bb5c92` |
| D | Sources CSV_ONLY sans secret/API, refus de rotation, périmètre/permissions, révocation conservant les preuves | `test_csv_source_postgres.py`, trois contrats complémentaires dans `test_contracts.py` ; [FIX CSV](ing-01-1-fix-01-csv-journey.md) ; `eeb9cee`, migration ing_0003 déjà qualifiée |
| H-API | Validation humaine des volets ING-01.2-A/B (backend/interface, pas deux entreprises) : 201/200/200/409, mesures 42/43 entreprise 2/capteur 5, F5, révocations et 401, conservation et navigation | [Clôture humaine API](ing-01-2-consolidation.md), 22–23 décembre 2026 ; `008055e2c8a72e561bb96e07c767cf9e0387dd6e` |
| H-CSV | Sept fichiers/scénarios validés : deux mesures, reçus/provenance, rejeu initial, conflits, erreurs métier, périmètre, doublons et deux profils ; onze correctifs et retouche SCSS acceptés | [Clôture humaine CSV](ing-01-1-consolidation.md), 23 décembre 2026 ; `3d7d9f98e24d4c96372f0572d51036045068dc53` |

Applicabilité : le commit backend CSV `eeb9cee` contient les tests du socle API
et leurs adaptations ; le rapport FIX CSV consigne **67 tests backend**,
**25 tests PostgreSQL de socle + 3 nouveaux**, **118 Angular**, puis **23 Acquisition
revérifiés sans cumul**. Les campagnes API plus anciennes sont conservées dans
leur chronologie ; elles ne sont pas additionnées à ces campagnes de reprise.
La présence d'un test est distinguée de sa réussite historiquement consignée.
Les fichiers de production correspondant à ces preuves ne sont pas modifiés
par cette mission. Les preuves humaines sont déclarées dans les rapports de
clôture, pas réexécutées par Codex.

## Matrice initiale — avant compléments

Chaque exigence ci-dessous reprend littéralement l'intitulé officiel. Statut
initial identique pour les neuf lignes : **OUVERT — preuves ciblées**.

| Critère | Exigence officielle | Preuves techniques déjà acquises | Preuves humaines déjà acquises | Lacunes résiduelles identifiées | Action strictement nécessaire |
| --- | --- | --- | --- | --- | --- |
| X01 | Identité de source et révocation | A/B : rotation, mauvais secret, révocation sous verrou ; D : CSV_ONLY sans jeton et source révoquée | H-API : rotations/révocations et 401 ; H-CSV : source professionnelle sans identité API | Cycle opérationnel réel non qualifié ; changement réel de session/droits CSV après aperçu non explicitement testé | Complément session/droits CSV isolé ; conserver le besoin de qualification opérationnelle |
| X02 | Entreprise et capteurs explicitement autorisés | A/B/D : sources/capteurs étrangers et reçus isolés ; C : contexte de confirmation | H-API entreprise 2/capteur 5 ; H-CSV refus de référence non autorisée | Preuve positive d'admission dans le deuxième tenant à expliciter par canal ; couverture humaine A/B non exhaustive | Admission API puis CSV dans tenant 2 isolé ; parcours humain complémentaire seulement sur données déjà autorisées |
| X03 | Contrat JSON strict et reçu de mesure | A : schéma/borne/erreurs API ; C : enveloppe CSV, parser, profils, reçu ; D : mode de source | H-API reçu 200 ; H-CSV profils et reçus | Transport CSV : plafond d'enveloppe, clés JSON dupliquées, rejets de contrat non explicitement exercés par les tests API | Exercices HTTP CSV bornés et négatifs, sans relancer les contrats déjà concluants |
| X04 | Dates, retards, unités et incompatibilités | A : UTC, précision, dates/unité/fenêtre ; C : offsets équivalents et date sans fuseau | H-API/CSV °C et temps UTC dans les reçus | Couverture CSV directe de précision/borne temporelle à compléter ; horloges/unités industrielles toujours non qualifiées | Compléments CSV ciblés ; garder la lacune physique pour le pilote |
| X05 | Valeurs invalides et non finies | A : non-finis/bool/null/perte d'entier ; C : NaN, dépassement exponentiel, texte, vide | H-CSV erreurs métier sans admission | Quelques lexèmes CSV et qualités dégradées ne sont pas tous explicitement traversés par le parser | Paramètres CSV directs ciblés ; ne pas déduire une validation physique du signal |
| X06 | Doublons, répétition et concurrence | A : même lot/événement, conflits, historique, concurrence API ; C : rejeu CSV, doublons, concurrence CSV, collision après aperçu | H-API 200/409 ; H-CSV renommage/rejeu, conflit et doublons | Le test CSV nommé « order » ne réordonne pas deux lignes ; historique identique/dupliqué et concurrence mixte API/CSV non explicitement démontrés | Rejeu réordonné/offsets, historique identique 1/2 lignes pour chaque canal, compétition mixte sous verrou observé |
| X07 | Rejets, traçabilité et absence de faux succès | A : erreurs corrélées, rollback, commit échoué ; C : recontrôle/rollback et état UI incertain | H-API/CSV refus sans écrasement et preuves conservées | CSV : échec avant commit et perte d'accusé après commit non explicitement démontrés ; journal durable des refus absent | Injecter seulement ces deux cas dans l'HTTP CSV isolé, prouver la récupération ; garder la limite de traçabilité durable |
| X08 | Exploitation d’une mesure réellement admise | A/C : vrais Measurement isolés, read_business et provenance, liens | H-API mesures 42/43 + F5 ; H-CSV deux mesures, provenance et reçu | Aucune mesure physique ni ML industriel qualifié ; cela ne remplace pas les preuves logicielles déjà acquises | Réutiliser les preuves séparées API/CSV ; aucune réadmission DEV nécessaire |
| X09 | Middleware et permissions métier préservés | B : assemblage opt-in/refus génériques ; A : séparation machine/navigateur ; C/D : origine, droits et writer | H-API gestion/révocation ; H-CSV parcours autorisés et refus de périmètre | Profils non vérifiés et sécurité opérationnelle non exhaustifs ; permissions CSV changées après aperçu à démontrer explicitement | Complément CSV isolé ; pas de nouveau grant ou élargissement de droit |

## Compléments retenus

Deux nouveaux fichiers de tests seulement :

- `tests/ingestion/test_acquisition_qualification.py` : couverture CSV directe
  des valeurs/qualités/dates, ordre réel et bornage temporel du parser.
- `tests/ingestion/test_acquisition_qualification_postgres.py` : compléments
  HTTP CSV, historique identique/dupliqué, compétition API/CSV, récupération après
  commit incertain, deuxième tenant positif et contexte de session/droits.

Leur sélection découle des assertions effectivement lues, non du seul nom des
tests ni d'une assimilation API = CSV. La contrainte de non-écriture DEV est
maintenue ; seules les fixtures du schéma jetable reçoivent des données.

## Matrice finale et décision

**Décision technique validée : qualification globale PARTIELLE, aucun GO global
d'acquisition.** Trois exigences sont démontrées pour les canaux actuellement
livrés ; six restent partielles au regard des compléments officiels non démontrés.
Le bilan technique et documentaire est validé par Matar NDIAYE, avec maintien
de la qualification globale PARTIELLE. La campagne Phase 16 est clôturée sur
son périmètre de preuves ; les critères partiels restent ouverts, sans clôture
favorable de la qualification globale. Consolidation Git et publication autorisées.

| Critère | Exigence officielle | Preuves réutilisées | Preuves complémentaires | Lacunes résiduelles | Statut final |
| --- | --- | --- | --- | --- | --- |
| X01 | Identité de source et révocation | A/B/D, H-API ; source CSV_ONLY sans identité API utilisable, révocation de source et conservation | Q-AUTORITÉ : révocation réelle de session et retrait réel d'un droit CSV entre aperçu/confirmation, aucune admission | Cycle opérationnel réel des sources non qualifié ; responsabilités et situations dégradées à établir | PARTIEL |
| X02 | Entreprise et capteurs explicitement autorisés | A/B/C/D ; H-API entreprise 2/capteur 5, H-CSV périmètre refusé | Q-TENANT : admission positive dans le deuxième tenant, lectures/reçus autorisés et refus étrangers, séparément API et CSV ; Q-AUTORITÉ | Couverture humaine positive sur deux entreprises/profils non exhaustive ; fixtures isolées distinctes de DEV | PARTIEL |
| X03 | Contrat JSON strict et reçu de mesure | A : API stricte et reçus 201/200 ; C/D : enveloppe CSV/profils et source sans secret ; H-API/H-CSV reçus et profils | Q-HTTP : plafond propre CSV, JSON dupliqué, profil/champ/base64 invalides et compression ; Q-LIMITES : max_rows API et quota CSV ; Q-PARSER : délai CSV | Interfaces et producteurs industriels futurs non qualifiés ; aucune extension implicite aux protocoles ING-01.3 | SATISFAIT |
| X04 | Dates, retards, unités et incompatibilités | A/C, H-API/H-CSV ; unités exactes, UTC, offsets et refus de date ambiguë | Q-PARSER : précision/offset/calendrier CSV ; Q-TEMPS : retard/futur CSV refusés sans écriture ; Q-RÉORDRE : instants équivalents après admission | Horloges, unités et sémantiques des sources industrielles non qualifiées ; aucun référentiel physique de pilote fourni | PARTIEL |
| X05 | Valeurs invalides et non finies | A : bool/null/non-finis/perte d'entier ; C : syntaxe CSV, NaN, débordement, vide/texte ; H-CSV erreurs métier | Q-PARSER : lexèmes supplémentaires refusés et cinq qualités traversant le parser CSV sans promotion | Validité physique d'un signal non certifiée ; aucun seuil physique n'est inventé | SATISFAIT |
| X06 | Doublons, répétition et concurrence | A/C, H-API rejeu/conflit et H-CSV fichiers 02/03/06 | Q-HISTORIQUE : historique identique à une/deux lignes sur chaque canal sans mutation/provenance ; Q-MIXTE : API/CSV dans les deux ordres sous attente PostgreSQL observée ; Q-RÉORDRE : nouveau lot, mêmes mesures ; Q-LIMITES | Débit/capacité et garanties opérationnelles globales non qualifiés ; les écrivains hors protocole restent exclus de la garantie existante | PARTIEL |
| X07 | Rejets, traçabilité et absence de faux succès | A/C, H-API/H-CSV refus et preuves conservées, rollback et erreurs corrélées | Q-COMMIT : avant et après commit réel, 503/admitted=null sans faux succès ; récupération puis rejeu unique, cas API et CSV exécutés séparément | Journal durable des refus absent ; réponses corrélées ne démontrant pas une traçabilité d'exploitation exhaustive ni sa conservation après perte de réponse | PARTIEL |
| X08 | Exploitation d’une mesure réellement admise | A/C : vraies mesures isolées lues par read_business ; H-API 42/43 et F5 ; H-CSV deux mesures/reçus/provenance et navigation | Q-TENANT : lecture métier positive de mesures admises par chacun des deux canaux dans le deuxième tenant, refus étranger | Mesures synthétiques, sans preuve d'acquisition physique ou activation ML qualifiée ; réserves M02/M07/M12 inchangées | SATISFAIT |
| X09 | Middleware et permissions métier préservés | A/B/C/D : séparation machine/professionnel, assemblage, refus génériques, bornage du writer, H-API/H-CSV | Q-HTTP/Q-AUTORITÉ/Q-TENANT : contexte, session/droit retiré, périmètre et reçus isolés ; aucune modification de production ou de grant | Profils humains non vérifiés et sécurité opérationnelle non exhaustifs ; séparation ADMIN globale non requalifiée au-delà des preuves réutilisées | PARTIEL |

### Justifications individuelles

- **X01** : les révocations techniques, de source et de session sont démontrées.
  La réserve officielle sur le cycle opérationnel réel n'est pas remplacée par
  ces cas synthétiques. Pas de nouveau secret ni de mécanisme de source créé.
- **X02** : la lacune positive du deuxième tenant est comblée **techniquement
  pour chaque canal**. Le défaut de couverture humaine multi-entreprises/profils
  reste explicite ; les numéros de tenants/capteurs des fixtures ne désignent
  pas des objets DEV réels.
- **X03** : les contrats actuels et leurs reçus sont couverts par les preuves
  API et CSV distinctes, les contrôles de transport supplémentaires et les
  déclarations de bornes vérifiées dans les schémas. La portée MVP REST/CSV est
  celle du cadrage officiel ; aucun producteur industriel futur n'est ajouté
  à la décision. SATISFAIT ne signifie pas capacité de production qualifiée.
- **X04** : la validation logicielle est étayée séparément pour le CSV, mais
  l'exactitude des horloges/unités d'une source industrielle n'est pas établie.
  Aucune preuve physique ou donnée de site n'a été inventée.
- **X05** : les valeurs invalides et non finies/coercitives sont refusées dans
  les contrats actuels. Les qualités dégradées sont préservées. La qualité
  physique, réservée par le cadrage, n'est pas assimilée à une validation numérique.
- **X06** : la protection mixte et les historiques identiques/dupliqués sont
  maintenant démontrés sur PostgreSQL. Deux écrivains sous verrou ne sont pas
  une preuve de capacité ou de concurrence opérationnelle générale. Aucun débit
  arbitraire n'a été imposé pour transformer ce critère en SATISFAIT.
- **X07** : échec de commit et perte d'accusé après commit sont explicitement
  distingués. Le client ne reçoit ni faux succès ni faux zéro ; la reprise est
  idempotente. Le journal durable des refus reste une limite officielle : la
  mission n'ajoute pas cette fonctionnalité sans décision sur son périmètre.
- **X08** : « réellement admise » signifie ici Measurement persisté et retrouvé
  par les lectures existantes, pas signal physiquement qualifié. Cette exigence
  logicielle dispose de preuves humaines et techniques API **et** CSV ; les
  commandes métier transversales et réserves ML restent hors de cette satisfaction.
- **X09** : les protections examinées restent effectives et le code de production
  est inchangé. La couverture humaine et la sécurité d'exploitation non exhaustives
  empêchent d'en déduire une qualification globale des profils ou d'ADMIN.

## Résultats des seuls compléments nécessaires

| Réf. | Cas complémentaires et tests | Résultat |
| --- | --- | --- |
| Q-PARSER | Fichier `test_acquisition_qualification.py` : réordonnancement réel/offsets, cinq qualités, cinq lexèmes invalides, trois dates invalides, délai de parsing | 15 réussis |
| Q-HISTORIQUE | `test_identical_single_or_duplicate_history_never_gets_ingestion_provenance` ; 1/2 mesures identiques × API/CSV | 4 réussis |
| Q-MIXTE | `test_mixed_api_csv_contend_for_one_sensor_instant_under_observed_lock` ; API gagnant puis CSV gagnant | 2 réussis |
| Q-COMMIT | `test_csv_uncertain_commit_never_announces_success_and_recovers_one_receipt` et `test_api_uncertain_commit_recovers_without_confusing_csv_evidence` ; avant/après commit pour chaque canal | 4 réussis |
| Q-TENANT | `test_positive_second_tenant_admission_and_foreign_read_refusal` ; API/CSV | 2 réussis |
| Q-AUTORITÉ | `test_real_csv_authority_change_after_preview_blocks_confirmation` ; droit retiré/session révoquée dans les seules fixtures | 2 réussis |
| Q-HTTP | `test_csv_http_own_envelope_bounds_and_contract_rejections` | 1 réussi |
| Q-LIMITES | `test_source_row_or_rate_limit_has_no_partial_admission` ; max_rows API et quota CSV | 2 réussis |
| Q-TEMPS | `test_csv_source_time_window_refuses_old_and_future_without_writes` | 2 réussis |
| Q-RÉORDRE | `test_csv_reordered_offset_equivalent_file_reuses_original_measurements` ; nouvelle empreinte/lot, événements reconnus, aucune nouvelle mesure | 1 réussi |

**35 cas distincts réussis : 15 sans base, 20 PostgreSQL isolés.**
Exécution en trois sélections : 15 parser, 15 premiers PostgreSQL, puis les
5 compléments finaux seuls ; les 15 PostgreSQL déjà réussis ont été désélectionnés,
pas relancés. Les deux nouveaux cas HTTP CSV ont ensuite été rendus indépendants
de la date d'exécution (événement relatif à l'horloge du runtime HTTP) et seuls
ces **2 cas ont été revérifiés avec succès**, sans cumul aux 35 cas distincts.
Aucun échec ou cas ignoré parmi les sélections exécutées.
Les avertissements Starlette/httpx et utcnow SQLAlchemy existants restent conservés.
Leurs résultats ne sont pas additionnés aux campagnes ING historiques pour
produire un chiffre global artificiel. Aucun test Angular ou build nécessaire :
ni frontend ni production modifiés.

```powershell
.\backend\.venv\Scripts\python.exe -B -m pytest -q --tb=short -p no:cacheprovider -o 'pythonpath=backend tests infra/development' --junitxml=frontend/dist/qualification-acquisition-x01-x09/contracts.xml tests/ingestion/test_acquisition_qualification.py
$env:ING012_POSTGRES_QUALIFY='1'
$env:ING012_DEV_CONFIG='D:/integration/industrial-predict/development/config.json'
.\backend\.venv\Scripts\python.exe -B -m pytest -q -x --tb=short -p no:cacheprovider -o 'pythonpath=backend tests infra/development' --junitxml=frontend/dist/qualification-acquisition-x01-x09/postgres.xml tests/ingestion/test_acquisition_qualification_postgres.py
```

La seconde commande correspond au fichier dans son état initial de 15 cas.
Après ajout des cinq cas finaux, seule cette sélection a été exécutée :

```powershell
.\backend\.venv\Scripts\python.exe -B -m pytest -q -x --tb=short -p no:cacheprovider -o 'pythonpath=backend tests infra/development' --junitxml=frontend/dist/qualification-acquisition-x01-x09/postgres-final-complements.xml tests/ingestion/test_acquisition_qualification_postgres.py -k 'source_time_window or reordered_offset or api_uncertain_commit'
```

Revérification des deux seuls cas HTTP CSV après cette correction du test :

```powershell
.\backend\.venv\Scripts\python.exe -B -m pytest -q -x --tb=short -p no:cacheprovider -o 'pythonpath=backend tests infra/development' --junitxml=frontend/dist/qualification-acquisition-x01-x09/postgres-clock-recheck.xml tests/ingestion/test_acquisition_qualification_postgres.py -k 'csv_uncertain_commit'
```

Rapports JUnit et résumé des sélections conservés localement dans
`frontend/dist/qualification-acquisition-x01-x09`, ignorés par Git et exclus de
la publication. La consolidation autorisée sépare tests complémentaires et documentation.
Empreintes des sources de test finales :

| Fichier | SHA-256 |
| --- | --- |
| test_acquisition_qualification.py | ad9d9af760f9d64e38abc961628625010b2276d1cadabdacdef482ee5673b55b |
| test_acquisition_qualification_postgres.py | 6c88194455529ef10481986efe549a7dd92d26448250e946240602c1ee6bf6c6 |

## Validations humaines et prérequis encore attendus

### Retour humain du 27 décembre 2026 — recette complémentaire interrompue

Matar NDIAYE interrompt la recette complémentaire pour éviter la répétition des
parcours API/CSV déjà validés. Les preuves **H-API et H-CSV** du catalogue restent
réutilisées dans leurs périmètres respectifs ; aucune nouvelle admission demandée.

**Preuve humaine déclarée : consultation réussie des cinq sources d'INDUSTRIE
DEMO B le 27 décembre 2026**, dans Angular DEV, Acquisition de données → Sources
d'ingestion. Le compte et son profil exact ne sont pas précisés dans ce retour ;
aucune capture supplémentaire ou vérification par Codex n'est revendiquée.
Cette lecture positive contribue à X02/X09, sans démontrer l'isolation A/B, les
refus d'accès, ni une qualification exhaustive des permissions ou des capteurs.

Une seule entreprise est actuellement disponible pour la recette DEV.
Les lettres A/B désignent les contextes du scénario ; le nom INDUSTRIE DEMO B
ne constitue pas la preuve qu'un second contexte A est disponible.

| Scénario humain restant | État et précondition manquante | Critères |
| --- | --- | --- |
| Lectures de sources, reçus et mesures dans deux entreprises autorisées | **Non exécutable dans les préconditions actuelles** : seconde entreprise et objets déjà autorisés non disponibles pour cette recette | X02, X09 |
| Bascule A → B et disparition des détails de A | **Non exécutable** : deux contextes d'entreprise autorisés requis | X02, X09 |
| Lien de reçu de A sous contexte B, refus sans divulgation, puis poursuite des lectures autorisées de B | **Non exécutable** : deuxième contexte et reçu de l'autre entreprise requis ; aucune preuve humaine de ce refus ajoutée | X02, X09 |
| Profil de consultation sans gestion : lectures permises, création/import/rotation indisponibles comme actions autorisées | **Preuve humaine manquante** : disponibilité d'un compte existant au profil approprié non établie ; ne pas déduire ce profil de la consultation des cinq sources | X09 |
| Profil sans lecture industrielle : refus d'accès sans exposition de données | **Preuve humaine manquante** : disponibilité d'un compte existant au profil approprié non établie | X02, X09 |

Aucun compte, appartenance ou grant n'est créé pour lever ces préconditions.
Les preuves techniques Q-TENANT restent distinctes des preuves humaines DEV.
**X02 et X09 restent PARTIEL ; qualification globale PARTIELLE.** Les autres
statuts et réserves restent inchangés. Aucun parcours API/CSV déjà validé n'est
à rejouer ; la recette complémentaire est interrompue, pas déclarée réussie.

### Conditions d'exploitation et de pilote

- X01 : établir le cycle opérationnel des sources et des habilitations, ses
  responsables et les situations dégradées pertinentes.
- X04 : disposer des actifs, unités, horloges et sémantiques d'une source réelle,
  puis les qualifier dans leur périmètre. Aucun protocole industriel n'est développé.
- X06 : fixer le débit/volume et les situations de reprise réellement attendus,
  puis démontrer les garanties correspondantes ; aucun seuil de capacité inventé.
- X07 : statuer sur les besoins de traçabilité opérationnelle des refus et leur
  conservation, en tenant compte du journal durable explicitement non livré.
  Les réponses corrélées et la conservation des admissions sont seules démontrées.
- X09 : compléter les profils et situations de sécurité réellement retenus,
  sans prétendre à une exhaustivité industrielle ou à une autorité ADMIN implicite.

Ces points sont des lacunes réelles du périmètre global, pas une demande de
répéter les mêmes campagnes concluantes. Leur arbitrage ne doit pas abaisser
les exigences officielles pour fabriquer un GO.

## Préservation et modifications

Modifications limitées à **deux fichiers de tests et cinq documents** : présent
rapport, matrice officielle, roadmap, statut projet et bilan de qualification
transversale. Aucun défaut de production constaté par les compléments exécutés ;
aucune correction de backend, frontend, SQL, configuration ou migration.
Les clôtures Q-MVP-04 et ING-01.1/01.2 et leurs correctifs sont conservées.

Le mécanisme isolé existant crée uniquement un schéma `ing012_test_<uuid>` et
des séquences locales, redirige les requêtes du runtime vers ce schéma et le
supprime en fin de fixture. Les retraits de droit/révocations et historiques
des tests concernent ces seules fixtures. Aucun DML ou grant sur les objets
publics DEV n'est demandé ; aucune écriture hors de ce mécanisme n'est réalisée.
Cette préservation n'est pas présentée comme un audit global des données.

Empreintes de référence DEV conservées :

| Ressource | SHA-256 |
| --- | --- |
| main-4NV7QXJT.js | 8f3f74fa41b3215635e271d2213ec00cae12f8a051ca2399c0f4f89744f2acc4 |
| chunk-GOYXKJ5L.js | fef32a3c7616db4576fdea72084b9fee59ef2da995d0276ba40049a8451e7762 |
| chunk-33JILIY4.js | 57319834c95d6652009a98ff337553e852d8053298f14023c1af614ede36f8ff |
| index.html | 47d027c3621255bd5e254e76131afec37fc1beb32e478a2a79de8161fecf01b0 |

Pas de nouveau contrôle HTTP DEV ou de performance présenté comme preuve ;
les contrôles de publication antérieurs restent historiques. Les empreintes
de fichiers de production du périmètre et les ressources DEV sont comparées
avant/après ; aucun redémarrage, action Docker, déploiement ou nouvelle base.
ADMIN reste au HEAD initial. La consolidation finale autorisée part de main
`3d7d9f98...`, avec deux commits distincts, intégration exclusivement par
`--ff-only` et publication GitHub sans force-push. La branche de qualification
est conservée. Aucun test, build ou déploiement relancé pour cette consolidation.

## Réserves et prochaine action

Q-MVP-03 et Phase 14 restent ouverts avec leurs conditions propres. M12/restauration
effective sur cible isolée avant pilote persistant, restauration Google, cycle
Docker/Desktop/Windows, performance (cible trois secondes non satisfaite),
concurrence globale et couverture humaine des profils/accessibilité/responsive
restent réservés. La satisfaction de X08 ne clôture pas M02/M07 ou ces prérequis.

Failure Risk : GO méthodologique / NO-GO opérationnel ; Health Score : descriptif
uniquement ; RUL : GO méthodologique / NO-GO prédictif et industriel ; fraîcheur
NOT_QUALIFIED. Aucun modèle ou actionneur activé, aucune qualification du signal
physique et aucune conversion générale d'unités ajoutées.

**Prochaine étape proposée, à autoriser : cadrage documentaire d'un premier pilote
borné et plan de levée des réserves MVP**, sans développement ni nouvelle campagne.
Produire une fiche à arbitrer avec le responsable du futur site : actifs/capteurs,
interface réellement nécessaire (API/CSV existants ou besoin ING-01.3), unités,
horloges, volumes/fréquences et situations de reprise, responsables des sources et
habilitations, besoin de conservation des refus. Associer à chaque lacune X01,
X02, X04, X06, X07 et X09 une preuve attendue, un responsable et une précondition ;
pour A/B et les profils, inscrire les indisponibilités actuelles sans provisionner.
Inclure les conditions de restauration M12 sur cible isolée avant pilote
persistant, ainsi que les conditions propres à Q-MVP-03/Phase 14, sans les clore.
Le résultat attendu est un périmètre de pilote et un ordre d'actions soumis à
validation humaine ; aucune qualification ni exécution de restauration implicite.
ING-01.3 demeure non commencé et dépend de ce choix de site et d'interface.
Cette mission intégrée a traité les lacunes techniques identifiées sans multiplier les campagnes.
Les prérequis industriels manquants ne sont pas remplacés par des tests synthétiques.
Pas de GO global acquisition/MVP/client/industriel/prédictif : la validation
humaine clôt la campagne uniquement, sans lever les réserves.

Mise à jour du 27 décembre : documentation seulement, sans nouveau test, build,
déploiement, donnée DEV ou Computer Use. La décision finale de Matar NDIAYE
autorise ensuite la consolidation Git et la publication, sans nouvelle campagne.
Le cadrage du pilote et ING-01.3 ne sont pas commencés et ne sont pas autorisés
par cette consolidation.
