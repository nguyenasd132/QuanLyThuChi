from __future__ import annotations

from datetime import date, timedelta
from typing import Any

VN_WEEKDAYS = ["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "Chủ nhật"]


def format_vnd(amount: float | int) -> str:
    val = round(amount)
    formatted = f"{abs(val):,}".replace(",", ".")
    return f"-{formatted} ₫" if val < 0 else f"{formatted} ₫"


def format_short_vnd(amount: float | int) -> str:
    abs_val = abs(amount)
    sign = "-" if amount < 0 else ""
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


def format_period_label(period: str, compact: bool = False) -> str:
    if period == "Q4-2026":
        return "Quý 4/2026"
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


def get_period_transactions(transactions: list[dict[str, Any]], period: str) -> list[dict[str, Any]]:
    if period == "Q4-2026":
        return [t for t in transactions if "2026-10-01" <= t["date"] <= "2026-12-31"]
    if len(period) == 10:
        return [t for t in transactions if t["date"] == period]
    return [t for t in transactions if t["date"].startswith(period)]


def get_previous_period_transactions(transactions: list[dict[str, Any]], period: str) -> list[dict[str, Any]]:
    if period == "Q4-2026":
        return [t for t in transactions if "2026-07-01" <= t["date"] <= "2026-09-30"]
    if len(period) == 10:
        try:
            prev_dt = date.fromisoformat(period) - timedelta(days=1)
            prev_iso = prev_dt.isoformat()
            return [t for t in transactions if t["date"] == prev_iso]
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
    elif period == "Q4-2026":
        days_in_period = 92
    elif period == "2026-12":
        days_in_period = 15
    else:
        days_in_period = 30
    avg_daily_expense = round(total_expense / max(1, days_in_period))

    multiplier = 3 if period == "Q4-2026" else 1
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
    multiplier = 3 if period == "Q4-2026" else 1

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


def compute_trend_buckets(
    transactions: list[dict[str, Any]],
    period: str,
    mode: str,
) -> dict[str, Any]:
    weekday_short = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"]

    if mode == "weekly":
        if len(period) == 10:
            try:
                end_dt = date.fromisoformat(period)
            except ValueError:
                end_dt = date(2026, 12, 15)
        else:
            p_txs = get_period_transactions(transactions, period)
            if p_txs:
                latest_iso = max(t["date"] for t in p_txs)
                end_dt = date.fromisoformat(latest_iso)
            elif period == "Q4-2026":
                end_dt = date(2026, 12, 15)
            else:
                try:
                    y, m = map(int, period.split("-"))
                    next_m = date(y + (1 if m == 12 else 0), 1 if m == 12 else m + 1, 1)
                    end_dt = next_m - timedelta(days=1)
                except ValueError:
                    end_dt = date(2026, 12, 15)

        start_dt = end_dt - timedelta(days=6)
        buckets = []
        for offset in range(7):
            cur = start_dt + timedelta(days=offset)
            dt_str = cur.isoformat()
            wd = weekday_short[cur.weekday()]
            d_txs = [t for t in transactions if t["date"] == dt_str]
            buckets.append(
                {
                    "label": f"{wd}\n{cur.strftime('%d/%m')}",
                    "full_label": f"{wd} ({cur.strftime('%d/%m/%Y')})",
                    "income": sum(t["amount"] for t in d_txs if t["type"] == "income"),
                    "expense": sum(t["amount"] for t in d_txs if t["type"] == "expense"),
                }
            )
        return {
            "subtitle": f"Biến động thu – chi 7 ngày ({start_dt.strftime('%d/%m')} – {end_dt.strftime('%d/%m/%Y')})",
            "buckets": buckets,
        }

    if mode == "monthly":
        if period == "Q4-2026":
            months = ["2026-10", "2026-11", "2026-12"]
            buckets = []
            for ym in months:
                m_txs = [t for t in transactions if t["date"].startswith(ym)]
                buckets.append(
                    {
                        "label": f"Tháng {int(ym[5:7])}",
                        "full_label": f"Tháng {ym[5:7]}/2026",
                        "income": sum(t["amount"] for t in m_txs if t["type"] == "income"),
                        "expense": sum(t["amount"] for t in m_txs if t["type"] == "expense"),
                    }
                )
            return {
                "subtitle": "Biến động thu – chi theo tháng trong Quý 4/2026",
                "buckets": buckets,
            }

        target_month = period[:7]
        month_txs = [t for t in transactions if t["date"].startswith(target_month)]
        year_str, month_str = target_month.split("-")
        weeks = [
            {"label": "Tuần 1", "full_label": f"Tuần 1 (01–07/{month_str})", "min": 1, "max": 7, "income": 0, "expense": 0},
            {"label": "Tuần 2", "full_label": f"Tuần 2 (08–14/{month_str})", "min": 8, "max": 14, "income": 0, "expense": 0},
            {"label": "Tuần 3", "full_label": f"Tuần 3 (15–21/{month_str})", "min": 15, "max": 21, "income": 0, "expense": 0},
            {"label": "Tuần 4", "full_label": f"Tuần 4 (22–31/{month_str})", "min": 22, "max": 31, "income": 0, "expense": 0},
        ]
        for tx in month_txs:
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
            "buckets": [
                {k: wk[k] for k in ("label", "full_label", "income", "expense")}
                for wk in weeks
            ],
        }

    target_year = "2026" if period == "Q4-2026" else period[:4]
    months = [f"{target_year}-{m:02d}" for m in range(1, 13)]
    buckets = []
    for ym in months:
        m_txs = [t for t in transactions if t["date"].startswith(ym)]
        buckets.append(
            {
                "label": f"T{ym[5:7]}",
                "full_label": f"Tháng {ym[5:7]}/{target_year}",
                "income": sum(t["amount"] for t in m_txs if t["type"] == "income"),
                "expense": sum(t["amount"] for t in m_txs if t["type"] == "expense"),
            }
        )
    return {
        "subtitle": f"Biến động thu – chi cả năm {target_year} (Tháng 01 – 12)",
        "buckets": buckets,
    }


def compute_smart_insights(
    period: str,
    metrics: dict[str, Any],
    breakdown: list[dict[str, Any]],
) -> list[dict[str, str]]:
    """Sinh nhận xét tài chính tự động từ dữ liệu SQLite (không cần API key)."""
    insights: list[dict[str, str]] = []
    period_lbl = format_period_label(period)

    over_budget = [c for c in breakdown if c["budget_pct"] >= 100]
    near_budget = [c for c in breakdown if 85 <= c["budget_pct"] < 100]

    if over_budget:
        top_over = over_budget[0]
        insights.append(
            {
                "tone": "danger",
                "icon": "warning",
                "title": f"Vượt ngân sách: {top_over['name']}",
                "body": f"Đã chi {format_vnd(top_over['amount'])} / {format_vnd(top_over['limit'])} ({top_over['budget_pct']}%). Nên cân đối lại khoản này trong {period_lbl}.",
            }
        )
    elif near_budget:
        top_near = near_budget[0]
        insights.append(
            {
                "tone": "warning",
                "icon": "notifications_active",
                "title": f"Sắp chạm hạn mức: {top_near['name']}",
                "body": f"Đã dùng {top_near['budget_pct']}% ngân sách ({format_vnd(top_near['amount'])}). Còn lại {format_vnd(max(0, top_near['limit'] - top_near['amount']))}.",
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
        if sr >= 30:
            insights.append(
                {
                    "tone": "success",
                    "icon": "verified",
                    "title": f"Tỷ lệ tiết kiệm tốt ({sr}%)",
                    "body": f"Số dư ròng đạt {format_vnd(metrics['net_balance'])}. Chi tiêu trung bình {format_vnd(metrics['avg_daily_expense'])}/ngày.",
                }
            )
        elif sr >= 0:
            insights.append(
                {
                    "tone": "warning",
                    "icon": "savings",
                    "title": f"Tỷ lệ tiết kiệm ở mức trung bình ({sr}%)",
                    "body": f"Số dư ròng hiện tại {format_vnd(metrics['net_balance'])}. Nên hướng tới mốc ≥ 25% thu nhập.",
                }
            )
        else:
            insights.append(
                {
                    "tone": "danger",
                    "icon": "trending_down",
                    "title": "Chi tiêu đang vượt thu nhập",
                    "body": f"Âm {format_vnd(abs(metrics['net_balance']))} trong {period_lbl}. Hãy rà soát lại các khoản chi phát sinh.",
                }
            )

    if not insights:
        insights.append(
            {
                "tone": "primary",
                "icon": "insights",
                "title": f"Chưa có giao dịch trong {period_lbl}",
                "body": "Nhấn nút “+ Ghi giao dịch” ở góc trên bên phải để bắt đầu theo dõi thu chi.",
            }
        )
    return insights[:3]
