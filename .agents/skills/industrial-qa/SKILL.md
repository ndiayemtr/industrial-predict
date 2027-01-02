---
name: industrial-qa
description: >-
  Choisir et réaliser les vérifications ciblées d'Industrial Predict AI, préparer
  la recette humaine et contrôler une publication DEV nécessaire et autorisée.
  Pour une mission documentaire, ne déclencher aucun test applicatif par défaut.
---

# industrial-qa

## Sélection de la validation

Appliquer [AGENTS.md](../../../AGENTS.md) et les limites de la mission ; consulter
le [statut courant](../../../docs/project-status.md) pour les acquis et réserves.
Relier chaque changement à un risque observable et choisir les vérifications qui
le couvrent. Une documentation ou consolidation seule n'impose pas de suite applicative.

- Backend : utiliser `backend/.venv/Scripts/python.exe -m pytest` avec les fichiers
  ou cas pertinents. Lire `pytest.ini` ; ajouter `infra/development` au PYTHONPATH
  seulement si les tests sélectionnés en dépendent.
- Angular : depuis `frontend`, utiliser `npm test -- --watch=false` avec les
  `--include` des fichiers concernés ; vérifier les scripts dans `package.json`.
- PostgreSQL : seulement si nécessaire et autorisé, réutiliser les fixtures de
  qualification isolées existantes ; aucune suite ne doit viser les tables métier
  publiques par défaut. Ne provisionner ni environnement ni droits supplémentaires.
- Exécuter tests Angular et build séquentiellement. Après réussite, répéter ou
  élargir uniquement si un changement, un échec ou une incertitude le justifie.

## Build et publication DEV

Suivre la [procédure DEV](../../../docs/dev-runtime.md) seulement si l'opération
est nécessaire et autorisée. Un build ne vaut pas autorisation de publication.
Pour Angular, préparer le build `local-auth` dans un répertoire de sortie de mission
non servi, avec `--output-path`, sans serveur de prévisualisation. À la publication,
conserver l'index précédent, copier les ressources avant de remplacer l'index et
vérifier les empreintes des fichiers effectivement servis, avec TLS vérifié.
Ne relever aucun budget pour masquer un échec. Ne redémarrer FastAPI que si le
backend a changé et si le redémarrage est nécessaire et autorisé.
Choisir les contrôles légers du périmètre : health/readiness, bundle, régressions
HTTP utiles et préservation des données. `status-dev.ps1` consulte PostgreSQL :
ne pas l'utiliser lorsque la mission exclut tout accès SQL, même en lecture.
Éviter retries d'écriture, imports et migrations pour un simple contrôle technique.

## Preuves et recette humaine

Rapporter commandes et résultats réellement obtenus, fichiers couverts et limites ;
séparer résultats historiques et nouvelles exécutions, sans cumul artificiel.
Préparer une recette courte limitée au changement, avec profils et préconditions
existants, sans rejouer les scénarios humains acquis. Son exécution suit AGENTS.md.
Maintenir les réserves pertinentes du statut, dont qualification X01–X09, ML,
restauration et conservation des refus ; aucun succès de test ne vaut levée globale.
Distinguer automatisation, contrôle technique, validation humaine et qualification
industrielle. Signaler ce qui reste non démontré et l'état réel de la publication.
