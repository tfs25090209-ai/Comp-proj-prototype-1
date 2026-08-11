# db.py
# ---------------------------------------------------------------
# MySQL backend for the Escape Room app.
# Connection settings live in DB_CONFIG below — update these to
# match your local MySQL server.
# ---------------------------------------------------------------

import json
import mysql.connector
from datetime import datetime

# ---------------------------------------------------------------
# CONNECTION SETTINGS
# ---------------------------------------------------------------
DB_CONFIG = {
    "host": "127.0.0.1",
    "port": 3306,
    "user": "root",
    "password": "root",
    "database": "escape_room",
    # The C extension in some mysql-connector builds crashes on
    # Windows; use_pure=True forces the stable pure-Python driver.
    "use_pure": True,
}

ADMIN_USERNAME = "ADMIN"
ADMIN_PASSWORD = "12345"
RESET_VERSION = "2026-07-two-room-rework"


def _connect(database=True):
    cfg = dict(DB_CONFIG)
    if not database:
        cfg.pop("database", None)
    conn = mysql.connector.connect(**cfg)
    conn.autocommit = False
    return conn


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def init_db():
    """Create the MySQL database, tables, and seed the admin account."""
    # 1) Ensure the database itself exists (connect without a schema)
    conn = _connect(database=False)
    cur = conn.cursor()
    cur.execute(
        "CREATE DATABASE IF NOT EXISTS escape_room "
        "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
    )
    conn.commit()
    conn.close()

    # 2) Create tables inside escape_room
    conn = _connect()
    cur = conn.cursor(dictionary=True)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS meta (
            `key` VARCHAR(64) PRIMARY KEY,
            value VARCHAR(255) NOT NULL
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS profiles (
            id            INT AUTO_INCREMENT PRIMARY KEY,
            username      VARCHAR(64) NOT NULL UNIQUE,
            password_hash VARCHAR(128) NOT NULL,
            is_admin      TINYINT NOT NULL DEFAULT 0,
            created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS game_state (
            profile_id     INT PRIMARY KEY,
            current_room   VARCHAR(32) NOT NULL DEFAULT 'room_1',
            progress_pct   INT NOT NULL DEFAULT 0,
            keys_held      VARCHAR(64) NOT NULL DEFAULT '',
            lives          INT NOT NULL DEFAULT 5,
            password_parts VARCHAR(255) NOT NULL DEFAULT '[]',
            updated_at     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (profile_id) REFERENCES profiles(id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS game_runs (
            id              INT AUTO_INCREMENT PRIMARY KEY,
            profile_id      INT NOT NULL,
            started_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            finished_at     DATETIME,
            status          VARCHAR(16) NOT NULL DEFAULT 'active',
            score           INT NOT NULL DEFAULT 0,
            lives_remaining INT NOT NULL DEFAULT 5,
            deaths          INT NOT NULL DEFAULT 0,
            camera_deaths   INT NOT NULL DEFAULT 0,
            wrong_tiles     INT NOT NULL DEFAULT 0,
            safe_attempts   INT NOT NULL DEFAULT 0,
            rooms_completed INT NOT NULL DEFAULT 0,
            steps           INT NOT NULL DEFAULT 0,
            total_seconds   INT NOT NULL DEFAULT 0,
            FOREIGN KEY (profile_id) REFERENCES profiles(id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS game_events (
            id         INT AUTO_INCREMENT PRIMARY KEY,
            run_id     INT,
            profile_id INT NOT NULL,
            room       VARCHAR(32),
            event_type VARCHAR(64) NOT NULL,
            detail     VARCHAR(512),
            created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (run_id) REFERENCES game_runs(id) ON DELETE SET NULL,
            FOREIGN KEY (profile_id) REFERENCES profiles(id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """)

    cur.execute("SELECT value FROM meta WHERE `key` = 'reset_version'")
    row = cur.fetchone()
    if not row or row["value"] != RESET_VERSION:
        cur.execute("DELETE FROM game_events")
        cur.execute("DELETE FROM game_runs")
        cur.execute("DELETE FROM game_state")
        cur.execute("DELETE FROM profiles")
        cur.execute("""
            INSERT INTO profiles (username, password_hash, is_admin)
            VALUES (%s, %s, 1)
        """, (ADMIN_USERNAME, ADMIN_PASSWORD))
        admin_id = cur.lastrowid
        cur.execute("INSERT INTO game_state (profile_id) VALUES (%s)",
                    (admin_id,))
        cur.execute("""
            INSERT INTO meta (`key`, value) VALUES ('reset_version', %s)
            AS new ON DUPLICATE KEY UPDATE value = new.value
        """, (RESET_VERSION,))
    else:
        cur.execute("""
            INSERT INTO profiles (username, password_hash, is_admin)
            VALUES (%s, %s, 1)
            AS new ON DUPLICATE KEY UPDATE
                password_hash = new.password_hash,
                is_admin = 1
        """, (ADMIN_USERNAME, ADMIN_PASSWORD))
        cur.execute(
            "SELECT id FROM profiles WHERE username = %s",
            (ADMIN_USERNAME,))
        admin_row = cur.fetchone()
        admin_id = admin_row["id"] if admin_row else None
        if admin_id:
            cur.execute("""
                INSERT IGNORE INTO game_state (profile_id) VALUES (%s)
            """, (admin_id,))

    conn.commit()
    conn.close()
    print("Database initialised successfully.")


def get_all_profiles():
    conn = _connect()
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT id, username, is_admin
        FROM profiles
        ORDER BY is_admin DESC, username
    """)
    rows = cur.fetchall()
    conn.close()
    return [(r["id"], r["username"], r["is_admin"]) for r in rows]


def create_profile(username, password):
    try:
        conn = _connect()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO profiles (username, password_hash, is_admin)
            VALUES (%s, %s, 0)
        """, (username, password))
        profile_id = cur.lastrowid
        cur.execute("INSERT INTO game_state (profile_id) VALUES (%s)",
                    (profile_id,))
        conn.commit()
        conn.close()
        return True, profile_id
    except mysql.connector.errors.IntegrityError:
        return False, "Username already taken."
    except mysql.connector.Error as e:
        return False, str(e)


def verify_login(username, password):
    conn = _connect()
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT id, is_admin
        FROM profiles
        WHERE username = %s AND password_hash = %s
    """, (username, password))
    row = cur.fetchone()
    conn.close()
    if row:
        return True, row["id"], row["is_admin"]
    return False, None, None


def get_profile(profile_id):
    conn = _connect()
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT id, username, is_admin, created_at
        FROM profiles
        WHERE id = %s
    """, (profile_id,))
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None


def is_admin(profile_id):
    if not profile_id:
        return False
    conn = _connect()
    cur = conn.cursor(dictionary=True)
    cur.execute(
        "SELECT is_admin FROM profiles WHERE id = %s", (profile_id,))
    row = cur.fetchone()
    conn.close()
    return bool(row and row["is_admin"])


def rename_profile(profile_id, new_username):
    new_username = (new_username or "").strip()
    if not new_username:
        return False, "Username cannot be empty."
    if len(new_username) > 20:
        return False, "Username max 20 characters."
    try:
        conn = _connect()
        cur = conn.cursor()
        cur.execute(
            "UPDATE profiles SET username = %s WHERE id = %s",
            (new_username, profile_id))
        conn.commit()
        conn.close()
        return True, None
    except mysql.connector.errors.IntegrityError:
        return False, "Username already taken."
    except mysql.connector.Error as e:
        return False, str(e)


def get_game_state(profile_id):
    conn = _connect()
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT current_room, progress_pct, keys_held, lives, password_parts
        FROM game_state
        WHERE profile_id = %s
    """, (profile_id,))
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None


def save_game_state(profile_id, current_room, progress_pct, keys_held,
                    lives=5, password_parts=None):
    parts = password_parts
    if isinstance(parts, (list, tuple, set)):
        parts = json.dumps(list(parts))
    if parts is None:
        parts = "[]"
    conn = _connect()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO game_state
            (profile_id, current_room, progress_pct, keys_held, lives,
             password_parts, updated_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        AS new ON DUPLICATE KEY UPDATE
            current_room = new.current_room,
            progress_pct = GREATEST(game_state.progress_pct,
                                    new.progress_pct),
            keys_held = new.keys_held,
            lives = new.lives,
            password_parts = new.password_parts,
            updated_at = new.updated_at
    """, (profile_id, current_room, progress_pct, keys_held, lives,
          parts, _now()))
    conn.commit()
    conn.close()
    return True


def start_game_session(profile_id):
    conn = _connect()
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT id FROM game_runs
        WHERE profile_id = %s AND status = 'active'
        ORDER BY id DESC LIMIT 1
    """, (profile_id,))
    active = cur.fetchone()
    if active:
        run_id = active["id"]
    else:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO game_runs (profile_id, started_at)
            VALUES (%s, %s)
        """, (profile_id, _now()))
        run_id = cur.lastrowid
    conn.commit()
    conn.close()
    record_event(profile_id, "game_started", "Session opened")
    return run_id


def _active_run_id(conn, profile_id):
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT id FROM game_runs
        WHERE profile_id = %s AND status = 'active'
        ORDER BY id DESC LIMIT 1
    """, (profile_id,))
    row = cur.fetchone()
    return row["id"] if row else None


def record_event(profile_id, event_type, detail="", room=None):
    if not profile_id:
        return
    conn = _connect()
    run_id = _active_run_id(conn, profile_id)
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO game_events (run_id, profile_id, room, event_type,
                                 detail, created_at)
        VALUES (%s, %s, %s, %s, %s, %s)
    """, (run_id, profile_id, room, event_type, detail, _now()))
    conn.commit()
    conn.close()


def increment_run_stat(profile_id, field, amount=1):
    allowed = {
        "deaths", "camera_deaths", "wrong_tiles", "safe_attempts",
        "rooms_completed", "steps"
    }
    if field not in allowed or not profile_id:
        return
    conn = _connect()
    run_id = _active_run_id(conn, profile_id)
    if run_id:
        cur = conn.cursor()
        cur.execute(
            f"UPDATE game_runs SET {field} = {field} + %s WHERE id = %s",
            (amount, run_id)
        )
    conn.commit()
    conn.close()


def complete_game(profile_id, score, lives_remaining, deaths, camera_deaths,
                  wrong_tiles, safe_attempts, rooms_completed, steps,
                  total_seconds):
    conn = _connect()
    run_id = _active_run_id(conn, profile_id)
    if run_id:
        cur = conn.cursor()
        cur.execute("""
            UPDATE game_runs
            SET finished_at = %s, status = 'finished', score = %s,
                lives_remaining = %s, deaths = %s, camera_deaths = %s,
                wrong_tiles = %s, safe_attempts = %s, rooms_completed = %s,
                steps = %s, total_seconds = %s
            WHERE id = %s
        """, (_now(), score, lives_remaining, deaths, camera_deaths,
              wrong_tiles, safe_attempts, rooms_completed, steps,
              total_seconds, run_id))
    conn.commit()
    conn.close()
    save_game_state(profile_id, "complete", 100, "", lives_remaining,
                    ["CO", "IN"])
    record_event(profile_id, "game_finished", f"Finished with score {score}")


def abandon_run(profile_id, reason="exited mid-game"):
    """Mark the current active run as abandoned (player quit early)."""
    if not profile_id:
        return
    conn = _connect()
    run_id = _active_run_id(conn, profile_id)
    if run_id:
        cur = conn.cursor()
        cur.execute("""
            UPDATE game_runs
            SET finished_at = %s, status = 'abandoned'
            WHERE id = %s
        """, (_now(), run_id))
    conn.commit()
    conn.close()
    record_event(profile_id, "game_exited", reason, "desktop")


def get_all_runs(limit=200):
    """All gameplay runs across every profile — admin table data."""
    conn = _connect()
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT r.id, p.username, r.started_at, r.finished_at, r.status,
               r.score, r.lives_remaining, r.deaths, r.camera_deaths,
               r.wrong_tiles, r.safe_attempts, r.rooms_completed, r.steps,
               r.total_seconds
        FROM game_runs r
        JOIN profiles p ON p.id = r.profile_id
        ORDER BY r.id DESC
        LIMIT %s
    """, (limit,))
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_leaderboard():
    conn = _connect()
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT
            p.id,
            p.username,
            p.is_admin,
            p.created_at,
            COALESCE(MAX(r.score), 0) AS best_score,
            COALESCE(gs.progress_pct, 0) AS progress_pct,
            COALESCE(MIN(CASE WHEN r.status = 'finished'
                              THEN r.total_seconds END), 0) AS best_time,
            COALESCE(SUM(r.deaths), 0) AS deaths,
            COALESCE(COUNT(CASE WHEN r.status = 'finished' THEN 1 END),
                     0) AS wins,
            COALESCE(MAX(r.started_at), 'Never') AS last_login
        FROM profiles p
        LEFT JOIN game_state gs ON gs.profile_id = p.id
        LEFT JOIN game_runs r ON r.profile_id = p.id
        GROUP BY p.id
        ORDER BY best_score DESC, progress_pct DESC, deaths ASC, p.username
    """)
    rows = cur.fetchall()
    conn.close()
    ranked = []
    for idx, row in enumerate(rows, start=1):
        d = dict(row)
        d["rank"] = idx
        ranked.append(d)
    return ranked


def get_user_dashboard(profile_id):
    conn = _connect()
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT id, username, is_admin, created_at FROM profiles WHERE id = %s
    """, (profile_id,))
    profile = cur.fetchone()
    cur.execute("""
        SELECT current_room, progress_pct, lives, password_parts, updated_at
        FROM game_state WHERE profile_id = %s
    """, (profile_id,))
    state = cur.fetchone()
    cur.execute("""
        SELECT
            COALESCE(MAX(score), 0) AS best_score,
            COALESCE(SUM(deaths), 0) AS deaths,
            COALESCE(SUM(camera_deaths), 0) AS camera_deaths,
            COALESCE(SUM(wrong_tiles), 0) AS wrong_tiles,
            COALESCE(SUM(safe_attempts), 0) AS safe_attempts,
            COALESCE(COUNT(CASE WHEN status = 'finished' THEN 1 END),
                     0) AS wins,
            COALESCE(MAX(rooms_completed), 0) AS rooms_completed
        FROM game_runs WHERE profile_id = %s
    """, (profile_id,))
    totals = cur.fetchone()
    cur.execute("""
        SELECT room, event_type, detail, created_at
        FROM game_events
        WHERE profile_id = %s
        ORDER BY id DESC
        LIMIT 12
    """, (profile_id,))
    events = cur.fetchall()
    conn.close()

    leaderboard = get_leaderboard()
    rank = next((r["rank"] for r in leaderboard if r["id"] == profile_id),
                "-")
    return {
        "profile": dict(profile) if profile else {},
        "state": dict(state) if state else {},
        "totals": dict(totals) if totals else {},
        "events": [dict(e) for e in events],
        "rank": rank,
        "leaderboard_size": len(leaderboard),
    }


def get_admin_dashboard():
    return {
        "leaderboard": get_leaderboard(),
    }


if __name__ == "__main__":
    init_db()
    print(get_all_profiles())
