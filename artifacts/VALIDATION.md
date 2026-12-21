# Vérifications exécutées localement

- Python 3.12 : 50/50 tests unitaires et intégration du corpus Taskboard réussis.
- 21/21 tests de l'assistant réussis, avec transport API simulé uniquement.
- Parcours HTTP local réel : GET /health, POST /tasks, GET /tasks/{id} réussis.
- Absence de clé : l'assistant s'arrête explicitement avant tout appel facturable.
- Rapport préparatoire rendu : quatre pages A4, contrôlées visuellement.
- Génération PDF complète et MP4 testée sur un CSV synthétique temporaire
  uniquement pour vérifier les branches de formatage (220,93 s, 1280 × 720).
  Les données de cette fixture ne sont ni livrées ni considérées comme des mesures.
- Le CSV de livraison comporte uniquement les en-têtes; 0/320 essais LLM réels.
- Aucun appel API facturable effectué. Aucune performance LLM annoncée.

Pour terminer : ajouter votre clé à .env, choisir votre budget puis lancer
finish.py --live --budget <USD>. Relire les scores, les erreurs, le rapport
et narrer la vidéo si nécessaire.
