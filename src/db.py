from __future__ import annotations

import re
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Iterator

from src.categories import CATEGORY_MAP, EXPENSE_SLUGS, INCOME_SLUGS
from src.config import DB_PATH

DEMO_USER_ID = 0


def _connect(db_path: Path | None = None) -> sqlite3.Connection:
    path = db_path or DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


@contextmanager
def get_conn(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    conn = _connect(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _migrate_users_table(conn: sqlite3.Connection) -> None:
    """Safely add onboarding & profile columns without touching existing rows."""
    existing_cols = {row["name"] for row in conn.execute("PRAGMA table_info(users)").fetchall()}
    migrations = [
        ("onboarding_done", "INTEGER NOT NULL DEFAULT 0"),
        ("monthly_income", "REAL NOT NULL DEFAULT 0"),
        ("housing_cost", "REAL NOT NULL DEFAULT 0"),
        ("credits_cost", "REAL NOT NULL DEFAULT 0"),
        ("other_fixed_cost", "REAL NOT NULL DEFAULT 0"),
    ]
    for col, col_def in migrations:
        if col not in existing_cols:
            conn.execute(f"ALTER TABLE users ADD COLUMN {col} {col_def}")


def init_db(db_path: Path | None = None) -> None:
    with get_conn(db_path) as conn:
        conn.executescript(
            """
            DROP TABLE IF EXISTS ai_insights;

            CREATE TABLE IF NOT EXISTS users (
                tg_id INTEGER PRIMARY KEY,
                first_name TEXT NOT NULL DEFAULT 'Пользователь',
                username TEXT DEFAULT '',
                currency TEXT NOT NULL DEFAULT 'RUB',
                monthly_budget REAL NOT NULL DEFAULT 85000,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_tg_id INTEGER NOT NULL,
                type TEXT NOT NULL CHECK(type IN ('expense', 'income')),
                amount REAL NOT NULL CHECK(amount > 0),
                currency TEXT NOT NULL DEFAULT 'RUB',
                category TEXT NOT NULL,
                merchant TEXT NOT NULL,
                note TEXT DEFAULT '',
                occurred_at TEXT NOT NULL,
                source TEXT NOT NULL DEFAULT 'manual',
                is_recurring INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_tg_id) REFERENCES users(tg_id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_tx_user_date
                ON transactions(user_tg_id, occurred_at DESC);

            CREATE TABLE IF NOT EXISTS category_budgets (
                user_tg_id INTEGER NOT NULL,
                category TEXT NOT NULL,
                monthly_limit REAL NOT NULL CHECK(monthly_limit >= 0),
                PRIMARY KEY (user_tg_id, category),
                FOREIGN KEY (user_tg_id) REFERENCES users(tg_id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS merchant_rules (
                user_tg_id INTEGER NOT NULL,
                keyword TEXT NOT NULL,
                category TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                PRIMARY KEY (user_tg_id, keyword),
                FOREIGN KEY (user_tg_id) REFERENCES users(tg_id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS dreams (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_tg_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                target_amount REAL NOT NULL CHECK(target_amount > 0),
                saved_amount REAL NOT NULL DEFAULT 0 CHECK(saved_amount >= 0),
                deadline TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active', 'completed')),
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_tg_id) REFERENCES users(tg_id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_dreams_user
                ON dreams(user_tg_id, status, deadline ASC);

            CREATE TABLE IF NOT EXISTS dream_contributions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                dream_id INTEGER NOT NULL,
                user_tg_id INTEGER NOT NULL,
                amount REAL NOT NULL CHECK(amount > 0),
                note TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY (dream_id) REFERENCES dreams(id) ON DELETE CASCADE,
                FOREIGN KEY (user_tg_id) REFERENCES users(tg_id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_dream_contrib_dream
                ON dream_contributions(dream_id, created_at DESC);
            """
        )
        _migrate_users_table(conn)


def _now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def normalize_merchant_keyword(merchant: str) -> str:
    """Normalize merchant title into a stable lowercase lookup keyword."""
    cleaned = re.sub(r"\([^)]*\)", " ", (merchant or "").lower())
    cleaned = cleaned.replace("ё", "е")
    cleaned = re.sub(r"[^a-zа-я0-9\s\-]", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" -")
    return cleaned[:64]


def _row_to_user(row: sqlite3.Row) -> dict[str, Any]:
    d = dict(row)
    d["onboarding_done"] = bool(d.get("onboarding_done", 0))
    d["monthly_income"] = float(d.get("monthly_income") or 0.0)
    d["housing_cost"] = float(d.get("housing_cost") or 0.0)
    d["credits_cost"] = float(d.get("credits_cost") or 0.0)
    d["other_fixed_cost"] = float(d.get("other_fixed_cost") or 0.0)
    return d


def ensure_user(
    tg_id: int,
    first_name: str = "Пользователь",
    username: str = "",
    currency: str = "RUB",
    monthly_budget: float = 85000.0,
    db_path: Path | None = None,
) -> dict[str, Any]:
    with get_conn(db_path) as conn:
        row = conn.execute("SELECT * FROM users WHERE tg_id = ?", (tg_id,)).fetchone()
        if row is None:
            conn.execute(
                """
                INSERT INTO users (tg_id, first_name, username, currency, monthly_budget, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (tg_id, first_name or "Пользователь", username or "", currency, float(monthly_budget), _now_iso()),
            )
            row = conn.execute("SELECT * FROM users WHERE tg_id = ?", (tg_id,)).fetchone()
        else:
            if (first_name and first_name != "Пользователь" and row["first_name"] != first_name) or (
                username and row["username"] != username
            ):
                conn.execute(
                    "UPDATE users SET first_name = ?, username = ? WHERE tg_id = ?",
                    (first_name or row["first_name"], username or row["username"], tg_id),
                )
                row = conn.execute("SELECT * FROM users WHERE tg_id = ?", (tg_id,)).fetchone()
        return _row_to_user(row)


def save_onboarding_profile(
    user_tg_id: int,
    monthly_income: float = 0.0,
    housing_cost: float = 0.0,
    credits_cost: float = 0.0,
    other_fixed_cost: float = 0.0,
    currency: str | None = None,
    monthly_budget: float | None = None,
    onboarding_done: bool = True,
    db_path: Path | None = None,
) -> dict[str, Any]:
    user = ensure_user(user_tg_id, db_path=db_path)
    inc = max(0.0, round(float(monthly_income or 0), 2))
    hou = max(0.0, round(float(housing_cost or 0), 2))
    crd = max(0.0, round(float(credits_cost or 0), 2))
    oth = max(0.0, round(float(other_fixed_cost or 0), 2))
    cur = currency.upper() if currency and currency.upper() in ("RUB", "USD", "EUR", "KZT", "USDT") else user["currency"]
    bud = user["monthly_budget"] if monthly_budget is None else max(0.0, round(float(monthly_budget), 2))
    with get_conn(db_path) as conn:
        conn.execute(
            """
            UPDATE users
            SET monthly_income = ?, housing_cost = ?, credits_cost = ?, other_fixed_cost = ?,
                currency = ?, monthly_budget = ?, onboarding_done = ?
            WHERE tg_id = ?
            """,
            (inc, hou, crd, oth, cur, bud, 1 if onboarding_done else 0, user_tg_id),
        )
        row = conn.execute("SELECT * FROM users WHERE tg_id = ?", (user_tg_id,)).fetchone()
    return _row_to_user(row)


def mark_onboarding_skipped(user_tg_id: int, db_path: Path | None = None) -> dict[str, Any]:
    ensure_user(user_tg_id, db_path=db_path)
    with get_conn(db_path) as conn:
        conn.execute("UPDATE users SET onboarding_done = 1 WHERE tg_id = ?", (user_tg_id,))
        row = conn.execute("SELECT * FROM users WHERE tg_id = ?", (user_tg_id,)).fetchone()
    return _row_to_user(row)


def _normalize_category(category: str, tx_type: str) -> str:
    slug = (category or "").strip().lower()
    if tx_type == "income":
        return slug if slug in INCOME_SLUGS else "salary"
    return slug if slug in EXPENSE_SLUGS else "other"


def _row_to_tx(row: sqlite3.Row) -> dict[str, Any]:
    d = dict(row)
    d["is_recurring"] = bool(d.get("is_recurring", 0))
    cat = CATEGORY_MAP.get(d["category"])
    d["category_name"] = cat["name"] if cat else d["category"]
    d["category_color"] = cat["color"] if cat else "#7C828D"
    d["category_icon"] = cat["icon"] if cat else "tag"
    return d


def _row_to_dream(row: sqlite3.Row) -> dict[str, Any]:
    d = dict(row)
    d["target_amount"] = float(d.get("target_amount") or 0.0)
    d["saved_amount"] = float(d.get("saved_amount") or 0.0)
    return d


def list_dreams(user_tg_id: int, db_path: Path | None = None) -> list[dict[str, Any]]:
    with get_conn(db_path) as conn:
        rows = conn.execute(
            """
            SELECT * FROM dreams
            WHERE user_tg_id = ?
            ORDER BY CASE WHEN status = 'active' THEN 0 ELSE 1 END, deadline ASC, id DESC
            """,
            (user_tg_id,),
        ).fetchall()
    return [_row_to_dream(r) for r in rows]


def get_dream(user_tg_id: int, dream_id: int, db_path: Path | None = None) -> dict[str, Any] | None:
    with get_conn(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM dreams WHERE id = ? AND user_tg_id = ?",
            (dream_id, user_tg_id),
        ).fetchone()
    return _row_to_dream(row) if row else None


def create_dream(
    user_tg_id: int,
    title: str,
    target_amount: float,
    deadline: str,
    saved_amount: float = 0.0,
    db_path: Path | None = None,
) -> dict[str, Any]:
    ensure_user(user_tg_id, db_path=db_path)
    clean_title = str(title or "").strip()[:100]
    if not clean_title:
        raise ValueError("Укажите название мечты.")
    target = round(float(target_amount or 0), 2)
    if target <= 0:
        raise ValueError("Сумма цели должна быть больше нуля.")
    saved = max(0.0, round(float(saved_amount or 0), 2))
    dl_raw = str(deadline or "").strip()[:10]
    try:
        date.fromisoformat(dl_raw)
    except ValueError as exc:
        raise ValueError("Некорректная дата срока.") from exc
    status = "completed" if saved >= target else "active"
    with get_conn(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO dreams (user_tg_id, title, target_amount, saved_amount, deadline, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (user_tg_id, clean_title, target, saved, dl_raw, status, _now_iso()),
        )
        row = conn.execute("SELECT * FROM dreams WHERE id = ?", (cur.lastrowid,)).fetchone()
    return _row_to_dream(row)


def update_dream(
    user_tg_id: int,
    dream_id: int,
    patch: dict[str, Any],
    db_path: Path | None = None,
) -> dict[str, Any] | None:
    existing = get_dream(user_tg_id, dream_id, db_path=db_path)
    if not existing:
        return None
    title = str(patch.get("title", existing["title"])).strip()[:100] or existing["title"]
    target = existing["target_amount"]
    if "target_amount" in patch and patch["target_amount"] is not None:
        val = round(float(patch["target_amount"]), 2)
        if val > 0:
            target = val
    saved = existing["saved_amount"]
    if "saved_amount" in patch and patch["saved_amount"] is not None:
        saved = max(0.0, round(float(patch["saved_amount"]), 2))
    deadline = str(patch.get("deadline", existing["deadline"])).strip()[:10]
    try:
        date.fromisoformat(deadline)
    except ValueError:
        deadline = existing["deadline"]
    status = patch.get("status")
    if status not in ("active", "completed"):
        status = "completed" if saved >= target else "active"
    with get_conn(db_path) as conn:
        conn.execute(
            """
            UPDATE dreams
            SET title = ?, target_amount = ?, saved_amount = ?, deadline = ?, status = ?
            WHERE id = ? AND user_tg_id = ?
            """,
            (title, target, saved, deadline, status, dream_id, user_tg_id),
        )
        row = conn.execute(
            "SELECT * FROM dreams WHERE id = ? AND user_tg_id = ?",
            (dream_id, user_tg_id),
        ).fetchone()
    return _row_to_dream(row) if row else None


def delete_dream(user_tg_id: int, dream_id: int, db_path: Path | None = None) -> bool:
    with get_conn(db_path) as conn:
        cur = conn.execute(
            "DELETE FROM dreams WHERE id = ? AND user_tg_id = ?",
            (dream_id, user_tg_id),
        )
        return cur.rowcount > 0


def add_dream_contribution(
    user_tg_id: int,
    dream_id: int,
    amount: float,
    note: str = "",
    created_at: str | None = None,
    db_path: Path | None = None,
) -> dict[str, Any] | None:
    amt = round(float(amount or 0), 2)
    if amt <= 0:
        raise ValueError("Сумма пополнения должна быть больше нуля.")
    ts = created_at or _now_iso()
    with get_conn(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM dreams WHERE id = ? AND user_tg_id = ?",
            (dream_id, user_tg_id),
        ).fetchone()
        if not row:
            return None
        conn.execute(
            """
            INSERT INTO dream_contributions (dream_id, user_tg_id, amount, note, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (dream_id, user_tg_id, amt, str(note or "").strip()[:200], ts),
        )
        new_saved = round(float(row["saved_amount"]) + amt, 2)
        new_status = "completed" if new_saved >= float(row["target_amount"]) else "active"
        conn.execute(
            "UPDATE dreams SET saved_amount = ?, status = ? WHERE id = ? AND user_tg_id = ?",
            (new_saved, new_status, dream_id, user_tg_id),
        )
        updated = conn.execute(
            "SELECT * FROM dreams WHERE id = ? AND user_tg_id = ?",
            (dream_id, user_tg_id),
        ).fetchone()
    return _row_to_dream(updated)


def get_dream_month_contributions(
    user_tg_id: int,
    month_key: str,
    db_path: Path | None = None,
) -> dict[int, float]:
    with get_conn(db_path) as conn:
        rows = conn.execute(
            """
            SELECT dream_id, SUM(amount) AS total
            FROM dream_contributions
            WHERE user_tg_id = ? AND substr(created_at, 1, 7) = ?
            GROUP BY dream_id
            """,
            (user_tg_id, month_key),
        ).fetchall()
    return {int(r["dream_id"]): round(float(r["total"] or 0.0), 2) for r in rows}


def save_merchant_rule(
    user_tg_id: int,
    merchant: str,
    category: str,
    db_path: Path | None = None,
) -> str | None:
    """Persist a user-specific merchant -> category mapping for offline auto-learning."""
    keyword = normalize_merchant_keyword(merchant)
    if len(keyword) < 2:
        return None
    if keyword in {c["name"].lower().replace("ё", "е") for c in CATEGORY_MAP.values()}:
        return None
    if category not in CATEGORY_MAP:
        return None
    ensure_user(user_tg_id, db_path=db_path)
    with get_conn(db_path) as conn:
        conn.execute(
            """
            INSERT INTO merchant_rules (user_tg_id, keyword, category, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_tg_id, keyword)
            DO UPDATE SET category = excluded.category, updated_at = excluded.updated_at
            """,
            (user_tg_id, keyword, category, _now_iso()),
        )
    return keyword


def get_merchant_rules(user_tg_id: int, db_path: Path | None = None) -> dict[str, str]:
    with get_conn(db_path) as conn:
        rows = conn.execute(
            "SELECT keyword, category FROM merchant_rules WHERE user_tg_id = ?",
            (user_tg_id,),
        ).fetchall()
    return {r["keyword"]: r["category"] for r in rows}


def add_transactions(
    user_tg_id: int,
    items: list[dict[str, Any]],
    source: str = "manual",
    db_path: Path | None = None,
) -> list[dict[str, Any]]:
    if not items:
        return []
    user = ensure_user(user_tg_id, db_path=db_path)
    default_currency = user["currency"]
    created: list[dict[str, Any]] = []
    now = _now_iso()
    today = date.today().isoformat()
    with get_conn(db_path) as conn:
        for item in items:
            tx_type = "income" if item.get("type") == "income" else "expense"
            amount = round(float(item.get("amount", 0)), 2)
            if amount <= 0:
                continue
            category = _normalize_category(str(item.get("category", "")), tx_type)
            merchant = str(item.get("merchant") or CATEGORY_MAP[category]["name"]).strip()[:120]
            note = str(item.get("note") or "").strip()[:300]
            currency = str(item.get("currency") or default_currency).upper()[:8]
            occurred_at = str(item.get("occurred_at") or today).strip()[:10]
            try:
                date.fromisoformat(occurred_at)
            except ValueError:
                occurred_at = today
            is_recurring = 1 if item.get("is_recurring") else 0
            tx_source = str(item.get("source") or source)[:32]
            cur = conn.execute(
                """
                INSERT INTO transactions
                    (user_tg_id, type, amount, currency, category, merchant, note, occurred_at, source, is_recurring, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (user_tg_id, tx_type, amount, currency, category, merchant, note, occurred_at, tx_source, is_recurring, now),
            )
            row = conn.execute("SELECT * FROM transactions WHERE id = ?", (cur.lastrowid,)).fetchone()
            created.append(_row_to_tx(row))
    return created


def list_transactions(
    user_tg_id: int,
    month_key: str | None = None,
    category: str | None = None,
    tx_type: str | None = None,
    query: str | None = None,
    limit: int = 200,
    offset: int = 0,
    db_path: Path | None = None,
) -> list[dict[str, Any]]:
    sql = ["SELECT * FROM transactions WHERE user_tg_id = ?"]
    params: list[Any] = [user_tg_id]
    if month_key:
        sql.append("AND substr(occurred_at, 1, 7) = ?")
        params.append(month_key)
    if category and category != "all":
        sql.append("AND category = ?")
        params.append(category)
    if tx_type in ("expense", "income"):
        sql.append("AND type = ?")
        params.append(tx_type)
    if query:
        q = f"%{query.strip().lower()}%"
        sql.append("AND (lower(merchant) LIKE ? OR lower(note) LIKE ?)")
        params.extend([q, q])
    sql.append("ORDER BY occurred_at DESC, id DESC LIMIT ? OFFSET ?")
    params.append(max(1, min(int(limit), 1000)))
    params.append(max(0, int(offset)))
    with get_conn(db_path) as conn:
        rows = conn.execute(" ".join(sql), params).fetchall()
    return [_row_to_tx(r) for r in rows]


def count_transactions(user_tg_id: int, db_path: Path | None = None) -> int:
    with get_conn(db_path) as conn:
        row = conn.execute(
            "SELECT COUNT(*) AS cnt FROM transactions WHERE user_tg_id = ?",
            (user_tg_id,),
        ).fetchone()
    return int(row["cnt"] if row else 0)


def get_transaction(user_tg_id: int, tx_id: int, db_path: Path | None = None) -> dict[str, Any] | None:
    with get_conn(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM transactions WHERE id = ? AND user_tg_id = ?",
            (tx_id, user_tg_id),
        ).fetchone()
    return _row_to_tx(row) if row else None


def update_transaction(
    user_tg_id: int,
    tx_id: int,
    patch: dict[str, Any],
    learn_rule: bool = True,
    db_path: Path | None = None,
) -> dict[str, Any] | None:
    existing = get_transaction(user_tg_id, tx_id, db_path=db_path)
    if not existing:
        return None
    tx_type = patch.get("type", existing["type"])
    if tx_type not in ("expense", "income"):
        tx_type = existing["type"]
    amount = existing["amount"]
    if "amount" in patch and patch["amount"] is not None:
        val = round(float(patch["amount"]), 2)
        if val > 0:
            amount = val
    category = _normalize_category(str(patch.get("category", existing["category"])), tx_type)
    merchant = str(patch.get("merchant", existing["merchant"])).strip()[:120] or CATEGORY_MAP[category]["name"]
    note = str(patch.get("note", existing.get("note", ""))).strip()[:300]
    occurred_at = str(patch.get("occurred_at", existing["occurred_at"])).strip()[:10]
    try:
        date.fromisoformat(occurred_at)
    except ValueError:
        occurred_at = existing["occurred_at"]
    is_recurring = 1 if patch.get("is_recurring", existing["is_recurring"]) else 0
    with get_conn(db_path) as conn:
        conn.execute(
            """
            UPDATE transactions
            SET type = ?, amount = ?, category = ?, merchant = ?, note = ?, occurred_at = ?, is_recurring = ?
            WHERE id = ? AND user_tg_id = ?
            """,
            (tx_type, amount, category, merchant, note, occurred_at, is_recurring, tx_id, user_tg_id),
        )
        row = conn.execute(
            "SELECT * FROM transactions WHERE id = ? AND user_tg_id = ?",
            (tx_id, user_tg_id),
        ).fetchone()
    updated = _row_to_tx(row) if row else None
    if updated and learn_rule and category != existing["category"]:
        save_merchant_rule(user_tg_id, merchant, category, db_path=db_path)
        updated["rule_saved"] = True
    return updated


def delete_transaction(user_tg_id: int, tx_id: int, db_path: Path | None = None) -> bool:
    with get_conn(db_path) as conn:
        cur = conn.execute(
            "DELETE FROM transactions WHERE id = ? AND user_tg_id = ?",
            (tx_id, user_tg_id),
        )
        return cur.rowcount > 0


def get_available_months(user_tg_id: int, db_path: Path | None = None) -> list[str]:
    today_month = date.today().strftime("%Y-%m")
    with get_conn(db_path) as conn:
        rows = conn.execute(
            "SELECT DISTINCT substr(occurred_at, 1, 7) AS m FROM transactions WHERE user_tg_id = ? ORDER BY m DESC",
            (user_tg_id,),
        ).fetchall()
    months = {r["m"] for r in rows if r["m"]}
    months.add(today_month)
    first_of_this = date.today().replace(day=1)
    prev_month = (first_of_this - timedelta(days=1)).strftime("%Y-%m")
    months.add(prev_month)
    return sorted(months, reverse=True)


def get_category_budgets(user_tg_id: int, db_path: Path | None = None) -> dict[str, float]:
    with get_conn(db_path) as conn:
        rows = conn.execute(
            "SELECT category, monthly_limit FROM category_budgets WHERE user_tg_id = ?",
            (user_tg_id,),
        ).fetchall()
    return {r["category"]: float(r["monthly_limit"]) for r in rows}


def upsert_budget_settings(
    user_tg_id: int,
    monthly_budget: float | None = None,
    currency: str | None = None,
    category_limits: dict[str, float] | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    ensure_user(user_tg_id, db_path=db_path)
    with get_conn(db_path) as conn:
        if monthly_budget is not None and float(monthly_budget) >= 0:
            conn.execute(
                "UPDATE users SET monthly_budget = ? WHERE tg_id = ?",
                (round(float(monthly_budget), 2), user_tg_id),
            )
        if currency and currency.upper() in ("RUB", "USD", "EUR", "KZT", "USDT"):
            conn.execute(
                "UPDATE users SET currency = ? WHERE tg_id = ?",
                (currency.upper(), user_tg_id),
            )
        if category_limits:
            for cat, limit_val in category_limits.items():
                if cat not in EXPENSE_SLUGS:
                    continue
                lim = max(0.0, round(float(limit_val or 0), 2))
                if lim == 0:
                    conn.execute(
                        "DELETE FROM category_budgets WHERE user_tg_id = ? AND category = ?",
                        (user_tg_id, cat),
                    )
                else:
                    conn.execute(
                        """
                        INSERT INTO category_budgets (user_tg_id, category, monthly_limit)
                        VALUES (?, ?, ?)
                        ON CONFLICT(user_tg_id, category)
                        DO UPDATE SET monthly_limit = excluded.monthly_limit
                        """,
                        (user_tg_id, cat, lim),
                    )
    return {
        "user": ensure_user(user_tg_id, db_path=db_path),
        "category_limits": get_category_budgets(user_tg_id, db_path=db_path),
    }


def clear_user_data(user_tg_id: int, clear_rules: bool = False, db_path: Path | None = None) -> None:
    with get_conn(db_path) as conn:
        conn.execute("DELETE FROM transactions WHERE user_tg_id = ?", (user_tg_id,))
        conn.execute("DELETE FROM category_budgets WHERE user_tg_id = ?", (user_tg_id,))
        conn.execute("DELETE FROM dream_contributions WHERE user_tg_id = ?", (user_tg_id,))
        conn.execute("DELETE FROM dreams WHERE user_tg_id = ?", (user_tg_id,))
        if clear_rules:
            conn.execute("DELETE FROM merchant_rules WHERE user_tg_id = ?", (user_tg_id,))


def user_has_transactions(user_tg_id: int, db_path: Path | None = None) -> bool:
    with get_conn(db_path) as conn:
        row = conn.execute(
            "SELECT 1 FROM transactions WHERE user_tg_id = ? LIMIT 1",
            (user_tg_id,),
        ).fetchone()
    return row is not None


def _add_months(d: date, months: int) -> date:
    m = d.month - 1 + months
    y = d.year + m // 12
    m = m % 12 + 1
    return date(y, m, 1)


def seed_demo_data(user_tg_id: int = DEMO_USER_ID, reset: bool = False, db_path: Path | None = None) -> None:
    """Populate realistic Russian transactions (plus dream & profile for demo user)."""
    if not reset and user_has_transactions(user_tg_id, db_path=db_path):
        # Ensure existing demo user also gets a sample dream after schema upgrade
        if user_tg_id == DEMO_USER_ID and not list_dreams(user_tg_id, db_path=db_path):
            today = date.today()
            dl = _add_months(today, 6).isoformat()
            d = create_dream(user_tg_id, "Поездка в Японию", 180000, dl, saved_amount=30000, db_path=db_path)
            add_dream_contribution(user_tg_id, d["id"], 12000, "Отложил с зарплаты", db_path=db_path)
            save_onboarding_profile(
                user_tg_id,
                monthly_income=110000,
                housing_cost=22400,
                credits_cost=8500,
                other_fixed_cost=3500,
                currency="RUB",
                monthly_budget=85000,
                onboarding_done=True,
                db_path=db_path,
            )
        return
    ensure_user(
        user_tg_id,
        first_name="Демо" if user_tg_id == DEMO_USER_ID else "Пользователь",
        currency="RUB",
        monthly_budget=85000.0,
        db_path=db_path,
    )
    clear_user_data(user_tg_id, clear_rules=reset, db_path=db_path)
    upsert_budget_settings(
        user_tg_id,
        monthly_budget=85000.0,
        currency="RUB",
        category_limits={
            "food": 18000,
            "cafe": 6000,
            "transport": 7000,
            "housing": 25000,
            "subscriptions": 2000,
            "shopping": 10000,
            "health": 5000,
            "entertainment": 5000,
        },
        db_path=db_path,
    )

    if user_tg_id == DEMO_USER_ID:
        save_onboarding_profile(
            user_tg_id,
            monthly_income=110000,
            housing_cost=22400,
            credits_cost=8500,
            other_fixed_cost=3500,
            currency="RUB",
            monthly_budget=85000,
            onboarding_done=True,
            db_path=db_path,
        )

    today = date.today()
    cur_year, cur_month = today.year, today.month
    first_cur = today.replace(day=1)
    last_prev = first_cur - timedelta(days=1)
    prev_year, prev_month = last_prev.year, last_prev.month

    def d_cur(day: int) -> str:
        clamped = max(1, min(day, today.day))
        return date(cur_year, cur_month, clamped).isoformat()

    def d_prev(day: int) -> str:
        clamped = max(1, min(day, last_prev.day))
        return date(prev_year, prev_month, clamped).isoformat()

    items: list[dict[str, Any]] = [
        # --- Current month ---
        {"type": "income", "amount": 92000, "category": "salary", "merchant": "Зарплата", "note": "Основная выплата", "occurred_at": d_cur(5), "is_recurring": True},
        {"type": "income", "amount": 18500, "category": "freelance", "merchant": "Проект (дизайн-макет)", "note": "Разовый заказ", "occurred_at": d_cur(12), "is_recurring": False},
        {"type": "income", "amount": 1640, "category": "cashback", "merchant": "Кэшбэк Т-Банк", "note": "За ноябрь", "occurred_at": d_cur(10), "is_recurring": False},

        {"type": "expense", "amount": 22400, "category": "housing", "merchant": "ЖКХ и интернет", "note": "Ежемесячный платёж", "occurred_at": d_cur(2), "is_recurring": True},
        {"type": "expense", "amount": 399, "category": "subscriptions", "merchant": "Яндекс Плюс", "note": "Семейная подписка", "occurred_at": d_cur(3), "is_recurring": True},
        {"type": "expense", "amount": 349, "category": "subscriptions", "merchant": "Telegram Premium", "note": "Подписка", "occurred_at": d_cur(4), "is_recurring": True},
        {"type": "expense", "amount": 599, "category": "subscriptions", "merchant": "Кинопоиск + Амедиатека", "note": "Кино и сериалы", "occurred_at": d_cur(6), "is_recurring": True},
        {"type": "expense", "amount": 1490, "category": "subscriptions", "merchant": "Фитнес-клуб", "note": "Абонемент", "occurred_at": d_cur(1), "is_recurring": True},
        {"type": "expense", "amount": 650, "category": "subscriptions", "merchant": "Мобильная связь", "note": "Тариф", "occurred_at": d_cur(7), "is_recurring": True},

        {"type": "expense", "amount": 3480, "category": "food", "merchant": "ВкусВилл", "note": "Закупка на неделю", "occurred_at": d_cur(1), "is_recurring": False},
        {"type": "expense", "amount": 2190, "category": "food", "merchant": "Пятёрочка", "note": "Овощи, крупы, молоко", "occurred_at": d_cur(5), "is_recurring": False},
        {"type": "expense", "amount": 3120, "category": "food", "merchant": "Перекрёсток", "note": "Продукты к ужину", "occurred_at": d_cur(9), "is_recurring": False},
        {"type": "expense", "amount": 2840, "category": "food", "merchant": "ВкусВилл", "note": "Сыр, мясо, фрукты", "occurred_at": d_cur(14), "is_recurring": False},
        {"type": "expense", "amount": 1460, "category": "food", "merchant": "Самокат", "note": "Доставка домой", "occurred_at": d_cur(17), "is_recurring": False},

        {"type": "expense", "amount": 380, "category": "cafe", "merchant": "Surf Coffee", "note": "Латте и круассан", "occurred_at": d_cur(2), "is_recurring": False},
        {"type": "expense", "amount": 520, "category": "cafe", "merchant": "Дринкит", "note": "Раф с собой", "occurred_at": d_cur(4), "is_recurring": False},
        {"type": "expense", "amount": 1450, "category": "cafe", "merchant": "Кофемания (ланч)", "note": "Встреча", "occurred_at": d_cur(7), "is_recurring": False},
        {"type": "expense", "amount": 410, "category": "cafe", "merchant": "Скуратов", "note": "Капучино", "occurred_at": d_cur(10), "is_recurring": False},
        {"type": "expense", "amount": 490, "category": "cafe", "merchant": "Surf Coffee", "note": "Фильтр-кофе и печенье", "occurred_at": d_cur(13), "is_recurring": False},
        {"type": "expense", "amount": 2380, "category": "cafe", "merchant": "Osteria Mario", "note": "Ужин с друзьями", "occurred_at": d_cur(15), "is_recurring": False},
        {"type": "expense", "amount": 460, "category": "cafe", "merchant": "Шоколадница", "note": "Завтрак", "occurred_at": d_cur(18), "is_recurring": False},

        {"type": "expense", "amount": 640, "category": "transport", "merchant": "Яндекс Go", "note": "Домой вечером", "occurred_at": d_cur(3), "is_recurring": False},
        {"type": "expense", "amount": 1200, "category": "transport", "merchant": "Метро / Тройка", "note": "Пополнение карты", "occurred_at": d_cur(6), "is_recurring": False},
        {"type": "expense", "amount": 780, "category": "transport", "merchant": "Яндекс Go", "note": "На вокзал", "occurred_at": d_cur(11), "is_recurring": False},
        {"type": "expense", "amount": 1950, "category": "transport", "merchant": "АЗС Газпромнефть", "note": "Бензин", "occurred_at": d_cur(13), "is_recurring": False},
        {"type": "expense", "amount": 540, "category": "transport", "merchant": "Яндекс Go", "note": "Дождь, такси", "occurred_at": d_cur(16), "is_recurring": False},

        {"type": "expense", "amount": 4890, "category": "shopping", "merchant": "Ozon", "note": "Тёплый свитер и термокружка", "occurred_at": d_cur(8), "is_recurring": False},
        {"type": "expense", "amount": 6750, "category": "shopping", "merchant": "Яндекс Маркет", "note": "Подарки к Новому году", "occurred_at": d_cur(14), "is_recurring": False},
        {"type": "expense", "amount": 550, "category": "shopping", "merchant": "Wildberries", "note": "Мелочи для дома", "occurred_at": d_cur(16), "is_recurring": False},

        {"type": "expense", "amount": 1820, "category": "health", "merchant": "Аптека Горздрав", "note": "Витамины D3 и магний", "occurred_at": d_cur(9), "is_recurring": False},
        {"type": "expense", "amount": 1600, "category": "entertainment", "merchant": "Кино и попкорн", "note": "Вечерний сеанс", "occurred_at": d_cur(15), "is_recurring": False},
        {"type": "expense", "amount": 490, "category": "entertainment", "merchant": "Лабиринт", "note": "Электронная книга", "occurred_at": d_cur(18), "is_recurring": False},

        # --- Previous month ---
        {"type": "income", "amount": 92000, "category": "salary", "merchant": "Зарплата", "note": "Основная выплата", "occurred_at": d_prev(5), "is_recurring": True},
        {"type": "income", "amount": 1200, "category": "cashback", "merchant": "Кэшбэк Т-Банк", "note": "За октябрь", "occurred_at": d_prev(10), "is_recurring": False},

        {"type": "expense", "amount": 21900, "category": "housing", "merchant": "ЖКХ и интернет", "note": "Ежемесячный платёж", "occurred_at": d_prev(2), "is_recurring": True},
        {"type": "expense", "amount": 399, "category": "subscriptions", "merchant": "Яндекс Плюс", "note": "Семейная подписка", "occurred_at": d_prev(3), "is_recurring": True},
        {"type": "expense", "amount": 349, "category": "subscriptions", "merchant": "Telegram Premium", "note": "Подписка", "occurred_at": d_prev(4), "is_recurring": True},
        {"type": "expense", "amount": 599, "category": "subscriptions", "merchant": "Кинопоиск + Амедиатека", "note": "Кино и сериалы", "occurred_at": d_prev(6), "is_recurring": True},
        {"type": "expense", "amount": 650, "category": "subscriptions", "merchant": "Мобильная связь", "note": "Тариф", "occurred_at": d_prev(7), "is_recurring": True},

        {"type": "expense", "amount": 4120, "category": "food", "merchant": "ВкусВилл", "note": "Продукты", "occurred_at": d_prev(3), "is_recurring": False},
        {"type": "expense", "amount": 3890, "category": "food", "merchant": "Пятёрочка", "note": "Продукты", "occurred_at": d_prev(10), "is_recurring": False},
        {"type": "expense", "amount": 4650, "category": "food", "merchant": "Перекрёсток", "note": "Продукты", "occurred_at": d_prev(18), "is_recurring": False},
        {"type": "expense", "amount": 3900, "category": "food", "merchant": "ВкусВилл", "note": "Продукты", "occurred_at": d_prev(25), "is_recurring": False},

        {"type": "expense", "amount": 420, "category": "cafe", "merchant": "Surf Coffee", "note": "Кофе", "occurred_at": d_prev(6), "is_recurring": False},
        {"type": "expense", "amount": 1150, "category": "cafe", "merchant": "Обед в городе", "note": "Будни", "occurred_at": d_prev(12), "is_recurring": False},
        {"type": "expense", "amount": 1680, "category": "cafe", "merchant": "Ужин", "note": "Пятница", "occurred_at": d_prev(21), "is_recurring": False},
        {"type": "expense", "amount": 390, "category": "cafe", "merchant": "Дринкит", "note": "Кофе", "occurred_at": d_prev(26), "is_recurring": False},

        {"type": "expense", "amount": 1200, "category": "transport", "merchant": "Метро / Тройка", "note": "Проездной", "occurred_at": d_prev(4), "is_recurring": False},
        {"type": "expense", "amount": 2100, "category": "transport", "merchant": "АЗС Газпромнефть", "note": "Бензин", "occurred_at": d_prev(15), "is_recurring": False},
        {"type": "expense", "amount": 1450, "category": "transport", "merchant": "Яндекс Go", "note": "Такси", "occurred_at": d_prev(24), "is_recurring": False},

        {"type": "expense", "amount": 5400, "category": "shopping", "merchant": "Ozon", "note": "Для дома", "occurred_at": d_prev(11), "is_recurring": False},
        {"type": "expense", "amount": 2300, "category": "shopping", "merchant": "Wildberries", "note": "Аксессуары", "occurred_at": d_prev(22), "is_recurring": False},

        {"type": "expense", "amount": 2450, "category": "health", "merchant": "Аптека", "note": "Лекарства", "occurred_at": d_prev(16), "is_recurring": False},
        {"type": "expense", "amount": 2900, "category": "entertainment", "merchant": "Концерт", "note": "Билет", "occurred_at": d_prev(20), "is_recurring": False},
    ]

    add_transactions(user_tg_id, items, source="demo", db_path=db_path)

    # Seed 1 active dream with a current-month contribution so the Dream card is rich out of the box
    dl = _add_months(today, 6).isoformat()
    dream = create_dream(user_tg_id, "Поездка в Японию", 180000, dl, saved_amount=30000, db_path=db_path)
    add_dream_contribution(user_tg_id, dream["id"], 12000, "Отложил с зарплаты", db_path=db_path)
