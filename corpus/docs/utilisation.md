# Utilisation
Toutes les routes sauf GET /health exigent X-User (1 à 32 caractères alphanumériques, tiret ou underscore).
POST /tasks : JSON title obligatoire, description facultative, priority facultative.
La tâche créée est todo et priority vaut normal si non fournie.
GET /tasks?status=todo&limit=20&offset=0 liste les tâches du propriétaire, les plus récentes d'abord.
GET /tasks/{id} consulte une tâche ; PATCH /tasks/{id} accepte les modifications partielles.
DELETE /tasks/{id} supprime la tâche (204), mais conserve son historique.
GET /tasks/{id}/history renvoie les événements de l'utilisateur.
GET /stats renvoie les compteurs todo, doing, done, total et completion_rate (0 à 1).
Un objet inconnu n'est pas accessible (404), même si possédé par un autre utilisateur.
Une date limite, les notifications et les comptes authentifiés ne sont pas implémentés.
