---
name: industrial-dev
description: >-
  Développer ou corriger une fonctionnalité Industrial Predict AI dans Angular,
  FastAPI et PostgreSQL, en réutilisant les contrats et le DEV existants.
  Ne pas utiliser pour une simple analyse documentaire ou une consolidation Git.
---

# industrial-dev

## Cadre

Appliquer [AGENTS.md](../../../AGENTS.md) et les instructions de la mission.
Ce Skill décrit une méthode ; il n'étend ni le périmètre ni les autorisations.
Lire les clôtures récentes de la [roadmap](../../../docs/roadmap.md) et du
[statut](../../../docs/project-status.md) ; distinguer l'état courant des sections historiques.

## Développement ciblé

1. Vérifier branche, HEAD et diff ; préserver le travail existant. Identifier le
   parcours concerné et ses contrats avant de choisir les fichiers à modifier.
2. Suivre l'architecture existante : composants et transport Angular ; routes,
   schémas, services et repositories FastAPI ; modèles et migrations PostgreSQL.
   Réutiliser les services plutôt que créer un second moteur métier.
3. Pour l'UI, réutiliser Nebular, `frontend/src/app/shared/` et les tokens SCSS.
   Consulter l'[architecture frontend](../../../docs/frontend-architecture.md)
   ou le [design system](../../../docs/ui-design.md) uniquement pour le parcours touché.
4. Si les accès sont concernés, appliquer la revue ciblée
   [industrial-rbac](../industrial-rbac/SKILL.md). Préserver les contrats de
   lecture/écriture, diagnostics publics sûrs et conventions temporelles.
5. Pour l'acquisition, préserver atomicité, idempotence, reçus et provenance.
   Garder les écritures directes Measurements fermées ; un correctif d'acquisition
   ne vaut pas autorisation de les activer ni de purger les preuves.
6. Ajouter une migration seulement si le besoin l'exige dans le périmètre autorisé ;
   privilégier une évolution additive. Séparer sa préparation de son application,
   sans DDL implicite au démarrage ni modification des données historiques.

## Livraison

Sélectionner la validation et les contrôles nécessaires avec
[industrial-qa](../industrial-qa/SKILL.md), sans relancer les campagnes acquises.
Utiliser le [DEV quotidien](../../../docs/dev-runtime.md), sans prévisualisation
indépendante ; préserver données existantes, comptes, habilitations et ADMIN.
Présenter modifications, fichiers, preuves, limites et recette humaine ciblée.
Ne déduire d'une autorisation de développement ni consolidation Git ni autre mission.
