# Escape Room Project

Two-room escape game with local accounts, ranking, admin dashboard, gameplay
history, and a final dice exit challenge.

## Requirements

- Python 3.13 with `mysql-connector-python` installed:

```bash
pip install mysql-connector-python
```

- A local MySQL 8 server running on `127.0.0.1:3306`.

## Run

```bash
python main.py
```

The app stores all data in a MySQL database named `escape_room` (created
automatically on first launch). Connection settings live in `DB_CONFIG` at the
top of `db.py` — edit `user` / `password` to match your MySQL credentials.

If you get a "Could not connect to MySQL" error, make sure the MySQL service is
running (e.g. `Get-Service MySQL80`) and that the credentials in `db.py` are
correct.

## Admin Login

- Username: `ADMIN`
- Password: `12345`

The first launch after this version resets old sample data and keeps only the
admin account. New users can be created from the login screen.

## Game Flow

1. Room 1: camera hallway. Move only when the rotating camera is not facing
   the player. The coin safe gives password half `CO`.
2. Room 2: memory floor. The safe path is shown for 10 seconds, then the room
   goes dark. A wrong tile costs one life. The towel safe gives password half
   `IN`.
3. Final door: enter `COIN`, win the dice game, and finish the escape.
