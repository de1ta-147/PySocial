import os
from module_sql import recuperer_identifiants_utilisateurs, recuperer_relations_amitie

import networkx as nx

REPERTOIRE_BASE = os.path.dirname(os.path.abspath(__file__))
CHEMIN_BDD = os.path.join(REPERTOIRE_BASE, "database.db")

def creer_graphe_amitie():
    """Crée le graphe orienté à partir des relations d'amitié."""
    relations_amitie = recuperer_relations_amitie()
    graphe_amitie = nx.DiGraph()
    graphe_amitie.add_nodes_from(recuperer_identifiants_utilisateurs())
    graphe_amitie.add_edges_from(relations_amitie)
    return graphe_amitie



