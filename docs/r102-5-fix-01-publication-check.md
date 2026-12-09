# R102.5 FIX-01 — contrôle de publication DEV, 9 décembre 2026

## Retour final de recette et clôture

Après le rechargement du document Angular, l’utilisateur confirme que FIX-01 est
visible dans le DEV réel et valide le parcours principal R102.5, la timeline,
l’ouverture du détail n°3 et les sources/preuves. La validation complète reçue
est consignée dans le [bilan R102.5](r102-5-effectiveness.md).

**Le hash du bundle actif après ce dernier rechargement n’est pas confirmé par
une nouvelle lecture console**, malgré la visibilité réelle de FIX-01. La preuve
de concordance des fichiers construits/publiés/servis reste distincte. Aucun
nouveau build, cache modifié, serveur redémarré ou frontend republié pour la
consolidation Git. Les détails n°1/n°2, fermeture/focus, responsive/clavier complets
et une nouvelle recette humaine #9 ne sont pas attestés ; les autres limites
historiques sont maintenues. Clôture après publication Git et identité des hashes
local/distant, sans nouvelle validation humaine déduite.

Les sections ci-dessous retracent le diagnostic et les attentes de retour
antérieures à cette validation du parcours principal.

## Conclusion confirmée dans le navigateur de recette

Le dernier retour utilisateur confirme : document actif **`main-R4WRELS5.js`**,
mais requête HTML neuve dans ce même navigateur : **`main-BG6VJKIY.js`**, HTTP 200,
`Cache-Control: no-store`, contrôleur service worker null et aucun enregistrement
service worker. La publication FIX-01 est donc confirmée de bout en bout.

La cause observable de l’ancienne interface est l’ancien document Angular encore
actif ; le mécanisme précis qui l’a conservé après le rechargement initialement
rapporté n’a pas été instrumenté. Aucun défaut de publication, de cache HTTP
serveur ou de service worker n’est établi. Une nouvelle réponse HTML ne remplace
pas, à elle seule, les modules déjà exécutés dans un document Angular actif.

**Décision : aucune correction serveur, republication, reconstruction ou mutation
DEV.** L’utilisateur annonce un rechargement forcé puis la reprise de sa recette.
La recette humaine reste non validée jusqu’à son retour. Les paragraphes suivants
conservent la chronologie des vérifications initiales.

## Historique du diagnostic initial

Le contrôle direct du serveur le 09/12/2026 à partir de 14:26 UTC confirme que le
candidat FIX-01 est construit, publié et servi à l’identique sur
`https://127.0.0.1:4443`. Aucun écart de publication n’est établi par ces contrôles.
**Aucune republication, reconstruction, modification backend/configuration,
opération PostgreSQL, ACL/RBAC, redémarrage ou opération Git de consolidation.**

Le retour utilisateur précise que l’ancienne interface persiste dans un nouvel
onglet après Ctrl+Shift+R, sur cette même origine. L’hypothèse d’un onglet simplement
resté ouvert n’est donc pas retenue comme explication suffisante. La cause de
l’écart dans son navigateur reste à établir par le nom du script effectivement
exécuté, le module Maintenance chargé et l’éventuel contrôleur service worker.
Le retour console utilisateur confirme désormais **`main-R4WRELS5.js` dans le
document de recette**, sur
`https://127.0.0.1:4443/maintenance/8?company_id=2&site_id=3&equipment_id=4&page=1&page_size=20`.
Le même URL exact, interrogé directement avec les en-têtes de navigation Chrome,
renvoie l’index FIX-01 identique par empreinte, no-store, en 200. L’écart client /
réponse directe est établi ; sa cause ne peut pas être attribuée sans preuve à
un cache HTTP standard. Une seconde lecture ciblée compare l’HTML reçu par fetch
no-store dans ce même navigateur au script du document et relève ses service
workers. Elle ne lit ni identifiant de session, ni jeton, ni mot de passe.
Recette humaine non validée.

## 1. Index HTML réellement servi

GET HTTPS neuf et validation de la CA sur `/`, `/index.html`,
`/maintenance/8?company_id=2` et `/maintenance/9?company_id=2` : **200**, même corps
de **980 octets**, référence **`main-BG6VJKIY.js`**. Les quatre réponses sont
strictement identiques à l’index du candidat et à l’index du répertoire publié.

SHA-256 de l’index :
`4ad57a79f136f01458b7e55496f16dc42a7dbcea64b0626cfa51d20b9bb1176a`.
Last-Modified : `Wed, 09 Dec 2026 12:44:14 GMT`.
ETag : `"670cfbb9adad71b74d4893e7e4efacec"`.

## 2. Présence effective du main attendu

`/main-BG6VJKIY.js` est présent sur disque et renvoyé en HTTPS **200**, MIME
`text/javascript; charset=utf-8`. Son SHA-256 est identique dans le manifeste,
le candidat, le répertoire publié et la réponse réseau :
`35c5065f1df04cc76ee733198586d837672604ae2bbb6c72e25e09a0a15602f7`.

Un chargement neuf dans le navigateur de contrôle atteint la connexion
professionnelle et expose les scripts réellement présents dans le document :
`polyfills-LVNOU2XZ.js`, **`main-BG6VJKIY.js`**. Cette observation ne porte pas sur
l’onglet authentifié utilisé pour la vidéo et ne suffit pas à expliquer son écart.

## 3. Correspondance construit / publié / servi

**76/76 fichiers conformes par SHA-256**, statuts HTTP 200 et fichiers disque
strictement identiques au manifeste du build validé. Il ne s’agit pas seulement
d’un fichier main présent parmi les anciens assets : l’index courant le référence
et son graphe d’imports conduit au module Maintenance FIX-01.

Les anciens fichiers restent disponibles pour le retour arrière. Leur présence
sur disque ne signifie pas qu’ils sont référencés par l’index actuel.

## 4. Cache HTTP et service worker

Index et JS contrôlés renvoyés avec :

```http
Cache-Control: no-store
Pragma: no-cache
```

GET normal, sans `Cache-Control` forcé côté requête : **200** avec le même index
FIX-01. Les demandes utilisant l’ETag et le Last-Modified de l’ancien index
sauvegardé renvoient également **200** et le nouveau corps, pas un 304 incorrect.
Aucune directive de cache ou configuration serveur modifiée.

Aucune configuration/enregistrement de service worker trouvé dans les sources,
`angular.json` ou les dépendances du projet. `/ngsw-worker.js`, `/ngsw.json`,
`/service-worker.js` et `/sw.js` renvoient **404**. Cela ne démontre pas l’absence
d’un ancien service worker déjà enregistré dans le profil du navigateur de recette.
L’API navigateur de contrôle n’expose pas `navigator` dans son évaluation DOM en
lecture seule ; aucune conclusion de registre vide n’est tirée de cette limitation.

## 5. Modifications FIX-01 dans le module publié

Graphe d’imports effectivement présent dans les fichiers conformes servis :

```text
main-BG6VJKIY.js
  → chunk-SM7F767S.js
    → chunk-COW2OZBU.js
```

Le module Maintenance **`chunk-COW2OZBU.js`** a pour SHA-256 :
`3e8f66d148a1ca6fd04b0f7ebea73ed9af61bbf95bf0156c0f32a44aea8254dd`.
L’analyse syntaxique TypeScript du JS compilé, sans exécution, confirme les
chaînes décodées « Consulter le détail », « Fermer le détail », « Détail ouvert »,
et les structures `timeline`, `evaluation-detail`, `effectiveness-panel`.
L’ancienne classe `history-entry` est absente de ce module.
Les libellés accentués sont échappés dans le JS minifié ; une recherche brute du
texte accentué ne suffisait pas et a été complétée par le décodage syntaxique.

## 6. Répertoire de publication et serveur DEV

Candidat :
`D:/projets/industrial-predict/frontend/dist/r102-5-fix-01-candidate/browser`.

Publication :
`D:/projets/industrial-predict/frontend/dist/industrial-predict-ui-local-auth/browser`.

Le chemin publié résolu est identique au chemin transmis par le lanceur à
`install_local_professional`, lui-même utilisé par `FileResponse(index.html)` et
`StaticFiles(directory=build)`. Ce répertoire n’est ni une jonction ni un lien
symbolique. Les empreintes des réponses HTTPS concordent avec ce répertoire.
Le port 4443 est toujours détenu par **FastAPI PID 19804**, même lanceur
`serve-second-case.py`, sans redémarrage.

## Preuves et suite

Preuves locales ignorées dans `frontend/dist/r102-5-fix-01-publication-check/` :
`verification.json` (headers et empreintes des 76 réponses),
`conditional-cache.json`, `module-proof.json` et scripts de lecture associés.

Le contrôle automatique a refusé la sélection générale d’une fenêtre Chrome
exposant du contenu privé sans rapport avec DEV. Aucune tentative de contournement
ou modification de cette fenêtre n’est réalisée. La lecture ciblée dans le seul
onglet DEV de recette est l’alternative retenue.

Pas de changement de publication en l’absence d’écart établi. Les métadonnées
finales du navigateur de recette sont désormais concordantes avec la publication
neuve, tandis que l’ancien document reste actif. Aucun cache navigateur supprimé,
service worker désinscrit ou paramètre de navigateur modifié.

## Prévention opérationnelle, sans nouveau développement

Pour les prochaines recettes après publication statique :

1. Contrôler l’index HTTPS et les empreintes du candidat, comme lors de ce lot.
2. Recharger réellement le document de recette et se reconnecter si nécessaire.
3. Vérifier le main du **document actif**, pas seulement le résultat d’un fetch
   de l’index. Ici, le main attendu est `main-BG6VJKIY.js`.
4. Commencer la validation visuelle uniquement lorsque les deux correspondent.

Cette vérification de version fait partie de la recette de publication. Elle
ne nécessite ni purge globale du navigateur, ni changement des en-têtes déjà
appropriés, ni relance du build ou du serveur. Une automatisation future de
notification de nouvelle version serait un nouveau développement et n’est pas
introduite par ce diagnostic.
