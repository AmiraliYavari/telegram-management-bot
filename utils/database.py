"""
SQLite database — all schema creation and query helpers live here.
"""

import os
import sqlite3
from config import DB_PATH


def _conn() -> sqlite3.Connection:
    directory = os.path.dirname(DB_PATH)
    if directory:
        os.makedirs(directory, exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


def init_db():
    with _conn() as con:
        con.executescript("""
            CREATE TABLE IF NOT EXISTS warnings (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id     INTEGER NOT NULL,
                user_id     INTEGER NOT NULL,
                reason      TEXT,
                warned_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS messages_log (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id     INTEGER NOT NULL,
                user_id     INTEGER NOT NULL,
                user_name   TEXT,
                username    TEXT,
                sent_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS group_settings (
                chat_id     INTEGER PRIMARY KEY,
                is_open     INTEGER DEFAULT 1,
                filter_links INTEGER DEFAULT 1,
                filter_spam  INTEGER DEFAULT 1,
                language     TEXT DEFAULT 'fa',
                welcome_message TEXT
            );

            CREATE TABLE IF NOT EXISTS user_xp (
                chat_id     INTEGER NOT NULL,
                user_id     INTEGER NOT NULL,
                xp          INTEGER DEFAULT 0,
                level       INTEGER DEFAULT 0,
                last_xp_at  TIMESTAMP,
                PRIMARY KEY (chat_id, user_id)
            );

            CREATE TABLE IF NOT EXISTS wallets (
                chat_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                balance INTEGER NOT NULL DEFAULT 0 CHECK(balance >= 0),
                PRIMARY KEY(chat_id, user_id)
            );
            CREATE TABLE IF NOT EXISTS daily_claims (
                chat_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                claim_date TEXT NOT NULL,
                PRIMARY KEY(chat_id, user_id, claim_date)
            );
            CREATE TABLE IF NOT EXISTS wallet_transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id INTEGER NOT NULL,
                actor_id INTEGER NOT NULL,
                target_user_id INTEGER NOT NULL,
                amount INTEGER NOT NULL CHECK(amount > 0),
                kind TEXT NOT NULL CHECK(kind IN ('daily', 'transfer')),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            CREATE INDEX IF NOT EXISTS idx_wallet_tx_chat_created
                ON wallet_transactions(chat_id, created_at DESC);
            CREATE TRIGGER IF NOT EXISTS wallet_transactions_no_update
                BEFORE UPDATE ON wallet_transactions
                BEGIN SELECT RAISE(ABORT, 'wallet ledger is append-only'); END;
            CREATE TRIGGER IF NOT EXISTS wallet_transactions_no_delete
                BEFORE DELETE ON wallet_transactions
                BEGIN SELECT RAISE(ABORT, 'wallet ledger is append-only'); END;
            CREATE TRIGGER IF NOT EXISTS wallet_transactions_no_update
                BEFORE UPDATE ON wallet_transactions
                BEGIN SELECT RAISE(ABORT, 'wallet ledger is append-only'); END;
            CREATE TRIGGER IF NOT EXISTS wallet_transactions_no_delete
                BEFORE DELETE ON wallet_transactions
                BEGIN SELECT RAISE(ABORT, 'wallet ledger is append-only'); END;

            CREATE TABLE IF NOT EXISTS access_roles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                UNIQUE(chat_id, name)
            );
            CREATE TABLE IF NOT EXISTS role_permissions (
                role_id INTEGER NOT NULL,
                permission TEXT NOT NULL,
                PRIMARY KEY(role_id, permission),
                FOREIGN KEY(role_id) REFERENCES access_roles(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS user_roles (
                chat_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                role_id INTEGER NOT NULL,
                granted_by INTEGER,
                granted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY(chat_id, user_id, role_id),
                FOREIGN KEY(role_id) REFERENCES access_roles(id) ON DELETE CASCADE
            );
            CREATE INDEX IF NOT EXISTS idx_messages_chat_sent ON messages_log(chat_id, sent_at);
            CREATE INDEX IF NOT EXISTS idx_warnings_chat_user ON warnings(chat_id, user_id);
            CREATE INDEX IF NOT EXISTS idx_user_xp_chat_xp ON user_xp(chat_id, xp DESC);

            CREATE TABLE IF NOT EXISTS audit_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id INTEGER NOT NULL,
                actor_id INTEGER NOT NULL,
                action TEXT NOT NULL,
                outcome TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

        # Backward-compatible schema migrations.
        group_cols = {row["name"] for row in con.execute("PRAGMA table_info(group_settings)")}
        if "language" not in group_cols:
            con.execute("ALTER TABLE group_settings ADD COLUMN language TEXT DEFAULT 'fa'")
        if "welcome_message" not in group_cols:
            con.execute("ALTER TABLE group_settings ADD COLUMN welcome_message TEXT")

        message_cols = {row["name"] for row in con.execute("PRAGMA table_info(messages_log)")}
        if "user_name" not in message_cols:
            con.execute("ALTER TABLE messages_log ADD COLUMN user_name TEXT")
        if "username" not in message_cols:
            con.execute("ALTER TABLE messages_log ADD COLUMN username TEXT")


# ── Warnings ──────────────────────────────────────────────────────────────────

def add_warning(chat_id: int, user_id: int, reason: str = "") -> int:
    with _conn() as con:
        con.execute(
            "INSERT INTO warnings (chat_id, user_id, reason) VALUES (?, ?, ?)",
            (chat_id, user_id, reason)
        )
    return count_warnings(chat_id, user_id)


def count_warnings(chat_id: int, user_id: int) -> int:
    with _conn() as con:
        row = con.execute(
            "SELECT COUNT(*) AS c FROM warnings WHERE chat_id=? AND user_id=?",
            (chat_id, user_id)
        ).fetchone()
    return row["c"]


def clear_warnings(chat_id: int, user_id: int):
    with _conn() as con:
        con.execute("DELETE FROM warnings WHERE chat_id=? AND user_id=?", (chat_id, user_id))


# ── Message log (stats + spam detection) ─────────────────────────────────────

def log_message(chat_id: int, user_id: int, user_name: str = "", username: str = ""):
    with _conn() as con:
        con.execute(
            """INSERT INTO messages_log (chat_id, user_id, user_name, username)
               VALUES (?, ?, ?, ?)""",
            (chat_id, user_id, user_name, username)
        )


def get_stats(chat_id: int, days: int = 7) -> list[sqlite3.Row]:
    with _conn() as con:
        rows = con.execute(
            """
            SELECT user_id,
                   COUNT(*) AS msg_count,
                   COALESCE(
                       MAX(NULLIF(user_name, '')),
                       MAX(NULLIF(username, '')),
                       CAST(user_id AS TEXT)
                   ) AS display_name
            FROM messages_log
            WHERE chat_id = ?
              AND sent_at >= datetime('now', ? || ' days')
            GROUP BY user_id
            ORDER BY msg_count DESC
            LIMIT 10
            """,
            (chat_id, f"-{days}")
        ).fetchall()
    return rows


def recent_message_count(chat_id: int, user_id: int, window_sec: int) -> int:
    with _conn() as con:
        row = con.execute(
            """
            SELECT COUNT(*) AS c FROM messages_log
            WHERE chat_id=? AND user_id=?
              AND sent_at >= datetime('now', ? || ' seconds')
            """,
            (chat_id, user_id, f"-{window_sec}")
        ).fetchone()
    return row["c"]


# ── Group settings ─────────────────────────────────────────────────────────────

def get_settings(chat_id: int) -> sqlite3.Row:
    with _conn() as con:
        row = con.execute("SELECT * FROM group_settings WHERE chat_id=?", (chat_id,)).fetchone()
        if not row:
            con.execute("INSERT OR IGNORE INTO group_settings (chat_id) VALUES (?)", (chat_id,))
            row = con.execute("SELECT * FROM group_settings WHERE chat_id=?", (chat_id,)).fetchone()
    return row


def set_group_open(chat_id: int, is_open: bool):
    with _conn() as con:
        con.execute(
            "INSERT INTO group_settings (chat_id, is_open) VALUES (?, ?)"
            " ON CONFLICT(chat_id) DO UPDATE SET is_open=excluded.is_open",
            (chat_id, int(is_open))
        )


def get_language(chat_id: int) -> str:
    row = get_settings(chat_id)
    return row["language"] if row and row["language"] else "fa"


def set_language(chat_id: int, lang_code: str):
    get_settings(chat_id)
    with _conn() as con:
        con.execute("UPDATE group_settings SET language=? WHERE chat_id=?", (lang_code, chat_id))


def get_welcome_message(chat_id: int):
    row = get_settings(chat_id)
    return row["welcome_message"] if row and row["welcome_message"] else None


def set_welcome_message(chat_id: int, message: str):
    get_settings(chat_id)
    with _conn() as con:
        con.execute("UPDATE group_settings SET welcome_message=? WHERE chat_id=?", (message, chat_id))


# ── XP / leveling ────────────────────────────────────────────────────────────

def _level_for_xp(xp: int) -> int:
    level = 0
    needed = 100
    remaining = xp
    while remaining >= needed:
        remaining -= needed
        level += 1
        needed += 100
    return level


def add_xp(chat_id: int, user_id: int, amount: int, cooldown_sec: int) -> dict | None:
    with _conn() as con:
        row = con.execute(
            "SELECT xp, level, last_xp_at FROM user_xp WHERE chat_id=? AND user_id=?",
            (chat_id, user_id)
        ).fetchone()

        if row and row["last_xp_at"] and cooldown_sec > 0:
            still_cooling = con.execute(
                "SELECT 1 FROM user_xp WHERE chat_id=? AND user_id=?"
                " AND last_xp_at >= datetime('now', ?)",
                (chat_id, user_id, f"-{cooldown_sec} seconds")
            ).fetchone()
            if still_cooling:
                return None

        old_xp = row["xp"] if row else 0
        old_level = row["level"] if row else 0
        new_xp = old_xp + amount
        new_level = _level_for_xp(new_xp)

        con.execute(
            """
            INSERT INTO user_xp (chat_id, user_id, xp, level, last_xp_at)
            VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(chat_id, user_id) DO UPDATE SET
                xp = excluded.xp,
                level = excluded.level,
                last_xp_at = excluded.last_xp_at
            """,
            (chat_id, user_id, new_xp, new_level)
        )

    return {"xp": new_xp, "level": new_level, "leveled_up": new_level > old_level}


def get_user_xp(chat_id: int, user_id: int) -> sqlite3.Row:
    with _conn() as con:
        return con.execute(
            "SELECT xp, level FROM user_xp WHERE chat_id=? AND user_id=?",
            (chat_id, user_id)
        ).fetchone()


def get_leaderboard(chat_id: int, limit: int = 10) -> list[sqlite3.Row]:
    with _conn() as con:
        return con.execute(
            "SELECT user_id, xp, level FROM user_xp WHERE chat_id=? ORDER BY xp DESC LIMIT ?",
            (chat_id, limit)
        ).fetchall()


def get_message_leaderboard(chat_id: int, limit: int = 10) -> list[sqlite3.Row]:
    """Rank members by stored message counts, without per-member Telegram API calls."""
    with _conn() as con:
        return con.execute(
            """
            SELECT user_id, COUNT(*) AS msg_count,
                   MAX(NULLIF(user_name, '')) AS user_name,
                   MAX(NULLIF(username, '')) AS username
            FROM messages_log
            WHERE chat_id = ?
            GROUP BY user_id
            ORDER BY msg_count DESC
            LIMIT ?
            """,
            (chat_id, limit)
        ).fetchall()


def get_user_rank(chat_id: int, user_id: int) -> int:
    with _conn() as con:
        row = con.execute(
            """
            SELECT COUNT(*) + 1 AS rank FROM user_xp
            WHERE chat_id=? AND xp > (
                SELECT xp FROM user_xp WHERE chat_id=? AND user_id=?
            )
            """,
            (chat_id, chat_id, user_id)
        ).fetchone()
    return row["rank"] if row else 0


# Role-based access control and audit persistence

def create_access_role(chat_id: int, name: str) -> int:
    normalized = name.strip().lower()
    if not normalized or len(normalized) > 32:
        raise ValueError("Role name must contain 1-32 characters.")
    with _conn() as con:
        con.execute(
            "INSERT OR IGNORE INTO access_roles (chat_id, name) VALUES (?, ?)",
            (chat_id, normalized),
        )
        row = con.execute(
            "SELECT id FROM access_roles WHERE chat_id=? AND name=?",
            (chat_id, normalized),
        ).fetchone()
    return int(row["id"])


def set_role_permissions(role_id: int, permissions: list[str]) -> None:
    allowed = {
        "moderation.warn", "moderation.unwarn", "moderation.ban",
        "moderation.unban", "moderation.mute", "moderation.unmute",
        "group.stats", "group.settings", "group.schedule",
    }
    if any(permission not in allowed for permission in permissions):
        raise ValueError("Unknown permission identifier.")
    with _conn() as con:
        con.execute("DELETE FROM role_permissions WHERE role_id=?", (role_id,))
        con.executemany(
            "INSERT INTO role_permissions (role_id, permission) VALUES (?, ?)",
            [(role_id, permission) for permission in sorted(set(permissions))],
        )


def assign_access_role(chat_id: int, user_id: int, role_id: int, granted_by: int) -> None:
    with _conn() as con:
        con.execute(
            """INSERT OR IGNORE INTO user_roles (chat_id, user_id, role_id, granted_by)
               SELECT ?, ?, id, ? FROM access_roles WHERE id=? AND chat_id=?""",
            (chat_id, user_id, granted_by, role_id, chat_id),
        )


def revoke_access_role(chat_id: int, user_id: int, role_id: int) -> None:
    with _conn() as con:
        con.execute(
            "DELETE FROM user_roles WHERE chat_id=? AND user_id=? AND role_id=?",
            (chat_id, user_id, role_id),
        )


def user_has_permission(chat_id: int, user_id: int, permission: str) -> bool:
    with _conn() as con:
        row = con.execute(
            """SELECT 1
               FROM user_roles ur
               JOIN role_permissions rp ON rp.role_id=ur.role_id
               JOIN access_roles ar ON ar.id=ur.role_id AND ar.chat_id=ur.chat_id
               WHERE ur.chat_id=? AND ur.user_id=? AND rp.permission=?
               LIMIT 1""",
            (chat_id, user_id, permission),
        ).fetchone()
    return row is not None


def write_audit_event(chat_id: int, actor_id: int, action: str, outcome: str) -> None:
    if not action or len(action) > 80 or outcome not in {"allowed", "denied", "success", "failure"}:
        raise ValueError("Invalid audit event.")
    with _conn() as con:
        con.execute(
            """INSERT INTO audit_events (chat_id, actor_id, action, outcome)
               VALUES (?, ?, ?, ?)""",
            (chat_id, actor_id, action, outcome),
        )


def get_recent_audit_events(chat_id: int, limit: int = 50) -> list[sqlite3.Row]:
    safe_limit = max(1, min(int(limit), 200))
    with _conn() as con:
        return con.execute(
            """SELECT actor_id, action, outcome, created_at
               FROM audit_events WHERE chat_id=?
               ORDER BY id DESC LIMIT ?""",
            (chat_id, safe_limit),
        ).fetchall()


def get_access_role(chat_id: int, name: str):
    normalized = name.strip().lower()
    with _conn() as con:
        return con.execute(
            "SELECT id, name FROM access_roles WHERE chat_id=? AND name=?",
            (chat_id, normalized),
        ).fetchone()


def list_access_roles(chat_id: int) -> list[sqlite3.Row]:
    with _conn() as con:
        return con.execute(
            "SELECT id, name FROM access_roles WHERE chat_id=? ORDER BY name",
            (chat_id,),
        ).fetchall()


def get_role_permissions(chat_id: int, role_name: str) -> list[str]:
    with _conn() as con:
        rows = con.execute(
            """SELECT rp.permission FROM role_permissions rp
               JOIN access_roles ar ON ar.id=rp.role_id
               WHERE ar.chat_id=? AND ar.name=? ORDER BY rp.permission""",
            (chat_id, role_name.strip().lower()),
        ).fetchall()
    return [row["permission"] for row in rows]


# ── Virtual wallet and append-only transaction ledger ─────────────────────────

def get_wallet_balance(chat_id: int, user_id: int) -> int:
    with _conn() as con:
        row = con.execute(
            "SELECT balance FROM wallets WHERE chat_id=? AND user_id=?",
            (chat_id, user_id),
        ).fetchone()
    return int(row["balance"]) if row else 0


def claim_daily_reward(chat_id: int, user_id: int, amount: int = 100) -> bool:
    if not 1 <= amount <= 1_000_000_000:
        raise ValueError("Reward amount must be between 1 and 1,000,000,000.")
    with _conn() as con:
        con.execute("BEGIN IMMEDIATE")
        today = con.execute("SELECT date('now') AS today").fetchone()["today"]
        claimed = con.execute(
            "INSERT OR IGNORE INTO daily_claims (chat_id, user_id, claim_date) VALUES (?, ?, ?)",
            (chat_id, user_id, today),
        )
        if claimed.rowcount != 1:
            return False
        con.execute(
            "INSERT OR IGNORE INTO wallets (chat_id, user_id, balance) VALUES (?, ?, 0)",
            (chat_id, user_id),
        )
        con.execute(
            "UPDATE wallets SET balance=balance+? WHERE chat_id=? AND user_id=?",
            (amount, chat_id, user_id),
        )
        con.execute(
            """INSERT INTO wallet_transactions
               (chat_id, actor_id, target_user_id, amount, kind)
               VALUES (?, ?, ?, ?, 'daily')""",
            (chat_id, user_id, user_id, amount),
        )
    return True


def transfer_coins(chat_id: int, sender_id: int, recipient_id: int, amount: int) -> bool:
    if not 1 <= amount <= 1_000_000_000:
        raise ValueError("Transfer amount must be between 1 and 1,000,000,000.")
    if sender_id == recipient_id:
        raise ValueError("Cannot transfer coins to yourself.")
    with _conn() as con:
        con.execute("BEGIN IMMEDIATE")
        con.execute(
            "INSERT OR IGNORE INTO wallets (chat_id, user_id, balance) VALUES (?, ?, 0)",
            (chat_id, sender_id),
        )
        con.execute(
            "INSERT OR IGNORE INTO wallets (chat_id, user_id, balance) VALUES (?, ?, 0)",
            (chat_id, recipient_id),
        )
        sender = con.execute(
            "SELECT balance FROM wallets WHERE chat_id=? AND user_id=?",
            (chat_id, sender_id),
        ).fetchone()
        if int(sender["balance"]) < amount:
            return False
        con.execute(
            "UPDATE wallets SET balance=balance-? WHERE chat_id=? AND user_id=?",
            (amount, chat_id, sender_id),
        )
        con.execute(
            "UPDATE wallets SET balance=balance+? WHERE chat_id=? AND user_id=?",
            (amount, chat_id, recipient_id),
        )
        con.execute(
            """INSERT INTO wallet_transactions
               (chat_id, actor_id, target_user_id, amount, kind)
               VALUES (?, ?, ?, ?, 'transfer')""",
            (chat_id, sender_id, recipient_id, amount),
        )
    return True


def get_wallet_transactions(chat_id: int, user_id: int, limit: int = 10) -> list[sqlite3.Row]:
    safe_limit = max(1, min(int(limit), 50))
    with _conn() as con:
        return con.execute(
            """SELECT actor_id, target_user_id, amount, kind, created_at
               FROM wallet_transactions
               WHERE chat_id=? AND (actor_id=? OR target_user_id=?)
               ORDER BY id DESC LIMIT ?""",
            (chat_id, user_id, user_id, safe_limit),
        ).fetchall()
