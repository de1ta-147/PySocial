import datetime
import os
import sqlite3
import graph
from contextlib import closing
from flask import Flask, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from module_sql import *

app = Flask(__name__)
app.secret_key = "j8t-dqu1Vr[b_L5-"
REPERTOIRE_BASE = os.path.dirname(os.path.abspath(__file__))
CHEMIN_BDD = os.path.join(REPERTOIRE_BASE, "database.db")

# connexion + accueil
@app.context_processor
def injecter_contexte_utilisateur():
    return {
        "nom_utilisateur": session.get("username"),
        "identifiant_utilisateur": session.get("id"),
    }

@app.route("/")
def accueil():
    identifiant_utilisateur = session.get("id")
    amis = []
    if identifiant_utilisateur:
        connexion_bdd = obtenir_connexion_bdd()
        amis = [
            ligne[0] for ligne in connexion_bdd.execute(
                "SELECT friend_id FROM friends WHERE user_id = ?", (identifiant_utilisateur,)
            )
        ]
        connexion_bdd.close()

    publications = obtenir_publications()
        
    return render_template(
        "index.html", 
        amis=amis, 
        publications=publications
    )

# stats
@app.route("/stats")
def afficher_statistiques():
    graphe_amitie = graph.creer_graphe_amitie()

    with closing(obtenir_connexion_bdd()) as connexion_bdd:
        noms_utilisateurs = dict(
            connexion_bdd.execute("SELECT id, username FROM users").fetchall()
        )

    noeuds = [
        {
            "id": identifiant,
            "label": noms_utilisateurs.get(identifiant, identifiant),
        }
        for identifiant in graphe_amitie.nodes()
    ]
    liens = []
    paires_traitees = set()

    for origine, destination in graphe_amitie.edges():
        paire_aretes = tuple(sorted((origine, destination)))
        if paire_aretes in paires_traitees:
            continue
        paires_traitees.add(paire_aretes)

        relation_reciproque = (
            graphe_amitie.has_edge(origine, destination)
            and graphe_amitie.has_edge(destination, origine)
        )

        if relation_reciproque:
            liens.append({
                "from": origine,
                "to": destination,
                "arrows": "to, from",
                "dashes": False,
                "color": {"color": "#16a34a", "highlight": "#16a34a"},
            })
        else:
            liens.append({
                "from": origine,
                "to": destination,
                "arrows": "to",
                "dashes": True,
                "color": {"color": "#64748b", "highlight": "#64748b"},
            })
    
    return render_template(
        "stats.html",
        noeuds=noeuds,
        liens=liens,
        amis=obtenir_amis(session["id"]) if session.get("id") else [],
    )

@app.route("/api/stats/<identifiant>")
def statistiques_utilisateur(identifiant):
    with closing(obtenir_connexion_bdd()) as connexion_bdd:
        utilisateur = connexion_bdd.execute(
            "SELECT username FROM users WHERE id = ?", (identifiant,)
        ).fetchone()
        if utilisateur is None:
            return jsonify({"erreur": "Utilisateur introuvable"}), 404

        relations_sortantes = connexion_bdd.execute(
            "SELECT COUNT(*) FROM friends WHERE user_id = ?", (identifiant,)
        ).fetchone()[0]
        relations_entrantes = connexion_bdd.execute(
            "SELECT COUNT(*) FROM friends WHERE friend_id = ?", (identifiant,)
        ).fetchone()[0]
        relations_totales = connexion_bdd.execute(
            """
            SELECT COUNT(*) FROM (
                SELECT friend_id AS id FROM friends WHERE user_id = ?
                UNION
                SELECT user_id AS id FROM friends WHERE friend_id = ?
            )
            """,
            (identifiant, identifiant),
        ).fetchone()[0]
        amis_reciproques = connexion_bdd.execute(
            """
            SELECT COUNT(*)
            FROM friends AS relation
            WHERE relation.user_id = ?
              AND EXISTS (
                  SELECT 1
                  FROM friends AS reciproque
                  WHERE reciproque.user_id = relation.friend_id
                    AND reciproque.friend_id = relation.user_id
              )
            """,
            (identifiant,),
        ).fetchone()[0]
        nombre_publications = connexion_bdd.execute(
            "SELECT COUNT(*) FROM publications WHERE user_id = ?", (identifiant,)
        ).fetchone()[0]

    return jsonify({
        "identifiant": identifiant,
        "nom": utilisateur[0],
        "relations_totales": relations_totales,
        "amis_reciproques": amis_reciproques,
        "relations_non_reciproques": relations_totales - amis_reciproques,
        "relations_sortantes": relations_sortantes,
        "relations_entrantes": relations_entrantes,
        "publications": nombre_publications,
    })

@app.route("/api/stats/amis/<identifiant>")
def statistiques_amis_utilisateur(identifiant):
    with closing(obtenir_connexion_bdd()) as connexion_bdd:
        amis = connexion_bdd.execute(
            """
            SELECT users.id, users.username
            FROM friends
            JOIN users ON users.id = friends.friend_id
            WHERE friends.user_id = ?
            ORDER BY users.username
            """,
            (identifiant,),
        ).fetchall()

    amis_liste = [{"id": ami[0], "nom": ami[1]} for ami in amis]

    return jsonify({
        "identifiant": identifiant,
        "amis": amis_liste
    })

# amis
@app.route("/friends")
def page_amis():
    identifiant_utilisateur = session.get("id")
    if not identifiant_utilisateur:
        return redirect(url_for("connexion"))
    return render_template(
        "friends.html",
        amis=obtenir_amis(identifiant_utilisateur),
    )

@app.route("/add-friend", methods=["POST"])
def ajouter_ami():
    identifiant_utilisateur = session.get("id")
    if not identifiant_utilisateur:
        return redirect(url_for("connexion"))

    identifiant_ami = request.form.get("friend_id", "").strip()
    if not identifiant_ami:
        erreur = "Saisis l'identifiant de la personne à ajouter."
    elif identifiant_ami == identifiant_utilisateur:
        erreur = "Tu ne peux pas t'ajouter toi-même."
    else:
        with closing(obtenir_connexion_bdd()) as connexion_bdd:
            if not connexion_bdd.execute(
                "SELECT 1 FROM users WHERE id = ?", (identifiant_ami,)
            ).fetchone():
                erreur = "Aucun compte ne correspond à cet identifiant."
            elif connexion_bdd.execute(
                "SELECT 1 FROM friends WHERE user_id = ? AND friend_id = ?",
                (identifiant_utilisateur, identifiant_ami),
            ).fetchone():
                erreur = "Cette personne est déjà dans ta liste d'amis."
            else:
                connexion_bdd.execute(
                    "INSERT INTO friends (user_id, friend_id) VALUES (?, ?)",
                    (identifiant_utilisateur, identifiant_ami),
                )
                connexion_bdd.commit()
                return redirect(url_for("page_amis"))

    return render_template(
        "friends.html",
        amis=obtenir_amis(identifiant_utilisateur),
        erreur=erreur,
    )

@app.route("/remove-friend", methods=["POST"])
def retirer_ami():
    identifiant_utilisateur = session.get("id")
    if not identifiant_utilisateur:
        return redirect(url_for("connexion"))

    identifiant_ami = request.form.get("friend_id", "").strip()
    erreur = None
    if not identifiant_ami:
        erreur = "Saisis l'identifiant de la personne à supprimer."
    elif identifiant_ami == identifiant_utilisateur:
        erreur = "Tu ne peux pas te supprimer toi-même."
    else:
        with closing(obtenir_connexion_bdd()) as connexion_bdd:
            if not connexion_bdd.execute(
                "SELECT 1 FROM users WHERE id = ?", (identifiant_ami,)
            ).fetchone():
                erreur = "Aucun compte ne correspond à cet identifiant."
            elif not connexion_bdd.execute(
                "SELECT 1 FROM friends WHERE user_id = ? AND friend_id = ?",
                (identifiant_utilisateur, identifiant_ami),
            ).fetchone():
                erreur = "Cette personne n'est pas dans ta liste d'amis."
            else:
                connexion_bdd.execute(
                    "DELETE FROM friends WHERE friend_id = ? AND user_id = ?",
                    (identifiant_ami, identifiant_utilisateur),
                )
                connexion_bdd.commit()
                return redirect(url_for("page_amis"))

    return render_template(
        "friends.html",
        amis=obtenir_amis(identifiant_utilisateur),
        erreur=erreur,
    )   

@app.route("/publier")
def publier():
    if not session.get("id"):
        return redirect(url_for("connexion"))
    return render_template("post.html")

@app.route("/poster", methods=["POST"])
def poster():
    identifiant_utilisateur = session.get("id")
    if not identifiant_utilisateur:
        return redirect(url_for("connexion"))

    message = request.form.get("message", "").strip()
    if not message:
        erreur = "Le message ne peut pas être vide."
        return render_template("post.html", erreur=erreur)

    enregistrer_publication(identifiant_utilisateur, message)
    return redirect(url_for("accueil"))

@app.route("/posts")
def voir_publications():
    identifiant_utilisateur = session.get("id")
    if not identifiant_utilisateur:
        return redirect(url_for("connexion"))

    publications = obtenir_publications()
    return render_template(
        "index.html",
        amis=obtenir_amis(identifiant_utilisateur),
        publications=publications,
    )

# session
@app.route("/register", methods=["GET", "POST"])
def inscription():
    if request.method == "POST":
        identifiant_utilisateur = request.form["id"]
        nom_utilisateur = request.form["username"]
        mot_de_passe_chiffre = generate_password_hash(request.form["mdp"])
        connexion_bdd = obtenir_connexion_bdd()
        if connexion_bdd.execute(
            "SELECT 1 FROM users WHERE id = ?", (identifiant_utilisateur,)
        ).fetchone():
            connexion_bdd.close()
            return "Ce nom d'utilisateur existe déjà !"
        connexion_bdd.execute(
            "INSERT INTO users (id, username, mdp) VALUES (?, ?, ?)",
            (identifiant_utilisateur, nom_utilisateur, mot_de_passe_chiffre),
        )
        connexion_bdd.commit()
        connexion_bdd.close()
        return redirect(url_for("connexion"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def connexion():
    if request.method == "POST":
        identifiant_utilisateur = request.form["id"]
        connexion_bdd = obtenir_connexion_bdd()
        utilisateur = connexion_bdd.execute(
            "SELECT mdp, username FROM users WHERE id = ?",
            (identifiant_utilisateur,),
        ).fetchone()
        connexion_bdd.close()
        if utilisateur and check_password_hash(utilisateur[0], request.form["mdp"]):
            session["id"] = identifiant_utilisateur
            session["username"] = utilisateur[1]
            return redirect(url_for("accueil"))
        return "Identifiant ou mot de passe incorrect."
    return render_template("login.html")

@app.route("/logout")
def deconnexion():
    session.clear()
    return redirect(url_for("accueil"))

if __name__ == "__main__":
    initialiser_bdd()
    app.run(host="0.0.0.0", port=5000, debug=True)
