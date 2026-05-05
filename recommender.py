import sqlite3
import os
from collections import defaultdict, deque
 
DB_PATH = "data/streamrec.db"
 
# ---------------------------------------------------------------------------
# Persistencia SQLite
# ---------------------------------------------------------------------------
 
def _get_conn():
    os.makedirs("data", exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS ratings (
            user_id  INTEGER,
            movie_id INTEGER,
            rating   REAL,
            PRIMARY KEY (user_id, movie_id)
        )
    """)
    conn.commit()
    return conn
 
def load_user_ratings(user_id):
    """Carga desde SQLite los ratings guardados de un usuario."""
    conn = _get_conn()
    rows = conn.execute(
        "SELECT movie_id, rating FROM ratings WHERE user_id = ?", (user_id,)
    ).fetchall()
    conn.close()
    return {mid: r for mid, r in rows}
 
def save_rating(user_id, movie_id, rating):
    """Persiste un rating en SQLite."""
    conn = _get_conn()
    conn.execute(
        "INSERT OR REPLACE INTO ratings (user_id, movie_id, rating) VALUES (?,?,?)",
        (user_id, movie_id, rating)
    )
    conn.commit()
    conn.close()
 
 
# ---------------------------------------------------------------------------
# Utilidades de similitud (Collaborative Filtering)
# ---------------------------------------------------------------------------
 
def _cosine_sim(dict_a, dict_b):
    """Similitud coseno entre dos dicts {movie_id: rating}."""
    common = set(dict_a) & set(dict_b)
    if not common:
        return 0.0
    dot   = sum(dict_a[m] * dict_b[m] for m in common)
    norm_a = sum(v**2 for v in dict_a.values()) ** 0.5
    norm_b = sum(v**2 for v in dict_b.values()) ** 0.5
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)
 
 
# ---------------------------------------------------------------------------
# Recommender principal
# ---------------------------------------------------------------------------
 
class Recommender:
    """
    Sistema de recomendación híbrido:
      1. BFS sobre el grafo de películas  (requerido por el proyecto)
      2. Scoring híbrido: similitud de grafo × rating promedio global
      3. Collaborative filtering básico: boost desde usuarios similares
    """
 
    def __init__(self, movies, ratings_df, graph):
        self.movies      = movies
        self.ratings_df  = ratings_df
        self.graph       = graph
        self.users       = {}          # user_id -> {movie_id: rating}  (en memoria)
 
        # Índice global avg_rating por película
        self._avg = dict(zip(movies['movieId'], movies['avg_rating']))
 
        # Pre-cargar ratings de otros usuarios del CSV para collaborative filtering
        sample = ratings_df[ratings_df["userId"] <= 300]
        self._all_users = self._build_user_index(sample)
 
    # ------------------------------------------------------------------
    # Gestión de ratings
    # ------------------------------------------------------------------
 
    def add_rating(self, user_id, movie_id, rating):
        if user_id not in self.users:
            self.users[user_id] = load_user_ratings(user_id)
        self.users[user_id][movie_id] = float(rating)
        save_rating(user_id, movie_id, rating)
 
    def get_user_ratings(self, user_id):
        if user_id not in self.users:
            self.users[user_id] = load_user_ratings(user_id)
        return self.users[user_id]
 
    # ------------------------------------------------------------------
    # BFS sobre el grafo
    # ------------------------------------------------------------------
 
    def _bfs_scores(self, start_ids, candidates, max_depth=3):
        """
        BFS desde las películas semilla (start_ids).
        Retorna un dict {movie_id: score} para películas candidatas.
 
        El score base es:  edge_weight / (profundidad + 1)
        Luego se multiplica por el avg_rating global (scoring híbrido).
        """
        score  = defaultdict(float)
        reason = {}
 
        for start in start_ids:
            if start not in self.graph.G:
                continue
            queue   = deque([(start, 0)])
            visited = {start}
 
            while queue:
                current, dist = queue.popleft()
                if dist >= max_depth:
                    continue
 
                for neighbor in self.graph.get_neighbors(current):
                    if neighbor in visited:
                        continue
                    visited.add(neighbor)
 
                    if neighbor not in candidates:
                        queue.append((neighbor, dist + 1))
                        continue
 
                    edge_weight = self.graph.G[current][neighbor].get('weight', 1)
                    avg_r       = self._avg.get(neighbor, 3.0)
 
                    # Score híbrido: similitud de grafo × calidad global
                    score[neighbor] += (edge_weight / (dist + 1)) * (avg_r / 5.0)
 
                    if neighbor not in reason:
                        src_movie = self.graph.get_movie(current)
                        src_title = src_movie.title if src_movie else f"ID {current}"
                        reason[neighbor] = f"Similar a {src_title}"
 
                    queue.append((neighbor, dist + 1))
 
        return score, reason
 
    # ------------------------------------------------------------------
    # Collaborative filtering (boost)
    # ------------------------------------------------------------------
 
    def _build_user_index(self, ratings_df):
        """Construye {user_id: {movie_id: rating}} desde el CSV."""
        idx = defaultdict(dict)
        for _, row in ratings_df.iterrows():
            idx[int(row['userId'])][int(row['movieId'])] = float(row['rating'])
        return idx
 
    def _cf_boost(self, user_ratings, candidates, top_k=10):
        """
        Encuentra los top_k usuarios más similares y agrega un boost
        a películas que ellos vieron bien y el usuario aún no.
        """
        if not user_ratings:
            return defaultdict(float)
 
        sims = []
        for uid, uratings in self._all_users.items():
            sim = _cosine_sim(user_ratings, uratings)
            if sim > 0:
                sims.append((sim, uid))
        sims.sort(reverse=True)
        top_users = sims[:top_k]
 
        boost = defaultdict(float)
        for sim, uid in top_users:
            for mid, r in self._all_users[uid].items():
                if mid in user_ratings:      # ya visto
                    continue
                if mid not in candidates:
                    continue
                if r >= 4.0:                 # solo recomendar lo bien valorado
                    boost[mid] += sim * (r / 5.0)
 
        return boost
 
    # ------------------------------------------------------------------
    # Punto de entrada principal
    # ------------------------------------------------------------------
 
    def recommend(self, user_id, selected_genres=None, top_n=12):
        user_ratings = self.get_user_ratings(user_id)
        user_movies  = [mid for mid, r in user_ratings.items() if r >= 3.5]
 
        # Semillas: películas bien valoradas por el usuario, o fallback
        seeds = user_movies[:6] if user_movies else [1, 2, 3]
 
        # Candidatos filtrados por género si se especificaron
        if selected_genres:
            mask       = self.movies['genres_list'].apply(
                lambda x: any(g in x for g in selected_genres)
            )
            candidates = set(self.movies[mask]['movieId'])
        else:
            candidates = set(self.movies['movieId'])
 
        # Excluir películas ya vistas
        candidates -= set(user_ratings.keys())
 
        # 1. BFS + scoring híbrido
        score, reason = self._bfs_scores(seeds, candidates, max_depth=3)
 
        # 2. Boost colaborativo
        cf_boost = self._cf_boost(user_ratings, candidates)
        for mid, b in cf_boost.items():
            score[mid] += b * 0.3     # peso del boost CF
 
        # 3. Si no hay suficientes resultados del grafo, rellenar con top avg_rating
        if len(score) < top_n:
            for mid in candidates:
                if mid not in score:
                    score[mid] = self._avg.get(mid, 3.0) / 10.0
                    reason[mid] = "Popular en tu género"
 
        sorted_rec = sorted(score.items(), key=lambda x: x[1], reverse=True)
        rec_ids    = [mid for mid, _ in sorted_rec[:top_n]]
 
        result = []
        for mid in rec_ids:
            rows = self.movies[self.movies['movieId'] == mid]
            if rows.empty:
                continue
            row = rows.iloc[0]
            result.append({
                "movie_id": int(mid),
                "title":    row['title'],
                "genres":   ", ".join(list(row['genres_list'])[:4]),
                "reason":   reason.get(mid, "Recomendado para ti"),
                "avg_rating": round(float(row.get('avg_rating', 3.0)), 1),
            })
        return result
 
    # ------------------------------------------------------------------
    # Búsqueda por texto (para la barra de búsqueda)
    # ------------------------------------------------------------------
 
    def search(self, query, limit=20):
        q = query.lower().strip()
        if not q:
            return []
        mask    = self.movies['title'].str.lower().str.contains(q, na=False)
        results = self.movies[mask].head(limit)
        out = []
        for _, row in results.iterrows():
            out.append({
                "movie_id":   int(row['movieId']),
                "title":      row['title'],
                "genres":     ", ".join(list(row['genres_list'])[:4]),
                "avg_rating": round(float(row.get('avg_rating', 3.0)), 1),
                "reason":     "Resultado de búsqueda",
            })
        return out
 
    # ------------------------------------------------------------------
    # Top películas globales
    # ------------------------------------------------------------------
 
    def top_movies(self, n=10, min_votes=50):
        df = self.movies[self.movies['rating_count'] >= min_votes].copy()
        df = df.sort_values('avg_rating', ascending=False).head(n)
        out = []
        for _, row in df.iterrows():
            out.append({
                "movie_id":   int(row['movieId']),
                "title":      row['title'],
                "genres":     ", ".join(list(row['genres_list'])[:4]),
                "avg_rating": round(float(row['avg_rating']), 1),
                "reason":     f"Top global ({int(row['rating_count'])} votos)",
            })
        return out