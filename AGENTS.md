# Règle de développement et de recette

Codex assure le développement, les tests automatisés ciblés, le build, la
publication autorisée et la consolidation Git.

La recette visuelle et fonctionnelle dans le navigateur est réalisée exclusivement
par l’utilisateur avec son mentor ChatGPT. Ne pas utiliser Computer Use pour ces
recettes, sauf demande explicite de l’utilisateur.

Ne pas confondre résultats automatisés, contrôles techniques et validation humaine.
Conserver les réserves historiques non résolues dans les rapports de livraison.

# Règles permanentes de visibilité et de contrôle d'accès

Pour tous les futurs développements :

- Masquer entièrement les menus et modules non autorisés.
- Masquer les fonctionnalités non implémentées.
- Afficher les modules consultables en lecture seule sans leurs actions
  d'écriture interdites.
- Fonder la visibilité sur les permissions effectives et le contexte entreprise,
  jamais sur le seul rôle.
- Empêcher l'apparition transitoire des éléments interdits pendant la restauration
  de session.
- Maintenir impérativement les contrôles d'accès Angular et FastAPI.
- Ne jamais considérer le masquage frontend comme une protection suffisante.
