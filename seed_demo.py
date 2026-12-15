"""Script nạp bộ dữ liệu mẫu 1.000 giao dịch vào SQLite để demo đồ án Quản Lý Thu Chi."""

import analytics
import database as db


def main() -> None:
    stats = db.reset_demo_data(total_transactions=1000)
    txs = db.get_transactions()
    budgets = db.get_budgets()
    exp_cats = db.get_categories("expense")
    m12 = analytics.compute_period_metrics(txs, "2026-12", budgets, exp_cats)

    print("Đã nạp dữ liệu mẫu thành công vào:", db.DB_PATH)
    print(f"- Danh mục: {stats['categories']} (6 chi tiêu, 3 thu nhập)")
    print(f"- Hạn mức ngân sách: {stats['budgets']} danh mục")
    print(f"- Tổng số giao dịch: {stats['transactions']} (từ 01/01/2026 đến 15/12/2026)")
    print(
        f"- Tháng 12/2026 ({m12['income_count'] + m12['expense_count']} giao dịch): "
        f"Thu {analytics.format_vnd(m12['total_income'])} | "
        f"Chi {analytics.format_vnd(m12['total_expense'])} | "
        f"Dư {analytics.format_vnd(m12['net_balance'])}"
    )


if __name__ == "__main__":
    main()
