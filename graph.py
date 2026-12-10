import os
import sqlite3
from module_sql import recuperer_relations_amitie

import networkx as nx

REPERTOIRE_BASE = os.path.dirname(os.path.abspath(__file__))
CHEMIN_BDD = os.path.join(REPERTOIRE_BASE, "database.db")

def creer_graphe_amitie():
    """Crée le graphe orienté à partir des relations d'amitié."""
    relations_amitie = recuperer_relations_amitie()
    graphe_amitie = nx.DiGraph()
    graphe_amitie.add_edges_from(relations_amitie)
    return graphe_amitie



import os
import sqlite3

import networkx as nx

REPERTOIRE_BASE = os.path.dirname(os.path.abspath(__file__))
CHEMIN_BDD = os.path.join(REPERTOIRE_BASE, "database.db")

def recuperer_relations_amitie():
    """Récupère les relations d'amitié depuis la table friends."""
    relations_amitie = []
    connexion_bdd = sqlite3.connect(CHEMIN_BDD)
    curseur = connexion_bdd.cursor()
    curseur.execute("SELECT user_id, friend_id FROM friends")
    relations_amitie.extend(curseur.fetchall())
    connexion_bdd.close()
    return relations_amitie

def creer_graphe_amitie():
    """Crée le graphe orienté à partir des relations d'amitié."""
    relations_amitie = recuperer_relations_amitie()
    graphe_amitie = nx.DiGraph()
    graphe_amitie.add_edges_from(relations_amitie)
    return graphe_amitie



