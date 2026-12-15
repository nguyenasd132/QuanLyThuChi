from __future__ import annotations

import sqlite3
import time
from pathlib import Path
from typing import Any

DB_PATH = Path(__file__).resolve().parent / "quan_ly_thu_chi.db"

DEFAULT_EXPENSE_CATEGORIES: list[dict[str, Any]] = [
    {"id": "food", "name": "Ăn uống & Cà phê", "type": "expense", "icon": "restaurant", "hex": "#0037B0", "is_custom": 0},
    {"id": "housing", "name": "Nhà cửa & Tiện ích", "type": "expense", "icon": "home", "hex": "#4D5B94", "is_custom": 0},
    {"id": "transport", "name": "Di chuyển & Xăng xe", "type": "expense", "icon": "directions_car", "hex": "#B45309", "is_custom": 0},
    {"id": "tools", "name": "Thiết bị & Phần mềm", "type": "expense", "icon": "laptop_mac", "hex": "#15803D", "is_custom": 0},
    {"id": "lifestyle", "name": "Giải trí & Sức khỏe", "type": "expense", "icon": "favorite", "hex": "#E11D48", "is_custom": 0},
    {"id": "education", "name": "Học tập & Sách", "type": "expense", "icon": "school", "hex": "#0D9488", "is_custom": 1},
]

DEFAULT_INCOME_CATEGORIES: list[dict[str, Any]] = [
    {"id": "freelance", "name": "Hợp đồng Freelance", "type": "income", "icon": "work", "hex": "#15803D", "is_custom": 0},
    {"id": "salary", "name": "Thu nhập cố định", "type": "income", "icon": "payments", "hex": "#0037B0", "is_custom": 0},
    {"id": "other_in", "name": "Thưởng & Hoàn tiền", "type": "income", "icon": "savings", "hex": "#4D5B94", "is_custom": 0},
]

DEFAULT_BUDGETS: dict[str, int] = {
    "food": 4_500_000,
    "housing": 6_200_000,
    "transport": 1_800_000,
    "tools": 2_500_000,
    "lifestyle": 2_200_000,
    "education": 1_500_000,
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

DEFAULT_TRANSACTIONS: list[dict[str, Any]] = [
    # ===================== THÁNG 12/2026 (Dữ liệu chi tiết để demo) =====================
    {"id": "tx01", "type": "income", "category": "salary", "amount": 16000000, "date": "2026-12-01", "desc": "Lương tháng 12", "note": "Chuyển khoản công ty"},
    {"id": "tx02", "type": "expense", "category": "housing", "amount": 5500000, "date": "2026-12-02", "desc": "Tiền thuê căn hộ studio", "note": "Cố định hàng tháng"},
    {"id": "tx03", "type": "income", "category": "freelance", "amount": 8500000, "date": "2026-12-03", "desc": "Tạm ứng thiết kế App FinTech", "note": "Dự án FinTech 50%"},
    {"id": "tx04", "type": "expense", "category": "housing", "amount": 890000, "date": "2026-12-04", "desc": "Điện, nước & Internet cáp quang", "note": "Hóa đơn tháng 11"},
    {"id": "tx05", "type": "expense", "category": "tools", "amount": 1190000, "date": "2026-12-05", "desc": "Gia hạn Figma Pro & JetBrains", "note": "Chi phí công việc"},
    {"id": "tx06", "type": "expense", "category": "food", "amount": 640000, "date": "2026-12-06", "desc": "Đi siêu thị thực phẩm tuần 1", "note": "WinMart & rau củ"},
    {"id": "tx07", "type": "expense", "category": "transport", "amount": 280000, "date": "2026-12-07", "desc": "Đổ xăng & gửi xe tháng", "note": ""},
    {"id": "tx08", "type": "expense", "category": "education", "amount": 750000, "date": "2026-12-08", "desc": "Khóa học Python & SQL nâng cao", "note": "Udemy / Coursera"},
    {"id": "tx09", "type": "income", "category": "freelance", "amount": 7200000, "date": "2026-12-09", "desc": "Nghiệm thu Landing Page B2B", "note": "Dự án SaaS"},
    {"id": "tx10", "type": "expense", "category": "food", "amount": 950000, "date": "2026-12-09", "desc": "Ăn trưa team & cà phê họp", "note": "Quận 1"},
    {"id": "tx11", "type": "expense", "category": "food", "amount": 820000, "date": "2026-12-10", "desc": "Đi chợ & ăn tối cùng bạn", "note": ""},
    {"id": "tx12", "type": "expense", "category": "transport", "amount": 310000, "date": "2026-12-10", "desc": "Grab đi gặp khách hàng", "note": "Khứ hồi"},
    {"id": "tx13", "type": "expense", "category": "lifestyle", "amount": 1250000, "date": "2026-12-11", "desc": "Gói tập gym 1 tháng & khám nha khoa", "note": "Sức khỏe định kỳ"},
    {"id": "tx14", "type": "income", "category": "other_in", "amount": 1500000, "date": "2026-12-11", "desc": "Thưởng hoàn thành sprint & cashback thẻ", "note": "Hoàn tiền 5%"},
    {"id": "tx15", "type": "expense", "category": "tools", "amount": 1680000, "date": "2026-12-12", "desc": "Mua bàn phím cơ & cáp Thunderbolt", "note": "Nâng cấp góc làm việc"},
    {"id": "tx16", "type": "expense", "category": "food", "amount": 1150000, "date": "2026-12-13", "desc": "Cà phê làm việc & tiệc cuối tuần", "note": "Lẩu & nước uống"},
    {"id": "tx17", "type": "expense", "category": "transport", "amount": 690000, "date": "2026-12-13", "desc": "Bảo dưỡng xe & thay nhớt", "note": "Định kỳ 2.000 km"},
    {"id": "tx18", "type": "expense", "category": "education", "amount": 420000, "date": "2026-12-14", "desc": "Mua sách Clean Architecture & Tài liệu", "note": "Fahasa"},
    {"id": "tx19", "type": "expense", "category": "lifestyle", "amount": 540000, "date": "2026-12-14", "desc": "Vé xem phim IMAX & bắp nước", "note": "Cuối tuần"},
    {"id": "tx20", "type": "expense", "category": "food", "amount": 380000, "date": "2026-12-15", "desc": "Cơm trưa văn phòng & trà sữa", "note": "Hôm nay"},
    {"id": "tx21", "type": "expense", "category": "transport", "amount": 180000, "date": "2026-12-15", "desc": "Đổ xăng & phí cầu đường", "note": "Hôm nay"},

    # ===================== THÁNG 11/2026 =====================
    {"id": "tx22", "type": "income", "category": "salary", "amount": 16000000, "date": "2026-11-01", "desc": "Lương tháng 11", "note": "Chuyển khoản công ty"},
    {"id": "tx23", "type": "expense", "category": "housing", "amount": 6150000, "date": "2026-11-03", "desc": "Thuê nhà + điện nước tháng 11", "note": ""},
    {"id": "tx24", "type": "income", "category": "freelance", "amount": 12500000, "date": "2026-11-06", "desc": "Thiết kế hệ thống UI E-commerce", "note": "Dự án Retail"},
    {"id": "tx25", "type": "expense", "category": "food", "amount": 1450000, "date": "2026-11-09", "desc": "Siêu thị & ăn uống tuần 1-2", "note": ""},
    {"id": "tx26", "type": "expense", "category": "transport", "amount": 850000, "date": "2026-11-12", "desc": "Di chuyển nội thành & xăng xe", "note": ""},
    {"id": "tx27", "type": "expense", "category": "education", "amount": 980000, "date": "2026-11-15", "desc": "Đăng ký thi chứng chỉ & sách chuyên ngành", "note": ""},
    {"id": "tx28", "type": "expense", "category": "food", "amount": 2650000, "date": "2026-11-18", "desc": "Ăn uống & cà phê nửa cuối tháng 11", "note": ""},
    {"id": "tx29", "type": "expense", "category": "tools", "amount": 1200000, "date": "2026-11-20", "desc": "Tên miền & hosting cá nhân", "note": "Gia hạn 1 năm"},
    {"id": "tx30", "type": "expense", "category": "transport", "amount": 550000, "date": "2026-11-23", "desc": "Vé xe khách đi Đà Lạt", "note": "Khứ hồi"},
    {"id": "tx31", "type": "expense", "category": "lifestyle", "amount": 1950000, "date": "2026-11-25", "desc": "Du lịch ngắn ngày Đà Lạt", "note": "Khách sạn & ăn chơi"},
    {"id": "tx32", "type": "income", "category": "other_in", "amount": 900000, "date": "2026-11-28", "desc": "Hoàn tiền mua sắm & lãi tiết kiệm", "note": ""},

    # ===================== THÁNG 10/2026 =====================
    {"id": "tx33", "type": "income", "category": "salary", "amount": 16000000, "date": "2026-10-01", "desc": "Lương tháng 10", "note": "Chuyển khoản công ty"},
    {"id": "tx34", "type": "expense", "category": "housing", "amount": 6100000, "date": "2026-10-03", "desc": "Thuê nhà & tiện ích tháng 10", "note": ""},
    {"id": "tx35", "type": "income", "category": "freelance", "amount": 9500000, "date": "2026-10-08", "desc": "Tư vấn UX & Prototype", "note": "Dự án EduTech"},
    {"id": "tx36", "type": "expense", "category": "food", "amount": 1850000, "date": "2026-10-12", "desc": "Ăn uống & siêu thị nửa đầu tháng 10", "note": ""},
    {"id": "tx37", "type": "expense", "category": "education", "amount": 650000, "date": "2026-10-16", "desc": "Workshop thiết kế hệ thống", "note": ""},
    {"id": "tx38", "type": "expense", "category": "food", "amount": 2100000, "date": "2026-10-20", "desc": "Ăn uống sinh hoạt nửa cuối tháng 10", "note": ""},
    {"id": "tx39", "type": "expense", "category": "transport", "amount": 1350000, "date": "2026-10-21", "desc": "Xăng xe, gửi xe & Grab tháng 10", "note": ""},
    {"id": "tx40", "type": "expense", "category": "tools", "amount": 950000, "date": "2026-10-24", "desc": "Phần mềm bản quyền & iCloud", "note": ""},
    {"id": "tx41", "type": "expense", "category": "lifestyle", "amount": 1600000, "date": "2026-10-28", "desc": "Thể thao, cầu lông & giải trí", "note": ""},

    # ===================== THÁNG 7–9/2026 (Cho biểu đồ xu hướng 6 tháng) =====================
    {"id": "tx42", "type": "income", "category": "salary", "amount": 16000000, "date": "2026-09-01", "desc": "Lương tháng 9", "note": ""},
    {"id": "tx43", "type": "income", "category": "freelance", "amount": 10800000, "date": "2026-09-10", "desc": "Hợp đồng thiết kế Portal", "note": ""},
    {"id": "tx44", "type": "expense", "category": "housing", "amount": 6050000, "date": "2026-09-04", "desc": "Thuê nhà & điện nước tháng 9", "note": ""},
    {"id": "tx45", "type": "expense", "category": "food", "amount": 4350000, "date": "2026-09-18", "desc": "Chi phí ăn uống tháng 9", "note": ""},
    {"id": "tx46", "type": "expense", "category": "lifestyle", "amount": 2800000, "date": "2026-09-24", "desc": "Sức khỏe & giải trí tháng 9", "note": ""},

    {"id": "tx47", "type": "income", "category": "salary", "amount": 16000000, "date": "2026-08-01", "desc": "Lương tháng 8", "note": ""},
    {"id": "tx48", "type": "income", "category": "freelance", "amount": 6200000, "date": "2026-08-12", "desc": "Thiết kế nhận diện thương hiệu", "note": ""},
    {"id": "tx49", "type": "expense", "category": "housing", "amount": 6100000, "date": "2026-08-03", "desc": "Thuê nhà & tiện ích tháng 8", "note": ""},
    {"id": "tx50", "type": "expense", "category": "food", "amount": 4100000, "date": "2026-08-19", "desc": "Chi phí ăn uống tháng 8", "note": ""},
    {"id": "tx51", "type": "expense", "category": "tools", "amount": 2200000, "date": "2026-08-22", "desc": "Phụ kiện công nghệ tháng 8", "note": ""},

    {"id": "tx52", "type": "income", "category": "salary", "amount": 16000000, "date": "2026-07-01", "desc": "Lương tháng 7", "note": ""},
    {"id": "tx53", "type": "income", "category": "freelance", "amount": 8400000, "date": "2026-07-15", "desc": "Thu nhập dự án tháng 7", "note": ""},
    {"id": "tx54", "type": "expense", "category": "housing", "amount": 6000000, "date": "2026-07-03", "desc": "Thuê nhà & tiện ích tháng 7", "note": ""},
    {"id": "tx55", "type": "expense", "category": "food", "amount": 4600000, "date": "2026-07-17", "desc": "Ăn uống & giao lưu tháng 7", "note": ""},
    {"id": "tx56", "type": "expense", "category": "lifestyle", "amount": 3500000, "date": "2026-07-22", "desc": "Du lịch hè cùng bạn bè", "note": ""},
]


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db() -> None:
    """Tạo bảng SQLite và nạp dữ liệu mẫu nếu database còn trống."""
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
                created_at INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (category) REFERENCES categories(id) ON UPDATE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(date);
            CREATE INDEX IF NOT EXISTS idx_transactions_type ON transactions(type);
            CREATE INDEX IF NOT EXISTS idx_transactions_category ON transactions(category);
            """
        )

        cat_count = conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0]
        if cat_count == 0:
            seed_demo_data(conn)


def seed_demo_data(conn: sqlite3.Connection | None = None) -> None:
    own_conn = conn is None
    if own_conn:
        conn = get_connection()
    assert conn is not None

    try:
        conn.executemany(
            """
            INSERT OR IGNORE INTO categories (id, name, type, icon, hex, is_custom)
            VALUES (:id, :name, :type, :icon, :hex, :is_custom)
            """,
            DEFAULT_EXPENSE_CATEGORIES + DEFAULT_INCOME_CATEGORIES,
        )
        conn.executemany(
            """
            INSERT OR IGNORE INTO budgets (category_id, monthly_limit)
            VALUES (?, ?)
            """,
            list(DEFAULT_BUDGETS.items()),
        )
        now = int(time.time())
        tx_rows = [
            {**tx, "created_at": now - idx}
            for idx, tx in enumerate(DEFAULT_TRANSACTIONS)
        ]
        conn.executemany(
            """
            INSERT OR IGNORE INTO transactions (id, type, category, amount, date, desc, note, created_at)
            VALUES (:id, :type, :category, :amount, :date, :desc, :note, :created_at)
            """,
            tx_rows,
        )
        conn.commit()
    finally:
        if own_conn:
            conn.close()


def reset_demo_data() -> dict[str, int]:
    """Xóa sạch dữ liệu cũ và nạp lại toàn bộ bộ dữ liệu mẫu để demo."""
    init_db()
    with get_connection() as conn:
        conn.execute("DELETE FROM transactions")
        conn.execute("DELETE FROM budgets")
        conn.execute("DELETE FROM categories")
        conn.commit()
        seed_demo_data(conn)
        tx_count = conn.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
        cat_count = conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0]
        budget_count = conn.execute("SELECT COUNT(*) FROM budgets").fetchone()[0]
    return {
        "transactions": int(tx_count),
        "categories": int(cat_count),
        "budgets": int(budget_count),
    }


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
            SELECT id, type, category, amount, date, desc, note
            FROM transactions
            ORDER BY date DESC, created_at DESC
            """
        ).fetchall()
    return [dict(r) for r in rows]


def add_transaction(
    tx_type: str,
    category: str,
    amount: int,
    date: str,
    desc: str,
    note: str = "",
) -> str:
    tx_id = f"tx_{int(time.time() * 1000)}"
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO transactions (id, type, category, amount, date, desc, note, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (tx_id, tx_type, category, int(amount), date, desc.strip(), note.strip(), int(time.time())),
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
) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE transactions
            SET type = ?, category = ?, amount = ?, date = ?, desc = ?, note = ?
            WHERE id = ?
            """,
            (tx_type, category, int(amount), date, desc.strip(), note.strip(), tx_id),
        )
        conn.commit()


def delete_transaction(tx_id: str) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM transactions WHERE id = ?", (tx_id,))
        conn.commit()
