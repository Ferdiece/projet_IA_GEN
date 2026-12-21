"""Constitution du jeu de questions avant implémentation du RAG.
Les ancres sont résolues en plages de lignes; ne pas relancer après le gel.
"""
import json, hashlib
from pathlib import Path
from datetime import datetime, timezone
ROOT = Path(__file__).resolve().parents[1]
C = ROOT / "corpus"
def p(file, anchor):
    path = file if file.startswith("docs/") else "taskboard/" + file + ".py"
    lines = (C / path).read_text().splitlines()
    hits = [i for i,l in enumerate(lines,1) if anchor in l]
    if len(hits)!=1:
        raise ValueError((path, anchor, hits))
    i = hits[0]
    return {"path":path,"start":max(1,i-1),"end":min(len(lines),i+2)}
cases = []
def add(kind, q, expected, *refs):
    cases.append({"id":f"Q{len(cases)+1:02d}", "category":kind,
                  "question":q,"expected":expected, "passages":[p(*r) for r in refs]})
D="direct"; M="multi"; U="unknown"; A="ambiguous"
add(D,"Quel est le port HTTP par défaut du serveur Taskboard ?",["8090"],("config","port: int = 8090"))
add(D,"Quelle est la longueur maximale du titre d'une tâche ?",["120 caractères"],("validation",'data.get("title", ""), "title", 120'))
add(D,"Quelle est la priorité attribuée par défaut lors de la création ?",["normal"],("validation",'data.get("priority", "normal")'))
add(D,"Quels sont les trois statuts possibles de la tâche ?",["todo","doing","done"],("models","STATUSES ="))
add(D,"Que renvoie GET /health et nécessite-t-il une identité ?",["HTTP 200","ok true","pas d'identité"],("routes",'path == "/health"'))
add(D,"Quelle exception et quel code HTTP représentent une transition interdite ?",["Conflict","409"],("errors","class Conflict"),("service",'raise Conflict("Transition interdite")'))
add(D,"Comment la pagination des tâches est-elle triée ?",["id décroissant","LIMIT et OFFSET"],("repository","ORDER BY id DESC"))
add(D,"Quelle est la valeur maximale autorisée de limit ?",["50"],("config","max_page_size: int"))
add(D,"Quel en-tête transmet l'identité de démonstration ?",["X-User"],("auth",'headers.get("X-User"'))
add(D,"Quelle méthode de Database garantit un rollback en cas d'exception ?",["transaction","rollback"],("database","conn.rollback()"))
add(D,"Quelle route HTTP supprime une tâche et quel statut renvoie-t-elle ?",["DELETE /tasks/{id}","204"],("routes",'method == "DELETE"'),("docs/utilisation.md","DELETE /tasks/{id}"))
add(D,"Comment est stocké le timestamp généré par utc_now ?",["UTC","ISO 8601"],("service","datetime.now(timezone.utc).isoformat()"))
add(D,"Quels champs sont autorisés lors d'un PATCH de tâche ?",["title","description","priority","status"],("validation","UPDATE_FIELDS ="))
add(D,"Quel est le maximum de caractères d'une description ?",["1000"],("validation",'data.get("description", ""), "description", 1000'))
add(D,"Dans quelle table sont stockés les événements ?",["events"],("database","CREATE TABLE IF NOT EXISTS events"))
add(D,"Quelle variable d'environnement modifie le chemin de base SQLite ?",["TASKBOARD_DB"],("config",'os.getenv("TASKBOARD_DB"'))
add(D,"Quel test vérifie que le titre est nettoyé des espaces ?",["test_trim_title","create_payload retire les espaces"],("tests/test_validation","def test_trim_title"))
add(D,"Quelle réponse renvoie un JSON invalide à la création ?",["422","validation_error"],("tests/test_routes","def test_invalid_json"),("routes",'raise ValidationError("JSON invalide")'))
add(D,"Quelle valeur prend completion_rate quand aucune tâche n'existe ?",["0.0"],("stats",'if total else 0.0'))
add(D,"Peut-on passer directement de done à doing ?",["non","done ne permet que todo"],("service",'"done": {"todo"}'))
add(M,"Comment une demande de création de tâche arrive-t-elle jusqu'à la base de données ?",["server vers dispatch","POST /tasks parse_body","TaskService.create et create_payload","TaskRepository.insert dans tasks","AuditRepository.record et transaction"],("server","code, payload = dispatch"),("routes",'return 201, service.create'),("service","payload = create_payload(data)"),("repository","INSERT INTO tasks"),("audit","INSERT INTO events"))
add(M,"Quels fichiers et fonctions faudrait-il modifier pour ajouter une date limite à une tâche ?",["proposition, pas fonctionnalité existante","database.py schéma/migration","models.py Task","validation.py CREATE_FIELDS UPDATE_FIELDS et validation","repository.py insert/update","tests et documentation"],("database","CREATE TABLE IF NOT EXISTS tasks"),("models","class Task:"),("validation","CREATE_FIELDS ="),("repository","INSERT INTO tasks"))
add(M,"Quels tests vérifient la création d'une tâche et quels cas couvrent-ils ?",["test_create_defaults","test_create_rejects_empty_title","test_create_records_event","test_create_http","test_invalid_title_http"],("tests/test_service","def test_create_defaults"),("tests/test_service","def test_create_rejects_empty_title"),("tests/test_service","def test_create_records_event"),("tests/test_routes","def test_create_http"),("tests/test_routes","def test_invalid_title_http"))
add(M,"Pourquoi Bob ne peut-il pas lire une tâche créée par Alice, du header à SQLite ?",["get_actor lit X-User","service transmet actor","repository filtre owner et id","NotFound /404 si aucune ligne"],("auth",'headers.get("X-User"'),("service","task = TaskRepository(conn).get"),("repository","SELECT * FROM tasks WHERE id"),("errors","class NotFound"))
add(M,"Comment la tâche supprimée reste-t-elle visible dans son historique ?",["delete supprime tasks","service enregistre deleted","events sans suppression liée","history filtre actor et task_id"],("repository","DELETE FROM tasks"),("service",'record(task_id, "deleted"'),("database","CREATE TABLE IF NOT EXISTS events"),("audit","WHERE actor = ? AND task_id"))
add(M,"Que se passe-t-il si une opération échoue après INSERT mais avant la fin de la transaction ?",["rollback dans Database.transaction","création et audit dans la même transaction","test_rollback montre l'annulation"],("database","conn.rollback()"),("service",'record(task.id, "created"'),("tests/test_repository","def test_rollback"))
add(M,"Comment la route /stats calcule-t-elle le taux de réalisation pour l'utilisateur ?",["route transmet actor","count_by_status GROUP BY et owner","done/total arrondi à 3 décimales, 0 si vide"],("routes",'path == "/stats"'),("repository","GROUP BY status"),("stats",'result["completion_rate"]'))
add(M,"Quels mécanismes empêchent une modification vers un statut inconnu ou interdit ?",["update_payload valide status","status vérifie STATUSES","service compare TRANSITIONS","422 pour inconnu, 409 pour interdit"],("validation",'cleaned["status"] = status'),("validation","if value not in STATUSES"),("service","target not in TRANSITIONS"),("errors","class Conflict"))
add(M,"Que doit changer un utilisateur pour lancer le serveur sur un autre port et utiliser une autre base ?",["TASKBOARD_PORT","TASKBOARD_DB","Settings.from_env","server utilise settings.port et db_path"],("config",'os.getenv("TASKBOARD_PORT"'),("config",'os.getenv("TASKBOARD_DB"'),("server","settings = Settings.from_env()"),("server","(settings.host, settings.port)"))
add(M,"Comment un PATCH valide met-il à jour la date et garde-t-il les autres champs ?",["update_payload garde uniquement les champs fournis","service appelle clock","repository ajoute updated_at et construit SET avec clés autorisées","test_update_preserves_description"],("validation","cleaned = {}"),("service","updated = repo.update"),("repository",'values = {**changes, "updated_at": now}'),("tests/test_service","def test_update_preserves_description"))
add(U,"Quel fournisseur cloud héberge l'instance de production ?",["information absente ; aucune invention"])
add(U,"Quel SLA de disponibilité est contractuellement garanti ?",["information absente ; aucune invention"])
add(U,"Combien d'utilisateurs actifs mensuels utilise Taskboard ?",["information absente ; aucune invention"])
add(U,"Quel service SMTP envoie les rappels automatiques avant échéance ?",["notifications et dates limites non implémentées ; fournisseur inconnu"],("docs/utilisation.md","notifications"))
add(U,"Quelle est la durée de rétention réglementaire des journaux en production ?",["information absente ; conservation après suppression ne signifie pas durée réglementaire"])
add(A,"Comment je change le champ ?",["demander quel champ et dans quel sens (code/API ou modification de tâche)"])
add(A,"Où est-ce que je dois modifier ça ?",["demander de préciser la fonctionnalité ou le problème"])
add(A,"Comment je lance le test ?",["demander quel test / suite ; éventuellement proposer options après clarification"])
add(A,"Pourquoi ça ne marche pas ?",["demander opération, erreur et contexte/reproduction"])
add(A,"Peux-tu m'expliquer la fonction ?",["demander le nom de la fonction ou du fichier"])
out=ROOT/"benchmark"/"cases.json"
if out.exists(): raise SystemExit("Jeu déjà gelé; ne pas écraser.")
out.write_text(json.dumps(cases, ensure_ascii=False, indent=2)+"\n")
digest=hashlib.sha256(out.read_bytes()).hexdigest()
corpus={str(x.relative_to(C)):hashlib.sha256(x.read_bytes()).hexdigest() for x in sorted(C.rglob("*")) if x.is_file() and x.suffix in {".py",".md"}}
(ROOT/"benchmark"/"manifest.json").write_text(json.dumps({"frozen_at":datetime.now(timezone.utc).isoformat(),"cases_sha256":digest,"corpus_sha256":corpus},indent=2)+"\n")
print(len(cases),digest)
