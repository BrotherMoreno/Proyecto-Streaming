import pandas as pd
import os
import pickle
 
CACHE_PATH = "data/cache_movies.pkl"
 
def load_data(use_cache=True):
    if use_cache and os.path.exists(CACHE_PATH):
        print("Cargando desde caché...")
        with open(CACHE_PATH, "rb") as f:
            return pickle.load(f)
 
    print("Cargando datasets desde CSV...")
    movies  = pd.read_csv("data/movies.csv")
    ratings = pd.read_csv("data/ratings.csv")
 
    movies['genres_list'] = movies['genres'].str.split('|')
 
    # Rating promedio por película (usado en scoring híbrido)
    avg = ratings.groupby('movieId')['rating'].agg(['mean', 'count']).reset_index()
    avg.columns = ['movieId', 'avg_rating', 'rating_count']
    movies = movies.merge(avg, on='movieId', how='left')
    movies['avg_rating']    = movies['avg_rating'].fillna(3.0)
    movies['rating_count']  = movies['rating_count'].fillna(0)
 
    print(f"Películas cargadas: {len(movies)} | Ratings: {len(ratings)}")
 
    if use_cache:
        os.makedirs("data", exist_ok=True)
        with open(CACHE_PATH, "wb") as f:
            pickle.dump((movies, ratings), f)
        print("Caché guardada.")
 
    return movies, ratings
 