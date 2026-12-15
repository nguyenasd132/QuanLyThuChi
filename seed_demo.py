"""Script nạp bộ dữ liệu mẫu 1.000 giao dịch trong 3 tháng 10, 11, 12/2026 vào SQLite."""

import analytics
import database as db


def main() -> None:
    stats = db.reset_demo_data(total_transactions=1000)
    txs = db.get_transactions()
    budgets = db.get_budgets()
    exp_cats = db.get_categories("expense")

    print("Đã nạp dữ liệu mẫu thành công vào:", db.DB_PATH)
    print(f"- Tổng số giao dịch: {stats['transactions']} (chỉ trong 3 tháng 10, 11, 12/2026)")
    for ym in ("2026-10", "2026-11", "2026-12"):
        m = analytics.compute_period_metrics(txs, ym, budgets, exp_cats)
        cnt = m["income_count"] + m["expense_count"]
        print(
            f"  + {analytics.format_period_label(ym)} ({cnt} giao dịch): "
            f"Thu {analytics.format_vnd(m['total_income'])} | "
            f"Chi {analytics.format_vnd(m['total_expense'])} | "
            f"Dư {analytics.format_vnd(m['net_balance'])}"
        )


if __name__ == "__main__":
    main()
