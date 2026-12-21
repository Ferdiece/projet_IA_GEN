# Installation
Taskboard est un exemple Python 3.10+ utilisant uniquement la bibliothèque standard.
Depuis le répertoire corpus :
    python -m taskboard.server
Le serveur écoute sur 127.0.0.1:8090 par défaut.
La base SQLite locale est taskboard.sqlite3 et est initialisée au démarrage.
TASKBOARD_DB, TASKBOARD_HOST et TASKBOARD_PORT changent ces valeurs.
Le test de disponibilité GET /health est public.
Pour lancer les tests depuis corpus :
    python -m unittest discover -s taskboard/tests -t . -v
Utiliser uniquement des identités fictives comme alice et bob.
