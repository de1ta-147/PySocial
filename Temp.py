import sqlite3
from graph import recuperer_relations_amitie


def obtenir_connexion_bdd():
    connexion_bdd = sqlite3.connect("database.db")
    connexion_bdd.execute("PRAGMA foreign_keys = ON")
    return connexion_bdd

def recuperer_nb_user():
    connexion = obtenir_connexion_bdd()
    curseur = connexion.cursor()
    nb_user = curseur.execute("""
        SELECT COUNT(*) FROM users
    """).fetchall()
    connexion.close()
    return nb_user

def recuperer_nb_publication():
    connexion = obtenir_connexion_bdd()
    curseur = connexion.cursor()
    nb_publication = curseur.execute("""
        SELECT COUNT(*) FROM publication
    """).fetchall()
    connexion.close()
    return nb_publication

def recuperer_nb_amitie(user):
    connexion = obtenir_connexion_bdd()
    curseur = connexion.cursor()
    nb_amitie = curseur.execute("""
        SELECT COUNT(*) FROM friends
        WHERE user_id=?
    """, (user,)).fetchall()
    connexion.close()
    return nb_amitie

print(recuperer_nb_amitie("admin"))