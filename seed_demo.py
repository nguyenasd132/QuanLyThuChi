"""Script nạp lại bộ dữ liệu mẫu để demo đồ án Quản Lý Thu Chi (SQLite)."""

import analytics
import database as db


def main() -> None:
    stats = db.reset_demo_data()
    txs = db.get_transactions()
    budgets = db.get_budgets()
    exp_cats = db.get_categories("expense")
    m12 = analytics.compute_period_metrics(txs, "2026-12", budgets, exp_cats)

    print("Đã nạp dữ liệu mẫu thành công vào:", db.DB_PATH)
    print(f"- Danh mục: {stats['categories']} (bao gồm danh mục thu & chi)")
    print(f"- Hạn mức ngân sách: {stats['budgets']} danh mục chi tiêu")
    print(f"- Tổng số giao dịch: {stats['transactions']} (từ Tháng 07/2026 đến 15/12/2026)")
    print(f"- Tháng 12/2026: Thu {analytics.format_vnd(m12['total_income'])} | Chi {analytics.format_vnd(m12['total_expense'])} | Dư {analytics.format_vnd(m12['net_balance'])}")


if __name__ == "__main__":
    main()
