# engine.py
import math
import time
import tkinter as tk
from tkinter import messagebox
from game_state import STATE
import db

TILE          = 40
SPEED         = 5
INTERACT_DIST = TILE * 2.0

DIR_IMG = {
    "up":    "player_up",
    "down":  "player_down",
    "left":  "player_left",
    "right": "player_right",
}

ROOM_ORDER = ["room_1", "room_2", "room_3"]

class Engine:
    def __init__(self, root, canvas, hud, room_manager, on_exit=None):
        self.root         = root
        self.canvas       = canvas
        self.hud          = hud
        self.rm           = room_manager
        self.on_exit      = on_exit
        self.objects      = []
        self.player       = None
        self.keys         = set()
        self.room_config  = {}
        self.spawn_tx     = 2
        self.spawn_ty     = 7
        self.hazard_ids   = []
        self.camera_angle = math.pi
        self.camera_dir   = 1
        self.memory_revealed = True

        root.bind("<KeyPress>",   lambda e: self.keys.add(e.keysym.lower()))
        root.bind("<KeyRelease>", lambda e: self.keys.discard(e.keysym.lower()))
        root.bind("<Escape>", lambda e: self.confirm_exit())
        root.bind("<F1>", lambda e: self.open_admin_panel())

        if STATE.get("is_admin"):
            self.hud.enable_admin()
            self.canvas.tag_bind(
                "hud_admin", "<Button-1>",
                lambda e: self.open_admin_panel())
        self.canvas.tag_bind(
            "hud_exit", "<Button-1>",
            lambda e: self.confirm_exit())

    def set_objects(self, objects, player):
        """Called by room_manager every time a room loads."""
        self.objects = objects
        self.player  = player

    def configure_room(self, room_config, spawn_tx, spawn_ty):
        for item_id in self.hazard_ids:
            try:
                self.canvas.delete(item_id)
            except Exception:
                pass
        self.hazard_ids = []
        self.room_config = room_config or {}
        self.spawn_tx = spawn_tx
        self.spawn_ty = spawn_ty
        self.memory_revealed = bool(self.room_config.get("memory_path"))
        if self.room_config.get("mode") == "camera_hall":
            self._build_camera()

    # ----------------------------------------------------------
    # MAIN LOOP — called every 16ms
    # ----------------------------------------------------------
    def update(self):
        if not self.canvas.winfo_exists():
            return
        if not STATE["transitioning"] and self.player:
            # Show guide if pattern is still visible
            if self.memory_revealed:
                self.hud.set_guide("Memorize the pattern...")
            
            moved = self._move()
            if moved:
                STATE["steps"] += 1
                if STATE["steps"] % 20 == 0:
                    db.increment_run_stat(STATE.get("profile_id"), "steps", 20)
            self._update_room_hazards(moved)
            self._interact()
            self._check_door_walk()
            self.hud.update()
            self.hud.raise_all()
            self.canvas.tag_raise(self.player["id"])

        try:
            if self.root.winfo_exists():
                self.root.after(16, self.update)
        except:
            return
    # ----------------------------------------------------------
    # MOVEMENT + COLLISION
    # ----------------------------------------------------------
    def _move(self):
        # Block movement if memory pattern is being shown
        if self.memory_revealed:
            return False
            
        dx, dy = 0.0, 0.0
        if "w" in self.keys or "up"    in self.keys:
            dy -= 1; STATE["player_dir"] = "up"
        if "s" in self.keys or "down"  in self.keys:
            dy += 1; STATE["player_dir"] = "down"
        if "a" in self.keys or "left"  in self.keys:
            dx -= 1; STATE["player_dir"] = "left"
        if "d" in self.keys or "right" in self.keys:
            dx += 1; STATE["player_dir"] = "right"

        mag = math.hypot(dx, dy)
        if not mag:
            self._update_sprite()
            return False

        dx = dx / mag * SPEED
        dy = dy / mag * SPEED

        # Try X and Y separately so player slides along walls
        self._try_move(dx, 0)
        self._try_move(0, dy)
        self._update_sprite()
        return True

    def _try_move(self, dx, dy):
        p   = self.player
        nx  = p["x"] + dx
        ny  = p["y"] + dy
        ph  = TILE / 2

        for o in self.objects:
            if not o["solid"] or o is p:
                continue
            hw = o.get("half_w", o["half"])
            hh = o.get("half_h", o["half"])
            if (abs(nx - o["x"]) < ph + hw and
                    abs(ny - o["y"]) < ph + hh):
                return   # blocked — don't apply move

        p["x"] = nx
        p["y"] = ny
        self.canvas.coords(p["id"], nx, ny)

    def _update_sprite(self):
        from assets import img
        self.canvas.itemconfig(
            self.player["id"],
            image=img(DIR_IMG[STATE["player_dir"]]))

    # ----------------------------------------------------------
    # INTERACTION (E key)
    # ----------------------------------------------------------
    def _interact(self):
        p = self.player
        closest, best = None, INTERACT_DIST

        for o in self.objects:
            if not o["interactable"]:
                continue
            d = math.hypot(p["x"] - o["x"], p["y"] - o["y"])
            if d < best:
                best, closest = d, o

        if closest:
            self.hud.set_guide("[E]  Interact")
            if "e" in self.keys:
                self.keys.discard("e")
                closest["on_interact"](closest, self.root, self.hud)
        else:
            self.hud.set_guide("")

    # ----------------------------------------------------------
    # DOOR WALK-THROUGH DETECTION
    # Player steps into open door tile → trigger transition
    # ----------------------------------------------------------
    def _check_door_walk(self):
        p = self.player
        for o in self.objects:
            if o["kind"] != "door" or o["door_state"] != "open":
                continue
            # Use original tile position for trigger zone
            tx, ty = o.get("trigger_tx", 0), o.get("trigger_ty", 0)
            door_px = tx * TILE + TILE // 2
            door_py = ty * TILE + TILE // 2
            if (abs(p["x"] - door_px) < TILE * 1.5 and
                    abs(p["y"] - door_py) < TILE * 1.5):
                self.rm.transition(o["leads_to"], o["spawn"])

    def _build_camera(self):
        cam = self.room_config.get("camera", {})
        cx = cam.get("tx", 17) * TILE + TILE // 2
        cy = cam.get("ty", 7) * TILE + TILE // 2
        cone = self.canvas.create_polygon(
            cx, cy, cx - 240, cy - 90, cx - 240, cy + 90,
            fill="#b32323", stipple="gray25", outline="#ff6b6b")
        arm = self.canvas.create_line(cx, cy, cx - 90, cy, fill="#ffdddd", width=4)
        body = self.canvas.create_oval(
            cx - 18, cy - 18, cx + 18, cy + 18,
            fill="#151820", outline="#e4e9f0", width=3)
        lens = self.canvas.create_oval(
            cx - 8, cy - 8, cx + 8, cy + 8,
            fill="#84c5ff", outline="#ffffff")
        label = self.canvas.create_text(
            cx, cy - 34, text="CAMERA", fill="#ffffff",
            font=("Arial", 9, "bold"))
        self.hazard_ids = [cone, arm, body, lens, label]

    def _update_room_hazards(self, moved):
        mode = self.room_config.get("mode")
        if mode == "camera_hall":
            self._update_camera(moved)
        elif mode == "memory_floor":
            self._check_memory_floor()

    def _update_camera(self, moved):
        if len(self.hazard_ids) < 2:
            return
        cam = self.room_config.get("camera", {})
        cx = cam.get("tx", 17) * TILE + TILE // 2
        cy = cam.get("ty", 7) * TILE + TILE // 2
        sweep = math.radians(cam.get("sweep_deg", 70))
        speed = math.radians(cam.get("speed_deg", 1.4))
        center = math.pi
        self.camera_angle += self.camera_dir * speed
        if self.camera_angle > center + sweep:
            self.camera_angle = center + sweep
            self.camera_dir = -1
        elif self.camera_angle < center - sweep:
            self.camera_angle = center - sweep
            self.camera_dir = 1

        reach = cam.get("reach", 620)
        width = math.radians(cam.get("cone_deg", 26))
        p1 = (cx + math.cos(self.camera_angle - width) * reach,
              cy + math.sin(self.camera_angle - width) * reach)
        p2 = (cx + math.cos(self.camera_angle + width) * reach,
              cy + math.sin(self.camera_angle + width) * reach)
        tip = (cx + math.cos(self.camera_angle) * 110,
               cy + math.sin(self.camera_angle) * 110)
        self.canvas.coords(self.hazard_ids[0], cx, cy, p1[0], p1[1], p2[0], p2[1])
        self.canvas.coords(self.hazard_ids[1], cx, cy, tip[0], tip[1])

        if moved and self._camera_sees_player(cx, cy, self.camera_angle, width, reach):
            self.penalize_player("camera")

    def _camera_sees_player(self, cx, cy, angle, width, reach):
        dx = self.player["x"] - cx
        dy = self.player["y"] - cy
        dist = math.hypot(dx, dy)
        if dist > reach or dist < TILE:
            return False
        target = math.atan2(dy, dx)
        diff = math.atan2(math.sin(target - angle), math.cos(target - angle))
        return abs(diff) < width * 0.7

    def _check_memory_floor(self):
        if self.memory_revealed:
            return
        path = set(tuple(p) for p in self.room_config.get("memory_path", []))
        tiles = set(tuple(p) for p in self.room_config.get("memory_tiles", []))
        tx = int(self.player["x"] // TILE)
        ty = int(self.player["y"] // TILE)
        if (tx, ty) in tiles and (tx, ty) not in path:
            self.penalize_player("wrong_tile")

    def penalize_player(self, reason):
        if STATE.get("transitioning") or STATE.get("game_complete"):
            return
        STATE["lives"] -= 1
        STATE["deaths"] += 1
        STATE["room_deaths"] += 1
        db.increment_run_stat(STATE.get("profile_id"), "deaths")
        if reason == "camera":
            STATE["camera_deaths"] += 1
            db.increment_run_stat(STATE.get("profile_id"), "camera_deaths")
            db.record_event(STATE.get("profile_id"), "camera_death",
                            "Moved while the camera was facing the player",
                            STATE["current_room"])
            self.hud.flash(f"Camera spotted you. Lives left: {STATE['lives']}")
        elif reason == "wrong_tile":
            STATE["wrong_tiles"] += 1
            db.increment_run_stat(STATE.get("profile_id"), "wrong_tiles")
            db.record_event(STATE.get("profile_id"), "wrong_tile",
                            "Stepped on a false memory tile",
                            STATE["current_room"])
            self.hud.flash(f"Wrong tile. Lives left: {STATE['lives']}")
        else:
            db.record_event(STATE.get("profile_id"), "life_lost",
                            reason, STATE["current_room"])
            self.hud.flash(f"Life lost. Lives left: {STATE['lives']}")

        if STATE["lives"] <= 0:
            self._reset_run()
            return
        self._reset_player_to_spawn()
        self._persist_state()

    def _reset_player_to_spawn(self):
        self.player["x"] = self.spawn_tx * TILE + TILE // 2
        self.player["y"] = self.spawn_ty * TILE + TILE // 2
        self.canvas.coords(self.player["id"], self.player["x"], self.player["y"])

    def _reset_run(self):
        STATE["lives"] = 5
        STATE["keys"].clear()
        STATE["password_parts"] = []
        STATE["room_puzzles_solved"] = 0
        STATE["total_puzzles_solved"] = 0
        db.record_event(STATE.get("profile_id"), "game_over",
                        "Lives reached zero", STATE["current_room"])
        self.hud.flash("No lives left. Restarting from room 1.", 3000)
        if self.rm:
            self.rm.load("room_1", 2, 7)

    def _persist_state(self):
        db.save_game_state(
            STATE.get("profile_id"),
            STATE.get("current_room", "room_1"),
            100 if STATE.get("game_complete") else 10,
            ",".join(sorted(STATE["keys"])),
            STATE["lives"],
            STATE["password_parts"],
        )

    def finish_game(self):
        if STATE.get("game_complete"):
            return
        STATE["game_complete"] = True
        elapsed = int(time.time() - (STATE.get("game_started_at") or time.time()))
        score = max(1000 + STATE["lives"] * 150 - STATE["deaths"] * 80
                    - STATE["wrong_tiles"] * 30 - elapsed, 100)
        db.complete_game(
            STATE.get("profile_id"),
            score,
            STATE["lives"],
            STATE["deaths"],
            STATE["camera_deaths"],
            STATE["wrong_tiles"],
            STATE["safe_attempts"],
            STATE["rooms_completed"],
            STATE["steps"],
            elapsed,
        )
        self.canvas.create_rectangle(0, 0, 800, 600, fill="#07120d", outline="")
        self.canvas.create_text(
            400, 250, text="ESCAPE COMPLETE",
            fill="#7dffb2", font=("Arial", 34, "bold"))
        self.canvas.create_text(
            400, 310, text=f"Score: {score}   Lives: {STATE['lives']}",
            fill="#dfffea", font=("Arial", 16, "bold"))
        self.canvas.create_text(
            400, 370, text="[  BACK TO DASHBOARD  ]",
            fill="#7dffb2", font=("Arial", 14, "bold"),
            tags=("hud_ui", "hud_back"))
        self.canvas.tag_bind(
            "hud_back", "<Button-1>",
            lambda e: self.return_to_desktop())

    # ----------------------------------------------------------
    # EXIT GAME — available to ALL profiles
    # ----------------------------------------------------------
    def confirm_exit(self):
        if STATE.get("transitioning"):
            return
        if STATE.get("game_complete"):
            self.return_to_desktop()
            return
        if not messagebox.askyesno(
                "Exit Game",
                "Quit the game and return to the desktop?\n"
                "Your progress will be saved."):
            return
        self.exit_to_desktop()

    def return_to_desktop(self):
        self.root.unbind("<Escape>")
        self.root.unbind("<F1>")
        if self.on_exit:
            self.on_exit()

    def exit_to_desktop(self):
        self.root.unbind("<Escape>")
        self.root.unbind("<F1>")
        self._persist_state()
        db.abandon_run(STATE.get("profile_id"),
                       f"Exited mid-game in {STATE.get('current_room')}")
        if self.on_exit:
            self.on_exit()

    # ----------------------------------------------------------
    # ADMIN ABUSE CONTROLS — only reachable by admin profiles
    # ----------------------------------------------------------
    def _admin_log(self, detail):
        db.record_event(STATE.get("profile_id"), "admin_abuse",
                        detail, STATE.get("current_room"))

    def open_admin_panel(self):
        if not STATE.get("is_admin"):
            self.hud.flash("Admin only.", 1500)
            return
        if STATE.get("game_complete"):
            return

        win = tk.Toplevel(self.root)
        win.title("Admin Abuse Controls")
        win.resizable(False, False)
        win.configure(bg="#121212")

        tk.Label(win, text="ADMIN ABUSE CONTROLS",
                 font=("Tahoma", 14, "bold"),
                 bg="#121212", fg="#ff8c00").pack(pady=(14, 4))
        tk.Label(win, text="Cheat tools — admin privileges only",
                 font=("Tahoma", 9), bg="#121212",
                 fg="#888888").pack(pady=(0, 10))

        def _btn(text, cmd):
            tk.Button(win, text=text, command=cmd,
                      font=("Tahoma", 10, "bold"),
                      bg="#1a1a1a", fg="#f5f5f5",
                      activebackground="#404040",
                      activeforeground="#ff8c00",
                      relief="flat", bd=0, cursor="hand2",
                      width=30).pack(pady=3)

        _btn("+1 Life", self.admin_add_life)
        _btn("-1 Life (Kill)", self.admin_remove_life)
        _btn("Skip to Next Room", self.admin_skip_room)
        _btn("Give All Room Keys", self.admin_give_keys)
        _btn("Give Final Password Part (RICH)", self.admin_give_password)
        _btn("Win Game (Finish)", self.admin_win)
        _btn("View All Players' Gameplay Data", self.admin_view_runs)
        _btn("Exit Game", self.confirm_exit)

    def admin_add_life(self):
        STATE["lives"] += 1
        self._admin_log("Admin +1 life")
        self._persist_state()
        self.hud.flash(f"Admin: +1 life  (now {STATE['lives']})")

    def admin_remove_life(self):
        self._admin_log("Admin removed a life")
        self.penalize_player("admin")

    def admin_skip_room(self):
        cur = STATE.get("current_room")
        if cur in ROOM_ORDER and cur != ROOM_ORDER[-1]:
            nxt = ROOM_ORDER[ROOM_ORDER.index(cur) + 1]
            self._admin_log(f"Admin skipped to {nxt}")
            self.hud.flash(f"Admin: skipping to {nxt.replace('_', ' ').title()}")
            if self.rm:
                self.rm.transition(nxt, (2, 7))
        else:
            self.hud.flash("Admin: already in the final room.")

    def admin_give_keys(self):
        for key_id in ("room1_exit_key", "room2_exit_key"):
            STATE["keys"].add(key_id)
        self._admin_log("Admin granted all room keys")
        self._persist_state()
        self.hud.flash("Admin: all room keys granted!")

    def admin_give_password(self):
        if self.rm:
            self.rm.add_password_part("RICH", self.hud)
        else:
            if "RICH" not in STATE["password_parts"]:
                STATE["password_parts"].append("RICH")
        self._admin_log("Admin granted final password part")

    def admin_win(self):
        self._admin_log("Admin force-finished the game")
        self.finish_game()

    def admin_view_runs(self):
        try:
            from desktop import show_runs_table
        except ImportError:
            self.hud.flash("Could not open data table.", 2000)
            return
        show_runs_table(self.root)
