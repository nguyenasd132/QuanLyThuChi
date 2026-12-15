from __future__ import annotations

import math
import statistics
from collections import defaultdict
from datetime import date, timedelta
from typing import Any

VN_WEEKDAYS = ["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "Chủ nhật"]
VN_WEEKDAYS_SHORT = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"]


def format_vnd(amount: float | int) -> str:
    val = round(amount)
    formatted = f"{abs(val):,}".replace(",", ".")
    return f"-{formatted} ₫" if val < 0 else f"{formatted} ₫"


def format_short_vnd(amount: float | int) -> str:
    abs_val = abs(amount)
    sign = "-" if amount < 0 else ""
    if abs_val >= 1_000_000_000:
        num = f"{abs_val / 1_000_000_000:.2f}".rstrip("0").rstrip(".")
        return f"{sign}{num}tỷ"
    if abs_val >= 1_000_000:
        num = f"{abs_val / 1_000_000:.1f}".rstrip("0").rstrip(".")
        return f"{sign}{num}tr"
    if abs_val >= 1_000:
        return f"{sign}{round(abs_val / 1_000)}k"
    return f"{sign}{round(abs_val)}"


def format_date_vn(iso_date: str) -> str:
    parts = iso_date.split("-")
    if len(parts) != 3:
        return iso_date
    return f"{parts[2]}/{parts[1]}/{parts[0]}"


def _week_bounds(iso_date: str) -> tuple[date, date]:
    dt = date.fromisoformat(iso_date)
    monday = dt - timedelta(days=dt.weekday())
    sunday = monday + timedelta(days=6)
    return monday, sunday


def _quarter_bounds(year_str: str, q_num: int) -> tuple[str, str]:
    start_m = (q_num - 1) * 3 + 1
    end_m = start_m + 2
    end_day = 31 if end_m in (3, 12) else 30
    return f"{year_str}-{start_m:02d}-01", f"{year_str}-{end_m:02d}-{end_day:02d}"


def format_period_label(period: str, compact: bool = False) -> str:
    if period == "ALL":
        return "Toàn bộ"
    if period == "LAST-7D":
        return "7 ngày gần đây"
    if period == "LAST-3M":
        return "3 tháng gần đây"
    if period.startswith("RANGE-"):
        parts = period[6:].split("_")
        if len(parts) == 2:
            if compact:
                return f"{parts[0][8:10]}/{parts[0][5:7]}–{parts[1][8:10]}/{parts[1][5:7]}"
            return f"{format_date_vn(parts[0])} – {format_date_vn(parts[1])}"
        return period
    if period.startswith("QUARTER-"):
        parts = period[8:].split("-Q")
        if len(parts) == 2:
            return f"Q{parts[1]}/{parts[0]}" if compact else f"Quý {parts[1]}/{parts[0]}"
        return period
    if period.startswith("WEEK-"):
        try:
            mon, sun = _week_bounds(period[5:])
            return f"Tuần {mon.strftime('%d/%m')}–{sun.strftime('%d/%m')}" if compact else f"Tuần {mon.strftime('%d/%m')} – {sun.strftime('%d/%m/%Y')}"
        except ValueError:
            return period
    if period.startswith("YEAR-"):
        return f"Năm {period[5:]}"
    if len(period) == 10:
        return format_date_vn(period)
    parts = period.split("-")
    if len(parts) == 2:
        prefix = "T" if compact else "Tháng "
        return f"{prefix}{int(parts[1])}/{parts[0]}"
    return period


def format_date_group_label(iso_date: str) -> str:
    try:
        dt = date.fromisoformat(iso_date)
        return f"{VN_WEEKDAYS[dt.weekday()]}, {format_date_vn(iso_date)}"
    except ValueError:
        return format_date_vn(iso_date)


def get_category_meta(
    cat_id: str,
    expense_categories: list[dict[str, Any]],
    income_categories: list[dict[str, Any]],
) -> dict[str, Any]:
    for c in expense_categories + income_categories:
        if c["id"] == cat_id:
            return c
    return {
        "id": cat_id,
        "name": "Khác",
        "type": "expense",
        "icon": "receipt",
        "hex": "#747686",
    }


def get_available_period_presets(transactions: list[dict[str, Any]]) -> list[tuple[str, str]]:
    """Sinh danh sách kỳ chọn nhanh gọn: Tất cả và các năm có dữ liệu."""
    if not transactions:
        return [("ALL", "Tất cả")]
    years = sorted({t["date"][:4] for t in transactions}, reverse=True)
    presets: list[tuple[str, str]] = [("ALL", "Tất cả")]
    for y in years[:4]:
        presets.append((f"YEAR-{y}", y))
    return presets


def _get_anchor_date(transactions: list[dict[str, Any]]) -> date:
    if not transactions:
        return date(2018, 9, 20)
    latest_iso = max(t["date"] for t in transactions)
    try:
        return date.fromisoformat(latest_iso)
    except ValueError:
        return date(2018, 9, 20)


def get_period_transactions(transactions: list[dict[str, Any]], period: str) -> list[dict[str, Any]]:
    if period == "ALL":
        return list(transactions)
    if period.startswith("RANGE-"):
        parts = period[6:].split("_")
        if len(parts) == 2:
            lo, hi = min(parts[0], parts[1]), max(parts[0], parts[1])
            return [t for t in transactions if lo <= t["date"] <= hi]
        return []
    if period.startswith("QUARTER-"):
        parts = period[8:].split("-Q")
        if len(parts) == 2 and parts[1].isdigit():
            lo, hi = _quarter_bounds(parts[0], int(parts[1]))
            return [t for t in transactions if lo <= t["date"] <= hi]
        return []
    if period.startswith("WEEK-"):
        try:
            mon, sun = _week_bounds(period[5:])
            return [t for t in transactions if mon.isoformat() <= t["date"] <= sun.isoformat()]
        except ValueError:
            return []
    if period == "LAST-7D":
        end_dt = _get_anchor_date(transactions)
        start_iso = (end_dt - timedelta(days=6)).isoformat()
        end_iso = end_dt.isoformat()
        return [t for t in transactions if start_iso <= t["date"] <= end_iso]
    if period == "LAST-3M":
        end_dt = _get_anchor_date(transactions)
        start_iso = (end_dt - timedelta(days=89)).isoformat()
        end_iso = end_dt.isoformat()
        return [t for t in transactions if start_iso <= t["date"] <= end_iso]
    if period.startswith("YEAR-"):
        yr = period[5:]
        return [t for t in transactions if t["date"].startswith(yr)]
    if len(period) == 10:
        return [t for t in transactions if t["date"] == period]
    return [t for t in transactions if t["date"].startswith(period)]


def get_previous_period_transactions(transactions: list[dict[str, Any]], period: str) -> list[dict[str, Any]]:
    if period == "ALL":
        return []
    if period.startswith("RANGE-"):
        parts = period[6:].split("_")
        if len(parts) == 2:
            try:
                d1, d2 = date.fromisoformat(parts[0]), date.fromisoformat(parts[1])
                lo, hi = (d1, d2) if d1 <= d2 else (d2, d1)
                span = (hi - lo).days + 1
                prev_hi = lo - timedelta(days=1)
                prev_lo = prev_hi - timedelta(days=span - 1)
                return [t for t in transactions if prev_lo.isoformat() <= t["date"] <= prev_hi.isoformat()]
            except ValueError:
                return []
        return []
    if period.startswith("QUARTER-"):
        parts = period[8:].split("-Q")
        if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
            y, q = int(parts[0]), int(parts[1]) - 1
            if q < 1:
                q = 4
                y -= 1
            lo, hi = _quarter_bounds(str(y), q)
            return [t for t in transactions if lo <= t["date"] <= hi]
        return []
    if period.startswith("WEEK-"):
        try:
            mon, sun = _week_bounds(period[5:])
            prev_mon = (mon - timedelta(days=7)).isoformat()
            prev_sun = (sun - timedelta(days=7)).isoformat()
            return [t for t in transactions if prev_mon <= t["date"] <= prev_sun]
        except ValueError:
            return []
    if period == "LAST-7D":
        end_dt = _get_anchor_date(transactions) - timedelta(days=7)
        start_iso = (end_dt - timedelta(days=6)).isoformat()
        end_iso = end_dt.isoformat()
        return [t for t in transactions if start_iso <= t["date"] <= end_iso]
    if period == "LAST-3M":
        end_dt = _get_anchor_date(transactions) - timedelta(days=90)
        start_iso = (end_dt - timedelta(days=89)).isoformat()
        end_iso = end_dt.isoformat()
        return [t for t in transactions if start_iso <= t["date"] <= end_iso]
    if period.startswith("YEAR-"):
        try:
            prev_y = str(int(period[5:]) - 1)
            return [t for t in transactions if t["date"].startswith(prev_y)]
        except ValueError:
            return []
    if len(period) == 10:
        try:
            prev_dt = date.fromisoformat(period) - timedelta(days=1)
            return [t for t in transactions if t["date"] == prev_dt.isoformat()]
        except ValueError:
            return []
    parts = period.split("-")
    if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
        year, month = int(parts[0]), int(parts[1]) - 1
        if month < 1:
            month = 12
            year -= 1
        prev_ym = f"{year}-{month:02d}"
        return [t for t in transactions if t["date"].startswith(prev_ym)]
    return []


def _period_month_multiplier(period_txs: list[dict[str, Any]], period: str) -> int:
    if period == "LAST-7D" or period.startswith("WEEK-"):
        return 1
    if period == "LAST-3M" or period.startswith("QUARTER-"):
        return 3
    if period == "ALL" or period.startswith("YEAR-") or period.startswith("RANGE-"):
        distinct_months = len({t["date"][:7] for t in period_txs})
        return max(1, distinct_months)
    return 1


def compute_period_metrics(
    transactions: list[dict[str, Any]],
    period: str,
    budgets: dict[str, int],
    expense_categories: list[dict[str, Any]],
) -> dict[str, Any]:
    period_txs = get_period_transactions(transactions, period)
    incomes = [t for t in period_txs if t["type"] == "income"]
    expenses = [t for t in period_txs if t["type"] == "expense"]

    total_income = sum(t["amount"] for t in incomes)
    total_expense = sum(t["amount"] for t in expenses)
    net_balance = total_income - total_expense
    savings_rate = round((net_balance / total_income) * 100) if total_income > 0 else 0

    prev_txs = get_previous_period_transactions(transactions, period)
    prev_income = sum(t["amount"] for t in prev_txs if t["type"] == "income")
    prev_expense = sum(t["amount"] for t in prev_txs if t["type"] == "expense")

    income_delta_pct = round(((total_income - prev_income) / prev_income) * 100) if prev_income > 0 else None
    expense_delta_pct = round(((total_expense - prev_expense) / prev_expense) * 100) if prev_expense > 0 else None

    if len(period) == 10:
        days_in_period = 1
    elif period_txs:
        min_d = date.fromisoformat(min(t["date"] for t in period_txs))
        max_d = date.fromisoformat(max(t["date"] for t in period_txs))
        days_in_period = max(1, (max_d - min_d).days + 1)
    else:
        days_in_period = 30
    avg_daily_expense = round(total_expense / max(1, days_in_period))

    multiplier = _period_month_multiplier(period_txs, period)
    total_budget = sum((budgets.get(c["id"], 1_000_000)) * multiplier for c in expense_categories)
    budget_used_pct = round((total_expense / total_budget) * 100) if total_budget > 0 else 0

    return {
        "total_income": total_income,
        "total_expense": total_expense,
        "income_count": len(incomes),
        "expense_count": len(expenses),
        "net_balance": net_balance,
        "savings_rate": savings_rate,
        "avg_daily_expense": avg_daily_expense,
        "income_delta_pct": income_delta_pct,
        "expense_delta_pct": expense_delta_pct,
        "total_budget": total_budget,
        "budget_used_pct": budget_used_pct,
    }


def compute_category_breakdown(
    period_txs: list[dict[str, Any]],
    period: str,
    budgets: dict[str, int],
    expense_categories: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    expenses = [t for t in period_txs if t["type"] == "expense"]
    total_expense = sum(t["amount"] for t in expenses)
    multiplier = _period_month_multiplier(period_txs, period)

    items: list[dict[str, Any]] = []
    for c in expense_categories:
        cat_txs = [t for t in expenses if t["category"] == c["id"]]
        amount = sum(t["amount"] for t in cat_txs)
        count = len(cat_txs)
        pct = round((amount / total_expense) * 100) if total_expense > 0 else 0
        limit = budgets.get(c["id"], 1_000_000) * multiplier
        budget_pct = round((amount / limit) * 100) if limit > 0 else 0
        items.append(
            {
                **c,
                "amount": amount,
                "count": count,
                "pct": pct,
                "limit": limit,
                "budget_pct": budget_pct,
            }
        )
    items.sort(key=lambda x: x["amount"], reverse=True)
    return items


def _infer_tx_hour(tx: dict[str, Any]) -> int:
    """Suy ra giờ phát sinh hợp lý (0..23) cho biểu đồ 24h theo ngày."""
    desc_l = (tx.get("desc") or "").lower()
    cat = tx.get("category") or ""
    if any(k in desc_l for k in ("sáng", "breakfast", "milk", "bread", "cà phê sáng", "poha")):
        return 7 + (sum(ord(c) for c in tx["id"]) % 3)  # 07h-09h
    if any(k in desc_l for k in ("trưa", "lunch", "cơm trưa")):
        return 11 + (sum(ord(c) for c in tx["id"]) % 3)  # 11h-13h
    if any(k in desc_l for k in ("chiều", "trà sữa", "snack", "chai", "vặt")):
        return 15 + (sum(ord(c) for c in tx["id"]) % 3)  # 15h-17h
    if any(k in desc_l for k in ("tối", "dinner", "lẩu", "pizza", "phim", "nhậu")):
        return 18 + (sum(ord(c) for c in tx["id"]) % 4)  # 18h-21h
    if tx.get("type") == "income" or cat in ("salary", "housing", "subscription"):
        return 9 + (sum(ord(c) for c in tx["id"]) % 3)  # 09h-11h
    return 8 + (sum(ord(c) for c in tx["id"]) % 13)  # 08h-20h


def compute_trend_buckets(
    transactions: list[dict[str, Any]],
    period: str,
    mode: str = "auto",
) -> dict[str, Any]:
    """Tự động điều chỉnh trục thời gian của biểu đồ Xu hướng Thu – Chi theo đúng kỳ đang chọn."""
    p_txs = get_period_transactions(transactions, period)

    # 1. Chọn 1 ngày cụ thể (YYYY-MM-DD) -> Hiển thị 24 giờ trong ngày (00h – 23h)
    if len(period) == 10:
        inc_h = [0] * 24
        exp_h = [0] * 24
        for tx in p_txs:
            h = _infer_tx_hour(tx)
            if tx["type"] == "income":
                inc_h[h] += tx["amount"]
            else:
                exp_h[h] += tx["amount"]
        buckets = [
            {
                "label": f"{h:02d}h",
                "full_label": f"{h:02d}:00 – {h:02d}:59 ({format_date_vn(period)})",
                "income": inc_h[h],
                "expense": exp_h[h],
            }
            for h in range(24)
        ]
        return {
            "subtitle": f"Biến động thu – chi 24 giờ trong ngày {format_date_vn(period)}",
            "buckets": buckets,
        }

    # 2. Chọn theo Tuần (WEEK-YYYY-MM-DD) -> Hiển thị 7 ngày trong tuần (T2 – CN)
    if period.startswith("WEEK-"):
        try:
            start_dt, end_dt = _week_bounds(period[5:])
        except ValueError:
            end_dt = _get_anchor_date(transactions)
            start_dt = end_dt - timedelta(days=6)
        buckets = []
        for offset in range(7):
            cur = start_dt + timedelta(days=offset)
            dt_str = cur.isoformat()
            wd = VN_WEEKDAYS_SHORT[cur.weekday()]
            d_txs = [t for t in p_txs if t["date"] == dt_str]
            buckets.append(
                {
                    "label": f"{wd}\n{cur.strftime('%d/%m')}",
                    "full_label": f"{wd} ({cur.strftime('%d/%m/%Y')})",
                    "income": sum(t["amount"] for t in d_txs if t["type"] == "income"),
                    "expense": sum(t["amount"] for t in d_txs if t["type"] == "expense"),
                }
            )
        return {
            "subtitle": f"Biến động thu – chi 7 ngày trong tuần ({start_dt.strftime('%d/%m')} – {end_dt.strftime('%d/%m/%Y')})",
            "buckets": buckets,
        }

    # 3. Chọn theo Tháng (YYYY-MM) -> Hiển thị 4 tuần trong tháng
    if len(period) == 7 and "-" in period:
        year_str, month_str = period.split("-")
        weeks = [
            {"label": "Tuần 1", "full_label": f"Tuần 1 (01–07/{month_str})", "min": 1, "max": 7, "income": 0, "expense": 0},
            {"label": "Tuần 2", "full_label": f"Tuần 2 (08–14/{month_str})", "min": 8, "max": 14, "income": 0, "expense": 0},
            {"label": "Tuần 3", "full_label": f"Tuần 3 (15–21/{month_str})", "min": 15, "max": 21, "income": 0, "expense": 0},
            {"label": "Tuần 4", "full_label": f"Tuần 4 (22–31/{month_str})", "min": 22, "max": 31, "income": 0, "expense": 0},
        ]
        for tx in p_txs:
            day = int(tx["date"][8:10])
            for wk in weeks:
                if wk["min"] <= day <= wk["max"]:
                    if tx["type"] == "income":
                        wk["income"] += tx["amount"]
                    else:
                        wk["expense"] += tx["amount"]
                    break
        return {
            "subtitle": f"Biến động thu – chi theo tuần trong Tháng {int(month_str)}/{year_str}",
            "buckets": [{k: wk[k] for k in ("label", "full_label", "income", "expense")} for wk in weeks],
        }

    # 4. Chọn theo Năm (YEAR-YYYY) -> Hiển thị 12 tháng trong năm
    if period.startswith("YEAR-"):
        target_year = period[5:]
        months = [f"{target_year}-{m:02d}" for m in range(1, 13)]
        buckets = []
        for ym in months:
            m_txs = [t for t in p_txs if t["date"].startswith(ym)]
            buckets.append(
                {
                    "label": f"T{ym[5:7]}",
                    "full_label": f"Tháng {ym[5:7]}/{target_year}",
                    "income": sum(t["amount"] for t in m_txs if t["type"] == "income"),
                    "expense": sum(t["amount"] for t in m_txs if t["type"] == "expense"),
                }
            )
        return {
            "subtitle": f"Biến động thu – chi 12 tháng trong Năm {target_year}",
            "buckets": buckets,
        }

    # 5. Chọn theo Khoảng ngày (RANGE-start_end)
    if period.startswith("RANGE-"):
        parts = period[6:].split("_")
        if len(parts) == 2:
            try:
                d1, d2 = date.fromisoformat(parts[0]), date.fromisoformat(parts[1])
                lo, hi = (d1, d2) if d1 <= d2 else (d2, d1)
                span = (hi - lo).days + 1
                if span <= 31:
                    buckets = []
                    for i in range(span):
                        cur = lo + timedelta(days=i)
                        ds = cur.isoformat()
                        d_txs = [t for t in p_txs if t["date"] == ds]
                        buckets.append(
                            {
                                "label": cur.strftime("%d/%m"),
                                "full_label": cur.strftime("%d/%m/%Y"),
                                "income": sum(t["amount"] for t in d_txs if t["type"] == "income"),
                                "expense": sum(t["amount"] for t in d_txs if t["type"] == "expense"),
                            }
                        )
                    return {
                        "subtitle": f"Biến động thu – chi theo ngày ({lo.strftime('%d/%m/%Y')} – {hi.strftime('%d/%m/%Y')})",
                        "buckets": buckets,
                    }
                # > 31 days -> group by month
                months = sorted({t["date"][:7] for t in p_txs})
                buckets = [
                    {
                        "label": f"T{int(ym[5:7])}/{ym[2:4]}",
                        "full_label": f"Tháng {ym[5:7]}/{ym[:4]}",
                        "income": sum(t["amount"] for t in p_txs if t["date"].startswith(ym) and t["type"] == "income"),
                        "expense": sum(t["amount"] for t in p_txs if t["date"].startswith(ym) and t["type"] == "expense"),
                    }
                    for ym in months
                ]
                return {
                    "subtitle": f"Biến động thu – chi theo tháng ({lo.strftime('%d/%m/%Y')} – {hi.strftime('%d/%m/%Y')})",
                    "buckets": buckets,
                }
            except ValueError:
                pass

    # 6. Tất cả (ALL) -> So sánh theo năm
    years = sorted({t["date"][:4] for t in transactions}) or ["2026"]
    buckets = [
        {
            "label": f"Năm {yr}",
            "full_label": f"Năm {yr}",
            "income": sum(t["amount"] for t in transactions if t["date"].startswith(yr) and t["type"] == "income"),
            "expense": sum(t["amount"] for t in transactions if t["date"].startswith(yr) and t["type"] == "expense"),
        }
        for yr in years
    ]
    return {
        "subtitle": f"Tổng hợp thu – chi theo năm ({years[0]} – {years[-1]})",
        "buckets": buckets,
    }


def compute_smart_insights(
    period: str,
    metrics: dict[str, Any],
    breakdown: list[dict[str, Any]],
) -> list[dict[str, str]]:
    """Sinh nhận xét tài chính tự động từ dữ liệu SQLite."""
    insights: list[dict[str, str]] = []
    period_lbl = format_period_label(period)

    over_budget = [c for c in breakdown if c["budget_pct"] >= 100 and c["amount"] > 0]
    near_budget = [c for c in breakdown if 85 <= c["budget_pct"] < 100 and c["amount"] > 0]

    if over_budget:
        top_over = over_budget[0]
        insights.append(
            {
                "tone": "danger",
                "icon": "warning",
                "title": f"Vượt ngân sách: {top_over['name']}",
                "body": f"Đã chi {format_vnd(top_over['amount'])} / {format_vnd(top_over['limit'])} ({top_over['budget_pct']}%). Cần cân đối lại trong {period_lbl}.",
            }
        )
    elif near_budget:
        top_near = near_budget[0]
        insights.append(
            {
                "tone": "warning",
                "icon": "notifications_active",
                "title": f"Sắp chạm hạn mức: {top_near['name']}",
                "body": f"Đã dùng {top_near['budget_pct']}% ngân sách ({format_vnd(top_near['amount'])}).",
            }
        )

    if breakdown and breakdown[0]["amount"] > 0:
        top_cat = breakdown[0]
        insights.append(
            {
                "tone": "primary",
                "icon": "pie_chart",
                "title": f"Khoản chi lớn nhất: {top_cat['name']}",
                "body": f"Chiếm {top_cat['pct']}% tổng chi tiêu ({format_vnd(top_cat['amount'])} qua {top_cat['count']} giao dịch).",
            }
        )

    sr = metrics["savings_rate"]
    if metrics["total_income"] > 0:
        if sr >= 25:
            insights.append(
                {
                    "tone": "success",
                    "icon": "verified",
                    "title": f"Tỷ lệ tiết kiệm tốt ({sr}%)",
                    "body": f"Số dư ròng đạt {format_vnd(metrics['net_balance'])}. Chi tiêu TB {format_vnd(metrics['avg_daily_expense'])}/ngày.",
                }
            )
        elif sr >= 0:
            insights.append(
                {
                    "tone": "warning",
                    "icon": "savings",
                    "title": f"Tỷ lệ tiết kiệm trung bình ({sr}%)",
                    "body": f"Số dư ròng {format_vnd(metrics['net_balance'])}. Nên hướng tới ≥ 25% thu nhập.",
                }
            )
        else:
            insights.append(
                {
                    "tone": "danger",
                    "icon": "trending_down",
                    "title": "Chi tiêu đang vượt thu nhập",
                    "body": f"Âm {format_vnd(abs(metrics['net_balance']))} trong {period_lbl}.",
                }
            )

    if not insights:
        insights.append(
            {
                "tone": "primary",
                "icon": "insights",
                "title": f"Chưa có giao dịch trong {period_lbl}",
                "body": "Nhấn “+ Ghi giao dịch” hoặc “Nạp dữ liệu thực tế” để bắt đầu.",
            }
        )
    return insights[:3]


def _percentile(sorted_vals: list[float], p: float) -> float:
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return float(sorted_vals[0])
    k = (len(sorted_vals) - 1) * p
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return float(sorted_vals[int(k)])
    return float(sorted_vals[f] + (sorted_vals[c] - sorted_vals[f]) * (k - f))


def compute_eda_summary(
    transactions: list[dict[str, Any]],
    expense_categories: list[dict[str, Any]],
) -> dict[str, Any]:
    """Tính toàn bộ chỉ số EDA: thống kê mô tả, phân phối, outlier (IQR), boxplot, thứ trong tuần, phương thức thanh toán."""
    expenses = [t for t in transactions if t["type"] == "expense"]
    incomes = [t for t in transactions if t["type"] == "income"]
    exp_vals = sorted(float(t["amount"]) for t in expenses)
    inc_vals = sorted(float(t["amount"]) for t in incomes)

    def desc_stats(vals: list[float]) -> dict[str, float]:
        if not vals:
            return {"count": 0, "mean": 0, "median": 0, "std": 0, "min": 0, "q1": 0, "q3": 0, "iqr": 0, "max": 0, "skew": 0}
        mean_v = statistics.mean(vals)
        std_v = statistics.stdev(vals) if len(vals) > 1 else 0.0
        q1 = _percentile(vals, 0.25)
        med = _percentile(vals, 0.50)
        q3 = _percentile(vals, 0.75)
        iqr = q3 - q1
        skew = 0.0
        if std_v > 0 and len(vals) > 2:
            skew = sum(((x - mean_v) / std_v) ** 3 for x in vals) / len(vals)
        return {
            "count": len(vals),
            "mean": round(mean_v),
            "median": round(med),
            "std": round(std_v),
            "min": round(vals[0]),
            "q1": round(q1),
            "q3": round(q3),
            "iqr": round(iqr),
            "max": round(vals[-1]),
            "skew": round(skew, 2),
        }

    exp_stats = desc_stats(exp_vals)
    inc_stats = desc_stats(inc_vals)

    # 1. Distribution Histogram (tiered VND buckets to show right-skewed distribution clearly)
    hist_bins = [
        ("< 20k", 0, 20_000),
        ("20k–50k", 20_000, 50_000),
        ("50k–100k", 50_000, 100_000),
        ("100k–250k", 100_000, 250_000),
        ("250k–500k", 250_000, 500_000),
        ("500k–1tr", 500_000, 1_000_000),
        ("1tr–5tr", 1_000_000, 5_000_000),
        ("> 5tr", 5_000_000, float("inf")),
    ]
    hist_counts = []
    for lbl, lo, hi in hist_bins:
        cnt = sum(1 for v in exp_vals if lo <= v < hi)
        hist_counts.append({"label": lbl, "count": cnt})

    # 2. IQR Outlier Detection
    upper_fence = exp_stats["q3"] + 1.5 * exp_stats["iqr"]
    outliers = sorted([t for t in expenses if t["amount"] > upper_fence], key=lambda x: x["amount"], reverse=True)

    # 3. Boxplot per expense category (in nghìn ₫ or triệu ₫; use triệu ₫ rounded 2 decimals)
    boxplot_labels: list[str] = []
    boxplot_data: list[list[float]] = []
    for cat in expense_categories:
        c_vals = sorted(float(t["amount"]) for t in expenses if t["category"] == cat["id"])
        if len(c_vals) >= 3:
            q1 = _percentile(c_vals, 0.25)
            med = _percentile(c_vals, 0.50)
            q3 = _percentile(c_vals, 0.75)
            iqr = q3 - q1
            w_low = max(c_vals[0], q1 - 1.5 * iqr)
            w_high = min(c_vals[-1], q3 + 1.5 * iqr)
            boxplot_labels.append(cat["name"].split("&")[0].strip())
            boxplot_data.append(
                [
                    round(w_low / 1_000, 1),
                    round(q1 / 1_000, 1),
                    round(med / 1_000, 1),
                    round(q3 / 1_000, 1),
                    round(w_high / 1_000, 1),
                ]
            )

    # 4. Day-of-week spending pattern
    dow_totals = [0] * 7
    dow_counts = [0] * 7
    for t in expenses:
        try:
            wd = date.fromisoformat(t["date"]).weekday()
            dow_totals[wd] += t["amount"]
            dow_counts[wd] += 1
        except ValueError:
            pass
    dow_data = [
        {
            "label": VN_WEEKDAYS_SHORT[i],
            "total": dow_totals[i],
            "count": dow_counts[i],
            "avg": round(dow_totals[i] / dow_counts[i]) if dow_counts[i] else 0,
        }
        for i in range(7)
    ]

    # 5. Payment Mode Breakdown
    mode_totals: dict[str, int] = defaultdict(int)
    mode_counts: dict[str, int] = defaultdict(int)
    for t in expenses:
        m = t.get("payment_mode") or "Tiền mặt"
        mode_totals[m] += t["amount"]
        mode_counts[m] += 1
    payment_modes = sorted(
        [{"mode": k, "amount": mode_totals[k], "count": mode_counts[k]} for k in mode_totals],
        key=lambda x: x["amount"],
        reverse=True,
    )

    # 6. Category Treemap & Pareto (80/20)
    total_exp = sum(t["amount"] for t in expenses)
    cat_totals = []
    for cat in expense_categories:
        c_txs = [t for t in expenses if t["category"] == cat["id"]]
        amt = sum(t["amount"] for t in c_txs)
        if amt > 0:
            cat_totals.append(
                {
                    "id": cat["id"],
                    "name": cat["name"],
                    "short_name": cat["name"].split("&")[0].strip(),
                    "hex": cat["hex"],
                    "amount": amt,
                    "count": len(c_txs),
                    "pct": round((amt / total_exp) * 100, 1) if total_exp > 0 else 0.0,
                }
            )
    cat_totals.sort(key=lambda x: x["amount"], reverse=True)
    cum_amt = 0
    pareto = []
    for item in cat_totals:
        cum_amt += item["amount"]
        cum_pct = round((cum_amt / total_exp) * 100, 1) if total_exp > 0 else 0.0
        pareto.append({**item, "cum_pct": cum_pct})

    # 7. Monthly Time-Series Cashflow
    monthly_map: dict[str, dict[str, int]] = defaultdict(lambda: {"income": 0, "expense": 0})
    for t in transactions:
        ym = t["date"][:7]
        if t["type"] == "income":
            monthly_map[ym]["income"] += t["amount"]
        else:
            monthly_map[ym]["expense"] += t["amount"]
    monthly_series = []
    for ym in sorted(monthly_map.keys()):
        inc_m = monthly_map[ym]["income"]
        exp_m = monthly_map[ym]["expense"]
        monthly_series.append(
            {
                "ym": ym,
                "label": f"T{int(ym[5:7])}/{ym[2:4]}",
                "income": inc_m,
                "expense": exp_m,
                "net": inc_m - exp_m,
            }
        )

    # 8. Heatmap: Weekday (0..6) x Top 6 Expense Categories — AVERAGE per transaction (nghìn ₫)
    top_cats_hm = cat_totals[:6]
    hm_cat_ids = [c["id"] for c in top_cats_hm]
    hm_cat_labels = [c["short_name"] for c in top_cats_hm]
    hm_sum: dict[tuple[int, int], int] = defaultdict(int)
    hm_cnt: dict[tuple[int, int], int] = defaultdict(int)
    for t in expenses:
        if t["category"] in hm_cat_ids:
            try:
                wd = date.fromisoformat(t["date"]).weekday()
                ci = hm_cat_ids.index(t["category"])
                hm_sum[(wd, ci)] += t["amount"]
                hm_cnt[(wd, ci)] += 1
            except ValueError:
                pass
    heatmap_data = []
    hm_vals: list[float] = []
    for wd in range(7):
        for ci in range(len(hm_cat_ids)):
            cnt = hm_cnt[(wd, ci)]
            avg_k = round((hm_sum[(wd, ci)] / cnt) / 1_000) if cnt > 0 else 0
            if avg_k > 0:
                hm_vals.append(avg_k)
            heatmap_data.append(
                {
                    "value": [wd, ci, avg_k],
                    "name": f"{VN_WEEKDAYS_SHORT[wd]} ({hm_cat_labels[ci]}): {avg_k:,} nghìn ₫".replace(",", "."),
                }
            )
    # Cap color scale at 90th percentile so 1 extreme cell doesn't wash out all other cells
    hm_sorted = sorted(hm_vals)
    hm_max = max(50, round(_percentile(hm_sorted, 0.90))) if hm_sorted else 100

    # 9. Auto EDA Takeaways (Vietnamese narrative insights)
    takeaways: list[str] = []
    if exp_stats["count"] > 0:
        if exp_stats["mean"] > exp_stats["median"] * 1.5:
            takeaways.append(
                f"Phân phối chi tiêu lệch phải mạnh (Skewness = {exp_stats['skew']}), trung bình ({format_vnd(exp_stats['mean'])}) "
                f"cao gấp {exp_stats['mean'] / max(1, exp_stats['median']):.1f} lần trung vị ({format_vnd(exp_stats['median'])}) do có {len(outliers)} khoản chi ngoại lai lớn."
            )
        if len(pareto) >= 2:
            top2_pct = pareto[1]["cum_pct"]
            takeaways.append(
                f"Quy luật Pareto: Chỉ 2 nhóm chi lớn nhất ({pareto[0]['name']} & {pareto[1]['name']}) đã chiếm {top2_pct}% tổng chi tiêu."
            )
        peak_day = max(dow_data, key=lambda d: d["total"])
        low_day = min(dow_data, key=lambda d: d["total"])
        takeaways.append(
            f"Hành vi theo tuần: Chi tiêu cao nhất vào {peak_day['label']} ({format_vnd(peak_day['total'])}, {peak_day['count']} GD) "
            f"và thấp nhất vào {low_day['label']} ({format_vnd(low_day['total'])})."
        )
        if payment_modes:
            pm0 = payment_modes[0]
            pm_pct = round((pm0["amount"] / total_exp) * 100, 1) if total_exp > 0 else 0
            takeaways.append(
                f"Kênh thanh toán chủ đạo: {pm0['mode']} chiếm {pm_pct}% tổng giá trị chi tiêu ({pm0['count']} giao dịch)."
            )

    return {
        "expense_stats": exp_stats,
        "income_stats": inc_stats,
        "histogram": hist_counts,
        "upper_fence": round(upper_fence),
        "outlier_count": len(outliers),
        "outlier_pct": round((len(outliers) / len(expenses)) * 100, 1) if expenses else 0.0,
        "top_outliers": outliers[:10],
        "boxplot_labels": boxplot_labels,
        "boxplot_data": boxplot_data,
        "day_of_week": dow_data,
        "payment_modes": payment_modes,
        "treemap": cat_totals,
        "pareto": pareto,
        "monthly_series": monthly_series,
        "heatmap_cats": hm_cat_labels,
        "heatmap_data": heatmap_data,
        "heatmap_max": max(0.5, hm_max),
        "takeaways": takeaways,
    }
