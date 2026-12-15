from __future__ import annotations

import re
import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

from nicegui import ui

import analytics
import database as db

CUSTOM_HEAD_HTML = """
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600&family=JetBrains+Mono:wght@500;600&family=Source+Sans+3:wght@400;600;700&display=swap" rel="stylesheet" />
<link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght,FILL@100..700,0..1&display=block" rel="stylesheet" />
<style>
  :root {
    --primary: #0037B0;
    --primary-container: #1D4ED8;
    --secondary: #4D5B94;
    --success: #15803D;
    --success-bg: #DCFCE7;
    --warning: #B45309;
    --warning-bg: #FEF3C7;
    --danger: #BA1A1A;
    --danger-bg: #FFDAD6;
    --accent: #E11D48;
    --surface: #F6F8FB;
    --card: #FFFFFF;
    --border: #E0E5F0;
    --text: #1A1B23;
    --muted: #434655;
    --subtle: #747686;
  }
  body {
    background-color: var(--surface) !important;
    color: var(--text);
    font-family: 'Source Sans 3', system-ui, -apple-system, sans-serif;
    margin: 0;
  }
  .font-display {
    font-family: 'Fraunces', Georgia, serif;
  }
  .font-mono-num {
    font-family: 'JetBrains Mono', ui-monospace, monospace;
    font-variant-numeric: tabular-nums;
  }
  .ms-icon {
    font-family: 'Material Symbols Outlined';
    font-weight: normal;
    font-style: normal;
    line-height: 1;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    white-space: nowrap;
    user-select: none;
  }
  .app-card {
    background: #FFFFFF;
    border: 1px solid #E0E5F0;
    border-radius: 14px;
    box-shadow: 0 1px 2px rgba(26, 27, 35, 0.03);
  }
  .nicegui-content {
    padding: 0 !important;
  }
</style>
"""

PERIOD_PRESETS = [
    ("2026-12", "Tháng 12/2026"),
    ("2026-11", "Tháng 11/2026"),
    ("2026-10", "Tháng 10/2026"),
    ("Q4-2026", "Quý 4/2026"),
]


@dataclass
class AppState:
    period: str = "2026-12"
    trend_mode: str = "weekly"
    search: str = ""
    type_filter: str = "all"
    category_filter: str = "all"
    sort_by: str = "date-desc"
    ledger_limit: int = 80
    transactions: list[dict[str, Any]] = field(default_factory=list)
    budgets: dict[str, int] = field(default_factory=dict)
    expense_categories: list[dict[str, Any]] = field(default_factory=list)
    income_categories: list[dict[str, Any]] = field(default_factory=list)

    def reload(self) -> None:
        self.transactions = db.get_transactions()
        self.budgets = db.get_budgets()
        self.expense_categories = db.get_categories("expense")
        self.income_categories = db.get_categories("income")

    def default_drawer_date(self) -> str:
        if len(self.period) == 10:
            return self.period
        if self.period == "Q4-2026":
            return "2026-12-15"
        return f"{self.period}-15"


def ms_icon(name: str, size_px: int = 20, color: str = "currentColor", extra_classes: str = "") -> ui.html:
    return ui.html(
        f'<span class="ms-icon {extra_classes}" style="font-size:{size_px}px;color:{color};">{name}</span>',
        sanitize=False,
    )


def slugify_category_id(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    return f"cat_{slug[:16]}_{int(time.time()) % 10000}"


@ui.page("/")
def index_page() -> None:
    ui.add_head_html(CUSTOM_HEAD_HTML)
    ui.page_title("Sổ Chi Tiêu — Quản lý & Phân tích thu chi cá nhân")

    state = AppState()
    state.reload()

    # ---------- Shared refresh helper ----------
    def refresh_all() -> None:
        state.reload()
        render_header_controls.refresh()
        render_kpi_strip.refresh()
        update_trend_card()
        render_spending_card.refresh()
        render_budget_card.refresh()
        render_insights_card.refresh()
        render_ledger_card.refresh()

    def refresh_ledger_and_spending() -> None:
        render_spending_card.refresh()
        render_ledger_card.refresh()

    # ---------- Modals / Dialogs ----------
    tx_dialog = ui.dialog()
    cat_dialog = ui.dialog()
    budget_dialog = ui.dialog()
    date_picker_dialog = ui.dialog()
    demo_dialog = ui.dialog()

    def open_tx_dialog(editing_tx: dict[str, Any] | None = None, preset_type: str | None = None, preset_cat: str | None = None) -> None:
        tx_dialog.clear()
        is_edit = editing_tx is not None
        tx_type_val = editing_tx["type"] if is_edit else (preset_type or "expense")

        with tx_dialog, ui.card().classes("w-full max-w-[460px] p-0 rounded-2xl overflow-hidden"):
            # Header
            with ui.row().classes("w-full items-center justify-between px-6 py-4 bg-[#F6F8FB] border-b border-[#E0E5F0]"):
                with ui.column().classes("gap-0"):
                    ui.label("Chỉnh sửa giao dịch" if is_edit else "Ghi giao dịch mới").classes(
                        "font-display text-[20px] font-semibold text-[#1A1B23]"
                    )
                    ui.label("Dữ liệu được lưu trực tiếp vào SQLite").classes("text-xs text-[#747686]")
                ui.button(icon="close", on_click=tx_dialog.close).props("flat round dense").classes("text-[#434655]")

            # Body
            with ui.column().classes("w-full px-6 py-5 gap-4"):
                form_state = {
                    "type": tx_type_val,
                    "category": (
                        editing_tx["category"]
                        if is_edit
                        else (preset_cat or (state.expense_categories[0]["id"] if tx_type_val == "expense" else state.income_categories[0]["id"]))
                    ),
                }

                # Type Toggle
                type_toggle = ui.toggle(
                    {"expense": "Chi tiêu", "income": "Thu nhập"},
                    value=form_state["type"],
                ).props("no-caps spread unelevated toggle-color=primary").classes("w-full border border-[#E0E5F0] rounded-lg")

                # Amount
                amount_input = ui.number(
                    label="Số tiền (VNĐ) *",
                    value=editing_tx["amount"] if is_edit else None,
                    min=1000,
                    step=10000,
                    placeholder="Ví dụ: 150000",
                ).props("outlined dense").classes("w-full font-mono-num")

                # Category select + quick add
                def get_cat_options(t: str) -> dict[str, str]:
                    cats = state.expense_categories if t == "expense" else state.income_categories
                    return {c["id"]: c["name"] for c in cats}

                with ui.row().classes("w-full items-end gap-2 no-wrap"):
                    cat_select = ui.select(
                        options=get_cat_options(form_state["type"]),
                        value=form_state["category"],
                        label="Danh mục *",
                    ).props("outlined dense").classes("flex-1")

                    ui.button(
                        "+ Mới",
                        on_click=lambda: open_cat_dialog(default_type=form_state["type"], return_to_tx=True),
                    ).props("outline no-caps dense").classes("h-10 px-3 text-xs font-semibold text-[#0037B0] border-[#C4C5D7]")

                def on_type_change(e: Any) -> None:
                    new_t = e.value
                    form_state["type"] = new_t
                    opts = get_cat_options(new_t)
                    cat_select.options = opts
                    first_key = next(iter(opts.keys()), "")
                    cat_select.value = first_key
                    cat_select.update()

                type_toggle.on_value_change(on_type_change)

                # Date
                date_input = ui.input(
                    label="Ngày giao dịch *",
                    value=editing_tx["date"] if is_edit else state.default_drawer_date(),
                ).props("outlined dense type=date").classes("w-full")

                # Description
                desc_input = ui.input(
                    label="Mô tả giao dịch *",
                    value=editing_tx["desc"] if is_edit else "",
                    placeholder="Ví dụ: Cà phê làm việc với khách hàng",
                ).props("outlined dense").classes("w-full")

                # Note
                note_input = ui.textarea(
                    label="Ghi chú (tùy chọn)",
                    value=editing_tx.get("note", "") if is_edit else "",
                    placeholder="Thông tin thêm, mã dự án...",
                ).props("outlined dense rows=2").classes("w-full")

                def handle_save() -> None:
                    amt = amount_input.value
                    desc = (desc_input.value or "").strip()
                    dt_val = (date_input.value or "").strip()
                    cat_val = cat_select.value
                    if not amt or amt <= 0:
                        ui.notify("Vui lòng nhập số tiền hợp lệ (> 0).", type="warning")
                        return
                    if not desc:
                        ui.notify("Vui lòng nhập mô tả giao dịch.", type="warning")
                        return
                    if not dt_val or len(dt_val) != 10:
                        ui.notify("Vui lòng chọn ngày hợp lệ.", type="warning")
                        return
                    if not cat_val:
                        ui.notify("Vui lòng chọn danh mục.", type="warning")
                        return

                    if is_edit and editing_tx:
                        db.update_transaction(
                            tx_id=editing_tx["id"],
                            tx_type=form_state["type"],
                            category=cat_val,
                            amount=int(round(amt)),
                            date=dt_val,
                            desc=desc,
                            note=note_input.value or "",
                        )
                        ui.notify("Đã cập nhật giao dịch.", type="positive")
                    else:
                        db.add_transaction(
                            tx_type=form_state["type"],
                            category=cat_val,
                            amount=int(round(amt)),
                            date=dt_val,
                            desc=desc,
                            note=note_input.value or "",
                        )
                        ui.notify("Đã thêm giao dịch mới vào SQLite.", type="positive")
                    tx_dialog.close()
                    refresh_all()

                def handle_delete() -> None:
                    if editing_tx:
                        db.delete_transaction(editing_tx["id"])
                        ui.notify("Đã xóa giao dịch.", type="info")
                        tx_dialog.close()
                        refresh_all()

                # Footer buttons
                with ui.row().classes("w-full items-center justify-between pt-2 border-t border-[#E0E5F0]"):
                    if is_edit:
                        ui.button("Xóa giao dịch", icon="delete", on_click=handle_delete).props(
                            "flat no-caps color=negative"
                        )
                    else:
                        ui.element("div")
                    with ui.row().classes("gap-2"):
                        ui.button("Hủy", on_click=tx_dialog.close).props("flat no-caps").classes("text-[#434655]")
                        ui.button(
                            "Lưu thay đổi" if is_edit else "Lưu giao dịch",
                            on_click=handle_save,
                        ).props("unelevated no-caps").classes("bg-[#0037B0] text-white font-semibold px-4 rounded-lg")

        tx_dialog.open()

    def open_cat_dialog(default_type: str = "expense", return_to_tx: bool = False) -> None:
        cat_dialog.clear()
        cat_state = {
            "type": default_type,
            "icon": db.CAT_ICON_OPTIONS[0],
            "hex": db.CAT_COLOR_OPTIONS[0]["hex"],
        }

        with cat_dialog, ui.card().classes("w-full max-w-[440px] p-0 rounded-2xl overflow-hidden"):
            with ui.row().classes("w-full items-center justify-between px-6 py-4 bg-[#F6F8FB] border-b border-[#E0E5F0]"):
                ui.label("Thêm danh mục mới").classes("font-display text-[20px] font-semibold text-[#1A1B23]")
                ui.button(icon="close", on_click=cat_dialog.close).props("flat round dense").classes("text-[#434655]")

            with ui.column().classes("w-full px-6 py-5 gap-4"):
                name_input = ui.input(
                    label="Tên danh mục *",
                    placeholder="Ví dụ: Học tập, Mua sắm, Thú cưng...",
                ).props("outlined dense").classes("w-full")

                type_toggle = ui.toggle(
                    {"expense": "Chi tiêu", "income": "Thu nhập"},
                    value=cat_state["type"],
                ).props("no-caps spread unelevated toggle-color=primary").classes("w-full border border-[#E0E5F0] rounded-lg")

                budget_input = ui.number(
                    label="Ngân sách dự kiến / tháng (VNĐ)",
                    value=1_500_000,
                    min=0,
                    step=100_000,
                ).props("outlined dense").classes("w-full font-mono-num")
                budget_input.set_visibility(cat_state["type"] == "expense")

                def on_cat_type_change(e: Any) -> None:
                    cat_state["type"] = e.value
                    budget_input.set_visibility(e.value == "expense")

                type_toggle.on_value_change(on_cat_type_change)

                # Icon selector
                ui.label("Biểu tượng").classes("text-xs font-semibold text-[#434655] -mb-2")
                icon_buttons: dict[str, ui.button] = {}
                with ui.row().classes("w-full gap-1.5 flex-wrap"):
                    for ic in db.CAT_ICON_OPTIONS:
                        btn = ui.button(icon=ic).props("flat dense").classes(
                            "w-9 h-9 rounded-lg border"
                        )
                        icon_buttons[ic] = btn

                def select_icon(chosen: str) -> None:
                    cat_state["icon"] = chosen
                    for k, b in icon_buttons.items():
                        if k == chosen:
                            b.classes(replace="w-9 h-9 rounded-lg border border-[#0037B0] bg-[#DCE1FF] text-[#0037B0]")
                        else:
                            b.classes(replace="w-9 h-9 rounded-lg border border-[#E0E5F0] bg-white text-[#434655]")

                for ic, btn in icon_buttons.items():
                    btn.on_click(lambda _, x=ic: select_icon(x))
                select_icon(cat_state["icon"])

                # Color selector
                ui.label("Màu sắc nhận diện").classes("text-xs font-semibold text-[#434655] -mb-2")
                color_buttons: dict[str, ui.button] = {}
                with ui.row().classes("w-full gap-2 flex-wrap"):
                    for col in db.CAT_COLOR_OPTIONS:
                        cbtn = ui.button(col["label"]).props("flat no-caps dense").classes("px-2.5 py-1 rounded-full text-xs border")
                        color_buttons[col["hex"]] = cbtn

                def select_color(chosen_hex: str) -> None:
                    cat_state["hex"] = chosen_hex
                    for hx, b in color_buttons.items():
                        if hx == chosen_hex:
                            b.style(f"background:{hx};color:#FFFFFF;border-color:{hx};")
                        else:
                            b.style(f"background:#FFFFFF;color:{hx};border-color:#E0E5F0;")

                for hx, b in color_buttons.items():
                    b.on_click(lambda _, x=hx: select_color(x))
                select_color(cat_state["hex"])

                def handle_save_cat() -> None:
                    nm = (name_input.value or "").strip()
                    if not nm:
                        ui.notify("Vui lòng nhập tên danh mục.", type="warning")
                        return
                    new_id = slugify_category_id(nm)
                    db.add_category(
                        cat_id=new_id,
                        name=nm,
                        cat_type=cat_state["type"],
                        icon=cat_state["icon"],
                        hex_color=cat_state["hex"],
                        budget_limit=int(budget_input.value or 1_000_000) if cat_state["type"] == "expense" else None,
                    )
                    ui.notify(f"Đã tạo danh mục “{nm}”.", type="positive")
                    cat_dialog.close()
                    refresh_all()
                    if return_to_tx:
                        open_tx_dialog(preset_type=cat_state["type"], preset_cat=new_id)

                with ui.row().classes("w-full justify-end gap-2 pt-2 border-t border-[#E0E5F0]"):
                    ui.button("Hủy", on_click=cat_dialog.close).props("flat no-caps").classes("text-[#434655]")
                    ui.button("Tạo danh mục", on_click=handle_save_cat).props("unelevated no-caps").classes(
                        "bg-[#0037B0] text-white font-semibold px-4 rounded-lg"
                    )

        cat_dialog.open()

    def open_budget_dialog(cat: dict[str, Any]) -> None:
        budget_dialog.clear()
        current_limit = state.budgets.get(cat["id"], 1_000_000)
        with budget_dialog, ui.card().classes("w-full max-w-[380px] p-0 rounded-2xl overflow-hidden"):
            with ui.row().classes("w-full items-center justify-between px-5 py-4 bg-[#F6F8FB] border-b border-[#E0E5F0]"):
                ui.label("Điều chỉnh ngân sách tháng").classes("font-display text-[18px] font-semibold text-[#1A1B23]")
                ui.button(icon="close", on_click=budget_dialog.close).props("flat round dense").classes("text-[#434655]")

            with ui.column().classes("w-full px-5 py-4 gap-4"):
                with ui.row().classes("items-center gap-2.5"):
                    with ui.element("div").classes("w-9 h-9 rounded-lg flex items-center justify-center").style(
                        f"background:{cat['hex']}18;"
                    ):
                        ms_icon(cat["icon"], 20, cat["hex"])
                    with ui.column().classes("gap-0"):
                        ui.label(cat["name"]).classes("text-sm font-semibold text-[#1A1B23]")
                        ui.label(f"Hiện tại: {analytics.format_vnd(current_limit)} / tháng").classes("text-xs text-[#747686]")

                limit_input = ui.number(
                    label="Hạn mức mới (VNĐ / tháng)",
                    value=current_limit,
                    min=0,
                    step=100_000,
                ).props("outlined dense").classes("w-full font-mono-num")

                def save_budget() -> None:
                    val = limit_input.value
                    if val is None or val < 0:
                        ui.notify("Hạn mức phải ≥ 0.", type="warning")
                        return
                    db.update_budget(cat["id"], int(round(val)))
                    ui.notify(f"Đã cập nhật ngân sách “{cat['name']}”.", type="positive")
                    budget_dialog.close()
                    refresh_all()

                with ui.row().classes("w-full justify-end gap-2 pt-2 border-t border-[#E0E5F0]"):
                    ui.button("Hủy", on_click=budget_dialog.close).props("flat no-caps").classes("text-[#434655]")
                    ui.button("Cập nhật", on_click=save_budget).props("unelevated no-caps").classes(
                        "bg-[#0037B0] text-white font-semibold px-4 rounded-lg"
                    )
        budget_dialog.open()

    def open_date_picker() -> None:
        date_picker_dialog.clear()
        with date_picker_dialog, ui.card().classes("p-4 rounded-2xl"):
            ui.label("Chọn ngày cụ thể").classes("font-display text-base font-semibold text-[#1A1B23] mb-2")
            dt_widget = ui.date(value=state.default_drawer_date())

            def apply_date() -> None:
                if dt_widget.value:
                    state.period = dt_widget.value
                    date_picker_dialog.close()
                    refresh_all()

            with ui.row().classes("w-full justify-end gap-2 mt-2"):
                ui.button("Đóng", on_click=date_picker_dialog.close).props("flat no-caps")
                ui.button("Xem ngày này", on_click=apply_date).props("unelevated no-caps").classes("bg-[#0037B0] text-white")
        date_picker_dialog.open()

    def open_demo_reset_dialog() -> None:
        demo_dialog.clear()
        with demo_dialog, ui.card().classes("w-full max-w-[400px] p-5 rounded-2xl gap-3"):
            with ui.row().classes("items-center gap-2"):
                ms_icon("database", 22, "#0037B0")
                ui.label("Nạp lại dữ liệu mẫu demo").classes("font-display text-[18px] font-semibold text-[#1A1B23]")
            ui.label(
                "Khôi phục bộ dữ liệu mẫu gồm 1.000 giao dịch (01/01/2026 – 15/12/2026), 9 danh mục và 6 hạn mức ngân sách vào SQLite."
            ).classes("text-sm text-[#434655] leading-relaxed")

            def confirm_reset() -> None:
                stats = db.reset_demo_data(total_transactions=1000)
                state.period = "2026-12"
                state.search = ""
                state.type_filter = "all"
                state.category_filter = "all"
                state.ledger_limit = 80
                demo_dialog.close()
                refresh_all()
                ui.notify(
                    f"Đã nạp lại {stats['transactions']} giao dịch mẫu & {stats['categories']} danh mục!",
                    type="positive",
                )

            with ui.row().classes("w-full justify-end gap-2 pt-2 border-t border-[#E0E5F0]"):
                ui.button("Hủy", on_click=demo_dialog.close).props("flat no-caps").classes("text-[#434655]")
                ui.button("Nạp dữ liệu mẫu", icon="restart_alt", on_click=confirm_reset).props(
                    "unelevated no-caps"
                ).classes("bg-[#0037B0] text-white font-semibold px-4 rounded-lg")
        demo_dialog.open()

    # ---------- Sticky Top Header ----------
    with ui.header().classes("bg-white/95 backdrop-blur border-b border-[#E0E5F0] text-[#1A1B23] px-4 lg:px-6 py-2.5 shadow-none"):
        with ui.row().classes("w-full max-w-[1320px] mx-auto items-center justify-between gap-3 flex-wrap"):
            # Brand
            with ui.row().classes("items-center gap-3"):
                with ui.element("div").classes(
                    "w-9 h-9 rounded-xl bg-[#0037B0] text-white flex items-center justify-center shadow-sm"
                ):
                    ms_icon("account_balance_wallet", 20, "#FFFFFF")
                with ui.column().classes("gap-0"):
                    ui.label("Sổ Chi Tiêu").classes("font-display text-[19px] font-semibold leading-tight text-[#1A1B23]")
                    ui.label("Python Web App · SQLite").classes("text-[11px] font-semibold tracking-wide text-[#4D5B94]")

            # Period Controls + CTA
            @ui.refreshable
            def render_header_controls() -> None:
                with ui.row().classes("items-center gap-2 flex-wrap"):
                    with ui.row().classes("items-center bg-[#F0F3F9] p-1 rounded-xl gap-1"):
                        for p_code, p_label in PERIOD_PRESETS:
                            active = state.period == p_code
                            btn_cls = (
                                "px-3 py-1 rounded-lg text-xs font-semibold bg-white text-[#0037B0] shadow-xs"
                                if active
                                else "px-3 py-1 rounded-lg text-xs font-semibold text-[#434655] hover:bg-white/60"
                            )
                            ui.button(
                                p_label,
                                on_click=lambda _, pc=p_code: (setattr(state, "period", pc), refresh_all()),
                            ).props("flat no-caps dense").classes(btn_cls)

                    is_custom_day = len(state.period) == 10
                    day_lbl = analytics.format_date_vn(state.period) if is_custom_day else "Chọn ngày"
                    ui.button(
                        day_lbl,
                        icon="calendar_month",
                        on_click=open_date_picker,
                    ).props("outline no-caps dense").classes(
                        "px-3 h-8 rounded-lg text-xs font-semibold "
                        + ("border-[#0037B0] text-[#0037B0] bg-[#DCE1FF]/40" if is_custom_day else "border-[#C4C5D7] text-[#434655]")
                    )

                    ui.button(
                        "Dữ liệu mẫu",
                        icon="restart_alt",
                        on_click=open_demo_reset_dialog,
                    ).props("outline no-caps dense").classes(
                        "px-3 h-8 rounded-lg text-xs font-semibold border-[#C4C5D7] text-[#434655] hover:text-[#0037B0]"
                    ).tooltip("Khôi phục bộ dữ liệu mẫu để demo")

                    ui.button(
                        "Ghi giao dịch",
                        icon="add",
                        on_click=lambda: open_tx_dialog(),
                    ).props("unelevated no-caps").classes(
                        "bg-[#0037B0] hover:bg-[#1D4ED8] text-white font-semibold px-4 h-9 rounded-xl text-sm shadow-xs"
                    )

            render_header_controls()

    # ---------- Main Content Container ----------
    with ui.column().classes("w-full max-w-[1320px] mx-auto px-4 lg:px-6 py-6 gap-6"):
        # 1. KPI Summary Strip
        @ui.refreshable
        def render_kpi_strip() -> None:
            metrics = analytics.compute_period_metrics(
                state.transactions, state.period, state.budgets, state.expense_categories
            )
            period_lbl = analytics.format_period_label(state.period)

            def delta_badge(pct: int | None, good_when_up: bool = True) -> None:
                if pct is None:
                    ui.label("Không có kỳ trước").classes("text-[11px] text-[#747686]")
                    return
                is_good = (pct >= 0) if good_when_up else (pct <= 0)
                bg = "#DCFCE7" if is_good else "#FFDAD6"
                fg = "#14532D" if is_good else "#93000A"
                sign = "+" if pct > 0 else ""
                ui.label(f"{sign}{pct}% so với kỳ trước").classes(
                    "text-[11px] font-semibold px-2 py-0.5 rounded-full"
                ).style(f"background:{bg};color:{fg};")

            with ui.element("div").classes("w-full grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4"):
                # Card 1: Thu nhập
                with ui.element("div").classes("app-card p-5 flex flex-col gap-2"):
                    with ui.row().classes("w-full items-center justify-between"):
                        ui.label(f"Tổng thu nhập · {period_lbl}").classes("text-xs font-semibold text-[#434655]")
                        with ui.element("div").classes("w-8 h-8 rounded-lg bg-[#DCFCE7] flex items-center justify-center"):
                            ms_icon("south_west", 18, "#15803D")
                    ui.label(analytics.format_vnd(metrics["total_income"])).classes(
                        "font-mono-num text-[22px] font-semibold text-[#15803D]"
                    )
                    with ui.row().classes("items-center justify-between w-full"):
                        delta_badge(metrics["income_delta_pct"], good_when_up=True)
                        ui.label(f"{metrics['income_count']} khoản").classes("text-xs text-[#747686]")

                # Card 2: Chi tiêu
                with ui.element("div").classes("app-card p-5 flex flex-col gap-2"):
                    with ui.row().classes("w-full items-center justify-between"):
                        ui.label(f"Tổng chi tiêu · {period_lbl}").classes("text-xs font-semibold text-[#434655]")
                        with ui.element("div").classes("w-8 h-8 rounded-lg bg-[#FFDAD6] flex items-center justify-center"):
                            ms_icon("north_east", 18, "#BA1A1A")
                    ui.label(analytics.format_vnd(metrics["total_expense"])).classes(
                        "font-mono-num text-[22px] font-semibold text-[#1A1B23]"
                    )
                    with ui.row().classes("items-center justify-between w-full"):
                        delta_badge(metrics["expense_delta_pct"], good_when_up=False)
                        ui.label(f"{metrics['expense_count']} khoản").classes("text-xs text-[#747686]")

                # Card 3: Số dư ròng
                net = metrics["net_balance"]
                net_color = "#0037B0" if net >= 0 else "#BA1A1A"
                with ui.element("div").classes("app-card p-5 flex flex-col gap-2"):
                    with ui.row().classes("w-full items-center justify-between"):
                        ui.label("Số dư ròng & Tiết kiệm").classes("text-xs font-semibold text-[#434655]")
                        with ui.element("div").classes("w-8 h-8 rounded-lg bg-[#DCE1FF] flex items-center justify-center"):
                            ms_icon("savings", 18, "#0037B0")
                    ui.label(analytics.format_vnd(net)).classes(
                        "font-mono-num text-[22px] font-semibold"
                    ).style(f"color:{net_color};")
                    with ui.row().classes("items-center justify-between w-full"):
                        ui.label(f"Tỷ lệ tiết kiệm: {metrics['savings_rate']}%").classes(
                            "text-[11px] font-semibold px-2 py-0.5 rounded-full bg-[#F0F3F9] text-[#1D2C63]"
                        )
                        ui.label("Thu − Chi").classes("text-xs text-[#747686]")

                # Card 4: Tiến độ ngân sách
                b_pct = metrics["budget_used_pct"]
                b_color = "#BA1A1A" if b_pct >= 100 else ("#B45309" if b_pct >= 80 else "#15803D")
                with ui.element("div").classes("app-card p-5 flex flex-col gap-2"):
                    with ui.row().classes("w-full items-center justify-between"):
                        ui.label("Chi TB/ngày & Ngân sách").classes("text-xs font-semibold text-[#434655]")
                        with ui.element("div").classes("w-8 h-8 rounded-lg bg-[#FEF3C7] flex items-center justify-center"):
                            ms_icon("speed", 18, "#B45309")
                    ui.label(f"{analytics.format_vnd(metrics['avg_daily_expense'])}/ngày").classes(
                        "font-mono-num text-[20px] font-semibold text-[#1A1B23]"
                    )
                    with ui.row().classes("items-center justify-between w-full"):
                        ui.label(f"Đã dùng {b_pct}% ngân sách").classes(
                            "text-[11px] font-semibold"
                        ).style(f"color:{b_color};")
                        ui.label(analytics.format_short_vnd(metrics["total_budget"])).classes("text-xs font-mono-num text-[#747686]")

        render_kpi_strip()

        # 2. Main 12-Column Grid
        with ui.element("div").classes("w-full grid grid-cols-1 lg:grid-cols-12 gap-6 items-start"):
            # LEFT 7 COLUMNS: Charts & Budget
            with ui.column().classes("lg:col-span-7 w-full gap-6"):
                # 2A. Trend Chart Card (persistent EChart instance for reliable live updates)
                def build_trend_chart_options() -> tuple[str, dict[str, Any]]:
                    trend_data = analytics.compute_trend_buckets(state.transactions, state.period, state.trend_mode)
                    buckets = trend_data["buckets"]
                    income_vals = [round(b["income"] / 1_000_000, 2) for b in buckets]
                    expense_vals = [round(b["expense"] / 1_000_000, 2) for b in buckets]
                    opts = {
                        "animationDuration": 350,
                        "tooltip": {
                            "trigger": "axis",
                            "axisPointer": {"type": "shadow"},
                            "backgroundColor": "#1A1B23",
                            "borderWidth": 0,
                            "textStyle": {"color": "#F6F8FB", "fontFamily": "Source Sans 3"},
                            "valueFormatter": None,
                        },
                        "legend": {
                            "top": 0,
                            "right": 0,
                            "textStyle": {"color": "#434655", "fontSize": 12},
                            "icon": "circle",
                        },
                        "grid": {"left": "2%", "right": "2%", "bottom": "4%", "top": "16%", "containLabel": True},
                        "xAxis": {
                            "type": "category",
                            "data": [b["label"] for b in buckets],
                            "axisLine": {"lineStyle": {"color": "#E0E5F0"}},
                            "axisLabel": {"color": "#434655", "fontSize": 11, "interval": 0},
                        },
                        "yAxis": {
                            "type": "value",
                            "name": "triệu ₫",
                            "nameTextStyle": {"color": "#747686", "fontSize": 11, "padding": [0, 0, 0, 8]},
                            "splitLine": {"lineStyle": {"color": "#F0F3F9", "type": "dashed"}},
                            "axisLabel": {
                                "color": "#747686",
                                "fontSize": 11,
                                "formatter": "{value}tr",
                            },
                        },
                        "series": [
                            {
                                "name": "Thu nhập (tr ₫)",
                                "type": "bar",
                                "barMaxWidth": 26,
                                "itemStyle": {"color": "#15803D", "borderRadius": [6, 6, 0, 0]},
                                "data": income_vals,
                            },
                            {
                                "name": "Chi tiêu (tr ₫)",
                                "type": "bar",
                                "barMaxWidth": 26,
                                "itemStyle": {"color": "#0037B0", "borderRadius": [6, 6, 0, 0]},
                                "data": expense_vals,
                            },
                        ],
                    }
                    opts["tooltip"].pop("valueFormatter", None)
                    return trend_data["subtitle"], opts

                with ui.element("div").classes("app-card w-full p-5 flex flex-col gap-4"):
                    with ui.row().classes("w-full items-start justify-between gap-3 flex-wrap"):
                        with ui.column().classes("gap-0.5"):
                            ui.label("Xu hướng Thu – Chi").classes("font-display text-[19px] font-semibold text-[#1A1B23]")
                            trend_subtitle_lbl = ui.label("").classes("text-xs text-[#747686]")

                        @ui.refreshable
                        def render_trend_mode_buttons() -> None:
                            with ui.row().classes("bg-[#F0F3F9] p-1 rounded-xl gap-1"):
                                for mode_key, mode_lbl in [("weekly", "Tuần"), ("monthly", "Tháng"), ("yearly", "Năm")]:
                                    active = state.trend_mode == mode_key
                                    cls = (
                                        "px-3 py-1 rounded-lg text-xs font-semibold bg-white text-[#0037B0] shadow-xs"
                                        if active
                                        else "px-3 py-1 rounded-lg text-xs font-semibold text-[#434655]"
                                    )
                                    ui.button(
                                        mode_lbl,
                                        on_click=lambda _, mk=mode_key: (setattr(state, "trend_mode", mk), update_trend_card()),
                                    ).props("flat no-caps dense").classes(cls)

                        render_trend_mode_buttons()

                    init_sub, init_opts = build_trend_chart_options()
                    trend_subtitle_lbl.set_text(init_sub)
                    trend_chart = ui.echart(init_opts).classes("w-full h-[270px]")

                def update_trend_card() -> None:
                    sub, new_opts = build_trend_chart_options()
                    trend_subtitle_lbl.set_text(sub)
                    render_trend_mode_buttons.refresh()
                    trend_chart.options.clear()
                    trend_chart.options.update(new_opts)
                    trend_chart.update()

                # 2B. Spending Structure Card
                @ui.refreshable
                def render_spending_card() -> None:
                    period_txs = analytics.get_period_transactions(state.transactions, state.period)
                    breakdown = analytics.compute_category_breakdown(
                        period_txs, state.period, state.budgets, state.expense_categories
                    )
                    total_exp = sum(c["amount"] for c in breakdown)

                    with ui.element("div").classes("app-card w-full p-5 flex flex-col gap-4"):
                        with ui.row().classes("w-full items-center justify-between gap-2 flex-wrap"):
                            with ui.column().classes("gap-0.5"):
                                ui.label("Cơ cấu chi tiêu").classes("font-display text-[19px] font-semibold text-[#1A1B23]")
                                ui.label("Nhấn vào danh mục để lọc nhanh sổ giao dịch").classes("text-xs text-[#747686]")
                            with ui.row().classes("gap-2 items-center"):
                                if state.category_filter != "all":
                                    ui.button(
                                        "Xóa lọc",
                                        icon="filter_alt_off",
                                        on_click=lambda: (setattr(state, "category_filter", "all"), refresh_ledger_and_spending()),
                                    ).props("flat no-caps dense").classes("text-xs font-semibold text-[#BA1A1A]")
                                ui.button(
                                    "Thêm danh mục",
                                    icon="add",
                                    on_click=lambda: open_cat_dialog("expense"),
                                ).props("outline no-caps dense").classes("text-xs font-semibold text-[#0037B0] border-[#C4C5D7] px-2.5 rounded-lg")

                        with ui.element("div").classes("w-full grid grid-cols-1 md:grid-cols-12 gap-4 items-center"):
                            # Donut Chart
                            pie_data = [
                                {"name": c["name"], "value": c["amount"], "itemStyle": {"color": c["hex"]}}
                                for c in breakdown
                                if c["amount"] > 0
                            ]
                            if not pie_data:
                                pie_data = [{"name": "Chưa có chi tiêu", "value": 1, "itemStyle": {"color": "#E0E5F0"}}]

                            donut_opts = {
                                "tooltip": {"trigger": "item", "formatter": "{b}: {c} ₫ ({d}%)"},
                                "series": [
                                    {
                                        "name": "Chi tiêu",
                                        "type": "pie",
                                        "radius": ["56%", "84%"],
                                        "avoidLabelOverlap": True,
                                        "itemStyle": {"borderRadius": 6, "borderColor": "#FFFFFF", "borderWidth": 2},
                                        "label": {
                                            "show": True,
                                            "position": "center",
                                            "formatter": f"Tổng chi\n{analytics.format_short_vnd(total_exp)}",
                                            "fontSize": 14,
                                            "fontWeight": 600,
                                            "color": "#1A1B23",
                                        },
                                        "data": pie_data,
                                    }
                                ],
                            }
                            with ui.element("div").classes("md:col-span-5"):
                                ui.echart(donut_opts).classes("w-full h-[220px]")

                            # Category Breakdown List
                            with ui.column().classes("md:col-span-7 w-full gap-2"):
                                for c in breakdown:
                                    selected = state.category_filter == c["id"]
                                    row_cls = (
                                        "w-full px-3 py-2.5 rounded-xl border transition cursor-pointer "
                                        + (
                                            "border-[#0037B0] bg-[#DCE1FF]/35"
                                            if selected
                                            else "border-[#F0F3F9] bg-[#F6F8FB]/70 hover:bg-[#F0F3F9]"
                                        )
                                    )

                                    def toggle_cat(cid: str = c["id"]) -> None:
                                        state.category_filter = "all" if state.category_filter == cid else cid
                                        refresh_ledger_and_spending()

                                    with ui.row().classes(row_cls + " items-center justify-between").on("click", toggle_cat):
                                        with ui.row().classes("items-center gap-2.5"):
                                            with ui.element("div").classes("w-8 h-8 rounded-lg flex items-center justify-center").style(
                                                f"background:{c['hex']}1A;"
                                            ):
                                                ms_icon(c["icon"], 18, c["hex"])
                                            with ui.column().classes("gap-0"):
                                                ui.label(c["name"]).classes("text-sm font-semibold text-[#1A1B23]")
                                                ui.label(f"{c['count']} giao dịch · {c['pct']}%").classes("text-[11px] text-[#747686]")
                                        ui.label(analytics.format_vnd(c["amount"])).classes("font-mono-num text-sm font-semibold text-[#1A1B23]")

                render_spending_card()

                # 2C. Budget Tracker Card
                @ui.refreshable
                def render_budget_card() -> None:
                    period_txs = analytics.get_period_transactions(state.transactions, state.period)
                    breakdown = analytics.compute_category_breakdown(
                        period_txs, state.period, state.budgets, state.expense_categories
                    )

                    with ui.element("div").classes("app-card w-full p-5 flex flex-col gap-4"):
                        with ui.row().classes("w-full items-center justify-between"):
                            with ui.column().classes("gap-0.5"):
                                ui.label("Theo dõi ngân sách").classes("font-display text-[19px] font-semibold text-[#1A1B23]")
                                ui.label(f"Hạn mức theo danh mục · {analytics.format_period_label(state.period)}").classes("text-xs text-[#747686]")

                        with ui.column().classes("w-full gap-3.5"):
                            for c in breakdown:
                                pct = c["budget_pct"]
                                bar_color = "#BA1A1A" if pct >= 100 else ("#B45309" if pct >= 80 else c["hex"])
                                status_txt = "Vượt hạn mức" if pct >= 100 else ("Sắp chạm mức" if pct >= 80 else "Trong tầm kiểm soát")
                                status_bg = "#FFDAD6" if pct >= 100 else ("#FEF3C7" if pct >= 80 else "#DCFCE7")
                                status_fg = "#93000A" if pct >= 100 else ("#78350F" if pct >= 80 else "#14532D")

                                with ui.column().classes("w-full gap-1.5 pb-3 border-b border-[#F0F3F9] last:border-b-0 last:pb-0"):
                                    with ui.row().classes("w-full items-center justify-between gap-2"):
                                        with ui.row().classes("items-center gap-2"):
                                            ms_icon(c["icon"], 18, c["hex"])
                                            ui.label(c["name"]).classes("text-sm font-semibold text-[#1A1B23]")
                                            ui.label(status_txt).classes("text-[10px] font-semibold px-2 py-0.5 rounded-full").style(
                                                f"background:{status_bg};color:{status_fg};"
                                            )
                                        with ui.row().classes("items-center gap-2"):
                                            ui.label(
                                                f"{analytics.format_vnd(c['amount'])} / {analytics.format_vnd(c['limit'])}"
                                            ).classes("font-mono-num text-xs font-semibold text-[#434655]")
                                            ui.button(
                                                icon="edit",
                                                on_click=lambda _, cat_item=c: open_budget_dialog(cat_item),
                                            ).props("flat round dense size=sm").classes("text-[#747686] hover:text-[#0037B0]").tooltip("Sửa hạn mức")

                                    # Progress bar
                                    fill_w = min(100, pct)
                                    with ui.element("div").classes("w-full h-2 rounded-full bg-[#E8ECF5] overflow-hidden"):
                                        ui.element("div").classes("h-full rounded-full transition-all").style(
                                            f"width:{fill_w}%;background:{bar_color};"
                                        )

                render_budget_card()

            # RIGHT 5 COLUMNS: Smart Insights + Transaction Ledger
            with ui.column().classes("lg:col-span-5 w-full gap-6"):
                # 2D. Smart Insights Card (offline, SQLite-powered)
                @ui.refreshable
                def render_insights_card() -> None:
                    period_txs = analytics.get_period_transactions(state.transactions, state.period)
                    metrics = analytics.compute_period_metrics(
                        state.transactions, state.period, state.budgets, state.expense_categories
                    )
                    breakdown = analytics.compute_category_breakdown(
                        period_txs, state.period, state.budgets, state.expense_categories
                    )
                    insights = analytics.compute_smart_insights(state.period, metrics, breakdown)

                    tone_styles = {
                        "danger": ("#FFDAD6", "#93000A", "#BA1A1A"),
                        "warning": ("#FEF3C7", "#78350F", "#B45309"),
                        "success": ("#DCFCE7", "#14532D", "#15803D"),
                        "primary": ("#DCE1FF", "#1D2C63", "#0037B0"),
                    }

                    with ui.element("div").classes("app-card w-full p-5 flex flex-col gap-3"):
                        with ui.row().classes("w-full items-center justify-between"):
                            with ui.row().classes("items-center gap-2"):
                                ms_icon("auto_awesome", 20, "#0037B0")
                                ui.label("Phân tích tự động").classes("font-display text-[18px] font-semibold text-[#1A1B23]")
                            ui.label("Từ SQLite").classes("text-[11px] font-semibold px-2 py-0.5 rounded-full bg-[#F0F3F9] text-[#4D5B94]")

                        with ui.column().classes("w-full gap-2.5"):
                            for ins in insights:
                                bg, fg, ic_col = tone_styles.get(ins["tone"], tone_styles["primary"])
                                with ui.row().classes("w-full items-start gap-3 p-3 rounded-xl").style(f"background:{bg}66;"):
                                    ms_icon(ins["icon"], 19, ic_col, "mt-0.5")
                                    with ui.column().classes("gap-0.5 flex-1"):
                                        ui.label(ins["title"]).classes("text-xs font-bold").style(f"color:{fg};")
                                        ui.label(ins["body"]).classes("text-xs text-[#434655] leading-relaxed")

                render_insights_card()

                # 2E. Transaction Ledger Card
                @ui.refreshable
                def render_ledger_card() -> None:
                    period_txs = analytics.get_period_transactions(state.transactions, state.period)

                    filtered = []
                    q = state.search.strip().lower()
                    for tx in period_txs:
                        if state.type_filter != "all" and tx["type"] != state.type_filter:
                            continue
                        if state.category_filter != "all" and tx["category"] != state.category_filter:
                            continue
                        if q:
                            cat_meta = analytics.get_category_meta(tx["category"], state.expense_categories, state.income_categories)
                            haystack = f"{tx['desc']} {tx.get('note', '')} {cat_meta['name']}".lower()
                            if q not in haystack:
                                continue
                        filtered.append(tx)

                    if state.sort_by == "amount-desc":
                        filtered.sort(key=lambda x: x["amount"], reverse=True)
                    elif state.sort_by == "amount-asc":
                        filtered.sort(key=lambda x: x["amount"])
                    else:
                        filtered.sort(key=lambda x: x["date"], reverse=True)

                    with ui.element("div").classes("app-card w-full p-5 flex flex-col gap-4"):
                        with ui.row().classes("w-full items-center justify-between"):
                            with ui.column().classes("gap-0"):
                                ui.label("Sổ giao dịch").classes("font-display text-[19px] font-semibold text-[#1A1B23]")
                                ui.label(f"{len(filtered)} / {len(period_txs)} giao dịch trong kỳ").classes("text-xs text-[#747686]")
                            if state.search or state.type_filter != "all" or state.category_filter != "all":
                                ui.button(
                                    "Đặt lại",
                                    on_click=lambda: (
                                        setattr(state, "search", ""),
                                        setattr(state, "type_filter", "all"),
                                        setattr(state, "category_filter", "all"),
                                        refresh_ledger_and_spending(),
                                    ),
                                ).props("flat no-caps dense").classes("text-xs font-semibold text-[#0037B0]")

                        # Search & Filters
                        with ui.column().classes("w-full gap-2.5"):
                            search_box = ui.input(
                                value=state.search,
                                placeholder="Tìm theo mô tả, ghi chú, danh mục...",
                            ).props("outlined dense clearable").classes("w-full")
                            search_box.on_value_change(
                                lambda e: (setattr(state, "search", e.value or ""), render_ledger_card.refresh())
                            )

                            with ui.row().classes("w-full items-center justify-between gap-2 flex-wrap"):
                                with ui.row().classes("bg-[#F0F3F9] p-1 rounded-lg gap-1"):
                                    for tf_val, tf_lbl in [("all", "Tất cả"), ("expense", "Chi"), ("income", "Thu")]:
                                        active = state.type_filter == tf_val
                                        cls = (
                                            "px-2.5 py-0.5 rounded-md text-xs font-semibold bg-white text-[#0037B0] shadow-xs"
                                            if active
                                            else "px-2.5 py-0.5 rounded-md text-xs font-semibold text-[#434655]"
                                        )
                                        ui.button(
                                            tf_lbl,
                                            on_click=lambda _, v=tf_val: (setattr(state, "type_filter", v), render_ledger_card.refresh()),
                                        ).props("flat no-caps dense").classes(cls)

                                cat_opts = {"all": "Mọi danh mục"}
                                for c in state.expense_categories + state.income_categories:
                                    cat_opts[c["id"]] = c["name"]
                                cat_sel = ui.select(
                                    options=cat_opts,
                                    value=state.category_filter,
                                ).props("outlined dense").classes("min-w-[140px] flex-1 text-xs")
                                cat_sel.on_value_change(
                                    lambda e: (setattr(state, "category_filter", e.value or "all"), refresh_ledger_and_spending())
                                )

                                sort_sel = ui.select(
                                    options={
                                        "date-desc": "Mới nhất",
                                        "amount-desc": "Số tiền ↓",
                                        "amount-asc": "Số tiền ↑",
                                    },
                                    value=state.sort_by,
                                ).props("outlined dense").classes("w-[118px] text-xs")
                                sort_sel.on_value_change(
                                    lambda e: (setattr(state, "sort_by", e.value or "date-desc"), render_ledger_card.refresh())
                                )

                        # Transaction List grouped by date (when sorted by date)
                        if not filtered:
                            with ui.column().classes("w-full items-center justify-center py-10 gap-2 text-center"):
                                ms_icon("receipt_long", 36, "#C4C5D7")
                                ui.label("Không tìm thấy giao dịch phù hợp").classes("text-sm font-semibold text-[#434655]")
                                ui.button("Thêm giao dịch ngay", icon="add", on_click=lambda: open_tx_dialog()).props(
                                    "outline no-caps dense"
                                ).classes("text-xs text-[#0037B0] border-[#C4C5D7] px-3 rounded-lg")
                        else:
                            visible_txs = filtered[: state.ledger_limit]
                            has_more = len(filtered) > len(visible_txs)

                            with ui.scroll_area().classes("w-full h-[520px] pr-2"):
                                grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
                                if state.sort_by == "date-desc":
                                    for tx in visible_txs:
                                        grouped[tx["date"]].append(tx)
                                    groups = list(grouped.items())
                                else:
                                    groups = [("all", visible_txs)]

                                with ui.column().classes("w-full gap-4"):
                                    for group_key, tx_list in groups:
                                        with ui.column().classes("w-full gap-1.5"):
                                            if group_key != "all":
                                                day_sum = sum(
                                                    t["amount"] if t["type"] == "income" else -t["amount"] for t in tx_list
                                                )
                                                with ui.row().classes("w-full items-center justify-between px-1"):
                                                    ui.label(analytics.format_date_group_label(group_key)).classes(
                                                        "text-[11px] font-bold uppercase tracking-wider text-[#747686]"
                                                    )
                                                    ui.label(
                                                        ("+" if day_sum > 0 else "") + analytics.format_vnd(day_sum)
                                                    ).classes("font-mono-num text-[11px] font-semibold text-[#434655]")

                                            for tx in tx_list:
                                                cat_meta = analytics.get_category_meta(
                                                    tx["category"], state.expense_categories, state.income_categories
                                                )
                                                is_inc = tx["type"] == "income"
                                                amt_color = "#15803D" if is_inc else "#1A1B23"
                                                amt_prefix = "+" if is_inc else "-"

                                                with ui.row().classes(
                                                    "w-full items-center justify-between gap-2 px-3 py-2.5 rounded-xl "
                                                    "border border-[#F0F3F9] bg-white hover:border-[#C4C5D7] hover:bg-[#F6F8FB] "
                                                    "transition cursor-pointer no-wrap"
                                                ).on("click", lambda _, item=tx: open_tx_dialog(editing_tx=item)):
                                                    with ui.row().classes("items-center gap-2.5 min-w-0 flex-1 no-wrap"):
                                                        with ui.element("div").classes(
                                                            "w-9 h-9 rounded-lg flex items-center justify-center shrink-0"
                                                        ).style(f"background:{cat_meta['hex']}1A;"):
                                                            ms_icon(cat_meta["icon"], 18, cat_meta["hex"])
                                                        with ui.column().classes("gap-0 min-w-0 flex-1"):
                                                            ui.label(tx["desc"]).classes(
                                                                "text-sm font-semibold text-[#1A1B23] truncate w-full"
                                                            )
                                                            sub = cat_meta["name"]
                                                            if tx.get("note"):
                                                                sub += f" · {tx['note']}"
                                                            if group_key == "all":
                                                                sub = f"{analytics.format_date_vn(tx['date'])} · {sub}"
                                                            ui.label(sub).classes("text-[11px] text-[#747686] truncate w-full")

                                                    with ui.row().classes("items-center gap-1 shrink-0 no-wrap"):
                                                        ui.label(f"{amt_prefix}{analytics.format_vnd(tx['amount'])}").classes(
                                                            "font-mono-num text-sm font-semibold whitespace-nowrap"
                                                        ).style(f"color:{amt_color};")

                                                        def quick_delete(tx_id: str = tx["id"]) -> None:
                                                            db.delete_transaction(tx_id)
                                                            ui.notify("Đã xóa giao dịch.", type="info")
                                                            refresh_all()

                                                        ui.button(icon="delete_outline").props(
                                                            "flat round dense size=sm"
                                                        ).classes("text-[#8E90A0] hover:text-[#BA1A1A]").on(
                                                            "click.stop", quick_delete
                                                        )

                                    if has_more:
                                        with ui.row().classes("w-full justify-center py-2"):
                                            ui.button(
                                                f"Xem thêm ({len(filtered) - len(visible_txs)} giao dịch còn lại)",
                                                on_click=lambda: (
                                                    setattr(state, "ledger_limit", state.ledger_limit + 100),
                                                    render_ledger_card.refresh(),
                                                ),
                                            ).props("outline no-caps dense").classes(
                                                "text-xs font-semibold text-[#0037B0] border-[#C4C5D7] px-4 rounded-lg"
                                            )

                render_ledger_card()


def main() -> None:
    db.init_db()
    ui.run(
        title="Sổ Chi Tiêu — Quản lý thu chi cá nhân",
        host="127.0.0.1",
        port=8080,
        reload=False,
        show=False,
    )


if __name__ in {"__main__", "__mp_main__"}:
    main()
