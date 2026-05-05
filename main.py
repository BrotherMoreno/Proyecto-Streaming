import sys
import os
import threading
import tkinter as tk
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
 
from data_loader import load_data
from models      import MovieGraph
from recommender import Recommender
from ui          import MovieRecUI, C
 
def main():
    # 1. Splash screen que aparece INMEDIATAMENTE
    splash = tk.Tk()
    splash.title("StreamRec")
    splash.geometry("400x200")
    splash.configure(bg="#141414")
    splash.resizable(False, False)
 
    tk.Label(splash, text="STREAMREC", font=("Helvetica", 28, "bold"),
             fg="#e50914", bg="#141414").pack(pady=(30, 10))
 
    status_var = tk.StringVar(value="Iniciando...")
    tk.Label(splash, textvariable=status_var, font=("Helvetica", 11),
             fg="#aaaaaa", bg="#141414").pack()
 
    canvas = tk.Canvas(splash, bg="#1f1f1f", height=4, width=300, highlightthickness=0)
    canvas.pack(pady=20)
    bar = canvas.create_rectangle(0, 0, 0, 4, fill="#e50914", width=0)
 
    def set_progress(pct, msg):
        status_var.set(msg)
        canvas.coords(bar, 0, 0, int(300 * pct), 4)
        splash.update_idletasks()
 
    result = {}
 
    def load():
        try:
            splash.after(0, lambda: set_progress(0.1, "Cargando datos..."))
            movies, ratings = load_data(use_cache=True)
 
            splash.after(0, lambda: set_progress(0.4, "Cargando grafo..."))
            graph = MovieGraph(movies, max_nodes=1600, use_cache=True)
 
            splash.after(0, lambda: set_progress(0.7, "Iniciando recomendador..."))
            recommender = Recommender(movies, ratings, graph)
 
            splash.after(0, lambda: set_progress(1.0, "Listo!"))
            result['ok'] = (movies, ratings, graph, recommender)
            splash.after(400, launch)
        except Exception as e:
            splash.after(0, lambda: status_var.set(f"Error: {e}"))
            print(f"Error al cargar: {e}")
            import traceback; traceback.print_exc()
 
    def launch():
        splash.destroy()
        movies, ratings, graph, recommender = result['ok']
        app = MovieRecUI(recommender, movies)
        app.run()
 
    threading.Thread(target=load, daemon=True).start()
    splash.mainloop()
 
if __name__ == "__main__":
    main()
