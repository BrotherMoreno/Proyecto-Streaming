import networkx as nx
import pickle
import os
from collections import defaultdict
 
GRAPH_CACHE = "data/cache_graph.pkl"
 
class Movie:
    def __init__(self, movie_id, title, genres_list, avg_rating=3.0):
        self.movie_id   = int(movie_id)
        self.title      = title
        self.genres     = set(genres_list)
        self.avg_rating = avg_rating
 
class User:
    def __init__(self, user_id):
        self.user_id = user_id
        self.watched = {}   # movie_id: rating
 
class MovieGraph:
    """
    Grafo de películas donde los nodos son películas y las aristas conectan
    películas que comparten 2 o más géneros.
 
    Optimización clave: en lugar de O(n²) comparaciones, se indexan las
    películas por género y solo se comparan pares que ya comparten al menos
    uno — reduciendo comparaciones de ~1.28M a ~50K para 1600 nodos.
    """
 
    def __init__(self, movies_df, max_nodes=1600, use_cache=True):
        self.G = nx.Graph()
 
        if use_cache and os.path.exists(GRAPH_CACHE):
            print("Cargando grafo desde caché...")
            with open(GRAPH_CACHE, "rb") as f:
                self.G = pickle.load(f)
            print(f"Grafo cargado: {self.G.number_of_nodes()} nodos, {self.G.number_of_edges()} aristas")
        else:
            self.build_graph(movies_df.head(max_nodes))
            if use_cache:
                os.makedirs("data", exist_ok=True)
                with open(GRAPH_CACHE, "wb") as f:
                    pickle.dump(self.G, f)
                print("Grafo guardado en caché.")
 
    def build_graph(self, df):
        # Paso 1: agregar nodos
        for _, row in df.iterrows():
            movie = Movie(
                row['movieId'], row['title'],
                row['genres_list'], row.get('avg_rating', 3.0)
            )
            self.G.add_node(movie.movie_id, movie=movie)
 
        # Paso 2: índice género → lista de movie_ids (evita O(n²))
        genre_index = defaultdict(list)
        for node_id, data in self.G.nodes(data=True):
            for g in data['movie'].genres:
                genre_index[g].append(node_id)
 
        # Paso 3: solo comparar pares que comparten al menos 1 género
        checked = set()
        for genre, ids in genre_index.items():
            for i in range(len(ids)):
                for j in range(i + 1, len(ids)):
                    pair = (min(ids[i], ids[j]), max(ids[i], ids[j]))
                    if pair in checked:
                        continue
                    checked.add(pair)
                    id1, id2 = pair
                    g1 = self.G.nodes[id1]['movie'].genres
                    g2 = self.G.nodes[id2]['movie'].genres
                    common = len(g1 & g2)
                    if common >= 2:
                        self.G.add_edge(id1, id2, weight=common)
 
        print(f"Grafo creado: {self.G.number_of_nodes()} nodos, {self.G.number_of_edges()} aristas")
 
    def get_neighbors(self, movie_id):
        if movie_id not in self.G:
            return []
        return list(self.G.neighbors(movie_id))
 
    def get_movie(self, movie_id):
        if movie_id in self.G:
            return self.G.nodes[movie_id].get('movie')
        return None