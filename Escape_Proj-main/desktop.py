import tkinter as tk
from tkinter import ttk
import db


# Configure ttk theme for dark mode.
# NOTE: must NOT run at import time — ttk.Style() creates a hidden default
# Tk root if none exists yet, and PhotoImages created afterwards bind to that
# hidden interpreter, breaking the game canvas.
def _setup_styles():
    style = ttk.Style()
    style.theme_use('clam')
    style.configure('Treeview', background="#1a1a1a", foreground="#f5f5f5",
                    fieldbackground="#1a1a1a", borderwidth=0, font=("Helvetica", 10))
    style.map('Treeview', background=[('selected', '#ff8c00')])
    style.configure('Treeview.Heading', background="#2a2a2a", foreground="#f5f5f5",
                    borderwidth=1, font=("Helvetica", 10, "bold"))
    style.map('Treeview.Heading', background=[('active', '#3a3a3a')])


C = {
    "bg": "#0a0a0a",
    "panel": "#1a1a1a",
    "panel_2": "#2a2a2a",
    "line": "#3a3a3a",
    "text": "#f5f5f5",
    "muted": "#888888",
    "green": "#ff9933",
    "green_2": "#ff8c00",
    "blue": "#ff8c00",
    "red": "#ff6b6b",
    "gold": "#ffaa00",
}

FONT = {
    "title": ("Helvetica", 24, "bold"),
    "h2": ("Helvetica", 14, "bold"),
    "body": ("Helvetica", 11),
    "small": ("Helvetica", 9),
    "button": ("Helvetica", 16, "bold"),
}

W, H = 960, 620


def show_runs_table(parent):
    """Table of every player's gameplay run — used by the admin dashboard
    and by the in-game admin abuse panel."""
    dlg = tk.Toplevel(parent)
    dlg.title("All Players — Gameplay Data")
    dlg.geometry("1040x440")
    dlg.configure(bg=C["bg"])

    tk.Label(dlg, text="All Players — Gameplay Data",
             font=FONT["h2"], bg=C["bg"], fg=C["text"]).pack(
                 anchor="w", padx=14, pady=(12, 6))

    columns = (
        "id", "user", "started", "finished", "status", "score", "lives",
        "deaths", "camera", "tiles", "safes", "rooms", "steps", "time",
    )
    headings = {
        "id": "Run", "user": "Player", "started": "Started",
        "finished": "Finished", "status": "Status", "score": "Score",
        "lives": "Lives", "deaths": "Deaths", "camera": "Camera Hits",
        "tiles": "Wrong Tiles", "safes": "Safe Attempts",
        "rooms": "Rooms", "steps": "Steps", "time": "Seconds",
    }
    widths = {
        "id": 45, "user": 100, "started": 145, "finished": 145,
        "status": 85, "score": 60, "lives": 50, "deaths": 55,
        "camera": 75, "tiles": 75, "safes": 75, "rooms": 50,
        "steps": 50, "time": 60,
    }

    frame = tk.Frame(dlg, bg=C["bg"])
    frame.pack(fill=tk.BOTH, expand=True, padx=14, pady=(0, 14))

    scroll = ttk.Scrollbar(frame)
    scroll.pack(side=tk.RIGHT, fill=tk.Y)

    tree = ttk.Treeview(frame, columns=columns, show="headings",
                        yscrollcommand=scroll.set, height=15)
    scroll.config(command=tree.yview)
    for col in columns:
        tree.heading(col, text=headings[col])
        tree.column(col, width=widths[col], anchor=tk.CENTER)
    tree.pack(fill=tk.BOTH, expand=True)

    for row in db.get_all_runs():
        tree.insert("", tk.END, values=(
            row["id"], row["username"],
            row["started_at"] or "-",
            (row["finished_at"] or "-")[:16],
            row["status"], row["score"], row["lives_remaining"],
            row["deaths"], row["camera_deaths"], row["wrong_tiles"],
            row["safe_attempts"], row["rooms_completed"], row["steps"],
            row["total_seconds"],
        ))

    tk.Button(dlg, text="Close", command=dlg.destroy,
              font=FONT["body"], bg=C["panel_2"], fg=C["text"],
              relief="flat", padx=16, pady=6).pack(pady=(0, 12))


class LandingPage:
    """Clean landing page showing stats, leaderboard, and start button."""
    def __init__(self, root, profile_id, username, is_admin, on_logout, on_launch_game, on_view_dashboard):
        self.root = root
        self.profile_id = profile_id
        self.username = username
        self.is_admin = is_admin
        self.on_logout = on_logout
        self.on_launch_game = on_launch_game
        self.on_view_dashboard = on_view_dashboard
        self._pulse_step = 0

        self.root.title(f"Escape Room - {username}")
        self.root.geometry(f"{W}x{H}")
        self.root.resizable(False, False)
        self.root.configure(bg=C["bg"])

        self._build_landing()

    def _build_landing(self):
        if self.is_admin:
            self._build_admin_landing()
        else:
            self._build_user_landing()

    def _build_user_landing(self):
        """Build user landing page."""
        data = db.get_user_dashboard(self.profile_id)
        state = data["state"]
        totals = data["totals"]

        # Header with logout
        header = tk.Frame(self.root, bg=C["panel_2"], height=60)
        header.pack(fill=tk.X)
        header.pack_propagate(False)
        
        tk.Label(header, text=f"Welcome, {self.username}!",
                 font=FONT["title"], bg=C["panel_2"], fg=C["gold"]).pack(
                     side=tk.LEFT, padx=24, pady=12)
        
        btn_frame = tk.Frame(header, bg=C["panel_2"])
        btn_frame.pack(side=tk.RIGHT, padx=24, pady=12)
        
        tk.Button(btn_frame, text="Rename Profile", command=self._rename_profile,
                  font=FONT["body"], bg=C["panel_2"], fg="#000000",
                  activebackground=C["line"], activeforeground="#000000",
                  relief="flat", padx=12, pady=6).pack(side=tk.LEFT, padx=(0, 8))
        
        tk.Button(btn_frame, text="Dashboard", command=self.on_view_dashboard,
                  font=FONT["body"], bg=C["blue"], fg=C["text"],
                  relief="flat", padx=12, pady=6).pack(side=tk.LEFT, padx=(0, 8))
        
        tk.Button(btn_frame, text="Log Out", command=self.on_logout,
                  font=FONT["body"], bg=C["panel_2"], fg="#000000",
                  relief="flat", padx=12, pady=6).pack(side=tk.LEFT)

        # Main content
        content = tk.Frame(self.root, bg=C["bg"])
        content.pack(fill=tk.BOTH, expand=True, padx=24, pady=24)

        # Left side - Your stats
        left_panel = tk.Frame(content, bg=C["bg"])
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 24))

        tk.Label(left_panel, text="Your Stats",
                 font=("Helvetica", 18, "bold"), bg=C["bg"], fg=C["text"]).pack(anchor="w", pady=(0, 16))

        # Rank and progress
        rank_frame = tk.Frame(left_panel, bg=C["panel"], highlightthickness=1,
                              highlightbackground=C["line"])
        rank_frame.pack(fill=tk.X, pady=(0, 12))
        
        rank_text = f"Rank {data['rank']} of {data['leaderboard_size']}"
        tk.Label(rank_frame, text=rank_text, font=("Helvetica", 20, "bold"),
                 bg=C["panel"], fg=C["blue"]).pack(anchor="w", padx=16, pady=(12, 4))
        
        progress_text = f"Progress: {state.get('progress_pct', 0)}% | Lives: {state.get('lives', 5)}"
        tk.Label(rank_frame, text=progress_text, font=FONT["body"],
                 bg=C["panel"], fg=C["muted"]).pack(anchor="w", padx=16, pady=(0, 12))

        # Stats grid
        stat_items = [
            ("Best Score", totals.get("best_score", 0)),
            ("Wins", totals.get("wins", 0)),
            ("Deaths", totals.get("deaths", 0)),
            ("Wrong Tiles", totals.get("wrong_tiles", 0)),
        ]
        
        for i, (label, value) in enumerate(stat_items):
            stat_card = tk.Frame(left_panel, bg=C["panel"], highlightthickness=1,
                                highlightbackground=C["line"])
            stat_card.pack(fill=tk.X, pady=6)
            tk.Label(stat_card, text=str(value), font=("Helvetica", 16, "bold"),
                     bg=C["panel"], fg=C["text"]).pack(anchor="w", padx=12, pady=(8, 2))
            tk.Label(stat_card, text=label, font=FONT["small"],
                     bg=C["panel"], fg=C["muted"]).pack(anchor="w", padx=12, pady=(0, 8))

        # Right side - Leaderboard and start button
        right_panel = tk.Frame(content, bg=C["bg"])
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        tk.Label(right_panel, text="Leaderboard",
                 font=("Helvetica", 18, "bold"), bg=C["bg"], fg=C["text"]).pack(anchor="w", pady=(0, 12))

        # Mini leaderboard
        lb_frame = tk.Frame(right_panel, bg=C["panel"], highlightthickness=1,
                           highlightbackground=C["line"])
        lb_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 24))

        columns = ("rank", "user", "score")
        tree = ttk.Treeview(lb_frame, columns=columns, show="headings", height=8)
        tree.heading("rank", text="Rank")
        tree.heading("user", text="Player")
        tree.heading("score", text="Best Score")
        tree.column("rank", width=50, anchor=tk.CENTER)
        tree.column("user", width=150, anchor=tk.W)
        tree.column("score", width=100, anchor=tk.CENTER)
        tree.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        # Add top 10 from leaderboard
        leaderboard = db.get_leaderboard()
        for row in leaderboard[:10]:
            tree.insert("", tk.END, values=(row["rank"], row["username"], row["best_score"]))

        # Start button - prominent
        self.start_btn = tk.Button(right_panel, text="▶ START GAME",
                                  command=self._launch_game,
                                  font=("Helvetica", 18, "bold"),
                                  bg=C["green"], fg="#07120d",
                                  activebackground="#66ff99",
                                  relief="flat", padx=32, pady=20,
                                  cursor="hand2")
        self.start_btn.pack(fill=tk.X, pady=16)
        self._animate_start_button()

    def _build_admin_landing(self):
        """Build admin landing page."""
        data = db.get_admin_dashboard()

        # Header with logout
        header = tk.Frame(self.root, bg=C["panel_2"], height=60)
        header.pack(fill=tk.X)
        header.pack_propagate(False)
        
        tk.Label(header, text="Admin Panel",
                 font=FONT["title"], bg=C["panel_2"], fg=C["gold"]).pack(
                     side=tk.LEFT, padx=24, pady=12)
        
        btn_frame = tk.Frame(header, bg=C["panel_2"])
        btn_frame.pack(side=tk.RIGHT, padx=24, pady=12)
        
        tk.Button(btn_frame, text="Rename Profile", command=self._rename_profile,
                  font=FONT["body"], bg=C["panel_2"], fg="#000000",
                  activebackground=C["line"], activeforeground="#000000",
                  relief="flat", padx=12, pady=6).pack(side=tk.LEFT, padx=(0, 8))
        
        tk.Button(btn_frame, text="Dashboard", command=self.on_view_dashboard,
                  font=FONT["body"], bg=C["blue"], fg=C["text"],
                  relief="flat", padx=12, pady=6).pack(side=tk.LEFT, padx=(0, 8))
        
        tk.Button(btn_frame, text="Log Out", command=self.on_logout,
                  font=FONT["body"], bg=C["panel_2"], fg="#000000",
                  relief="flat", padx=12, pady=6).pack(side=tk.LEFT)

        # Main content
        content = tk.Frame(self.root, bg=C["bg"])
        content.pack(fill=tk.BOTH, expand=True, padx=24, pady=24)

        tk.Label(content, text="Admin Summary",
                 font=("Helvetica", 18, "bold"), bg=C["bg"], fg=C["text"]).pack(anchor="w", pady=(0, 16))

        # Summary stats
        leaderboard = data["leaderboard"]
        users = len([r for r in leaderboard if not r["is_admin"]])
        wins = sum(r["wins"] for r in leaderboard)
        best = leaderboard[0]["best_score"] if leaderboard else 0
        
        summary_frame = tk.Frame(content, bg=C["bg"])
        summary_frame.pack(fill=tk.X, pady=(0, 24))

        for label, value in [
            ("Total Users", users),
            ("Finished Runs", wins),
            ("Top Score", best),
        ]:
            stat_card = tk.Frame(summary_frame, bg=C["panel"], highlightthickness=1,
                                highlightbackground=C["line"])
            stat_card.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 12))
            tk.Label(stat_card, text=str(value), font=("Helvetica", 20, "bold"),
                     bg=C["panel"], fg=C["text"]).pack(anchor="w", padx=16, pady=(12, 2))
            tk.Label(stat_card, text=label, font=FONT["small"],
                     bg=C["panel"], fg=C["muted"]).pack(anchor="w", padx=16, pady=(0, 12))

        tk.Label(content, text="Start Game",
                 font=("Helvetica", 14, "bold"), bg=C["bg"], fg=C["text"]).pack(anchor="w", pady=(16, 8))

        self.start_btn = tk.Button(content, text="▶ START GAME",
                                  command=self._launch_game,
                                  font=("Helvetica", 16, "bold"),
                                  bg=C["green"], fg="#07120d",
                                  activebackground="#66ff99",
                                  relief="flat", padx=24, pady=16,
                                  cursor="hand2")
        self.start_btn.pack(fill=tk.X, pady=12)
        self._animate_start_button()

    def _animate_start_button(self):
        if not hasattr(self, "start_btn") or not self.start_btn.winfo_exists():
            return
        colors = [C["green"], "#5ee493", "#77b7ff", C["blue"], "#77b7ff", "#5ee493"]
        self.start_btn.configure(bg=colors[self._pulse_step % len(colors)])
        self._pulse_step += 1
        self.root.after(380, self._animate_start_button)

    def _launch_game(self):
        self.on_launch_game(self.profile_id)

    # ----------------------------------------------------------
    # RENAME PROFILE — available to every profile
    # ----------------------------------------------------------
    def _rename_profile(self):
        dlg = tk.Toplevel(self.root)
        dlg.title("Rename Profile")
        dlg.geometry("340x190")
        dlg.resizable(False, False)
        dlg.configure(bg=C["panel_2"])
        dlg.grab_set()
        dlg.transient(self.root)

        tk.Label(dlg, text="Rename Profile",
                 font=("Helvetica", 14, "bold"),
                 bg=C["panel_2"], fg=C["gold"]).pack(pady=(18, 2))
        tk.Label(dlg, text=f"Current name: {self.username}",
                 font=FONT["small"], bg=C["panel_2"],
                 fg=C["muted"]).pack()

        name_var = tk.StringVar(value=self.username)
        entry = tk.Entry(dlg, textvariable=name_var,
                         font=FONT["body"], bg=C["panel"],
                         fg=C["text"], relief="flat", width=26)
        entry.pack(pady=(10, 4), padx=20)
        entry.focus()
        entry.select_range(0, tk.END)

        err = tk.Label(dlg, text="", font=FONT["small"],
                       bg=C["panel_2"], fg=C["red"])
        err.pack()

        def _submit():
            ok, msg = db.rename_profile(self.profile_id, name_var.get())
            if not ok:
                err.config(text=msg)
                return
            self.username = name_var.get().strip()
            self.root.title(f"Escape Room - {self.username}")
            dlg.destroy()
            self._rebuild_landing()

        entry.bind("<Return>", lambda e: _submit())
        tk.Button(dlg, text="Save New Name", command=_submit,
                  font=FONT["body"], bg=C["green"], fg="#07120d",
                  activebackground=C["blue"], relief="flat",
                  padx=18, pady=6).pack(pady=10)

    def _rebuild_landing(self):
        for widget in self.root.winfo_children():
            widget.destroy()
        self._build_landing()


class Desktop:
    def __init__(self, root, profile_id, username, is_admin, on_logout, on_launch_game, show_landing=True):
        self.root = root
        self.profile_id = profile_id
        self.username = username
        self.is_admin = is_admin
        self.on_logout = on_logout
        self.on_launch_game = on_launch_game
        self._pulse_step = 0

        _setup_styles()
        self.root.title(f"Escape Room - {username}")
        self.root.geometry(f"{W}x{H}")
        self.root.resizable(False, False)
        self.root.configure(bg=C["bg"])

        if show_landing:
            # Show landing page first
            self._show_landing()
        else:
            self._show_full_dashboard()

    def _show_landing(self):
        """Clear and show the landing page."""
        for widget in self.root.winfo_children():
            widget.destroy()
        
        LandingPage(self.root, self.profile_id, self.username, self.is_admin,
                   on_logout=self.on_logout,
                   on_launch_game=self.on_launch_game,
                   on_view_dashboard=self._show_full_dashboard)

    def _show_full_dashboard(self):
        """Clear and show the full dashboard."""
        for widget in self.root.winfo_children():
            widget.destroy()
        
        self._build_header()
        if self.is_admin:
            self._build_admin()
        else:
            self._build_user_profile()

    def _build_header(self):
        header = tk.Frame(self.root, bg=C["bg"], height=66)
        header.pack(fill=tk.X)
        header.pack_propagate(False)
        tk.Label(header, text="Escape Room Control Panel",
                 font=FONT["title"], bg=C["bg"], fg=C["text"]).pack(
                     side=tk.LEFT, padx=24)
        tk.Label(header, text=self.username,
                 font=FONT["h2"], bg=C["bg"], fg=C["gold"]).pack(
                     side=tk.LEFT, padx=8)
        
        # Right side buttons
        btn_frame = tk.Frame(header, bg=C["bg"])
        btn_frame.pack(side=tk.RIGHT, padx=24)
        
        tk.Button(btn_frame, text="← Back", command=self._show_landing,
                  font=FONT["body"], bg=C["blue"], fg=C["text"],
                  relief="flat", padx=14, pady=6).pack(side=tk.LEFT, padx=(0, 8))
        
        tk.Button(btn_frame, text="Log Out", command=self._logout,
                  font=FONT["body"], bg=C["panel_2"], fg="#000000",
                  activebackground=C["line"], activeforeground="#000000",
                  relief="flat", padx=14, pady=6).pack(side=tk.LEFT)

    def _build_user_profile(self):
        data = db.get_user_dashboard(self.profile_id)
        state = data["state"]
        totals = data["totals"]

        hero = tk.Frame(self.root, bg=C["bg"])
        hero.pack(fill=tk.X, padx=24, pady=(10, 18))

        left = tk.Frame(hero, bg=C["bg"])
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        tk.Label(left, text="Ready to continue?",
                 font=("Helvetica", 30, "bold"),
                 bg=C["bg"], fg=C["text"]).pack(anchor="w")
        rank_text = f"Rank {data['rank']} of {data['leaderboard_size']}"
        tk.Label(left, text=rank_text,
                 font=FONT["h2"], bg=C["bg"], fg=C["blue"]).pack(anchor="w", pady=(8, 0))
        tk.Label(left, text=f"Progress: {state.get('progress_pct', 0)}%   Lives: {state.get('lives', 5)}",
                 font=FONT["body"], bg=C["bg"], fg=C["muted"]).pack(anchor="w", pady=(6, 0))

        self.start_btn = tk.Button(hero, text="START GAME",
                                   command=self._launch_game,
                                   font=FONT["button"],
                                   bg=C["green"], fg="#07120d",
                                   activebackground=C["blue"],
                                   activeforeground="#07120d",
                                   relief="flat", padx=38, pady=18,
                                   cursor="hand2")
        self.start_btn.pack(side=tk.RIGHT, padx=(20, 0), pady=12)
        self._animate_start_button()

        stats = tk.Frame(self.root, bg=C["bg"])
        stats.pack(fill=tk.X, padx=24)
        stat_items = [
            ("Best Score", totals.get("best_score", 0)),
            ("Wins", totals.get("wins", 0)),
            ("Deaths", totals.get("deaths", 0)),
            ("Camera Hits", totals.get("camera_deaths", 0)),
            ("Wrong Tiles", totals.get("wrong_tiles", 0)),
            ("Safe Attempts", totals.get("safe_attempts", 0)),
        ]
        for label, value in stat_items:
            self._stat_card(stats, label, value).pack(side=tk.LEFT, padx=(0, 10))

        self._events_panel(data["events"], "Recent Gameplay")

    def _build_admin(self):
        data = db.get_admin_dashboard()
        leaderboard = data["leaderboard"]

        summary = tk.Frame(self.root, bg=C["bg"])
        summary.pack(fill=tk.X, padx=24, pady=(10, 14))
        users = len([r for r in leaderboard if not r["is_admin"]])
        wins = sum(r["wins"] for r in leaderboard)
        best = leaderboard[0]["best_score"] if leaderboard else 0
        for label, value in [
            ("Users", users),
            ("Finished Runs", wins),
            ("Top Score", best),
            ("Admin Password", "12345"),
        ]:
            self._stat_card(summary, label, value, wide=True).pack(side=tk.LEFT, padx=(0, 12))

        body = tk.Frame(self.root, bg=C["bg"])
        body.pack(fill=tk.BOTH, expand=True, padx=24, pady=(0, 20))

        table_frame = tk.Frame(body, bg=C["panel"], highlightthickness=1,
                               highlightbackground=C["line"])
        table_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        tk.Label(table_frame, text="All Users - Ranking and Stats",
                 font=FONT["h2"], bg=C["panel"], fg=C["text"]).pack(
                     anchor="w", padx=14, pady=(12, 8))

        # Create treeview with scrollbar
        columns = ("rank", "user", "score", "progress", "wins", "deaths", "time", "last_login")
        tree_scroll = ttk.Scrollbar(table_frame)
        tree_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        tree = ttk.Treeview(table_frame, columns=columns, show="headings",
                           yscrollcommand=tree_scroll.set)
        tree_scroll.config(command=tree.yview)
        
        headings = {
            "rank": "Rank",
            "user": "User",
            "score": "Best Score",
            "progress": "Progress",
            "wins": "Wins",
            "deaths": "Deaths",
            "time": "Best Time",
            "last_login": "Last Login",
        }
        widths = {
            "rank": 50, "user": 120, "score": 90, "progress": 80,
            "wins": 60, "deaths": 70, "time": 75, "last_login": 150,
        }
        for col in columns:
            tree.heading(col, text=headings[col])
            tree.column(col, width=widths[col], anchor=tk.CENTER)
        tree.pack(fill=tk.BOTH, expand=True, padx=14, pady=(0, 14))

        for row in leaderboard:
            best_time = f"{row['best_time']}s" if row["best_time"] else "-"
            last_login = row["last_login"]
            # Format last_login to show just the date and time
            if last_login != "Never":
                try:
                    last_login = last_login[:16]  # "YYYY-MM-DD HH:MM"
                except:
                    pass
            tree.insert("", tk.END, values=(
                row["rank"],
                row["username"],
                row["best_score"],
                f"{row['progress_pct']}%",
                row["wins"],
                row["deaths"],
                best_time,
                last_login,
            ))

        side = tk.Frame(body, bg=C["panel"], width=250,
                        highlightthickness=1, highlightbackground=C["line"])
        side.pack(side=tk.RIGHT, fill=tk.Y, padx=(14, 0))
        side.pack_propagate(False)
        tk.Label(side, text="Admin Tools", font=FONT["h2"],
                 bg=C["panel"], fg=C["text"]).pack(anchor="w", padx=14, pady=(14, 8))
        tk.Button(side, text="Refresh Dashboard", command=self._refresh,
                  font=FONT["body"], bg=C["blue"], fg="#07111f",
                  relief="flat", pady=8).pack(fill=tk.X, padx=14, pady=6)
        tk.Button(side, text="All Players' Gameplay Data",
                  command=lambda: show_runs_table(self.root),
                  font=FONT["body"], bg=C["panel_2"], fg=C["text"],
                  activebackground=C["line"], relief="flat",
                  pady=8).pack(fill=tk.X, padx=14, pady=6)
        tk.Button(side, text="Start Game as Admin", command=self._launch_game,
                  font=FONT["body"], bg=C["green"], fg="#07120d",
                  relief="flat", pady=8).pack(fill=tk.X, padx=14, pady=6)
        tk.Label(side, text="All newly created users will appear here with ranking, progress, wins, deaths, and best score.",
                 font=FONT["small"], bg=C["panel"], fg=C["muted"],
                 justify=tk.LEFT, wraplength=210).pack(anchor="w", padx=14, pady=(16, 0))

    def _stat_card(self, parent, label, value, wide=False):
        frame = tk.Frame(parent, bg=C["panel"], highlightthickness=1,
                         highlightbackground=C["line"],
                         width=176 if wide else 142, height=78)
        frame.pack_propagate(False)
        tk.Label(frame, text=str(value), font=("Helvetica", 18, "bold"),
                 bg=C["panel"], fg=C["text"]).pack(anchor="w", padx=12, pady=(10, 0))
        tk.Label(frame, text=label, font=FONT["small"],
                 bg=C["panel"], fg=C["muted"]).pack(anchor="w", padx=12, pady=(2, 0))
        return frame

    def _events_panel(self, events, title):
        panel = tk.Frame(self.root, bg=C["panel"], highlightthickness=1,
                         highlightbackground=C["line"])
        panel.pack(fill=tk.BOTH, expand=True, padx=24, pady=20)
        tk.Label(panel, text=title, font=FONT["h2"], bg=C["panel"],
                 fg=C["text"]).pack(anchor="w", padx=14, pady=(12, 4))
        if not events:
            tk.Label(panel, text="No gameplay recorded yet.",
                     font=FONT["body"], bg=C["panel"],
                     fg=C["muted"]).pack(anchor="w", padx=14, pady=10)
            return
        for event in events:
            room = event.get("room") or "profile"
            text = f"{event['created_at']}  |  {room}  |  {event['event_type']}  |  {event.get('detail') or ''}"
            tk.Label(panel, text=text, font=FONT["small"], bg=C["panel"],
                     fg=C["muted"], anchor="w").pack(fill=tk.X, padx=14, pady=2)

    def _animate_start_button(self):
        if not hasattr(self, "start_btn") or not self.start_btn.winfo_exists():
            return
        colors = [C["green"], "#5ee493", "#77b7ff", C["blue"], "#77b7ff", "#5ee493"]
        self.start_btn.configure(bg=colors[self._pulse_step % len(colors)])
        self._pulse_step += 1
        self.root.after(380, self._animate_start_button)

    def _refresh(self):
        for widget in self.root.winfo_children():
            widget.destroy()
        self._build_header()
        if self.is_admin:
            self._build_admin()
        else:
            self._build_user_profile()

    def _launch_game(self):
        self.on_launch_game(self.profile_id)

    def _logout(self):
        self.on_logout()
