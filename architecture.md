# Architecture
server.py reçoit HTTP et transmet à routes.dispatch.
routes.py extrait l'identité, parse le JSON et appelle TaskService.
service.py contient les règles métier et ouvre les transactions.
validation.py nettoie les payloads; repository.py exécute les requêtes SQL.
database.py initialise SQLite et gère commit/rollback.
audit.py conserve les événements created, updated, deleted dans la même transaction.
Le modèle Task dans models.py décrit le contrat de réponse.
stats.py calcule un résumé par statut pour le propriétaire.
La création passe par POST /tasks, parse_body, TaskService.create,
create_payload, TaskRepository.insert puis AuditRepository.record.
Les requêtes filtrent par propriétaire. X-User est une identité de démonstration,
pas une authentification sécurisée destinée à la production.
