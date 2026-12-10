import sqlite3
import os
import datetime
from contextlib import closing

REPERTOIRE_BASE = os.path.dirname(os.path.abspath(__file__))
CHEMIN_BDD = os.path.join(REPERTOIRE_BASE, "database.db")

# gestion de la base de données
def obtenir_connexion_bdd():
    connexion_bdd = sqlite3.connect(CHEMIN_BDD)
    connexion_bdd.execute("PRAGMA foreign_keys = ON")
    return connexion_bdd

def initialiser_bdd():
    connexion_bdd = obtenir_connexion_bdd()
    curseur = connexion_bdd.cursor()
    curseur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY NOT NULL,
            username TEXT NOT NULL,
            mdp TEXT NOT NULL
        )
    """)
    curseur.execute("""
        CREATE TABLE IF NOT EXISTS friends (
            user_id TEXT NOT NULL,
            friend_id TEXT NOT NULL,
            PRIMARY KEY (user_id, friend_id),
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (friend_id) REFERENCES users (id),
            CHECK (user_id <> friend_id)
        )
    """)
    curseur.execute("""
        CREATE TABLE IF NOT EXISTS publications (
            publication_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            message TEXT NOT NULL,
            date TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)
    connexion_bdd.commit()
    connexion_bdd.close()

def recuperer_relations_amitie():
    """Récupère les relations d'amitié depuis la table friends."""
    relations_amitie = []
    connexion_bdd = sqlite3.connect(CHEMIN_BDD)
    curseur = connexion_bdd.cursor()
    curseur.execute("SELECT user_id, friend_id FROM friends")
    relations_amitie.extend(curseur.fetchall())
    connexion_bdd.close()
    return relations_amitie

def obtenir_connexion_bdd():
    connexion_bdd = sqlite3.connect(CHEMIN_BDD)
    connexion_bdd.execute("PRAGMA foreign_keys = ON")
    return connexion_bdd

def recuperer_nb_user():
    connexion = obtenir_connexion_bdd()
    curseur = connexion.cursor()
    nb_user = curseur.execute("""
        SELECT COUNT(*) FROM users
    """).fetchone()
    connexion.close()
    return nb_user

def recuperer_nb_publication():
    connexion = obtenir_connexion_bdd()
    curseur = connexion.cursor()
    nb_publication = curseur.execute("""
        SELECT COUNT(*) FROM publication
    """).fetchone()
    connexion.close()
    return nb_publication

def recuperer_nb_amitie(user):
    connexion = obtenir_connexion_bdd()
    curseur = connexion.cursor()
    nb_amitie = curseur.execute("""
        SELECT COUNT(*) FROM friends
        WHERE user_id=?
    """, (user,)).fetchone()
    connexion.close()
    return nb_amitie

def obtenir_amis(identifiant_utilisateur):
    connexion_bdd = obtenir_connexion_bdd()
    amis = connexion_bdd.execute("""
        SELECT users.id, users.username
        FROM friends
        JOIN users ON users.id = friends.friend_id
        WHERE friends.user_id = ?
        ORDER BY users.username
    """, (identifiant_utilisateur,)).fetchall()
    connexion_bdd.close()
    return amis

# publications
def enregistrer_publication(identifiant_utilisateur, message):
    date_publication = datetime.date.today().isoformat()
    with closing(obtenir_connexion_bdd()) as connexion_bdd:
        connexion_bdd.execute(
            "INSERT INTO publications (user_id, message, date) VALUES (?, ?, ?)",
            (identifiant_utilisateur, message, date_publication),
        )
        connexion_bdd.commit()

def obtenir_publications():
    with closing(obtenir_connexion_bdd()) as connexion_bdd:
        return connexion_bdd.execute(
            """
            SELECT users.username, publications.date, publications.message
            FROM publications
            JOIN users ON users.id = publications.user_id
            ORDER BY publications.date DESC, publications.publication_id DESC
            """
        ).fetchall()
