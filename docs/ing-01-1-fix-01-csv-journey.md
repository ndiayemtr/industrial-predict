# Phase 15.2 — ING-01.1-FIX-01 — Parcours CSV et sources d’ingestion

## Clôture officielle sur le périmètre testé — 23 décembre 2026

ING-01.1, les onze corrections FIX-01 ci-dessous et FIX-02 sont officiellement
validés humainement le 23 décembre 2026. [Bilan de clôture et consolidation](ing-01-1-consolidation.md).
Cette validation n’étend ni la qualification industrielle/ML, ni X01–X09,
Q-MVP-03 ou Phase 14. Les vérifications techniques et publications datées
ci-dessous sont conservées comme preuves historiques ; elles ne sont pas relancées.

## Décision et périmètre

Branche conservée : codex/ing-01-1-csv, avec tous les développements CSV existants.
Les sept scénarios CSV ont été validés humainement le **23 décembre 2026 dans DEV**.
Ce constat est fourni par l’utilisateur ; les vérifications automatisées de ce
correctif ne constituent pas une nouvelle recette visuelle ou fonctionnelle.
Aucun Computer Use ni parcours navigateur automatisé n’est réalisé.

Le blocage initial venait d’une source que l’utilisateur n’avait pas encore créée.
**Aucun bug de création de source n’est confirmé.** FIX-01 améliore le parcours ;
il ne requalifie pas cet incident en défaut serveur.

## Sept validations humaines acquises

| Fichier/scénario | Résultat humain du 23 décembre 2026 |
| --- | --- |
| 01 — valide | Deux mesures admises ; reçus et mesures consultables avec provenance CSV. |
| 02 — rejeu identique | Le reçu initial est restitué, sans nouvelle mesure. |
| 03 — conflit | Les événements conflictuels sont refusés, sans écrasement. |
| 04 — erreurs métier | Les données non conformes sont refusées. |
| 05 — périmètre refusé | Les capteurs non autorisés sont refusés sans fuite de données. |
| 06 — doublons identiques | Les répétitions sont gérées par le moteur commun. |
| 07 — point-virgule | Les deux profils CSV versionnés fonctionnent : virgule/point et point-virgule/virgule. |

Les onze corrections FIX-01 ont également reçu la validation humaine officielle
le 23 décembre 2026, dans leur périmètre testé.

## Onze corrections livrées

1. Création de source directement dans Import CSV, sans changer d’onglet.
2. Appellations Sources d’ingestion, création, descriptions et filtres harmonisés
   pour API et CSV ; la connexion technique reste explicitement API.
3. Mode CSV uniquement : aucune identité technique utilisable, aucune permission
   API et aucun jeton généré. Autorisations professionnelles serveur inchangées.
4. Action Créer une source près du sélecteur ; absence de source active expliquée,
   pagination conservée ; actualisation et sélection de la source après succès.
5. Sélecteur accessible : nom, taille, remplacement et effacement ; invalidation
   de l’aperçu au changement ; annulation du choix sans perte du fichier.
6. Cinq cartes KPI existantes : lignes analysées/conformes/en erreur, nouvelles
   mesures prévues et répétitions. Rejeu intégral et nouvelle admission composée
   uniquement de répétitions distingués ; les compteurs historiques d’un reçu
   rejoué ne sont pas présentés comme de nouvelles mesures.
7. Qualités françaises via le vocabulaire Mesures existant et badges :
   Bonne, Suspecte, Mauvaise, Manquante, Estimée ; valeurs backend inchangées.
8. Explications françaises CSV/ingestion, codes et corrélation filtrés ; aucune
   valeur soumise ou information d’entreprise/capteur étranger reflétée.
   Statuts 408/413/415/422/429 conservés par le transport.
9. Blocage, conflit, erreur métier et expiration : icônes, texte et couleurs
   cohérents ; le sens ne dépend pas uniquement de la couleur.
10. Champs de diagnostic traduits à l’affichage, contrats API conservés.
11. Tableau canonique masqué sans ligne exploitable ; état vide explicite existant.

Le formulaire est un seul template réutilisé dans les deux onglets.
Les services existants, le mapping et le moteur d’admission sont réutilisés.
Aucun moteur, infrastructure ou stockage parallèle n’est ajouté.

## Contrat et évolution backend minimale

SourceCommand.access_mode est optionnel et vaut API_CSV par défaut :
les sources historiques et clients API conservent leur comportement.
CSV_ONLY exige permissions=[] ; API_CSV exige toujours au moins une permission
explicite. Serveur et writer SQL refusent les combinaisons incohérentes.
Une source CSV utilise les mêmes autorisations administrateur professionnel,
contexte entreprise, catalogue et contrôles mapping/limites. Révocation conservée.

Le schéma existant impose un digest de 64 caractères. Pour CSV uniquement, ce
champ reçoit un marqueur inerte de 64 zéros ; aucun secret n’est généré. Le canal
technique refuse explicitement ces sources avant vérification de jeton ; la
rotation est interdite dans le service et le writer SQL. Mode et mapping sont
immuables. Le marqueur privé n’est jamais projeté au navigateur.

La fonction SQL existante refusait les permissions vides et autorisait la
rotation de toute source. Une migration est donc nécessaire :
ing_0003_csv_sources remplace uniquement cette fonction bornée, sans modifier
les tables, données historiques, grants ou rôles. La qualification vérifie sa
révision, son corps exact, son propriétaire, son search_path et ses privilèges.
La migration historique ing_0002_management reste inchangée.

L’adaptateur CSV conserve les contrôles professionnels avant aperçu et commit.
Validations communes, isolation multi-entreprises, mapping versionné, idempotence,
conflits, transactions atomiques, reçus et provenance sont conservés.

## Validation technique et DEV — historique FIX-01 avant FIX-02

Publication DEV réussie le **23 décembre 2026** :
[Acquisition de données / Import CSV](https://127.0.0.1:4443/data-acquisition?company_id=2).

| Vérification ciblée | Résultat |
| --- | --- |
| Backend : parsing, contrats CSV/API, routes et assemblage | 67 tests réussis |
| PostgreSQL isolé : socle admission, gestion, CSV | 25 tests existants réussis |
| PostgreSQL isolé : source CSV sans jeton, scope, writer SQL, reçu/provenance | 3 nouveaux tests réussis après correction de l’assertion du reçu enrichi |
| Angular : acquisition/CSV, transport, confidentialité, provenance, mesure | 118 tests réussis dans 6 fichiers |
| Relecture finale du libellé sans identité API | 23 tests Acquisition revérifiés, non additionnés aux 118 |
| Migration dans transaction annulée | Qualifiée ; révision initiale inchangée après rollback |
| Build final local-auth | Réussi ; 810,04 kB initiaux, module Acquisition 91,04 kB |
| git diff --check | Réussi ; aucun commit, merge ou push |

Premiers essais corrigés avant publication : fermeture de balise, typage de
fixture Angular, liaison des fonctions de diagnostic, parenthèses SQL et
assertion du reçu enrichi de son contexte. Les reprises ciblées passent ;
aucune suite globale n’a été relancée. Les avertissements Python existants
Starlette/httpx et datetime.utcnow restent sans modification.

Le backend a été redémarré une fois via le lanceur HTTPS existant : PID 20636
vers **32756**. PostgreSQL est resté actif, même conteneur, démarrage et montages.
Migration **ing_0003_csv_sources** appliquée et qualifiée : seul le writer borné
évolue ; aucune table ni donnée métier réécrite. Le dernier ajustement de libellé
Angular a ensuite été publié sans nouveau redémarrage ni nouvelle migration.

97 ressources finales vérifiées sur disque ; index, entrée Angular, module
Acquisition et module Provenance conformes octet pour octet par HTTPS :

| Ressource | Fichier final | SHA-256 |
| --- | --- | --- |
| Entrée Angular | main-2IUOFXOP.js | c4e9b990e53e7b47e40e896d9098a7832bb41a12432f73bd374b76dd162fcf8c |
| Acquisition / CSV | chunk-BXKRAWHU.js | ab0df802bb26a83fa102208a3f2c9fb87575ffcb0d764e0a66f0ec462f6ba909 |
| Provenance | chunk-33JILIY4.js | 57319834c95d6652009a98ff337553e852d8053298f14023c1af614ede36f8ff |

CSS global styles-VW5DPP54.css inchangé ; les styles de ce correctif restent
locaux au parcours CSV. Certificats, configuration et lanceur DEV inchangés.

Health, readiness locale et readiness plateforme : **200**.
Routes Angular Acquisition/Mesure/Reçu et ressources finales : **200**, index
et empreintes conformes. Sources/lots/catalogue/provenance/rotation sans session :
**401** ; création de source CSV sans session : **401** ; aperçu et confirmation
CSV sans session : **401** ; origine étrangère et écritures génériques : **403** ;
canal technique sans jeton : **401**. Readiness Google : **503 attendu**,
réserve inchangée. Ces contrôles HTTP ne qualifient pas un rendu navigateur.

Empreintes et nombres de lignes comparés avant/après migration et publication :
inchangés sur 13 tables métier/comptes/périmètres, dont mesures, sources, lots,
lignes et permissions. Aucune nouvelle mesure ou source de recette DEV créée
automatiquement. Les validations humaines déjà acquises ne sont pas rejouées
par Codex. ADMIN est propre au même HEAD d87acb28b7f3df7e790213236fdd9033e3584f2a.

Branche codex/ing-01-1-csv conservée, HEAD 008055e2c8a72e561bb96e07c767cf9e0387dd6e,
index vide ; tous les développements préexistants sont conservés. Aucun commit,
merge main ou push GitHub à ce stade historique. La validation humaine et
l’autorisation de consolidation ont depuis été données ; voir le bilan officiel.

Preuves locales ignorées par Git sous frontend/dist/ing-01-1-fix-01-evidence :
angular-final.log, angular-source-final.log, backend-targeted.log,
postgres-targeted.log et postgres-csv-source-recheck.log, build-final.log,
migration-dry-run.json, publication.json et publication-final.json.
Les sauvegardes d’index et le manifeste initial restent locaux.

Tests ciblés de contrats, admission/API/CSV, writer et gestion PostgreSQL isolée,
parcours Angular, transport, reçu/provenance ; aucune suite globale inutile.
Les schémas PostgreSQL de qualification sont détruits après les tests ;
aucune mesure de recette n’est injectée automatiquement dans DEV.

## Parcours de recette FIX-01 — validation humaine acquise le 23 décembre 2026

1. Ouvrir [DEV](https://127.0.0.1:4443/data-acquisition?company_id=2), Import CSV.
   Sans source active, vérifier le message et l’action Créer une source.
2. Créer une source CSV avec des capteurs autorisés et leurs unités. Vérifier
   l’absence de permissions API et de jeton ; rester dans le même onglet et
   constater la sélection automatique de la nouvelle source.
3. Choisir le valide : nom et taille. Remplacer puis effacer : l’aperçu disparaît.
   Annuler le sélecteur conserve le fichier.
4. Analyser avec chacun des deux profils : cinq KPI, Suspecte/Estimée,
   confirmation explicite avant admission.
5. Confirmer puis consulter reçu, mesure et provenance. Rejouer le même lot :
   reçu initial, aucune nouvelle admission. Une nouvelle admission de répétitions
   doit être distinguée, avec un nouveau reçu.
6. Refaire conflit, erreur métier et capteur non autorisé : français, champs,
   codes, icônes/couleurs de blocage, aucune donnée étrangère.
   Sans ligne canonique, vérifier l’état vide.
7. Vérifier non-administrateur, changement d’entreprise, révocation CSV et sources
   API existantes : rotation et jeton API inchangés. Ne pas réactiver les anciennes
   sources révoquées ni modifier ADMIN.

## FIX-02 — retouche visuelle validée le 23 décembre 2026

Marge verticale locale de 8 px (token $space-sm, 0,5 rem) sous le sélecteur
de source et avant le bouton + Créer une source dans Import CSV.
Seul csv-import.scss a changé pour cette retouche ; aucun backend, contrat ou
comportement fonctionnel modifié. Le build et la règle compilée ont été vérifiés
avant publication ; aucun nouveau test fonctionnel n’était nécessaire pour ce
changement CSS isolé. Aucun Computer Use ni recette visuelle par Codex.

Validation visuelle humaine officielle acquise le 23 décembre 2026, dans ce
périmètre. Bundle final main-4NV7QXJT.js, module chunk-GOYXKJ5L.js, empreintes
dans le bilan de consolidation. Publication antérieure sans migration ni
redémarrage backend ; health/readiness 200 constatés lors de cette publication.
Ces contrôles ne sont pas répétés pour la consolidation.

## Réserves et non-clôtures

ING-01.2-A/B, FIX-01 et FIX-02 restent clos dans leur périmètre déjà validé.
ADMIN et données DEV conservés. ING-01.1, FIX-01 et FIX-02 sont clos dans
leur périmètre testé ; consolidation main --ff-only et publication GitHub
autorisées, sans nouvelle exécution technique ni extension de qualification.

X01–X09, Q-MVP-03, Phase 14, M12 et les réserves de qualification globale,
sécurité opérationnelle, performance, concurrence, multi-comptes, accessibilité,
responsive et restauration restent ouverts. Q-MVP-04 reste clos documentairement.
Failure Risk : GO méthodologique / NO-GO opérationnel ; Health Score : GO
descriptif uniquement ; RUL : GO méthodologique / NO-GO prédictif et industriel ;
fraîcheur NOT_QUALIFIED. Aucun entraînement ni calcul ML déclenché par l’import,
pas de GO industriel, client ou pilote persistant déduit de cette livraison.
