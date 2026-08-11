# login_screen.py
# ---------------------------------------------------------------
# Windows XP-style login screen.
# Left/right arrows traverse profiles.
# Click a profile → password entry appears below.
# Admin profile is always present (password: 12345).
# New users can create a profile from the + card.
# ---------------------------------------------------------------

import tkinter as tk
from tkinter import font as tkfont
import db

# ---------------------------------------------------------------
# COLOUR PALETTE — Black and Orange Theme
# ---------------------------------------------------------------
C = {
    "sky_top":    "#0a0a0a",   # deep black
    "sky_bot":    "#1a1a1a",   # dark gray-black
    "panel":      "#121212",   # panel black
    "panel_dark": "#0d0d0d",
    "white":      "#ffffff",
    "off_white":  "#f5f5f5",
    "text_dark":  "#1a1a1a",
    "text_light": "#ffffff",
    "text_dim":   "#888888",
    "accent":     "#ff8c00",   # vibrant orange
    "accent_dark": "#cc7000",
    "green":      "#ff9933",   # orange for success
    "green_dim":  "#dd7700",
    "red":        "#ff4444",
    "card_bg":    "#1a1a1a",
    "card_hl":    "#2d2d2d",
    "input_bg":   "#f5f5f5",
    "shadow":     "#000000",
}

FONT_TITLE  = ("Tahoma", 32, "bold")
FONT_NAME   = ("Tahoma", 15, "bold")
FONT_SMALL  = ("Tahoma", 10)
FONT_TINY   = ("Tahoma", 9)
FONT_INPUT  = ("Tahoma", 12)
FONT_MONO   = ("Courier New", 11)

W, H = 960, 620

RUNNING = True

class LoginScreen:
    def __init__(self, root, on_login):
        """
        on_login(profile_id, username, is_admin) called on successful login.
        """
        self.root     = root
        self.on_login = on_login
        self.profiles = []   # [(id, username, is_admin), ...]
        self.index    = 0    # current profile index shown

        self._build_ui()
        self._load_profiles()

    # ----------------------------------------------------------
    # UI CONSTRUCTION
    # ----------------------------------------------------------
    def _build_ui(self):
        self.root.configure(bg=C["sky_top"])
        self.root.geometry(f"{W}x{H}")
        self.root.resizable(False, False)
        self.root.title("Welcome")

        # Main canvas — everything drawn here
        self.cv = tk.Canvas(self.root, width=W, height=H,
                            highlightthickness=0, bg=C["sky_top"])
        self.cv.pack()

        # Enhanced gradient sky background with more steps for smoother look
        steps = 60
        for i in range(steps):
            t   = i / steps
            # Create a richer gradient from black to dark orange
            r   = int(0x0a + t * (0x2d - 0x0a))
            g   = int(0x0a + t * (0x1a - 0x0a))
            b   = int(0x0a + t * (0x0d - 0x0a))
            col = f"#{r:02x}{g:02x}{b:02x}"
            y0  = int(i * H / steps)
            y1  = int((i + 1) * H / steps)
            self.cv.create_rectangle(0, y0, W, y1, fill=col, outline="")

        # Decorative elements for visual interest
        self.cv.create_rectangle(0, 0, W, 2, fill=C["accent"], outline="")
        
        # Top bar with enhanced design
        self.cv.create_rectangle(0, 0, W, 62, fill=C["panel_dark"], outline="")
        self.cv.create_rectangle(0, 60, W, 65, fill=C["accent"], outline="")
        
        # Main title with larger font for more impact
        self.cv.create_text(W // 2, 31, text="ESCAPE ROOM",
                            font=("Tahoma", 32, "bold"), fill=C["accent"])
        self.cv.create_text(W // 2, 50, text="Player Portal",
                            font=("Tahoma", 12), fill=C["text_dim"])

        # Bottom bar with enhanced styling
        self.cv.create_rectangle(0, H - 60, W, H,
                                 fill=C["panel_dark"], outline="")
        self.cv.create_rectangle(0, H - 62, W, H - 59,
                                 fill=C["accent"], outline="")
        self.cv.create_text(W // 2, H - 30,
                            text="← Navigate with arrow keys  •  Press ENTER to login →",
                            font=("Tahoma", 9), fill=C["text_dim"])

        # Instruction text with better styling
        self.cv.create_text(W // 2, 100,
                            text="Select your account",
                            font=("Tahoma", 14, "bold"), fill=C["off_white"])
        self.cv.create_text(W // 2, 120,
                            text="Use ◀ and ▶ or arrow keys to browse",
                            font=("Tahoma", 9), fill=C["text_dim"])

        # Left arrow button with enhanced styling
        self.btn_left = self.cv.create_text(
            52, H // 2 - 20, text="◀", font=("Tahoma", 48, "bold"),
            fill=C["accent"], tags="arrow_left")
        self.cv.tag_bind("arrow_left", "<Button-1>",
                         lambda e: self._shift(-1))
        self.cv.tag_bind("arrow_left", "<Enter>",
                         lambda e: self.cv.itemconfig(
                             self.btn_left, fill=C["green"]))
        self.cv.tag_bind("arrow_left", "<Leave>",
                         lambda e: self.cv.itemconfig(
                             self.btn_left, fill=C["accent"]))

        # Right arrow button with enhanced styling
        self.btn_right = self.cv.create_text(
            W - 52, H // 2 - 20, text="▶", font=("Tahoma", 48, "bold"),
            fill=C["accent"], tags="arrow_right")
        self.cv.tag_bind("arrow_right", "<Button-1>",
                         lambda e: self._shift(1))
        self.cv.tag_bind("arrow_right", "<Enter>",
                         lambda e: self.cv.itemconfig(
                             self.btn_right, fill=C["green"]))
        self.cv.tag_bind("arrow_right", "<Leave>",
                         lambda e: self.cv.itemconfig(
                             self.btn_right, fill=C["accent"]))

        # Keyboard navigation
        self.root.bind("<Left>",  lambda e: self._shift(-1))
        self.root.bind("<Right>", lambda e: self._shift(1))
        self.root.bind("<Return>", lambda e: self._try_login())

        # Profile card frame (centre of screen)
        # All card content is drawn into this sub-canvas
        card_w, card_h = 340, 380
        cx = (W - card_w) // 2
        cy = 140
        self.card_cv = tk.Canvas(self.cv, width=card_w, height=card_h,
                                  bg=C["card_bg"], highlightthickness=3,
                                  highlightbackground=C["accent"])
        self.card_win = self.cv.create_window(
            W // 2, cy + card_h // 2,
            window=self.card_cv, width=card_w, height=card_h)

        self._build_card()

        # Error / status message
       # Error / status message
        self.msg_var = tk.StringVar(value="")

        self.msg_id = self.cv.create_text(
            W // 2,
            cy + card_h + 30,
            text="",
            font=FONT_SMALL,
            fill=C["red"],
            tags="msg_text"
        )

    def _build_card(self):
        """Build the interior of the profile card."""
        self.card_cv.delete("all")
        cw, ch = 340, 380

        # Card background gradient effect (black to dark with orange tint)
        for i in range(5):
            shade = int(0x1a - i * 0x02)
            color = f"#{shade:02x}{shade - 0x04:02x}{shade - 0x08:02x}"
            self.card_cv.create_rectangle(0, i*ch//5, cw, (i+1)*ch//5,
                                           fill=color, outline="")

        # Enhanced avatar circle background with glow effect
        self.card_cv.create_oval(90, 25, 230, 165,
                                  fill=C["card_hl"],
                                  outline=C["accent"], width=4)
        self.card_cv.create_oval(92, 27, 228, 163,
                                  fill=C["panel_dark"],
                                  outline=C["accent"], width=2)

        # Avatar letter / placeholder — updated by _refresh_card
        self.avatar_text = self.card_cv.create_text(
            160, 95, text="?", font=("Tahoma", 56, "bold"),
            fill=C["accent"])

        # Admin lock icon placeholder
        self.lock_icon = self.card_cv.create_text(
            210, 145, text="", font=("Tahoma", 20),
            fill=C["green"])

        # Profile name with better styling
        self.name_text = self.card_cv.create_text(
            160, 182, text="",
            font=("Tahoma", 15, "bold"), fill=C["off_white"])

        # Decorative divider
        self.card_cv.create_line(30, 210, 310, 210,
                                  fill=C["card_hl"], width=2)

        # Password label
        self.pw_label = self.card_cv.create_text(
            50, 235, text="Password",
            font=("Tahoma", 10, "bold"), fill=C["text_dim"], anchor="w")

        # Password entry widget (inside card canvas) with better styling
        self.pw_var = tk.StringVar()
        self.pw_entry = tk.Entry(self.card_cv,
                                  textvariable=self.pw_var,
                                  font=("Tahoma", 12),
                                  show="●",
                                  bg="#f0f4fa",
                                  fg=C["text_dark"],
                                  insertbackground=C["accent"],
                                  relief="solid",
                                  bd=1,
                                  width=20)
        self.pw_entry_window = self.card_cv.create_window(160, 260, window=self.pw_entry,
                                    height=30)
        self.pw_entry.bind("<Return>", lambda e: self._try_login())

        # Login button with enhanced styling
        self.login_btn = tk.Button(self.card_cv,
                                    text="Log In  →",
                                    font=("Tahoma", 12, "bold"),
                                    bg="#2d2d2d", fg=C["green"],
                                    activebackground="#404040",
                                    activeforeground=C["accent"],
                                    relief="flat", bd=0,
                                    cursor="hand2",
                                    command=self._try_login)
        self.login_btn_window = self.card_cv.create_window(160, 310, window=self.login_btn,
                                    width=180, height=38)

        # "New profile" button — shown on the + card
        self.new_btn = tk.Button(self.card_cv,
                                  text="+ Create Profile",
                                  font=("Tahoma", 12, "bold"),
                                  bg="#2d2d2d", fg=C["accent"],
                                  activebackground="#404040",
                                  activeforeground=C["green"],
                                  relief="flat", bd=0,
                                  cursor="hand2",
                                  command=self._show_create_dialog)
        self.new_btn_window = self.card_cv.create_window(160, 310, window=self.new_btn,
                                    width=180, height=38)

        # Profile dots (navigation indicator)
        self.dots_frame = tk.Frame(self.card_cv, bg=C["card_bg"])
        self.card_cv.create_window(160, 355, window=self.dots_frame)


    # ----------------------------------------------------------
    # DATA
    # ----------------------------------------------------------
    def _load_profiles(self):
        """Fetch profiles from DB and add the + (new profile) card at end."""
        rows = db.get_all_profiles()
        # Each entry: (id, username, is_admin)
        # Append a sentinel for the "new profile" card
        self.profiles = list(rows) + [(-1, "+", 0)]
        self.index    = 0
        self._refresh_card()

    def _shift(self, direction):
        if not self.profiles:
            return
        self.index = (self.index + direction) % len(self.profiles)
        self.pw_var.set("")  # Clear password
        self.cv.itemconfig(self.msg_id, text="")  # Clear error message
        self._refresh_card()
        # Ensure password entry is visible and focused if we're on a normal profile
        pid, uname, is_admin = self.profiles[self.index]
        if pid != -1:
            self.root.after(100, lambda: self.pw_entry.focus())

    # ----------------------------------------------------------
    # CARD RENDERING
    # ----------------------------------------------------------
    def _refresh_card(self):
        if not self.profiles:
            return
        pid, uname, is_admin = self.profiles[self.index]
        is_new = (pid == -1)

        # Avatar letter
        letter  = "+" if is_new else uname[0].upper()
        av_col  = C["accent"] if is_admin else (
                  C["text_dim"] if is_new else C["white"])
        self.card_cv.itemconfig(self.avatar_text,
                                 text=letter, fill=av_col)

        # Lock icon
        self.card_cv.itemconfig(
            self.lock_icon,
            text="🔒" if is_admin else "")

        # Name
        display = "ADMIN" if is_admin else ("New Profile" if is_new else uname)
        self.card_cv.itemconfig(self.name_text, text=display)

        # Show/hide password entry vs create button
        if is_new:
            # Hide password elements by moving them off-screen
            self.card_cv.coords(self.pw_entry_window, -1000, -1000)
            self.card_cv.coords(self.login_btn_window, -1000, -1000)
            self.card_cv.coords(self.new_btn_window, 160, 310)
            self.card_cv.itemconfig(self.pw_label, text="")
        else:
            # Show password elements
            self.card_cv.coords(self.pw_entry_window, 160, 260)
            self.card_cv.coords(self.login_btn_window, 160, 310)
            self.card_cv.coords(self.new_btn_window, -1000, -1000)
            self.card_cv.itemconfig(self.pw_label, text="Password")
            self.pw_entry.focus()

        # Navigation dots
        for widget in self.dots_frame.winfo_children():
            widget.destroy()
        for i, _ in enumerate(self.profiles):
            col = C["white"] if i == self.index else C["panel_dark"]
            tk.Label(self.dots_frame, text="●",
                     font=("Tahoma", 8),
                     fg=col, bg=C["card_bg"]).pack(side=tk.LEFT, padx=2)

    # ----------------------------------------------------------
    # LOGIN
    # ----------------------------------------------------------
    def _try_login(self):
        if not self.profiles:
            return
        pid, uname, is_admin = self.profiles[self.index]
        if pid == -1:
            return   # new profile card — login button hidden

        password = self.pw_var.get()
        if not password:
            self._show_msg("Please enter a password.", C["red"])
            return

        ok, profile_id, admin_flag = db.verify_login(uname, password)
        if ok:
            self.root.unbind("<Left>")
            self.root.unbind("<Right>")
            self.root.unbind("<Return>")
            self.on_login(profile_id, uname, bool(admin_flag))
        else:
            self._show_msg("Incorrect password. Try again.", C["red"])
            self.pw_var.set("")
            self.pw_entry.focus()
    def safe_login(self, profile_id, uname, admin_flag):
        if self.root.winfo_exists():
            self.on_login(profile_id, uname, bool(admin_flag))

    def _show_msg(self, text, colour=None):
        if self.cv.winfo_exists():
            self.cv.itemconfig(self.msg_id, text=text)

        if colour:
            self.cv.itemconfig(self.msg_id, fill=colour)

    # ----------------------------------------------------------
    # CREATE PROFILE DIALOG
    # ----------------------------------------------------------
    def _show_create_dialog(self):
        dlg = tk.Toplevel(self.root)
        dlg.title("Create Profile")
        dlg.geometry("340x240")
        dlg.resizable(False, False)
        dlg.configure(bg=C["panel_dark"])
        dlg.grab_set()
        dlg.transient(self.root)

        tk.Label(dlg, text="Create New Profile",
                 font=("Tahoma", 14, "bold"),
                 bg=C["panel_dark"], fg=C["white"]).pack(pady=(20, 4))

        tk.Label(dlg, text="Username",
                 font=FONT_TINY, bg=C["panel_dark"],
                 fg=C["text_dim"]).pack()
        uname_var = tk.StringVar()
        uname_entry = tk.Entry(dlg, textvariable=uname_var,
                                font=FONT_INPUT,
                                bg=C["input_bg"], fg=C["text_dark"],
                                relief="flat", width=22)
        uname_entry.pack(pady=(2, 10))
        uname_entry.focus()

        tk.Label(dlg, text="Password",
                 font=FONT_TINY, bg=C["panel_dark"],
                 fg=C["text_dim"]).pack()
        pw_var   = tk.StringVar()
        pw_entry = tk.Entry(dlg, textvariable=pw_var,
                             font=FONT_INPUT, show="●",
                             bg=C["input_bg"], fg=C["text_dark"],
                             relief="flat", width=22)
        pw_entry.pack(pady=(2, 12))

        err_lbl = tk.Label(dlg, text="",
                            font=FONT_TINY, bg=C["panel_dark"],
                            fg=C["red"])
        err_lbl.pack()

        def _submit():
            uname = uname_var.get().strip()
            pw    = pw_var.get().strip()
            if not uname:
                err_lbl.config(text="Username cannot be empty.")
                return
            if len(uname) > 20:
                err_lbl.config(text="Username max 20 characters.")
                return
            if not pw:
                err_lbl.config(text="Password cannot be empty.")
                return
            ok, result = db.create_profile(uname, pw)
            if ok:
                dlg.destroy()
                self._load_profiles()
                # Jump to newly created profile
                for i, (pid, un, _) in enumerate(self.profiles):
                    if un == uname:
                        self.index = i
                        break
                self._refresh_card()
                self._show_msg(f"Profile '{uname}' created!", C["green"])
            else:
                err_lbl.config(text=result)

        pw_entry.bind("<Return>", lambda e: _submit())
        tk.Button(dlg, text="Create Profile",
                  font=("Tahoma", 11, "bold"),
                  bg=C["green"], fg=C["white"],
                  activebackground="#2da03a",
                  relief="flat", bd=0, cursor="hand2",
                  command=_submit).pack(pady=(4, 0),
                                        ipadx=12, ipady=6)


# ---------------------------------------------------------------
# Standalone test
# ---------------------------------------------------------------
if __name__ == "__main__":
    db.init_db()
    root = tk.Tk()

    def on_login(profile_id, username, is_admin):
        print(f"Logged in: {username}  admin={is_admin}  id={profile_id}")
        root.destroy()

    LoginScreen(root, on_login)
    root.mainloop()
