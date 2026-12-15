from __future__ import annotations

import random
import sqlite3
import time
from datetime import date, timedelta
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
    "food": 5_500_000,
    "housing": 6_800_000,
    "transport": 2_200_000,
    "tools": 2_500_000,
    "lifestyle": 2_800_000,
    "education": 1_800_000,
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

_EXPENSE_TEMPLATES: dict[str, list[tuple[str, int, int, str]]] = {
    "food": [
        ("Cơm trưa văn phòng", 45_000, 85_000, "Bữa trưa"),
        ("Cà phê sáng làm việc", 35_000, 75_000, "Highlands / Phúc Long"),
        ("Đi siêu thị thực phẩm", 180_000, 520_000, "WinMart / Bách Hóa Xanh"),
        ("Ăn tối cùng bạn bè", 150_000, 420_000, "Quận 1 / Bình Thạnh"),
        ("Bữa sáng bánh mì & sữa", 25_000, 55_000, ""),
        ("Trà sữa & đồ ăn vặt chiều", 45_000, 95_000, ""),
        ("Đặt đồ ăn GrabFood", 65_000, 165_000, "Giao tận nơi"),
        ("Đi chợ mua rau củ & trái cây", 90_000, 240_000, "Chợ sáng"),
        ("Tiệc lẩu / nướng cuối tuần", 280_000, 650_000, "Tụ tập cuối tuần"),
        ("Cà phê tiếp khách hàng", 110_000, 260_000, "Họp dự án"),
    ],
    "housing": [
        ("Mua đồ dùng gia đình", 120_000, 450_000, "Nước giặt, giấy vệ sinh"),
        ("Sửa chữa nhỏ trong phòng", 150_000, 480_000, "Bóng đèn, ổ cắm"),
        ("Phí quản lý & rác sinh hoạt", 150_000, 300_000, "Định kỳ"),
        ("Mua vật dụng bếp & gia vị", 95_000, 280_000, ""),
    ],
    "transport": [
        ("Đổ xăng RON 95", 65_000, 110_000, "Petrolimex"),
        ("Gửi xe văn phòng & trung tâm", 15_000, 45_000, ""),
        ("GrabBike / Xanh SM nội thành", 35_000, 120_000, "Di chuyển"),
        ("GrabCar đi gặp khách hàng", 85_000, 240_000, "Công việc"),
        ("Thay nhớt & rửa xe", 140_000, 320_000, "Bảo dưỡng"),
        ("Phí cầu đường & vé xe", 50_000, 220_000, ""),
    ],
    "tools": [
        ("Gia hạn iCloud / Google One", 59_000, 225_000, "Lưu trữ đám mây"),
        ("Gia hạn Figma / Adobe / JetBrains", 350_000, 1_190_000, "Phần mềm công việc"),
        ("Mua cáp sạc & phụ kiện USB-C", 180_000, 580_000, "Phụ kiện máy tính"),
        ("Gia hạn tên miền & VPS", 250_000, 850_000, "Hạ tầng cá nhân"),
        ("Mua chuột / bàn phím / lót chuột", 320_000, 1_450_000, "Góc làm việc"),
        ("Gói AI & công cụ năng suất", 450_000, 550_000, "Hỗ trợ lập trình"),
    ],
    "lifestyle": [
        ("Vé xem phim & bắp nước", 120_000, 280_000, "CGV / Galaxy"),
        ("Cắt tóc & chăm sóc cá nhân", 120_000, 350_000, ""),
        ("Tiền sân cầu lông / đá bóng", 70_000, 160_000, "Thể thao tuần"),
        ("Mua thuốc & vitamin", 95_000, 380_000, "Nhà thuốc Long Châu"),
        ("Gói tập gym / bơi lội", 350_000, 850_000, "Sức khỏe"),
        ("Mua quần áo & phụ kiện", 280_000, 950_000, ""),
        ("Quà sinh nhật bạn bè / gia đình", 250_000, 750_000, ""),
    ],
    "education": [
        ("Mua sách kỹ năng & công nghệ", 120_000, 380_000, "Fahasa / Tiki"),
        ("Khóa học online Python / SQL", 250_000, 790_000, "Udemy / Coursera"),
        ("In ấn tài liệu & văn phòng phẩm", 35_000, 140_000, "Đồ án"),
        ("Tham gia workshop chuyên ngành", 180_000, 500_000, "Networking"),
    ],
}

_INCOME_TEMPLATES: dict[str, list[tuple[str, int, int, str]]] = {
    "freelance": [
        ("Tạm ứng thiết kế giao diện Web", 3_500_000, 7_500_000, "Khách hàng SME"),
        ("Nghiệm thu dự án Python / Automation", 4_000_000, 9_500_000, "Thanh toán đợt cuối"),
        ("Tư vấn tối ưu UI/UX & Prototype", 2_500_000, 5_500_000, "Dự án ngắn hạn"),
        ("Bảo trì & nâng cấp hệ thống Web", 1_800_000, 4_200_000, "Hợp đồng định kỳ"),
    ],
    "other_in": [
        ("Hoàn tiền thẻ tín dụng (Cashback)", 180_000, 650_000, "Ngân hàng"),
        ("Lãi tiết kiệm trực tuyến", 220_000, 780_000, "Sổ tiết kiệm"),
        ("Thưởng hoàn thành sprint", 800_000, 2_500_000, "Thưởng nóng"),
        ("Thanh lý đồ công nghệ cũ", 450_000, 1_800_000, "Bán lại"),
    ],
}


def generate_demo_transactions(total_count: int = 1000, seed: int = 2026) -> list[dict[str, Any]]:
    """Sinh đúng `total_count` giao dịch thực tế trải đều từ 01/01/2026 đến 15/12/2026."""
    rng = random.Random(seed)
    start_dt = date(2026, 1, 1)
    end_dt = date(2026, 12, 15)
    total_days = (end_dt - start_dt).days + 1

    txs: list[dict[str, Any]] = []
    idx = 1

    def round_vnd(val: int, step: int = 5_000) -> int:
        return max(step, round(val / step) * step)

    # 1. Các khoản cố định hàng tháng (12 tháng x 3 khoản = 36 giao dịch)
    for month in range(1, 13):
        txs.append(
            {
                "id": f"tx_{idx:04d}",
                "type": "income",
                "category": "salary",
                "amount": 16_500_000 if month >= 7 else 15_000_000,
                "date": f"2026-{month:02d}-01",
                "desc": f"Lương cố định tháng {month}/2026",
                "note": "Chuyển khoản công ty",
            }
        )
        idx += 1

        txs.append(
            {
                "id": f"tx_{idx:04d}",
                "type": "expense",
                "category": "housing",
                "amount": 5_500_000,
                "date": f"2026-{month:02d}-02",
                "desc": f"Tiền thuê căn hộ studio T{month}",
                "note": "Cố định hàng tháng",
            }
        )
        idx += 1

        txs.append(
            {
                "id": f"tx_{idx:04d}",
                "type": "expense",
                "category": "housing",
                "amount": round_vnd(rng.randint(780_000, 1_280_000), 10_000),
                "date": f"2026-{month:02d}-04",
                "desc": f"Điện, nước & Internet tháng {month}",
                "note": "Hóa đơn tiện ích",
            }
        )
        idx += 1

    # 2. Thu nhập Freelance & Thưởng hàng tháng (~44 giao dịch)
    for month in range(1, 13):
        max_day = 15 if month == 12 else 28
        for _ in range(2):
            desc, lo, hi, note = rng.choice(_INCOME_TEMPLATES["freelance"])
            day = rng.randint(3, max_day)
            txs.append(
                {
                    "id": f"tx_{idx:04d}",
                    "type": "income",
                    "category": "freelance",
                    "amount": round_vnd(rng.randint(lo, hi), 100_000),
                    "date": f"2026-{month:02d}-{day:02d}",
                    "desc": desc,
                    "note": note,
                }
            )
            idx += 1

        desc, lo, hi, note = rng.choice(_INCOME_TEMPLATES["other_in"])
        day = rng.randint(5, max_day)
        txs.append(
            {
                "id": f"tx_{idx:04d}",
                "type": "income",
                "category": "other_in",
                "amount": round_vnd(rng.randint(lo, hi), 10_000),
                "date": f"2026-{month:02d}-{day:02d}",
                "desc": desc,
                "note": note,
            }
        )
        idx += 1

    # 3. Sinh phần còn lại để đạt đúng `total_count` giao dịch (chủ yếu chi tiêu sinh hoạt hằng ngày)
    expense_cats = ["food", "transport", "lifestyle", "tools", "education", "housing"]
    expense_weights = [46, 22, 14, 8, 6, 4]

    remaining = max(0, total_count - len(txs))
    for _ in range(remaining):
        day_offset = rng.randint(0, total_days - 1)
        tx_date = (start_dt + timedelta(days=day_offset)).isoformat()

        # 4% cơ hội là khoản thu phụ, 96% là chi tiêu hằng ngày
        if rng.random() < 0.04:
            cat_id = "other_in"
            desc, lo, hi, note = rng.choice(_INCOME_TEMPLATES[cat_id])
            txs.append(
                {
                    "id": f"tx_{idx:04d}",
                    "type": "income",
                    "category": cat_id,
                    "amount": round_vnd(rng.randint(lo, hi), 10_000),
                    "date": tx_date,
                    "desc": desc,
                    "note": note,
                }
            )
        else:
            cat_id = rng.choices(expense_cats, weights=expense_weights, k=1)[0]
            desc, lo, hi, note = rng.choice(_EXPENSE_TEMPLATES[cat_id])
            txs.append(
                {
                    "id": f"tx_{idx:04d}",
                    "type": "expense",
                    "category": cat_id,
                    "amount": round_vnd(rng.randint(lo, hi), 5_000),
                    "date": tx_date,
                    "desc": desc,
                    "note": note,
                }
            )
        idx += 1

    txs.sort(key=lambda x: (x["date"], x["id"]), reverse=True)
    return txs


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
            seed_demo_data(conn, total_transactions=1000)


def seed_demo_data(conn: sqlite3.Connection | None = None, total_transactions: int = 1000) -> None:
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
        demo_txs = generate_demo_transactions(total_count=total_transactions)
        tx_rows = [
            {**tx, "created_at": now - idx}
            for idx, tx in enumerate(demo_txs)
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


def reset_demo_data(total_transactions: int = 1000) -> dict[str, int]:
    """Xóa sạch dữ liệu cũ và nạp lại bộ dữ liệu mẫu gồm `total_transactions` giao dịch."""
    init_db()
    with get_connection() as conn:
        conn.execute("DELETE FROM transactions")
        conn.execute("DELETE FROM budgets")
        conn.execute("DELETE FROM categories")
        conn.commit()
        seed_demo_data(conn, total_transactions=total_transactions)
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
