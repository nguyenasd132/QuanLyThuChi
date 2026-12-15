"""Module thu thập, làm sạch dữ liệu thực tế (ETL) & quy đổi tỷ giá qua API.

Nguồn dữ liệu thực tế:
- Tên: Daily Household Transactions (Kaggle / mirror công khai trên GitHub)
- URL: https://raw.githubusercontent.com/Rayyan9477/Household-Transactions-Analysis-and-Clustering/main/Daily%20Household%20Transactions.csv
- API tỷ giá: https://open.er-api.com/v6/latest/INR (INR -> VND)
"""

from __future__ import annotations

import csv
import json
import random
import statistics
import urllib.request
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import database as db

DATA_DIR = Path(__file__).resolve().parent / "data"
CSV_PATH = DATA_DIR / "daily_household_transactions.csv"

SOURCE_NAME = "Daily Household Transactions (2015–2018, Kaggle) + Bổ sung mô phỏng (2025–2026)"
SOURCE_URL = (
    "https://raw.githubusercontent.com/Rayyan9477/"
    "Household-Transactions-Analysis-and-Clustering/main/Daily%20Household%20Transactions.csv"
)
FX_API_URL = "https://open.er-api.com/v6/latest/INR"
FALLBACK_INR_TO_VND = 300.0

DATE_FORMATS = (
    "%d/%m/%Y %H:%M:%S",
    "%d/%m/%Y",
    "%d-%m-%Y %H:%M:%S",
    "%d-%m-%Y",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d",
)


def fetch_inr_to_vnd_rate() -> tuple[float, str]:
    """Lấy tỷ giá INR -> VND thực tế từ open.er-api.com (có fallback an toàn)."""
    try:
        req = urllib.request.Request(FX_API_URL, headers={"User-Agent": "QuanLyThuChi-PythonApp/1.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        rate = float(payload["rates"]["VND"])
        if rate > 0:
            return round(rate, 2), "open.er-api.com (API thực tế)"
    except Exception:
        pass
    return FALLBACK_INR_TO_VND, "Tỷ giá dự phòng (300 ₫/INR)"


def ensure_csv_downloaded(force_download: bool = False) -> Path:
    """Đảm bảo file CSV thực tế đã được tải về thư mục data/."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if force_download or not CSV_PATH.exists() or CSV_PATH.stat().st_size == 0:
        req = urllib.request.Request(SOURCE_URL, headers={"User-Agent": "QuanLyThuChi-PythonApp/1.0"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            CSV_PATH.write_bytes(resp.read())
    return CSV_PATH


def _parse_iso_date(raw_date: str) -> str | None:
    s = (raw_date or "").strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(s, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


def _normalize_mode(raw_mode: str) -> str:
    m = (raw_mode or "").strip().lower()
    if "cash" in m:
        return "Tiền mặt"
    if "credit card" in m:
        return "Thẻ tín dụng"
    if "debit card" in m:
        return "Thẻ ghi nợ"
    if "bank" in m or "saving" in m:
        return "Chuyển khoản ngân hàng"
    if "fund" in m or "share" in m or "deposit" in m or "equity" in m:
        return "Quỹ / Chứng khoán"
    return "Chuyển khoản ngân hàng"


def _map_category(raw_cat: str, tx_type: str) -> str:
    c = (raw_cat or "").strip().lower()
    if tx_type == "income":
        if "salary" in c or "bonus" in c or "stipend" in c:
            return "salary"
        if any(k in c for k in ("interest", "dividend", "maturity", "mutual", "fund", "share", "ppf", "deposit")):
            return "investment_in"
        return "other_in"

    # Expense mapping
    if any(k in c for k in ("food", "grocer", "snack", "cafe", "dining")):
        return "food"
    if any(k in c for k in ("transport", "travel", "fuel", "petrol", "cab", "train", "bus")):
        return "transport"
    if any(k in c for k in ("household", "family", "rent", "maid", "electric", "water", "utility", "home", "festiv")):
        return "housing"
    if any(k in c for k in ("subscription", "recharge", "mobile", "internet", "bill", "netflix", "amazon prime")):
        return "subscription"
    if any(k in c for k in ("health", "medical", "doctor", "medicine", "hospital", "grooming", "beauty")):
        return "health"
    if any(k in c for k in ("apparel", "shopping", "gift", "culture", "social", "entertainment", "tourism", "self-development", "education")):
        return "shopping"
    if any(k in c for k in ("investment", "deposit", "fund", "provident", "share", "equity", "tax", "insurance", "life")):
        return "investment_out"
    return "other_exp"


def generate_supplemental_2025_2026_transactions(count_per_year: int = 600, seed: int = 2026) -> list[dict[str, Any]]:
    """Sinh dữ liệu mô phỏng thực tế bằng VNĐ cho năm 2025 và 2026 (đến 15/12/2026)."""
    rng = random.Random(seed)
    exp_templates: dict[str, list[tuple[str, int, int]]] = {
        "food": [
            ("Cơm trưa văn phòng", 35_000, 75_000),
            ("Cà phê sáng làm việc", 28_000, 65_000),
            ("Đi siêu thị WinMart / BHX", 120_000, 420_000),
            ("Ăn tối cùng bạn bè", 110_000, 360_000),
            ("Đặt đồ ăn GrabFood", 55_000, 150_000),
            ("Đi chợ mua thực phẩm tươi", 75_000, 210_000),
            ("Trà sữa & đồ ăn vặt", 35_000, 85_000),
        ],
        "transport": [
            ("Đổ xăng RON 95", 60_000, 105_000),
            ("GrabBike / Xanh SM nội thành", 25_000, 95_000),
            ("Gửi xe văn phòng & trung tâm", 10_000, 35_000),
            ("Bảo dưỡng xe & thay nhớt", 160_000, 450_000),
            ("Vé tàu / xe khách công tác", 180_000, 650_000),
        ],
        "housing": [
            ("Mua đồ dùng gia đình & vệ sinh", 90_000, 320_000),
            ("Sửa chữa thiết bị trong nhà", 150_000, 550_000),
            ("Vật dụng bếp & nội thất nhỏ", 120_000, 420_000),
        ],
        "subscription": [
            ("Gói cước di động 4G/5G", 90_000, 180_000),
            ("Gia hạn iCloud / Google One", 59_000, 225_000),
            ("Gia hạn Netflix / Spotify / YouTube", 79_000, 260_000),
            ("Gói công cụ AI & phần mềm làm việc", 350_000, 550_000),
        ],
        "health": [
            ("Mua thuốc & vitamin Long Châu", 80_000, 320_000),
            ("Gói tập gym / thể thao", 250_000, 650_000),
            ("Khám sức khỏe / nha khoa", 300_000, 1_450_000),
            ("Cắt tóc & chăm sóc cá nhân", 90_000, 280_000),
        ],
        "shopping": [
            ("Mua quần áo & giày dép", 220_000, 950_000),
            ("Vé xem phim & giải trí cuối tuần", 110_000, 320_000),
            ("Mua sách & khóa học online", 120_000, 580_000),
            ("Quà tặng gia đình & bạn bè", 200_000, 750_000),
        ],
        "investment_out": [
            ("Mua chứng chỉ quỹ ETF định kỳ", 1_500_000, 3_500_000),
            ("Gửi tiết kiệm tích lũy online", 2_000_000, 4_500_000),
            ("Đầu tư cổ phiếu dài hạn", 1_800_000, 4_000_000),
        ],
        "other_exp": [
            ("Phí ngân hàng & dịch vụ công", 30_000, 180_000),
            ("Đóng góp quỹ nhóm / sự kiện", 100_000, 350_000),
            ("Chi phí phát sinh khác", 75_000, 290_000),
        ],
    }

    exp_cats = list(exp_templates.keys())
    exp_weights = [40, 18, 10, 9, 7, 10, 2, 4]
    modes = ["Chuyển khoản ngân hàng", "Tiền mặt", "Thẻ tín dụng", "Thẻ ghi nợ", "Quỹ / Chứng khoán"]
    mode_weights = [46, 36, 12, 4, 2]

    def rnd_vnd(val: int, step: int = 1_000) -> int:
        return max(step, round(val / step) * step)

    txs: list[dict[str, Any]] = []
    seq = 1

    for yr in (2025, 2026):
        end_m = 12
        start_dt = date(yr, 1, 1)
        end_dt = date(2026, 12, 15) if yr == 2026 else date(2025, 12, 31)
        span_days = (end_dt - start_dt).days + 1

        # Fixed monthly salary, rent, utilities, and freelance/bonus
        for m in range(1, end_m + 1):
            max_d = 15 if (yr == 2026 and m == 12) else 28
            txs.append({
                "id": f"sim_{yr}_{seq:04d}",
                "type": "income",
                "category": "salary",
                "amount": 25_000_000 if yr == 2026 else 22_500_000,
                "date": f"{yr}-{m:02d}-01",
                "desc": f"Lương tháng {m}/{yr}",
                "note": f"Mô phỏng {yr} · Thu nhập chính",
                "payment_mode": "Chuyển khoản ngân hàng",
            })
            seq += 1

            txs.append({
                "id": f"sim_{yr}_{seq:04d}",
                "type": "expense",
                "category": "housing",
                "amount": 5_500_000 if yr == 2026 else 5_200_000,
                "date": f"{yr}-{m:02d}-02",
                "desc": f"Tiền thuê căn hộ tháng {m}/{yr}",
                "note": f"Mô phỏng {yr} · Cố định",
                "payment_mode": "Chuyển khoản ngân hàng",
            })
            seq += 1

            txs.append({
                "id": f"sim_{yr}_{seq:04d}",
                "type": "expense",
                "category": "housing",
                "amount": rnd_vnd(rng.randint(820_000, 1_350_000), 10_000),
                "date": f"{yr}-{m:02d}-05",
                "desc": f"Điện, nước & Internet tháng {m}/{yr}",
                "note": f"Mô phỏng {yr} · Hóa đơn tiện ích",
                "payment_mode": "Chuyển khoản ngân hàng",
            })
            seq += 1

            # Side income / dividend / bonus
            inc_cat = rng.choice(["other_in", "investment_in"])
            txs.append({
                "id": f"sim_{yr}_{seq:04d}",
                "type": "income",
                "category": inc_cat,
                "amount": rnd_vnd(rng.randint(1_200_000, 6_500_000), 50_000),
                "date": f"{yr}-{m:02d}-{rng.randint(6, max_d):02d}",
                "desc": "Thưởng dự án / Freelance" if inc_cat == "other_in" else "Lãi tiết kiệm & cổ tức",
                "note": f"Mô phỏng {yr} · Thu nhập bổ sung",
                "payment_mode": "Chuyển khoản ngân hàng",
            })
            seq += 1

        # Daily realistic expenses + occasional realistic outliers
        for _ in range(count_per_year):
            cur = start_dt + timedelta(days=rng.randint(0, span_days - 1))
            is_wknd = cur.weekday() >= 5
            cat_id = rng.choices(exp_cats, weights=exp_weights, k=1)[0]
            desc, lo, hi = rng.choice(exp_templates[cat_id])
            amt = rng.randint(lo, hi)
            if is_wknd and cat_id in ("food", "shopping"):
                amt = int(amt * 1.25)
            # 1.5% realistic outlier (e.g., laptop upgrade, travel, medical)
            if rng.random() < 0.015:
                cat_id = rng.choice(["shopping", "health", "investment_out"])
                desc = rng.choice(["Du lịch nghỉ dưỡng cuối tuần", "Nâng cấp thiết bị làm việc", "Đầu tư tích lũy đợt lớn"])
                amt = rng.randint(5_500_000, 14_500_000)

            pm = "Quỹ / Chứng khoán" if cat_id == "investment_out" else rng.choices(modes, weights=mode_weights, k=1)[0]
            txs.append({
                "id": f"sim_{yr}_{seq:04d}",
                "type": "expense",
                "category": cat_id,
                "amount": rnd_vnd(amt, 1_000),
                "date": cur.isoformat(),
                "desc": desc,
                "note": f"Mô phỏng {yr}",
                "payment_mode": pm,
            })
            seq += 1

    return txs


def run_etl_pipeline(force_download: bool = False, include_2025_2026: bool = True) -> dict[str, Any]:
    """Chạy toàn bộ quy trình ETL: Tải CSV thực tế -> Lấy tỷ giá API -> Làm sạch -> Bổ sung 2025–2026 -> Lưu SQLite."""
    csv_file = ensure_csv_downloaded(force_download=force_download)
    fx_rate, fx_source = fetch_inr_to_vnd_rate()

    with csv_file.open("r", encoding="utf-8", errors="replace") as f:
        raw_rows = list(csv.DictReader(f))

    raw_count = len(raw_rows)
    seen_exact: set[tuple[str, ...]] = set()
    duplicates_removed = 0
    transfers_filtered = 0
    invalid_rows_removed = 0
    missing_subcat_filled = 0
    missing_note_filled = 0

    clean_txs: list[dict[str, Any]] = []

    for idx, r in enumerate(raw_rows, start=1):
        row_key = tuple((r.get(k) or "").strip() for k in ("Date", "Mode", "Category", "Subcategory", "Note", "Amount", "Income/Expense", "Currency"))
        if row_key in seen_exact:
            duplicates_removed += 1
            continue
        seen_exact.add(row_key)

        raw_type = (r.get("Income/Expense") or "").strip().lower()
        if raw_type == "transfer-out":
            transfers_filtered += 1
            continue
        if raw_type == "income":
            tx_type = "income"
        elif raw_type == "expense":
            tx_type = "expense"
        else:
            invalid_rows_removed += 1
            continue

        iso_date = _parse_iso_date(r.get("Date") or "")
        try:
            raw_amount = float((r.get("Amount") or "").replace(",", "").strip())
        except ValueError:
            raw_amount = -1.0

        if not iso_date or raw_amount <= 0:
            invalid_rows_removed += 1
            continue

        raw_cat = (r.get("Category") or "Other").strip()
        raw_subcat = (r.get("Subcategory") or "").strip()
        raw_note = (r.get("Note") or "").strip()

        if not raw_subcat:
            missing_subcat_filled += 1
            raw_subcat = "Chung"
        if not raw_note:
            missing_note_filled += 1

        vnd_amount = max(1_000, int(round((raw_amount * fx_rate) / 1_000) * 1_000))
        mapped_cat = _map_category(raw_cat, tx_type)
        payment_mode = _normalize_mode(r.get("Mode") or "")

        # Description readable & informative
        desc = raw_note if raw_note else f"{raw_cat.title()} ({raw_subcat})"
        note_parts = [f"Gốc: {raw_cat}"]
        if raw_subcat != "Chung":
            note_parts.append(raw_subcat)
        note_parts.append(f"{raw_amount:,.0f} INR")
        clean_note = " · ".join(note_parts)

        clean_txs.append(
            {
                "id": f"real_{idx:05d}",
                "type": tx_type,
                "category": mapped_cat,
                "amount": vnd_amount,
                "date": iso_date,
                "desc": desc[:120],
                "note": clean_note[:160],
                "payment_mode": payment_mode,
            }
        )

    if include_2025_2026:
        sim_txs = generate_supplemental_2025_2026_transactions(count_per_year=550, seed=2026)
        clean_txs.extend(sim_txs)

    clean_txs.sort(key=lambda x: (x["date"], x["id"]), reverse=True)

    # Auto-calculate realistic monthly budgets from median monthly spend per category
    monthly_cat_totals: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for tx in clean_txs:
        if tx["type"] == "expense":
            monthly_cat_totals[tx["category"]][tx["date"][:7]] += tx["amount"]

    computed_budgets = dict(db.DEFAULT_BUDGETS)
    for cat in db.DEFAULT_EXPENSE_CATEGORIES:
        cid = cat["id"]
        vals = list(monthly_cat_totals.get(cid, {}).values())
        if vals:
            med = statistics.median(vals)
            # Round budget to nearest 100,000 VND with ~15% buffer
            computed_budgets[cid] = max(500_000, int(round((med * 1.15) / 100_000) * 100_000))

    audit = {
        "source_name": SOURCE_NAME,
        "source_url": SOURCE_URL,
        "fx_rate": fx_rate,
        "fx_source": fx_source,
        "raw_rows": raw_count,
        "duplicates_removed": duplicates_removed,
        "transfers_filtered": transfers_filtered,
        "invalid_rows_removed": invalid_rows_removed,
        "missing_subcategory_filled": missing_subcat_filled,
        "missing_note_filled": missing_note_filled,
        "clean_rows": len(clean_txs),
        "imported_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }

    db.replace_all_data(
        categories=db.DEFAULT_EXPENSE_CATEGORIES + db.DEFAULT_INCOME_CATEGORIES,
        budgets=computed_budgets,
        transactions=clean_txs,
        etl_audit=audit,
    )
    return audit


if __name__ == "__main__":
    res = run_etl_pipeline(force_download=False)
    print("ETL hoàn tất!")
    for k, v in res.items():
        print(f"  - {k}: {v}")
