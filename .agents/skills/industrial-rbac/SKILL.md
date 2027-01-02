---
name: industrial-rbac
description: >-
  Développer ou vérifier les permissions, l'isolation interentreprises et la
  navigation autorisée d'Industrial Predict AI. Utiliser pour un changement
  d'accès ou une régression RBAC, sans déclencher un audit général de sécurité.
---

# industrial-rbac

## Cadre et références

Appliquer les invariants d'accès d'[AGENTS.md](../../../AGENTS.md), sans les remplacer.
Lire seulement les contrats du module touché :
`backend/app/core/authorization.py`, ses routes/services et les guards/transports
Angular correspondants. Les conditions serveur complémentaires restent applicables ;
un nom de rôle ne remplace pas les permissions effectives.

## Revue du parcours

1. Établir la matrice ressource × action × entreprise : lecture, création,
   modification et actions spécialisées, selon les habilitations réellement disponibles.
2. Vérifier côté FastAPI la session ou l'identité technique, les permissions
   requises et l'appartenance des objets à l'entreprise autorisée. Borner listes,
   détails, jointures, filtres et reçus ; un identifiant fourni ne confère aucun accès.
3. Pour une écriture, conserver les protections du canal, le recontrôle d'autorité
   et les garanties transactionnelles existantes. Refuser sans écriture partielle ;
   limiter les erreurs publiques pour éviter de révéler objets étrangers ou secrets.
4. Vérifier dans Angular menus, onglets, panneaux et actions. Attendre le contexte
   et les capacités serveur avant affichage ; invalider les réponses anciennes au
   changement d'entreprise/session. Prévoir un onglet ou retour autorisé et une
   navigation clavier limitée aux éléments visibles, y compris après restauration.
5. Vérifier séparément les routes et appels directs : l'UI ne suffit pas à la preuve.
   Conserver les restrictions d'écriture et la séparation ADMIN/métier déjà définies.

## Vérifications ciblées

Selon les autorisations de la mission, sélectionner avec
[industrial-qa](../industrial-qa/SKILL.md) les cas utiles : lecture habilitée,
écriture habilitée, lecture seule, permission manquante, contexte/objet étranger,
session invalide et réponse devenue obsolète. Couvrir refus ET accès permis.
Réutiliser les profils existants et leurs droits effectifs ; ne créer aucun compte,
rôle ou grant pour faire réussir un scénario. Un cas indisponible reste non démontré.
Privilégier les fixtures isolées prévues ; toute mutation DEV réelle doit appartenir
au périmètre autorisé. Distinguer les preuves serveur, Angular et humaines, en
précisant les entreprises, actions et profils réellement couverts.
