# hud.py
from game_state import STATE

class HUD:
    def __init__(self, canvas, W, H):
        self.canvas   = canvas
        self.W        = W
        self._job     = None

        self._counter = canvas.create_text(
            10, 10, anchor="nw", text="",
            fill="yellow", font=("Courier", 13, "bold"))

        self._guide   = canvas.create_text(
            W // 2, 28, text="",
            fill="white", font=("Arial", 15, "bold"))

        self._msg     = canvas.create_text(
            W // 2, 56, text="",
            fill="tomato", font=("Arial", 13, "bold"))

        # Exit button — clickable, returns to desktop (all profiles)
        self._exit = canvas.create_text(
            W - 12, 12, anchor="ne", text="[ EXIT ]",
            fill="white", font=("Arial", 10, "bold"),
            tags=("hud_ui", "hud_exit"))

        # Admin panel button — only enabled for admin profiles
        self._admin = None

    def enable_admin(self):
        if self._admin is None:
            self._admin = self.canvas.create_text(
                self.W - 12, 34, anchor="ne", text="[ ADMIN PANEL ]",
                fill="#ff8c00", font=("Arial", 10, "bold"),
                tags=("hud_ui", "hud_admin"))

    def flash(self, text, ms=2500):
        self.canvas.itemconfig(self._msg, text=text)
        if self._job:
            self.canvas.after_cancel(self._job)
        self._job = self.canvas.after(
            ms, lambda: self.canvas.itemconfig(self._msg, text=""))

    def set_guide(self, text):
        self.canvas.itemconfig(self._guide, text=text)

    def update(self):
        self.canvas.itemconfig(
            self._counter,
            
            text=(
                f"Lives: {STATE['lives']}  |  "
                f"Parts: {''.join(STATE['password_parts']) or '--'}  |  "
                f"Puzzles: {STATE['room_puzzles_solved']}"
            ))

    def raise_all(self):
        items = [self._counter, self._guide, self._msg, self._exit]
        if self._admin is not None:
            items.append(self._admin)
        for item in items:
            self.canvas.tag_raise(item)
