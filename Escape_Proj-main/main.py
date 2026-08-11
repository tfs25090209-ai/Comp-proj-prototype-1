# main.py
import tkinter as tk
import db
from login_screen import LoginScreen
from desktop import Desktop

# ── Constants ─────────────────────────────────────────────────
GAME_W, GAME_H = 800, 600
LOGIN_W, LOGIN_H = 960, 620
TILE = 40

APP_RUNNING = True


def launch_game(root, profile_id, on_exit=None):
    """
    Called from Desktop when the user double-clicks The Game icon.
    Tears down the desktop and starts the game engine.
    Receives root so it doesn't need to import main at all.
    on_exit() is called when the player quits mid-game (saves progress
    and returns to the desktop).
    """
    from assets import load_all
    from engine import Engine
    from hud import HUD
    from room_manager import RoomManager
    from game_state import STATE
    import time

    db.start_game_session(profile_id)
    STATE.update({
        "profile_id": profile_id,
        "is_admin": db.is_admin(profile_id),
        "room_puzzles_solved": 0,
        "total_puzzles_solved": 0,
        "keys": set(),
        "current_room": "room_1",
        "player_dir": "down",
        "transitioning": False,
        "lives": 5,
        "password_parts": [],
        "room_deaths": 0,
        "steps": 0,
        "deaths": 0,
        "camera_deaths": 0,
        "wrong_tiles": 0,
        "safe_attempts": 0,
        "rooms_completed": 0,
        "game_started_at": time.time(),
        "game_complete": False,
    })

    # Clear all desktop widgets
    for widget in root.winfo_children():
        try:
            widget.destroy()
        except Exception:
            pass

    root.geometry(f"{GAME_W}x{GAME_H}")
    root.title("Lab Escape")

    canvas = tk.Canvas(root, width=GAME_W, height=GAME_H, bg="black")
    canvas.pack()

    load_all(TILE)

    hud    = HUD(canvas, GAME_W, GAME_H)
    engine = Engine(root, canvas, hud, None, on_exit=on_exit)
    rm     = RoomManager(canvas, engine, hud, GAME_W, GAME_H)
    engine.rm = rm

    rm.load("room_1", spawn_tx=2, spawn_ty=7)
    engine.update()


# ── Only runs when you do: python main.py ─────────────────────
# NOT when desktop.py does: import main
if __name__ == "__main__":
    root = tk.Tk()
    root.resizable(False, False)

    # Initialise database
    try:
        db.init_db()
    except Exception as e:
        import tkinter.messagebox as mb
        mb.showerror("Database Error",
                     f"Could not connect to MySQL.\n\n{e}\n\n"
                     "Make sure MySQL is running and your password\n"
                     "in db.py is correct.")
        root.destroy()
        raise SystemExit

    def clear_root():
        for widget in root.winfo_children():
            try:
                widget.destroy()
            except Exception:
                pass

    def show_login():
        clear_root()
        root.geometry(f"{LOGIN_W}x{LOGIN_H}")
        LoginScreen(root, on_login=show_desktop)

    def show_desktop(profile_id, username, is_admin):
        clear_root()
        root.geometry(f"{LOGIN_W}x{LOGIN_H}")
        # Refresh profile info from DB so renames show up after a game exit.
        def on_game_exit():
            prof = db.get_profile(profile_id)
            if prof:
                show_desktop(prof["id"], prof["username"],
                             bool(prof["is_admin"]))
            else:
                show_login()
        # Pass launch_game as a lambda so Desktop never needs to import main
        Desktop(root, profile_id, username, is_admin,
                on_logout=show_login,
                on_launch_game=lambda pid: launch_game(
                    root, pid, on_exit=on_game_exit))

    show_login()
    root.mainloop()
