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

def obtenir_connexion_bdd():
    connexion_bdd = sqlite3.connect(CHEMIN_BDD)
    connexion_bdd.execute("PRAGMA foreign_keys = ON")
    return connexion_bdd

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

def recuperer_relations_amitie():
    with closing(obtenir_connexion_bdd()) as connexion_bdd:
        return connexion_bdd.execute(
            "SELECT user_id, friend_id FROM friends"
        ).fetchall()

def recuperer_identifiants_utilisateurs():
    with closing(obtenir_connexion_bdd()) as connexion_bdd:
        return [
            identifiant
            for (identifiant,) in connexion_bdd.execute(
                "SELECT id FROM users"
            ).fetchall()
        ]

# publications
def enregistrer_publication(identifiant_utilisateur, message):
    date_heure_publication = datetime.date.today().isoformat() + ", " + datetime.datetime.now().strftime("%H:%M:%S")
    with closing(obtenir_connexion_bdd()) as connexion_bdd:
        connexion_bdd.execute(
            "INSERT INTO publications (user_id, message, date) VALUES (?, ?, ?)",
            (identifiant_utilisateur, message, date_heure_publication),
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
