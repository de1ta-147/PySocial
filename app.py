import os
import sqlite3
import graph
import json
from flask import Flask, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.secret_key = "j8t-dqu1Vr[b_L5-"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_PATH = os.path.join(BASE_DIR, "database.db")

def get_db_connection():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY NOT NULL,
            username TEXT NOT NULL,
            mdp TEXT NOT NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS friends (
            user_id TEXT NOT NULL,
            friend_id TEXT NOT NULL,
            PRIMARY KEY (user_id, friend_id),
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (friend_id) REFERENCES users (id),
            CHECK (user_id <> friend_id)
        )
    """)
    conn.commit()
    conn.close()

@app.context_processor
def inject_user_context():
    return {
        "username": session.get("username"),
        "user_id": session.get("id"),
    }

@app.route("/")
def index():
    user_id = session.get("id")
    friends = []
    if user_id:
        conn = get_db_connection()
        friends = [
            row[0] for row in conn.execute(
                "SELECT friend_id FROM friends WHERE user_id = ?", (user_id,)
            )
        ]
        conn.close()
    return render_template("index.html", friends=friends)

# stats
@app.route("/stats")
def statistiques():
    G = graph.creer_graphe()

    nodes = [{"id": n, "label": n} for n in G.nodes()]
    edges = []
    vu = set()

    for u, v in G.edges():
        paire = tuple(sorted((u, v)))
        if paire in vu:
            continue
        vu.add(paire)

        reciproque = G.has_edge(u, v) and G.has_edge(v, u)

        if reciproque:
            edges.append({
                "from": u,
                "to": v,
                "arrows": "to, from",
                "dashes": False,
                "color": {"color": "#16a34a", "highlight": "#16a34a"},
            })
        else:
            edges.append({
                "from": u,
                "to": v,
                "arrows": "to",
                "dashes": True,
                "color": {"color": "#64748b", "highlight": "#64748b"},
            })
    
    return render_template(
        "stats.html",
        nodes_json=json.dumps(nodes),
        edges_json=json.dumps(edges),
    )

# amis
@app.route("/friends")
def friends_page():
    user_id = session.get("id")
    if not user_id:
        return redirect(url_for("login"))
    return render_template("friends.html", friends=get_friends(user_id))

def get_friends(user_id):
    conn = get_db_connection()
    friends = conn.execute("""
        SELECT users.id, users.username
        FROM friends
        JOIN users ON users.id = friends.friend_id
        WHERE friends.user_id = ?
        ORDER BY users.username
    """, (user_id,)).fetchall()
    conn.close()
    return friends

@app.route("/add-friend", methods=["POST"])
def ajouter_ami():
    user_id = session.get("id")
    if not user_id:
        return redirect(url_for("login"))

    friend_id = request.form.get("friend_id", "").strip()
    error = None
    if not friend_id:
        error = "Saisis l'identifiant de la personne à ajouter."
    elif friend_id == user_id:
        error = "Tu ne peux pas t'ajouter toi-même."
    else:
        conn = get_db_connection()
        if not conn.execute("SELECT 1 FROM users WHERE id = ?", (friend_id,)).fetchone():
            error = "Aucun compte ne correspond à cet identifiant."
        elif conn.execute(
            "SELECT 1 FROM friends WHERE user_id = ? AND friend_id = ?",
            (user_id, friend_id),
        ).fetchone():
            error = "Cette personne est déjà dans ta liste d'amis."
        else:
            conn.execute(
                "INSERT INTO friends (user_id, friend_id) VALUES (?, ?)",
                (user_id, friend_id),
            )
            conn.commit()
            conn.close()
            return redirect(url_for("friends_page"))
        conn.close()

    return render_template("friends.html", friends=get_friends(user_id), error=error)
# session
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        user_id = request.form["id"]
        username = request.form["username"]
        password = generate_password_hash(request.form["mdp"])
        conn = get_db_connection()
        if conn.execute("SELECT 1 FROM users WHERE id = ?", (user_id,)).fetchone():
            conn.close()
            return "Ce nom d'utilisateur existe déjà !"
        conn.execute(
            "INSERT INTO users (id, username, mdp) VALUES (?, ?, ?)",
            (user_id, username, password),
        )
        conn.commit()
        conn.close()
        return redirect(url_for("login"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user_id = request.form["id"]
        conn = get_db_connection()
        user = conn.execute(
            "SELECT mdp, username FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        conn.close()
        if user and check_password_hash(user[0], request.form["mdp"]):
            session["id"] = user_id
            session["username"] = user[1]
            return redirect(url_for("index"))
        return "Identifiant ou mot de passe incorrect."
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)
