import os
import sqlite3

import networkx as nx

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_PATH = os.path.join(BASE_DIR, "database.db")

def recup_toutes_amities():
    """Recupere les relations depuis le tableau friends."""
    amities = []
    connect = sqlite3.connect(DATABASE_PATH)
    cursor = connect.cursor()
    cursor.execute("SELECT user_id, friend_id FROM friends")
    amities.extend(cursor.fetchall())
    connect.close()
    return amities

def creer_graphe():
    """On utilise la fonction recup_toutes_amities() et on crée le graphe avec networkx a partir de la liste d'amitiés"""
    amities = recup_toutes_amities()
    G = nx.DiGraph()
    G.add_edges_from(amities)
    return G



