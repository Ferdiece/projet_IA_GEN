# CodeAtlas — assistant de compréhension d'un projet de code

**ECE Paris · DATA & IA APP · IA générative**  
Ferdinand Deloison | Mathis Cauchie | Paul Chevalier

CodeAtlas aide un développeur à comprendre un dépôt Python inconnu. Le corpus
Taskboard est un projet fictif de gestion de tâches, original, composé de 19
fichiers Python (815 lignes), trois documents et une suite de tests métier.

## État de livraison

- Quatre niveaux N0, N1, N2, N3 implémentés.
- 40 questions et corpus gelés par SHA-256, avant l'implémentation du RAG.
- 50 tests du dépôt et 21 tests de l'assistant exécutés localement.
- Le CSV est vide (en-têtes seulement) : aucune mesure OpenAI réelle n'a été effectuée.
- Rapport préparatoire 4 pages dans artifacts/Rapport_CodeAtlas.pdf.
- Générateur de vidéo MP4 3 min 41 s à partir des réponses et scores, sans voix.
- Aucun secret réel dans le dépôt. Un modèle actuel et économique est choisi :
  gpt-6-luna, embeddings text-embedding-3-small. Une clé OpenAI API avec les
  accès adéquats et des crédits est indispensable (ChatGPT Plus ne les inclut pas).

## Lancement rapide (Windows)

Dans PowerShell, depuis le dossier CodeAtlas :

    powershell -ExecutionPolicy Bypass -File .\Lancer.ps1 -Budget 5

5 USD est un exemple de plafond estimé par session, à choisir avant lancement.
Au premier lancement, renseigner la clé dans `.env`, enregistrer, puis relancer
la même commande. Le script installe les dépendances et reprend les essais
existants. Si FFmpeg est absent, il produit uniquement le rapport et les mesures.

## 1. Installation (Windows PowerShell)

Décompresser l'archive, ouvrir PowerShell dans le dossier contenant ce README.

    py -3 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    Copy-Item .env.example .env
    notepad .env

Remplacer uniquement la valeur OPENAI_API_KEY par sa propre clé. Le fichier
.env est ignoré par Git. Ne jamais le joindre au dépôt ni à la vidéo.
Pour le MP4, installer FFmpeg puis vérifier que ffmpeg -version fonctionne.
Exemple sous Windows : winget install Gyan.FFmpeg (installation facultative).
Sans FFmpeg, utiliser --no-video puis relancer make_video.py après installation.

Sous macOS/Linux :

    python3 -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
    cp .env.example .env

Dans les commandes suivantes, python représente l'interpréteur de cet
environnement; sous Windows, utiliser .\.venv\Scripts\python.exe si nécessaire.

## 2. Vérifier sans API ni coût

    python -m unittest discover -s tests -v
    cd corpus
    python -m unittest discover -s taskboard/tests -t . -v
    cd ..
    python eval.py

Les tests d'assistant injectent un transport simulé et vérifient la logique,
le contrat HTTP, le RAG, la fusion, les restrictions de lecture et les métriques.
Ils ne mesurent pas la qualité d'un LLM. Le benchmark réel est séparé.

## 3. Faire une démonstration réelle

Appels payants sur votre compte après --live; plafond estimé en USD :

    python ask.py --compare --live --budget 0.20 "Comment une demande de création de tâche arrive-t-elle jusqu'à la base de données ?"
    python ask.py --level 3 --live --budget 0.10 "Quels tests vérifient la création d'une tâche ?"

Les quatre niveaux ont le même modèle, le même prompt système et mêmes paramètres.
La boucle choisit ses actions à partir de la sortie JSON du modèle; les trois outils
sont réellement exécutés en Python, lecture seule. Pas de framework d'agents.

| Niveau | Méthode |
|---|---|
| 0 | LLM sans corpus ni outil |
| 1 | Embeddings, cosinus, 5 passages numérotés |
| 2 | Agent : search, read_file, find_symbol |
| 3 | Même agent, remplacement du classement de search par BM25 + RRF |

Les passages ont au plus 28 lignes, chevauchement de 8. Le classement sémantique
utilise la similarité cosinus des embeddings du texte et du chemin. N3 combine
les 30 premiers résultats sémantiques et les 30 premiers résultats BM25 non nuls
par Reciprocal Rank Fusion : somme de 1/(60+rang). Le top 5 est renvoyé.
BM25 et RRF sont implémentés sans dépendance de recherche ni framework.

## 4. Générer les livrables finaux à partir de vrais résultats

    python finish.py --live --budget 5 --no-video

Le plafond estimé de 5 USD est un exemple que vous choisissez vous-même,
pas une facture ni un coût garanti. Le script contrôle le plafond avant chaque
appel en estimant le pire cas raisonnable, compte les tokens renvoyés et ne
réessaie pas automatiquement les erreurs réseau. Surveillez aussi la facturation
dans le portail OpenAI. Suivant les latences et le quota de l'API, le benchmark
peut prendre plusieurs dizaines de minutes. Il n'est pas nécessaire de le
relancer si les résultats sont déjà complets.

Une fois fini, pour produire la vidéo après installation de FFmpeg :

    python make_video.py

Ou tout faire directement avec FFmpeg disponible :

    python finish.py --live --budget 5

Le script exécute les 320 essais (N0 et N1 : 40 chacun, N2 et N3 : 3 × 40),
les note par appels indépendants, puis calcule le rapport de 4 pages et la vidéo.
Une interruption ne supprime pas les essais sauvegardés, la même commande reprend.
Le budget est **par session**; une reprise ne doit pas oublier les coûts précédents.
Le coût API comptabilisé est une estimation au tarif standard, sans remise de
cache; il ne couvre pas forcément une requête interrompue sans réponse.
Consulter les fichiers de coût et le relevé OpenAI.

Pour une petite vérification réelle avant le benchmark, en autorisant le coût :

    python run_eval.py --live --budget 0.20 --limit 4

Pour exécuter et noter séparément :

    python run_eval.py --live --budget 5
    python grade.py --live --budget 2
    python eval.py
    python make_report.py
    python make_video.py

Chaque réponse finalisée est écrite dans results.csv immédiatement. Les notes sont
enregistrées après chaque appel juge. L'index est mis en cache et son coût initial
est inscrit dans results.index.jsonl. La notation n'est pas parfaite : relire
les réponses, surtout les erreurs et les affirmations importantes. Pour corriger
une note à la main, modifier exact, citation_correct, faithful et success (0/1),
laisser citation_correct et faithful vides pour N0, expliquer dans judge_note
et mettre grade_source=human; ne pas modifier la réponse brute, puis relancer
eval.py, make_report.py et make_video.py. Ne jamais modifier les cas afin de
faire monter le score. Le rapport signalera les mesures incomplètes.

## 5. Protocole reproductible

- Jeu gelé dans benchmark/cases.json et benchmark/manifest.json, 20 directs, 10
  multi-étapes, 5 inconnus, 5 ambigus. Chaque question a ses critères de justesse
  et ses passages attendus quand applicables. benchmark/freeze.py décrit la
  construction initiale et refuse d'écraser le jeu.
- SYSTEM dans assistant/engine.py est identique aux quatre niveaux. Pas de
  réponses préécrites utilisées dans la génération. Le juge voit les critères,
  mais pas l'assistant. Modèle et version retournée, empreinte du prompt, date,
  limite de sortie et effort sont enregistrés pour chaque essai.
- Success pour N0 = exact. Success pour N1 à N3 = exact AND citation_correct AND
  faithful. Abstentions et clarifications exactes séparées. Recall@5 : fraction
  des plages gold recouvertes à 50 % ou plus dans le premier top 5; pas de
  recherche = zéro, pas de gold = N/A. Couverture totale des outils séparée.
- Exactitude, citations, fidélité, comparaison appariée et objectif N3 sont
  mesurés sur le premier essai. Recall, latence, tokens et coûts utilisent
  tous les essais disponibles. Pass^3 = proportion des cas ayant réussi chacun
  des trois essais; taux individuels également calculés.
- Objectif N3 : 32/40 réussites dont au moins 4/5 abstentions et 4/5 clarifications.
  Une cible n'est pas un résultat observé.
- Le rapport analyse jusqu'à cinq erreurs par niveau, toutes s'il y en a moins.
  Les commentaires intégraux, réponses, passages et traces sont dans le CSV.
- Les scores humains ou du juge ne constituent pas une vérité absolue. La
  performance réelle de chaque niveau reste à mesurer.

## 6. Structure

    assistant/        API, corpus, retrieval, moteur
    benchmark/        cas, manifeste, protocole
    corpus/           Taskboard, documentation, tests métiers
    tests/            tests logiciels du projet assistant
    ask.py            démonstration CLI comparative
    run_eval.py       génération réelle par essai
    grade.py          notation indépendante
    eval.py           calcul des mesures, sans API
    finish.py         génération des livrables
    make_report.py    rapport PDF 4 pages
    make_video.py     vidéo MP4 (texte commenté)
    results.csv       essais et notes (initialement vide)
    DEMO.md           déroulé de la narration et commandes
    artifacts/        métriques, rapport, vidéo après évaluation

Le projet ne requiert aucun GPU. Pour relancer Taskboard indépendamment :
depuis corpus, python -m taskboard.server puis GET http://127.0.0.1:8090/health.
X-User est seulement une identité de démonstration, pas une authentification
de production.

## 7. Remise Git

Créer un dépôt distant selon les consignes de l'ECE puis, dans le dossier :

    git init
    git add .
    git status
    git commit -m "Projet IA générative CodeAtlas"
    git branch -M main
    git remote add origin URL_DU_DEPOT
    git push -u origin main

Vérifier que .env et artifacts/embeddings-*.json ne figurent pas dans git status.
Le dépôt distant n'est pas créé automatiquement. Les CSV, rapport et vidéo
finalisés doivent être inclus dans la remise. Le script DEMO.md permet
d'ajouter une narration humaine à la vidéo.

## Sources techniques / déclaration IA

- OpenAI Responses API : https://developers.openai.com/api/reference/resources/responses/methods/create
- Modèle : https://developers.openai.com/api/docs/models/gpt-6-luna
- Embeddings : https://developers.openai.com/api/docs/models/text-embedding-3-small
- Tarifs : https://developers.openai.com/api/docs/pricing (consultés le 21/12/2026)

ChatGPT a contribué au corpus, à la rédaction du benchmark avant RAG, au code,
aux tests, à la rédaction et aux générateurs. Les auteurs doivent relire les
livrables et juger les mesures réelles; aucun score n'a été fabriqué.
