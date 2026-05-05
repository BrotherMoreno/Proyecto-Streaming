import tkinter as tk
from tkinter import ttk, messagebox
import threading

C = {
    "bg":        "#141414",
    "surface":   "#1f1f1f",
    "surface2":  "#2a2a2a",
    "accent":    "#e50914",
    "accent_dk": "#b0060f",
    "text":      "#ffffff",
    "text_muted":"#aaaaaa",
    "text_dim":  "#555555",
    "border":    "#333333",
    "star":      "#f5c518",
    "green":     "#46d369",
}

GENRES = [
    "Action","Adventure","Animation","Children","Comedy",
    "Crime","Drama","Fantasy","Horror","Mystery",
    "Romance","Sci-Fi","Thriller","Western",
]

GENRE_EMOJI = {
    "Action":"⚡","Adventure":"🗺","Animation":"✨","Children":"🎈",
    "Comedy":"😄","Crime":"🔍","Drama":"🎭","Fantasy":"🔮",
    "Horror":"👻","Mystery":"🌑","Romance":"❤","Sci-Fi":"🚀",
    "Thriller":"🔪","Western":"🤠",
}

POSTER_COLORS = [
    "#1a2a3a","#1a1a2e","#0d1f0d","#2a1a0d","#1f0d1f",
    "#0d1a1f","#2a0d0d","#1a2a1a","#2a2a0d","#0d0d2a",
    "#1f1a0d","#0d1a2a","#2a0d1a","#1a0d2a","#0d2a1a",
]

def _poster_color(title):
    return POSTER_COLORS[hash(title) % len(POSTER_COLORS)]

def _stars_str(avg):
    n = max(0, min(5, int(round(float(avg)))))
    return "★" * n + "☆" * (5 - n)

def _btn(parent, text, cmd, bg=None, fg="white", size=11, **kw):
    bg = bg or C["accent"]
    kw.setdefault("padx", 12)
    kw.setdefault("pady", 6)
    b = tk.Button(
        parent, text=text, command=cmd,
        bg=bg, fg=fg,
        activebackground=C["accent_dk"] if bg == C["accent"] else C["surface2"],
        activeforeground="white",
        font=("Helvetica", size, "bold"),
        relief="flat", cursor="hand2", bd=0, **kw
    )
    hover_bg = C["accent_dk"] if bg == C["accent"] else C["surface"]
    b.bind("<Enter>", lambda e: b.config(bg=hover_bg))
    b.bind("<Leave>", lambda e: b.config(bg=bg))
    return b

# ---------------------------------------------------------------------------
# Scrollable canvas helper
# ---------------------------------------------------------------------------

def _make_scrollable(parent):
    canvas = tk.Canvas(parent, bg=C["bg"], highlightthickness=0)
    sb = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
    inner = tk.Frame(canvas, bg=C["bg"])
    win = canvas.create_window((0, 0), window=inner, anchor="nw")

    def _resize(e): canvas.itemconfig(win, width=e.width)
    def _scroll(e): canvas.configure(scrollregion=canvas.bbox("all"))
    canvas.bind("<Configure>", _resize)
    inner.bind("<Configure>", _scroll)
    canvas.configure(yscrollcommand=sb.set)

    canvas.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")

    def _mwheel(e): canvas.yview_scroll(int(-1*(e.delta/120)), "units")
    canvas.bind("<MouseWheel>", _mwheel)
    inner.bind("<MouseWheel>", _mwheel)
    return inner

# ---------------------------------------------------------------------------
# Tarjeta de película (frame visual estilo Netflix)
# ---------------------------------------------------------------------------

class MovieCard(tk.Frame):
    W = 190
    H = 280

    def __init__(self, parent, data, on_rate=None, on_add=None):
        super().__init__(parent, bg=C["surface"], width=self.W, height=self.H,
                         highlightbackground=C["border"], highlightthickness=1)
        self.pack_propagate(False)
        self._data    = data
        self._on_rate = on_rate
        self._on_add  = on_add
        self._build()
        self._hover_bind()

    def _build(self):
        d = self._data
        title  = d.get("title", "—")
        genres = d.get("genres", "")
        reason = d.get("reason", "")
        avg    = d.get("avg_rating", 0)

        # Poster
        pc = _poster_color(title)
        poster = tk.Frame(self, bg=pc, height=110)
        poster.pack(fill="x")
        poster.pack_propagate(False)
        initial = title[0].upper() if title else "?"
        tk.Label(poster, text=initial, font=("Helvetica", 42, "bold"),
                 fg=C["accent"], bg=pc).place(relx=.5, rely=.5, anchor="center")

        # Body
        body = tk.Frame(self, bg=C["surface"], padx=10, pady=6)
        body.pack(fill="both", expand=True)

        # Título
        t = title if len(title) <= 22 else title[:20] + "…"
        tk.Label(body, text=t, font=("Helvetica", 10, "bold"),
                 fg=C["text"], bg=C["surface"],
                 anchor="w", justify="left").pack(fill="x")

        # Géneros
        g = genres if len(genres) <= 28 else genres[:26] + "…"
        tk.Label(body, text=g, font=("Helvetica", 8),
                 fg=C["text_muted"], bg=C["surface"],
                 anchor="w").pack(fill="x", pady=(2,0))

        # Razón
        r = reason if len(reason) <= 30 else reason[:28] + "…"
        tk.Label(body, text=r, font=("Helvetica", 8),
                 fg=C["accent"], bg=C["surface"],
                 anchor="w").pack(fill="x", pady=(2,4))

        # Rating
        rating_row = tk.Frame(body, bg=C["surface"])
        rating_row.pack(fill="x")
        tk.Label(rating_row, text=f"{_stars_str(avg)} {avg}",
                 font=("Helvetica", 9), fg=C["star"],
                 bg=C["surface"]).pack(side="left")

        # Botones
        btn_row = tk.Frame(body, bg=C["surface"])
        btn_row.pack(fill="x", pady=(6,0))

        if self._on_add:
            _btn(btn_row, "+ Lista", lambda: self._on_add(d),
                 bg=C["surface2"], fg=C["text_muted"],
                 size=8, padx=8, pady=3).pack(side="left", padx=(0,4))
        if self._on_rate:
            _btn(btn_row, "Calificar", lambda: self._on_rate(d),
                 size=8, padx=8, pady=3).pack(side="left")

    def _hover_bind(self):
        def enter(e):
            self.config(highlightbackground=C["accent"], highlightthickness=2)
        def leave(e):
            self.config(highlightbackground=C["border"], highlightthickness=1)
        for w in [self] + list(self.winfo_children()):
            w.bind("<Enter>", enter)
            w.bind("<Leave>", leave)

# ---------------------------------------------------------------------------
# Grid de tarjetas con scroll
# ---------------------------------------------------------------------------

class CardGrid(tk.Frame):
    COLS = 5

    def __init__(self, parent, **kw):
        super().__init__(parent, bg=C["bg"], **kw)
        self._on_rate = None
        self._on_add  = None
        self._scroll_frame = tk.Frame(self, bg=C["bg"])
        self._scroll_frame.pack(fill="both", expand=True)
        self._inner = _make_scrollable(self._scroll_frame)

    def set_callbacks(self, on_rate, on_add):
        self._on_rate = on_rate
        self._on_add  = on_add

    def render(self, movies, empty_msg="Sin resultados"):
        for w in self._inner.winfo_children():
            w.destroy()

        if not movies:
            tk.Label(self._inner, text=empty_msg,
                     font=("Helvetica", 13), fg=C["text_muted"],
                     bg=C["bg"]).pack(pady=60)
            return

        cols = self.COLS
        for i, m in enumerate(movies):
            r, c = divmod(i, cols)
            card = MovieCard(self._inner, m,
                             on_rate=self._on_rate, on_add=self._on_add)
            card.grid(row=r, column=c, padx=8, pady=8, sticky="nw")
            # bind mousewheel on card children too
            self._inner.nametowidget(str(self._inner))  # noop to force update

# ---------------------------------------------------------------------------
# Panel de calificación
# ---------------------------------------------------------------------------

class RatingPanel(tk.Toplevel):
    def __init__(self, parent, movie_data, on_confirm):
        super().__init__(parent)
        self.title("Calificar")
        self.configure(bg=C["bg"])
        self.resizable(False, False)
        self.grab_set()
        self._rating = 3
        self._btns   = []
        self._build(movie_data, on_confirm)
        self.geometry("340x230")

    def _build(self, d, on_confirm):
        title = d.get("title","")[:38]
        tk.Label(self, text=title, font=("Helvetica", 12, "bold"),
                 fg=C["text"], bg=C["bg"], wraplength=310).pack(pady=(20,4))
        tk.Label(self, text="¿Cuántas estrellas le das?",
                 font=("Helvetica", 10), fg=C["text_muted"], bg=C["bg"]).pack()

        sf = tk.Frame(self, bg=C["bg"])
        sf.pack(pady=14)
        for i in range(1, 6):
            b = tk.Label(sf, text="★", font=("Helvetica", 28),
                         fg=C["star"] if i <= 3 else C["border"],
                         bg=C["bg"], cursor="hand2")
            b.pack(side="left", padx=4)
            b.bind("<Button-1>", lambda e, v=i: self._set(v))
            self._btns.append(b)

        _btn(self, "Guardar",
             lambda: [on_confirm(d, self._rating), self.destroy()],
             ).pack(pady=6)

    def _set(self, v):
        self._rating = v
        for i, b in enumerate(self._btns):
            b.config(fg=C["star"] if i < v else C["border"])

# ---------------------------------------------------------------------------
# UI principal
# ---------------------------------------------------------------------------

class MovieRecUI:
    def __init__(self, recommender, movies):
        self.recommender  = recommender
        self.movies       = movies
        self.current_user = 1

        self.root = tk.Tk()
        self.root.title("StreamRec")
        self.root.geometry("1300x820")
        self.root.configure(bg=C["bg"])
        self.root.minsize(1000, 640)

        self._apply_styles()
        self._setup_ui()

    def _apply_styles(self):
        s = ttk.Style()
        s.theme_use("default")
        s.configure("TNotebook",     background=C["bg"], borderwidth=0)
        s.configure("TNotebook.Tab", background=C["surface2"], foreground=C["text_muted"],
                    font=("Helvetica", 11), padding=[18, 9])
        s.map("TNotebook.Tab",
              background=[("selected", C["accent"])],
              foreground=[("selected", "white")])
        s.configure("Vertical.TScrollbar",
                    background=C["surface2"], troughcolor=C["bg"],
                    arrowcolor=C["text_muted"], borderwidth=0)

    def _setup_ui(self):
        self._build_header()
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True)
        for attr, label, builder in [
            ("tab_explore", "🎬  Explorar",      self._build_explore_tab),
            ("tab_profile", "🎯  Mi Perfil",     self._build_profile_tab),
            ("tab_mine",    "📋  Mis Películas", self._build_mine_tab),
        ]:
            f = tk.Frame(self.notebook, bg=C["bg"])
            self.notebook.add(f, text=label)
            setattr(self, attr, f)
            builder(f)

    # ── Header ──────────────────────────────────────────────────────────

    def _build_header(self):
        hdr = tk.Frame(self.root, bg="#0d0d0d", height=62)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)

        tk.Label(hdr, text="STREAMREC", font=("Helvetica", 22, "bold"),
                 fg=C["accent"], bg="#0d0d0d").pack(side="left", padx=24)

        # Usuario pill
        uf = tk.Frame(hdr, bg="#0d0d0d")
        uf.pack(side="right", padx=20)
        pill = tk.Frame(uf, bg=C["surface2"],
                        highlightbackground=C["border"], highlightthickness=1)
        pill.pack()
        dot = tk.Frame(pill, bg=C["accent"], width=8, height=8)
        dot.pack(side="left", padx=(8,4), pady=10)
        tk.Label(pill, text="Usuario:", fg=C["text_muted"], bg=C["surface2"],
                 font=("Helvetica", 10)).pack(side="left")
        self._user_var = tk.StringVar(value="1")
        ue = tk.Entry(pill, textvariable=self._user_var, width=4,
                      bg=C["surface2"], fg=C["text"], insertbackground="white",
                      relief="flat", font=("Helvetica", 11), bd=0)
        ue.pack(side="left", padx=(2,8))
        ue.bind("<Return>", self._change_user)

        # Estado
        self._status_var = tk.StringVar(value="Listo")
        tk.Label(hdr, textvariable=self._status_var, fg=C["text_dim"],
                 bg="#0d0d0d", font=("Helvetica", 9)).pack(side="right", padx=12)

        # Búsqueda
        sf = tk.Frame(hdr, bg="#0d0d0d")
        sf.pack(side="left", padx=24)
        self._search_var = tk.StringVar()
        se = tk.Entry(sf, textvariable=self._search_var, width=36,
                      bg=C["surface2"], fg=C["text"], insertbackground="white",
                      relief="flat", font=("Helvetica", 11))
        se.pack(side="left", ipady=7, padx=(0,6))
        se.bind("<Return>", self._do_search)
        _btn(sf, "Buscar", self._do_search, size=10, pady=7).pack(side="left")

    # ── Tab Explorar ─────────────────────────────────────────────────────

    def _build_explore_tab(self, parent):
        # Filtros género (scrollable horizontal)
        filter_bar = tk.Frame(parent, bg=C["bg"])
        filter_bar.pack(fill="x", padx=16, pady=(10,4))

        tk.Label(filter_bar, text="Géneros:", fg=C["text_muted"], bg=C["bg"],
                 font=("Helvetica", 10)).pack(side="left", padx=(0,8))

        self._genre_vars = {}
        self._genre_btns = {}
        for g in GENRES:
            var = tk.BooleanVar(value=False)
            self._genre_vars[g] = var
            # Pill-style toggle button
            lbl = tk.Label(filter_bar,
                           text=f"{GENRE_EMOJI.get(g,'')} {g}",
                           font=("Helvetica", 9),
                           fg=C["text_muted"], bg=C["surface2"],
                           padx=10, pady=4, cursor="hand2",
                           relief="flat",
                           highlightbackground=C["border"],
                           highlightthickness=1)
            lbl.pack(side="left", padx=3)
            self._genre_btns[g] = lbl
            lbl.bind("<Button-1>", lambda e, genre=g: self._toggle_genre(genre))

        # Barra de acciones
        ab = tk.Frame(parent, bg=C["bg"])
        ab.pack(fill="x", padx=16, pady=(4,8))
        _btn(ab, "⭐  Top Global",      self._show_top,  size=10).pack(side="left", padx=(0,8))
        _btn(ab, "🎯  Recomendaciones", self._show_recs, size=10).pack(side="left", padx=(0,8))
        _btn(ab, "✕  Limpiar",         self._clear_genres,
             bg=C["surface2"], fg=C["text_muted"], size=10).pack(side="left")

        # Contador
        self._count_var = tk.StringVar(value="")
        tk.Label(ab, textvariable=self._count_var,
                 fg=C["text_dim"], bg=C["bg"],
                 font=("Helvetica", 9)).pack(side="left", padx=12)

        # Grid
        self._explore_grid = CardGrid(parent)
        self._explore_grid.set_callbacks(self._open_rating, self._add_to_list)
        self._explore_grid.pack(fill="both", expand=True, padx=8)

        self.root.after(300, self._show_top)

    def _toggle_genre(self, genre):
        var = self._genre_vars[genre]
        var.set(not var.get())
        btn = self._genre_btns[genre]
        if var.get():
            btn.config(bg=C["accent"], fg="white",
                       highlightbackground=C["accent"])
        else:
            btn.config(bg=C["surface2"], fg=C["text_muted"],
                       highlightbackground=C["border"])
        selected = [g for g, v in self._genre_vars.items() if v.get()]
        if selected:
            self._show_recs(selected)
        else:
            self._show_top()

    def _clear_genres(self):
        for g, v in self._genre_vars.items():
            v.set(False)
            self._genre_btns[g].config(bg=C["surface2"], fg=C["text_muted"],
                                       highlightbackground=C["border"])
        self._show_top()

    # ── Tab Mi Perfil ────────────────────────────────────────────────────

    def _build_profile_tab(self, parent):
        outer, inner = tk.Frame(parent, bg=C["bg"]), None
        outer.pack(fill="both", expand=True)
        inner_scroll = _make_scrollable(outer)

        pad = tk.Frame(inner_scroll, bg=C["bg"])
        pad.pack(fill="both", expand=True, padx=40, pady=20)

        tk.Label(pad, text="Configura tu perfil",
                 font=("Helvetica", 18, "bold"), fg=C["text"], bg=C["bg"]).pack(anchor="w", pady=(0,4))
        tk.Label(pad, text="Selecciona tus géneros favoritos para recibir recomendaciones personalizadas.",
                 font=("Helvetica", 11), fg=C["text_muted"], bg=C["bg"]).pack(anchor="w", pady=(0,20))

        grid = tk.Frame(pad, bg=C["bg"])
        grid.pack(anchor="w")
        self._profile_genre_vars = {}
        self._profile_genre_btns = {}
        for idx, g in enumerate(GENRES):
            var = tk.BooleanVar()
            self._profile_genre_vars[g] = var
            cell = tk.Frame(grid, bg=C["surface"],
                            highlightbackground=C["border"], highlightthickness=1)
            cell.grid(row=idx//4, column=idx%4, padx=6, pady=6)
            lbl = tk.Label(cell,
                           text=f"{GENRE_EMOJI.get(g,'')}  {g}",
                           font=("Helvetica", 11),
                           fg=C["text_muted"], bg=C["surface"],
                           padx=16, pady=10, cursor="hand2")
            lbl.pack()
            self._profile_genre_btns[g] = (cell, lbl)
            lbl.bind("<Button-1>", lambda e, genre=g: self._toggle_profile_genre(genre))
            cell.bind("<Button-1>", lambda e, genre=g: self._toggle_profile_genre(genre))

        # Stats
        sf = tk.Frame(pad, bg=C["bg"])
        sf.pack(anchor="w", pady=(24,0))
        tk.Label(sf, text="Estadísticas", font=("Helvetica", 13, "bold"),
                 fg=C["text"], bg=C["bg"]).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0,8))

        self._stat_vars = {
            "watched": tk.StringVar(value="0"),
            "avg":     tk.StringVar(value="—"),
        }
        for col, (key, lbl_text) in enumerate([
            ("watched","Películas vistas"), ("avg","Rating promedio")
        ]):
            box = tk.Frame(sf, bg=C["surface"],
                           highlightbackground=C["border"], highlightthickness=1)
            box.grid(row=1, column=col, padx=8, sticky="nsew")
            tk.Label(box, textvariable=self._stat_vars[key],
                     font=("Helvetica", 24, "bold"), fg=C["accent"],
                     bg=C["surface"], padx=30, pady=10).pack()
            tk.Label(box, text=lbl_text, font=("Helvetica", 9),
                     fg=C["text_muted"], bg=C["surface"]).pack(pady=(0,10))

        _btn(pad, "  Obtener Recomendaciones Personalizadas  ",
             self._recommend_from_profile, size=12).pack(anchor="w", pady=20)

    def _toggle_profile_genre(self, genre):
        var = self._profile_genre_vars[genre]
        var.set(not var.get())
        cell, lbl = self._profile_genre_btns[genre]
        if var.get():
            cell.config(highlightbackground=C["accent"])
            lbl.config(fg=C["text"], bg=C["surface"])
        else:
            cell.config(highlightbackground=C["border"])
            lbl.config(fg=C["text_muted"], bg=C["surface"])

    # ── Tab Mis Películas ────────────────────────────────────────────────

    def _build_mine_tab(self, parent):
        tk.Label(parent, text="Mis Películas Calificadas",
                 font=("Helvetica", 14, "bold"), fg=C["text"],
                 bg=C["bg"]).pack(anchor="w", padx=20, pady=(16,8))

        # Panel para buscar y calificar del CSV
        add_outer = tk.Frame(parent, bg=C["surface"],
                             highlightbackground=C["border"], highlightthickness=1)
        add_outer.pack(fill="x", padx=20, pady=(0,12))

        add_inner = tk.Frame(add_outer, bg=C["surface"])
        add_inner.pack(padx=16, pady=12, fill="x")

        tk.Label(add_inner, text="Buscar y calificar película del catálogo:",
                 font=("Helvetica", 10), fg=C["text_muted"],
                 bg=C["surface"]).pack(anchor="w", pady=(0,8))

        row1 = tk.Frame(add_inner, bg=C["surface"])
        row1.pack(fill="x")

        # Búsqueda dentro del CSV
        self._catalog_var = tk.StringVar()
        ce = tk.Entry(row1, textvariable=self._catalog_var, width=40,
                      bg=C["surface2"], fg=C["text"], insertbackground="white",
                      relief="flat", font=("Helvetica", 11))
        ce.pack(side="left", ipady=6, padx=(0,8))
        ce.bind("<KeyRelease>", self._filter_catalog)
        _btn(row1, "Limpiar", lambda: [self._catalog_var.set(""), self._filter_catalog()],
             bg=C["surface2"], fg=C["text_muted"], size=10).pack(side="left")

        # Listbox del catálogo
        list_frame = tk.Frame(add_inner, bg=C["surface"])
        list_frame.pack(fill="x", pady=(8,0))

        sb2 = ttk.Scrollbar(list_frame, orient="vertical")
        sb2.pack(side="right", fill="y")

        self._catalog_lb = tk.Listbox(
            list_frame, bg=C["surface2"], fg=C["text"],
            font=("Helvetica", 10), height=6,
            selectbackground=C["accent"], selectforeground="white",
            activestyle="none", relief="flat", bd=0,
            highlightthickness=0, yscrollcommand=sb2.set
        )
        self._catalog_lb.pack(side="left", fill="x", expand=True)
        sb2.config(command=self._catalog_lb.yview)
        self._catalog_lb.bind("<MouseWheel>",
            lambda e: self._catalog_lb.yview_scroll(int(-1*(e.delta/120)), "units"))

        # Rating rápido
        row2 = tk.Frame(add_inner, bg=C["surface"])
        row2.pack(fill="x", pady=(10,0))

        tk.Label(row2, text="Rating:", fg=C["text_muted"], bg=C["surface"],
                 font=("Helvetica", 10)).pack(side="left", padx=(0,6))

        self._quick_rating = tk.IntVar(value=4)
        self._quick_star_btns = []
        for i in range(1, 6):
            b = tk.Label(row2, text="★", font=("Helvetica", 20),
                         fg=C["star"] if i <= 4 else C["border"],
                         bg=C["surface"], cursor="hand2")
            b.pack(side="left", padx=2)
            b.bind("<Button-1>", lambda e, v=i: self._set_quick_stars(v))
            self._quick_star_btns.append(b)

        _btn(row2, "  Calificar seleccionada  ",
             self._rate_from_catalog, size=10).pack(side="left", padx=(16,0))

        # Cargar todas las películas en el listbox
        self._catalog_all = []
        self.root.after(100, self._load_catalog)

        # Grid de películas calificadas
        tk.Label(parent, text="Historial de calificaciones",
                 font=("Helvetica", 11, "bold"), fg=C["text_muted"],
                 bg=C["bg"]).pack(anchor="w", padx=20, pady=(4,4))

        self._mine_grid = CardGrid(parent)
        self._mine_grid.set_callbacks(self._open_rating, None)
        self._mine_grid.pack(fill="both", expand=True, padx=8)

    def _load_catalog(self):
        self._catalog_all = []
        for _, row in self.movies.iterrows():
            self._catalog_all.append((int(row['movieId']), row['title']))
        self._populate_catalog(self._catalog_all)

    def _populate_catalog(self, items):
        self._catalog_lb.delete(0, tk.END)
        for mid, title in items:
            self._catalog_lb.insert(tk.END, f"  [{mid}]  {title}")

    def _filter_catalog(self, event=None):
        q = self._catalog_var.get().lower().strip()
        if not q:
            self._populate_catalog(self._catalog_all)
        else:
            filtered = [(mid, t) for mid, t in self._catalog_all
                        if q in t.lower()]
            self._populate_catalog(filtered[:200])

    def _set_quick_stars(self, v):
        self._quick_rating.set(v)
        for i, b in enumerate(self._quick_star_btns):
            b.config(fg=C["star"] if i < v else C["border"])

    def _rate_from_catalog(self):
        sel = self._catalog_lb.curselection()
        if not sel:
            messagebox.showwarning("Atención", "Selecciona una película de la lista", parent=self.root)
            return
        line = self._catalog_lb.get(sel[0])
        try:
            mid = int(line.strip().split("]")[0].replace("[",""))
        except:
            return
        rating = self._quick_rating.get()
        self.recommender.add_rating(self.current_user, mid, rating)
        self._refresh_mine_tab()
        self._update_stats()
        self._set_status(f"Calificaste ID {mid} con {rating}⭐")

    # ── Lógica ───────────────────────────────────────────────────────────

    def _show_top(self):
        self._set_status("Cargando top películas…")
        def _run():
            try:
                data = self.recommender.top_movies(n=20)
                self.root.after(0, lambda: [
                    self._explore_grid.render(data),
                    self._count_var.set(f"{len(data)} películas"),
                    self._set_status("Top global listo")
                ])
            except Exception as e:
                self.root.after(0, lambda: self._set_status(f"Error: {e}"))
                import traceback; traceback.print_exc()
        threading.Thread(target=_run, daemon=True).start()

    def _show_recs(self, genres=None):
        self._set_status("Calculando recomendaciones…")
        def _run():
            try:
                data = self.recommender.recommend(self.current_user, genres, top_n=20)
                self.root.after(0, lambda: [
                    self._explore_grid.render(
                        data, "Sin recomendaciones — califica algunas películas primero"),
                    self.notebook.select(0),
                    self._count_var.set(f"{len(data)} resultados"),
                    self._set_status(f"{len(data)} recomendaciones listas")
                ])
            except Exception as e:
                self.root.after(0, lambda: self._set_status(f"Error: {e}"))
                import traceback; traceback.print_exc()
        threading.Thread(target=_run, daemon=True).start()

    def _recommend_from_profile(self):
        selected = [g for g, v in self._profile_genre_vars.items() if v.get()]
        if not selected:
            messagebox.showwarning("Atención", "Selecciona al menos un género", parent=self.root)
            return
        for g in GENRES:
            val = g in selected
            self._genre_vars[g].set(val)
            self._genre_btns[g].config(
                bg=C["accent"] if val else C["surface2"],
                fg="white" if val else C["text_muted"],
                highlightbackground=C["accent"] if val else C["border"]
            )
        self._show_recs(selected)

    def _do_search(self, event=None):
        query = self._search_var.get().strip()
        if not query:
            return
        self._set_status(f"Buscando '{query}'…")
        def _run():
            try:
                data = self.recommender.search(query)
                self.root.after(0, lambda: [
                    self._explore_grid.render(data, f"Sin resultados para '{query}'"),
                    self.notebook.select(0),
                    self._count_var.set(f"{len(data)} resultados"),
                    self._set_status(f"{len(data)} resultados para '{query}'")
                ])
            except Exception as e:
                self.root.after(0, lambda: self._set_status(f"Error: {e}"))
        threading.Thread(target=_run, daemon=True).start()

    def _open_rating(self, movie_data):
        def _confirm(d, rating):
            self.recommender.add_rating(self.current_user, d["movie_id"], rating)
            self._update_stats()
            self._refresh_mine_tab()
            self._set_status(f"Calificaste '{d['title']}' con {rating}⭐")
        RatingPanel(self.root, movie_data, _confirm)

    def _add_to_list(self, movie_data):
        self.recommender.add_rating(self.current_user, movie_data["movie_id"], 3.5)
        self._refresh_mine_tab()
        self._update_stats()
        self._set_status(f"'{movie_data['title']}' agregada a tu lista")

    def _refresh_mine_tab(self):
        ur = self.recommender.get_user_ratings(self.current_user)
        data = []
        for mid, rating in sorted(ur.items(), key=lambda x: -x[1]):
            rows = self.movies[self.movies['movieId'] == mid]
            if rows.empty:
                continue
            row = rows.iloc[0]
            data.append({
                "movie_id":   int(mid),
                "title":      row['title'],
                "genres":     ", ".join(list(row['genres_list'])[:4]),
                "avg_rating": rating,
                "reason":     f"Tu calificación: {rating}⭐",
            })
        self._mine_grid.render(data, "Aún no has calificado ninguna película")

    def _update_stats(self):
        ur = self.recommender.get_user_ratings(self.current_user)
        avg = round(sum(ur.values()) / len(ur), 1) if ur else "—"
        self._stat_vars["watched"].set(str(len(ur)))
        self._stat_vars["avg"].set(str(avg))

    def _change_user(self, event=None):
        try:
            self.current_user = int(self._user_var.get())
            self._refresh_mine_tab()
            self._update_stats()
            self._set_status(f"Usuario {self.current_user}")
        except ValueError:
            pass

    def _set_status(self, msg):
        self._status_var.set(msg)

    def run(self):
        self.root.mainloop()