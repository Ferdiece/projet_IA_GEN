# Vidéo 3 à 5 min - conduite de la démonstration

Le MP4 automatisé (200 secondes, texte commenté, sans voix) est créé par
python make_video.py après la génération et la notation des 320 essais.
Il utilise les réponses réellement écrites dans le CSV, pour Q21 et Q22 à chaque
niveau, puis les valeurs recalculées et une erreur réelle.
Pour une soutenance plus naturelle, enregistrez votre propre voix sur le MP4
ou filmez l'interface terminal avec le déroulé ci-dessous.

## Script oral (environ 4 minutes)
- 0:00–0:25 : « Nous avons créé CodeAtlas pour aider un développeur à comprendre
  un projet inconnu. Notre corpus est Taskboard, écrit en Python avec SQLite,
  et contient 19 fichiers ainsi que trois documents. »
- 0:25–0:45 : « Notre protocole contient 40 questions gelées avant le RAG :
  20 directes, 10 multi-étapes, 5 sans réponse, 5 ambiguës. Nous comparons le
  même modèle et le même prompt. »
- 0:45–2:55 : afficher Q21 (création de tâche) et Q22 (date limite) au niveau 0,
  1, 2, 3. Lire une phrase clé, citer les fichiers et lignes s'il y en a,
  expliquer les outils vraiment utilisés, puis dire si la réponse a réussi.
  Ne pas prétendre qu'une réponse est exacte si le CSV la note en échec.
- 2:55–3:35 : afficher artifacts/metrics.json ou le rapport. Lire les résultats,
  recall@5, pass^3, coût et latence; citer combien de cas ont progressé ou régressé.
- 3:35–4:00 : commenter un échec réellement observé, les limites du corpus et
  du juge, et conclure sur l'objectif 32/40 seulement si les résultats le permettent.

Enregistrement terminal (facultatif, appels API facturables) :

    python ask.py --compare --live --budget 0.20 "Comment une demande de création de tâche arrive-t-elle jusqu'à la base de données ?"
    python ask.py --compare --live --budget 0.20 "Quels fichiers et fonctions faudrait-il modifier pour ajouter une date limite à une tâche ?"
    python eval.py

Ne pas afficher la clé API, ni utiliser la vidéo comme preuve d'un score
si le benchmark n'a pas été réellement effectué.

