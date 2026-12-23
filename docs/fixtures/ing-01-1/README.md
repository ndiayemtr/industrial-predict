# Recette CSV synthétique ING-01.1

Les sept scénarios sont validés humainement le 23 décembre 2026 dans DEV.
[Clôture ING-01.1/FIX-01/FIX-02 et limites de qualification](../../ing-01-1-consolidation.md).
La consolidation ne rejoue aucun fichier et ne modifie aucune donnée DEV.

Entreprise 2, source de test explicitement créée par l'utilisateur, référence
`temperature` liée au capteur 5 en °C. Aucune donnée industrielle réelle ni secret.
[Procédure Angular complète](../../ing-01-1-secure-csv-import.md).

Les fichiers sont UTF-8, datés du 23 décembre 2026 à 10:00:01/02 UTC,
microsecondes 123456. Fenêtre et instants libres à vérifier par l'aperçu ; ne
jamais supprimer ou modifier l'historique pour réussir le scénario. Pour une
recette au-delà des 30 jours par défaut, adapter les instants ensemble dans
tous les fichiers. Aucun script ne les importe automatiquement dans DEV.

| Fichier | Scénario attendu |
| --- | --- |
| 01-valide.csv | 2 nouvelles mesures seulement après confirmation humaine |
| 02-rejeu-identique.csv | Même fichier renommé : même reçu, aucune nouvelle mesure |
| 03-conflit.csv | Après 01 : valeur modifiée au même instant, confirmation bloquée |
| 04-erreurs-metier.csv | NaN, date sans fuseau, qualité inconnue ; pas d'admission |
| 05-perimetre-refuse.csv | Référence absente du mapping ; pas d'admission |
| 06-doublons-identiques.csv | Après 01 : 0 nouvelle, 2 répétitions dans un autre lot |
| 07-point-virgule.csv | Profil point-virgule/décimale virgule ; après 01 : 0 nouvelle, 2 répétitions |

Les numéros de mesures sont attribués par le serveur. Relever les IDs obtenus,
sans les inventer et sans modifier les mesures historiques 42 et 43.
