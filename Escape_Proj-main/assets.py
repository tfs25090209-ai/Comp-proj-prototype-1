# assets.py
import tkinter as tk

_cache = {}
_tile_size = 40


def load_all(tile_size):
    global _tile_size
    _tile_size = tile_size
    for key in (
        "player_up", "player_down", "player_left", "player_right",
        "door_closed", "door_open", "computer",
    ):
        _cache[(key, tile_size)] = _draw_asset(key, tile_size)
        _cache[key] = _cache[(key, tile_size)]


def make_photo(key, pixel_size):
    cache_key = (key, int(pixel_size))
    if cache_key not in _cache:
        _cache[cache_key] = _draw_asset(key, int(pixel_size))
    return _cache[cache_key]


def load_bg(key, w, h):
    cache_key = (key, int(w), int(h))
    if cache_key not in _cache:
        _cache[cache_key] = _draw_background(key, int(w), int(h))
    return _cache[cache_key]


def img(key):
    if key not in _cache:
        _cache[key] = _draw_asset(key, _tile_size)
    return _cache[key]


def _put(photo, color, x1, y1, x2, y2):
    photo.put(color, to=(max(0, x1), max(0, y1), max(0, x2), max(0, y2)))


def _draw_asset(key, size):
    photo = tk.PhotoImage(width=size, height=size)

    if key.startswith("player"):
        _draw_player(photo, key, size)
    elif key == "door_closed":
        _draw_door(photo, size, open_state=False)
    elif key == "door_open":
        _draw_door(photo, size, open_state=True)
    elif key == "computer":
        _draw_computer(photo, size)
    else:
        _put(photo, "#8b9bb0", 2, 2, size - 2, size - 2)
    return photo


def _draw_player(photo, key, s):
    body = "#40b8ff"
    shade = "#0b5f9c"
    face = "#f3d6b5"
    _put(photo, shade, s // 4, s // 3, s * 3 // 4, s * 9 // 10)
    _put(photo, body, s // 4 + 2, s // 3, s * 3 // 4 - 2, s * 4 // 5)
    _put(photo, face, s // 3, s // 10, s * 2 // 3, s // 3 + 2)
    _put(photo, "#1f2937", s // 3, s // 10, s * 2 // 3, s // 5)

    if key == "player_up":
        _put(photo, "#dff7ff", s // 2 - 3, s // 8, s // 2 + 3, s // 5)
    elif key == "player_left":
        _put(photo, "#dff7ff", s // 3, s // 5, s // 3 + 4, s // 4)
    elif key == "player_right":
        _put(photo, "#dff7ff", s * 2 // 3 - 4, s // 5, s * 2 // 3, s // 4)
    else:
        _put(photo, "#dff7ff", s // 2 - 7, s // 4, s // 2 - 3, s // 3)
        _put(photo, "#dff7ff", s // 2 + 3, s // 4, s // 2 + 7, s // 3)


def _draw_door(photo, s, open_state):
    if open_state:
        _put(photo, "#111827", s // 5, s // 12, s * 4 // 5, s * 11 // 12)
        _put(photo, "#3d2416", s // 5, s // 12, s // 3, s * 11 // 12)
        _put(photo, "#f7d774", s // 5, s // 12, s * 4 // 5, s // 12 + 3)
    else:
        _put(photo, "#5a321d", s // 5, s // 12, s * 4 // 5, s * 11 // 12)
        _put(photo, "#8a552f", s // 5 + 4, s // 12 + 4, s * 4 // 5 - 4, s * 11 // 12 - 4)
        _put(photo, "#f7d774", s * 2 // 3, s // 2, s * 2 // 3 + 5, s // 2 + 5)


def _draw_computer(photo, s):
    _put(photo, "#202938", s // 8, s // 6, s * 7 // 8, s * 2 // 3)
    _put(photo, "#78d7ff", s // 6, s // 5, s * 5 // 6, s * 3 // 5)
    _put(photo, "#111827", s // 3, s * 2 // 3, s * 2 // 3, s * 3 // 4)
    _put(photo, "#d7dee9", s // 5, s * 3 // 4, s * 4 // 5, s * 5 // 6)


def _draw_background(key, w, h):
    photo = tk.PhotoImage(width=w, height=h)
    if key == "bg_lab":
        top, bottom = (18, 24, 35), (39, 51, 70)
        floor = "#222834"
    else:
        top, bottom = (42, 18, 24), (83, 29, 35)
        floor = "#1d2028"

    for y in range(h):
        t = y / max(1, h - 1)
        r = int(top[0] + (bottom[0] - top[0]) * t)
        g = int(top[1] + (bottom[1] - top[1]) * t)
        b = int(top[2] + (bottom[2] - top[2]) * t)
        photo.put(f"#{r:02x}{g:02x}{b:02x}", to=(0, y, w, y + 1))

    horizon = int(h * 0.62)
    _put(photo, floor, 0, horizon, w, h)
    for x in range(0, w, 80):
        _put(photo, "#2f3745", x, horizon, x + 2, h)
    for y in range(horizon, h, 45):
        _put(photo, "#303847", 0, y, w, y + 2)
    return photo
