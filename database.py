from __future__ import annotations

import sqlite3
import time
from pathlib import Path
from typing import Any

DB_PATH = Path(__file__).resolve().parent / "quan_ly_thu_chi.db"

DEFAULT_EXPENSE_CATEGORIES: list[dict[str, Any]] = [
    {"id": "food", "name": "Ăn uống & Thực phẩm", "type": "expense", "icon": "restaurant", "hex": "#0037B0", "is_custom": 0},
    {"id": "transport", "name": "Di chuyển & Xăng xe", "type": "expense", "icon": "directions_car", "hex": "#B45309", "is_custom": 0},
    {"id": "housing", "name": "Nhà cửa & Gia đình", "type": "expense", "icon": "home", "hex": "#4D5B94", "is_custom": 0},
    {"id": "subscription", "name": "Dịch vụ & Đăng ký", "type": "expense", "icon": "subscriptions", "hex": "#0D9488", "is_custom": 0},
    {"id": "health", "name": "Sức khỏe & Y tế", "type": "expense", "icon": "medical_services", "hex": "#E11D48", "is_custom": 0},
    {"id": "shopping", "name": "Mua sắm & Giải trí", "type": "expense", "icon": "shopping_bag", "hex": "#7C3AED", "is_custom": 0},
    {"id": "investment_out", "name": "Đầu tư & Tích lũy", "type": "expense", "icon": "trending_up", "hex": "#15803D", "is_custom": 0},
    {"id": "other_exp", "name": "Chi tiêu khác", "type": "expense", "icon": "receipt_long", "hex": "#64748B", "is_custom": 0},
]

DEFAULT_INCOME_CATEGORIES: list[dict[str, Any]] = [
    {"id": "salary", "name": "Lương & Thu nhập chính", "type": "income", "icon": "payments", "hex": "#15803D", "is_custom": 0},
    {"id": "investment_in", "name": "Lãi & Cổ tức đầu tư", "type": "income", "icon": "savings", "hex": "#0037B0", "is_custom": 0},
    {"id": "other_in", "name": "Thưởng & Thu nhập khác", "type": "income", "icon": "card_giftcard", "hex": "#4D5B94", "is_custom": 0},
]

DEFAULT_BUDGETS: dict[str, int] = {
    "food": 3_500_000,
    "transport": 2_000_000,
    "housing": 3_000_000,
    "subscription": 1_200_000,
    "health": 1_500_000,
    "shopping": 2_000_000,
    "investment_out": 5_000_000,
    "other_exp": 1_500_000,
}

CAT_ICON_OPTIONS: list[str] = [
    "shopping_bag", "school", "pets", "flight", "medical_services", "savings",
    "sports_esports", "electric_bolt", "local_cafe", "fitness_center", "card_giftcard", "trending_up",
]

CAT_COLOR_OPTIONS: list[dict[str, str]] = [
    {"hex": "#0037B0", "label": "Xanh dương"},
    {"hex": "#4D5B94", "label": "Xanh lam"},
    {"hex": "#B45309", "label": "Vàng hổ phách"},
    {"hex": "#15803D", "label": "Xanh lá"},
    {"hex": "#E11D48", "label": "Đỏ hồng"},
    {"hex": "#0D9488", "label": "Ngọc lam"},
]

PAYMENT_MODES: list[str] = [
    "Chuyển khoản ngân hàng",
    "Tiền mặt",
    "Thẻ tín dụng",
    "Thẻ ghi nợ",
    "Quỹ / Chứng khoán",
]


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db() -> None:
    """Tạo lược đồ bảng SQLite và nâng cấp cột nếu cần."""
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS categories (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                type TEXT NOT NULL CHECK (type IN ('income', 'expense')),
                icon TEXT NOT NULL DEFAULT 'receipt',
                hex TEXT NOT NULL DEFAULT '#0037B0',
                is_custom INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS budgets (
                category_id TEXT PRIMARY KEY,
                monthly_limit INTEGER NOT NULL CHECK (monthly_limit >= 0),
                FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS transactions (
                id TEXT PRIMARY KEY,
                type TEXT NOT NULL CHECK (type IN ('income', 'expense')),
                category TEXT NOT NULL,
                amount INTEGER NOT NULL CHECK (amount > 0),
                date TEXT NOT NULL,
                desc TEXT NOT NULL,
                note TEXT NOT NULL DEFAULT '',
                payment_mode TEXT NOT NULL DEFAULT 'Tiền mặt',
                created_at INTEGER NOT NULL DEFAULT 0,
                deleted_at INTEGER DEFAULT NULL,
                FOREIGN KEY (category) REFERENCES categories(id) ON UPDATE CASCADE
            );

            CREATE TABLE IF NOT EXISTS etl_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_name TEXT NOT NULL,
                source_url TEXT NOT NULL,
                fx_rate REAL NOT NULL,
                fx_source TEXT NOT NULL,
                raw_rows INTEGER NOT NULL,
                duplicates_removed INTEGER NOT NULL,
                transfers_filtered INTEGER NOT NULL,
                invalid_rows_removed INTEGER NOT NULL,
                missing_subcategory_filled INTEGER NOT NULL,
                missing_note_filled INTEGER NOT NULL,
                clean_rows INTEGER NOT NULL,
                imported_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(date);
            CREATE INDEX IF NOT EXISTS idx_transactions_type ON transactions(type);
            CREATE INDEX IF NOT EXISTS idx_transactions_category ON transactions(category);
            """
        )

        # Safe migration if old DB exists without payment_mode or deleted_at columns
        cols = [r["name"] for r in conn.execute("PRAGMA table_info(transactions)").fetchall()]
        if "payment_mode" not in cols:
            conn.execute("ALTER TABLE transactions ADD COLUMN payment_mode TEXT NOT NULL DEFAULT 'Tiền mặt'")
        if "deleted_at" not in cols:
            conn.execute("ALTER TABLE transactions ADD COLUMN deleted_at INTEGER DEFAULT NULL")
        # Auto-purge trash older than 30 days
        cutoff = int(time.time()) - 30 * 86400
        conn.execute("DELETE FROM transactions WHERE deleted_at IS NOT NULL AND deleted_at < ?", (cutoff,))
        conn.commit()


def replace_all_data(
    categories: list[dict[str, Any]],
    budgets: dict[str, int],
    transactions: list[dict[str, Any]],
    etl_audit: dict[str, Any] | None = None,
) -> dict[str, int]:
    """Thay thế toàn bộ dữ liệu SQLite bằng tập dữ liệu đã làm sạch từ ETL."""
    init_db()
    with get_connection() as conn:
        conn.execute("DELETE FROM transactions")
        conn.execute("DELETE FROM budgets")
        conn.execute("DELETE FROM categories")

        conn.executemany(
            """
            INSERT INTO categories (id, name, type, icon, hex, is_custom)
            VALUES (:id, :name, :type, :icon, :hex, :is_custom)
            """,
            categories,
        )
        conn.executemany(
            """
            INSERT INTO budgets (category_id, monthly_limit)
            VALUES (?, ?)
            """,
            list(budgets.items()),
        )
        now = int(time.time())
        tx_rows = [
            {
                "id": tx["id"],
                "type": tx["type"],
                "category": tx["category"],
                "amount": int(tx["amount"]),
                "date": tx["date"],
                "desc": tx["desc"],
                "note": tx.get("note", ""),
                "payment_mode": tx.get("payment_mode", "Tiền mặt"),
                "created_at": now - idx,
            }
            for idx, tx in enumerate(transactions)
        ]
        conn.executemany(
            """
            INSERT INTO transactions (id, type, category, amount, date, desc, note, payment_mode, created_at)
            VALUES (:id, :type, :category, :amount, :date, :desc, :note, :payment_mode, :created_at)
            """,
            tx_rows,
        )
        if etl_audit:
            conn.execute(
                """
                INSERT INTO etl_runs (
                    source_name, source_url, fx_rate, fx_source,
                    raw_rows, duplicates_removed, transfers_filtered, invalid_rows_removed,
                    missing_subcategory_filled, missing_note_filled, clean_rows, imported_at
                ) VALUES (
                    :source_name, :source_url, :fx_rate, :fx_source,
                    :raw_rows, :duplicates_removed, :transfers_filtered, :invalid_rows_removed,
                    :missing_subcategory_filled, :missing_note_filled, :clean_rows, :imported_at
                )
                """,
                etl_audit,
            )
        conn.commit()
    return {
        "categories": len(categories),
        "budgets": len(budgets),
        "transactions": len(transactions),
    }


def get_latest_etl_run() -> dict[str, Any] | None:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM etl_runs ORDER BY id DESC LIMIT 1").fetchone()
    return dict(row) if row else None


def get_categories(cat_type: str | None = None) -> list[dict[str, Any]]:
    with get_connection() as conn:
        if cat_type:
            rows = conn.execute(
                "SELECT id, name, type, icon, hex, is_custom FROM categories WHERE type = ? ORDER BY is_custom ASC, rowid ASC",
                (cat_type,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, name, type, icon, hex, is_custom FROM categories ORDER BY is_custom ASC, rowid ASC"
            ).fetchall()
    return [dict(r) for r in rows]


def add_category(
    cat_id: str,
    name: str,
    cat_type: str,
    icon: str,
    hex_color: str,
    budget_limit: int | None = None,
) -> dict[str, Any]:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO categories (id, name, type, icon, hex, is_custom)
            VALUES (?, ?, ?, ?, ?, 1)
            """,
            (cat_id, name.strip(), cat_type, icon, hex_color),
        )
        if cat_type == "expense":
            limit_val = max(0, int(budget_limit or 1_000_000))
            conn.execute(
                """
                INSERT INTO budgets (category_id, monthly_limit)
                VALUES (?, ?)
                ON CONFLICT(category_id) DO UPDATE SET monthly_limit = excluded.monthly_limit
                """,
                (cat_id, limit_val),
            )
        conn.commit()
    return {
        "id": cat_id,
        "name": name.strip(),
        "type": cat_type,
        "icon": icon,
        "hex": hex_color,
        "is_custom": 1,
    }


def get_budgets() -> dict[str, int]:
    with get_connection() as conn:
        rows = conn.execute("SELECT category_id, monthly_limit FROM budgets").fetchall()
    return {row["category_id"]: int(row["monthly_limit"]) for row in rows}


def update_budget(category_id: str, monthly_limit: int) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO budgets (category_id, monthly_limit)
            VALUES (?, ?)
            ON CONFLICT(category_id) DO UPDATE SET monthly_limit = excluded.monthly_limit
            """,
            (category_id, max(0, int(monthly_limit))),
        )
        conn.commit()


def get_transactions() -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, type, category, amount, date, desc, note, payment_mode, created_at, deleted_at
            FROM transactions
            WHERE deleted_at IS NULL
            ORDER BY date DESC, created_at DESC
            """
        ).fetchall()
    return [dict(r) for r in rows]


def get_trash_transactions(retention_days: int = 30) -> list[dict[str, Any]]:
    """Lấy danh sách giao dịch trong thùng rác (tự động xóa các mục quá 30 ngày)."""
    now = int(time.time())
    cutoff = now - retention_days * 86400
    with get_connection() as conn:
        conn.execute("DELETE FROM transactions WHERE deleted_at IS NOT NULL AND deleted_at < ?", (cutoff,))
        conn.commit()
        rows = conn.execute(
            """
            SELECT id, type, category, amount, date, desc, note, payment_mode, created_at, deleted_at
            FROM transactions
            WHERE deleted_at IS NOT NULL
            ORDER BY deleted_at DESC
            """
        ).fetchall()
    return [dict(r) for r in rows]


def commit_workspace_snapshot(
    categories: list[dict[str, Any]],
    budgets: dict[str, int],
    active_transactions: list[dict[str, Any]],
    trash_transactions: list[dict[str, Any]],
) -> None:
    """Lưu đồng bộ toàn bộ trạng thái làm việc (danh mục, ngân sách, giao dịch & thùng rác) vào SQLite."""
    init_db()
    now = int(time.time())
    cutoff = now - 30 * 86400
    with get_connection() as conn:
        conn.execute("DELETE FROM transactions")
        conn.execute("DELETE FROM budgets")
        conn.execute("DELETE FROM categories")

        conn.executemany(
            """
            INSERT INTO categories (id, name, type, icon, hex, is_custom)
            VALUES (:id, :name, :type, :icon, :hex, :is_custom)
            """,
            [
                {
                    "id": c["id"],
                    "name": c["name"],
                    "type": c["type"],
                    "icon": c.get("icon", "receipt"),
                    "hex": c.get("hex", "#0037B0"),
                    "is_custom": int(c.get("is_custom", 0)),
                }
                for c in categories
            ],
        )
        conn.executemany(
            "INSERT INTO budgets (category_id, monthly_limit) VALUES (?, ?)",
            [(cid, max(0, int(val))) for cid, val in budgets.items()],
        )

        all_txs = []
        for idx, tx in enumerate(active_transactions):
            all_txs.append(
                {
                    "id": tx["id"],
                    "type": tx["type"],
                    "category": tx["category"],
                    "amount": int(tx["amount"]),
                    "date": tx["date"],
                    "desc": tx["desc"],
                    "note": tx.get("note", ""),
                    "payment_mode": tx.get("payment_mode", "Tiền mặt"),
                    "created_at": int(tx.get("created_at") or (now - idx)),
                    "deleted_at": None,
                }
            )
        for tx in trash_transactions:
            del_ts = int(tx.get("deleted_at") or now)
            if del_ts < cutoff:
                continue
            all_txs.append(
                {
                    "id": tx["id"],
                    "type": tx["type"],
                    "category": tx["category"],
                    "amount": int(tx["amount"]),
                    "date": tx["date"],
                    "desc": tx["desc"],
                    "note": tx.get("note", ""),
                    "payment_mode": tx.get("payment_mode", "Tiền mặt"),
                    "created_at": int(tx.get("created_at") or now),
                    "deleted_at": del_ts,
                }
            )

        conn.executemany(
            """
            INSERT INTO transactions (id, type, category, amount, date, desc, note, payment_mode, created_at, deleted_at)
            VALUES (:id, :type, :category, :amount, :date, :desc, :note, :payment_mode, :created_at, :deleted_at)
            """,
            all_txs,
        )
        conn.commit()


def add_transaction(
    tx_type: str,
    category: str,
    amount: int,
    date: str,
    desc: str,
    note: str = "",
    payment_mode: str = "Chuyển khoản ngân hàng",
) -> str:
    tx_id = f"tx_{int(time.time() * 1000)}"
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO transactions (id, type, category, amount, date, desc, note, payment_mode, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (tx_id, tx_type, category, int(amount), date, desc.strip(), note.strip(), payment_mode, int(time.time())),
        )
        conn.commit()
    return tx_id


def update_transaction(
    tx_id: str,
    tx_type: str,
    category: str,
    amount: int,
    date: str,
    desc: str,
    note: str = "",
    payment_mode: str = "Chuyển khoản ngân hàng",
) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE transactions
            SET type = ?, category = ?, amount = ?, date = ?, desc = ?, note = ?, payment_mode = ?
            WHERE id = ?
            """,
            (tx_type, category, int(amount), date, desc.strip(), note.strip(), payment_mode, tx_id),
        )
        conn.commit()


def delete_transaction(tx_id: str) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM transactions WHERE id = ?", (tx_id,))
        conn.commit()


def restore_transaction(tx: dict[str, Any]) -> None:
    """Khôi phục lại giao dịch vừa xóa vào SQLite (Hoàn tác)."""
    with get_connection() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO transactions (id, type, category, amount, date, desc, note, payment_mode, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                tx["id"],
                tx["type"],
                tx["category"],
                int(tx["amount"]),
                tx["date"],
                tx["desc"],
                tx.get("note", ""),
                tx.get("payment_mode", "Tiền mặt"),
                int(tx.get("created_at") or time.time()),
            ),
        )
        conn.commit()
