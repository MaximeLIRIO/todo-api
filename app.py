#import des différentes libs
import json
import os #lire les variables d'env
import socket # connaitre le nom de la machine ( ici le conteneteur)
import uuid #generer  des Id uniques

# Bibliothèques externes (installées via requirements.txt)
import redis #client pour parler à la base Redis

from flask import Flask, jsonify, request #framework web

# ---------------------------------------------------------------
# Création de l'application
# ---------------------------------------------------------------

# Flask(__name__) crée l'application web. Toutes les routes
# (les URL) seront attachées à cet objet "app".
app = Flask(__name__)

# ---------------------------------------------------------------
# Configuration : lue dans les variables d'environnement
# ---------------------------------------------------------------

# os.getenv("NOM", "défaut") renvoie la variable si elle existe,
# sinon la valeur par défaut. Docker et Kubernetes rempliront
# ces variables : le même code marche partout sans modification.
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
APP_VERSION = os.getenv("APP_VERSION", "v1")

# Connexion à Redis. decode_responses=True fait que Redis renvoie
# du texte (str) au lieu d'octets bruts (bytes).
# La connexion réelle n'est ouverte qu'à la première requête.
db = redis.Redis(host=REDIS_HOST,port=REDIS_PORT, decode_responses=True)

# ---------------------------------------------------------------
# Les routes : chaque fonction répond à une URL + une méthode HTTP
# ---------------------------------------------------------------

# @app.get("/health") = "quand on fait GET /health, appelle health()"
@app.get("/health")
def health():
    # jsonify() transforme les arguments en réponse JSON.
    # socket.gethostname() donne le nom du conteneur ou du pod :
    # utile pour voir QUEL pod a répondu dans Kubernetes.
    return jsonify(status="ok", version=APP_VERSION, host=socket.gethostname())

@app.get("/todos")
def list_todos():
    # Les todos sont rangés dans un "hash" Redis nommé "todos" :
    # une sorte de dictionnaire  id -> todo (stocké en texte JSON).
    # hvals() renvoie toutes les valeurs, json.loads() les
    # retransforme en dictionnaires Python.
    todos = [json.loads(t) for t in db.hvals("todos")]
    return jsonify(todos)

@app.post("/todos")
def add_todo():
    # request contient la requête reçue. get_json(silent=True)
    # lit le corps JSON, ou renvoie None s'il est absent ou invalide
    # (le "or {}" remplace alors None par un dict vide).
    data = request.get_json(silent=True) or {}
    title = data.get("title")
    if not title:
        # On renvoie un message d'erreur avec le code HTTP 400
        # ("requête invalide").
        return jsonify(error="le champ 'title' est obligatoire"), 400

  # uuid4() génère un identifiant aléatoire unique ; on garde
    # les 8 premiers caractères pour qu'il soit court.
    todo = {"id": str(uuid.uuid4())[:8], "title": title, "done": False}

     # hset() range le todo dans le hash "todos" sous la clé todo["id"].
    # json.dumps() transforme le dict en texte, car Redis stocke du texte.
    db.hset("todos", todo["id"], json.dumps(todo))
    #   Code HTTP 201 = "créé"
    return jsonify(todo), 201

# <todo_id> est une partie variable de l'URL : DELETE /todos/ab12cd34
# appelle delete_todo(todo_id="ab12cd34").
@app.delete("/todos/<todo_id>")
def delete_todo(todo_id):
    # hdel() supprime la clé et renvoie le nombre de clés supprimées :
    # 0 veut dire que ce todo n'existait pas.
    if db.hdel("todos", todo_id) == 0:
        return jsonify(error="todo introuvable"), 404   # 404 = "pas trouvé"
    return "", 204   # 204 = "OK, rien à renvoyer"

# Ce bloc ne sert que si on lance "python app.py" à la main
# (serveur de développement de Flask). Dans Docker, c'est gunicorn
# qui importe "app" et sert l'application : ce bloc est ignoré.
if __name__ == "__main__":
    # host="0.0.0.0" : écouter sur toutes les interfaces réseau,
    # indispensable dans un conteneur pour être joignable de l'extérieur.
    app.run(host="0.0.0.0", port=5000)