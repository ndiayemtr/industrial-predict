# EM-01

Interface métier Angular intégrée au shell : `/equipment-monitoring` et
`/equipment-monitoring/:equipmentId`. Contrat de lecture dans
`backend/app/schemas/equipment_monitoring.py`.

Les deux GET `/api/v1/equipment-monitoring` et
`/api/v1/equipment-monitoring/{equipment_id}` utilisent la session professionnelle,
`X-Company-ID` et les trois permissions `assets:read`, `measurements:read`,
`predictions:read`. Aucun GET ne déclenche de calcul ou d’écriture.

Le détail conserve les liens métier existants, dont `r102_id` pour ouvrir une
recommandation dans Prédictions. Les limites d’affichage sont explicites : 100
mesures par capteur, 20 analyses, 20 recommandations et 20 interventions.

FIX-01 organise la fiche en cinq onglets Nebular : Vue d’ensemble, Capteurs et
mesures, Anomalies et analyses, Recommandations, Interventions. Les graphiques SVG
respectent les intervalles réels ; les témoins sont regroupés visuellement par
observation, sans perte de source ni assimilation à des anomalies physiques distinctes.
Les métadonnées complémentaires utilisent les GET Capteurs/Maintenance existants ;
aucun appel supplémentaire au changement d’onglet. Validation humaine finale acquise.

Règles, inspection, validation et activation DEV : `docs/em-01-equipment-monitoring.md`
et `docs/em-01-fix-01-ui.md`. La recette navigateur relève de l’utilisateur et de son
mentor ChatGPT ; Computer Use seulement sur demande explicite.
