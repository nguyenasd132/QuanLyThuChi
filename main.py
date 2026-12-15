from __future__ import annotations

import re
import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

from nicegui import run, ui

import analytics
import database as db
import etl
import ml_models
import rag_llm

CUSTOM_HEAD_HTML = """
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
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
  html, body, #app, .q-layout, .q-page-container, .q-page {
    background-color: var(--surface) !important;
    color: var(--text);
    font-family: 'Source Sans 3', system-ui, -apple-system, sans-serif;
    margin: 0;
    max-width: 100vw !important;
    overflow-x: hidden !important;
    box-sizing: border-box;
  }
  *, *::before, *::after {
    box-sizing: border-box;
  }
  .q-table__container, .q-table__middle {
    overflow-x: hidden !important;
    max-width: 100% !important;
  }
  .q-table {
    width: 100% !important;
    table-layout: auto !important;
  }
  .q-table th, .q-table td {
    white-space: normal !important;
    word-break: break-word !important;
    padding: 6px 8px !important;
  }
  .q-scrollarea__content {
    max-width: 100% !important;
    overflow-x: hidden !important;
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
  .no-scrollbar::-webkit-scrollbar {
    display: none;
  }
  .no-scrollbar {
    -ms-overflow-style: none;
    scrollbar-width: none;
  }
  @media (max-width: 640px) {
    .q-table th, .q-table td {
      font-size: 11px !important;
      padding: 5px 6px !important;
    }
    .q-dialog__inner > div {
      max-width: 96vw !important;
    }
  }
</style>
"""


@dataclass
class AppState:
    active_tab: str = "dashboard"  # "dashboard" | "eda"
    eda_scope: str = "original"  # "original" (dữ liệu gốc GitHub) | "combined" (gốc + cập nhật)
    period: str = "YEAR-2026"
    trend_mode: str = "monthly"
    kmeans_k: int = 4
    llm_provider: str = "ollama"  # "ollama" | "gemini" | "local"
    ollama_model: str = "qwen2.5:3b"
    gemini_api_key: str = ""
    chat_history: list[dict[str, Any]] = field(default_factory=list)
    search: str = ""
    date_filter: str = ""  # YYYY-MM-DD calendar filter inside Lịch sử thu chi
    type_filter: str = "all"
    category_filter: str = "all"
    sort_by: str = "date-desc"
    ledger_limit: int = 80
    pending_changes: int = 0
    transactions: list[dict[str, Any]] = field(default_factory=list)
    trash_transactions: list[dict[str, Any]] = field(default_factory=list)
    budgets: dict[str, int] = field(default_factory=dict)
    expense_categories: list[dict[str, Any]] = field(default_factory=list)
    income_categories: list[dict[str, Any]] = field(default_factory=list)
    etl_run: dict[str, Any] | None = None

    def reload(self) -> None:
        self.transactions = db.get_transactions()
        self.trash_transactions = db.get_trash_transactions(retention_days=30)
        self.budgets = db.get_budgets()
        self.expense_categories = db.get_categories("expense")
        self.income_categories = db.get_categories("income")
        self.etl_run = db.get_latest_etl_run()
        self.pending_changes = 0

        # Ensure selected period has valid fallback if DB changed
        presets = [p[0] for p in analytics.get_available_period_presets(self.transactions)]
        is_custom_period = (
            len(self.period) in (7, 10)
            or self.period.startswith(("WEEK-", "YEAR-", "QUARTER-", "RANGE-"))
        )
        if self.period not in presets and not is_custom_period:
            self.period = presets[1] if len(presets) > 1 else "ALL"

    def save_to_sqlite(self) -> None:
        db.commit_workspace_snapshot(
            categories=self.expense_categories + self.income_categories,
            budgets=self.budgets,
            active_transactions=self.transactions,
            trash_transactions=self.trash_transactions,
        )
        self.pending_changes = 0

    def default_drawer_date(self) -> str:
        if len(self.period) == 10:
            return self.period
        p_txs = analytics.get_period_transactions(self.transactions, self.period)
        if p_txs:
            return max(t["date"] for t in p_txs)
        if self.transactions:
            return max(t["date"] for t in self.transactions)
        return "2018-09-20"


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
    ui.page_title("Sổ Chi Tiêu — Quản lý & Phân tích EDA thu chi (Python + SQLite)")

    state = AppState()
    state.reload()

    # ---------- Shared refresh helpers ----------
    def refresh_ui() -> None:
        """Cập nhật toàn bộ giao diện từ trạng thái hiện tại (giữ các thay đổi chưa bấm Lưu)."""
        render_header_controls.refresh()
        render_nav_tabs.refresh()
        render_kpi_strip.refresh()
        update_trend_card()
        update_spending_card()
        render_budget_card.refresh()
        render_insights_card.refresh()
        render_ledger_card.refresh()
        if state.active_tab == "eda":
            render_eda_workspace.refresh()

    def refresh_all() -> None:
        state.reload()
        refresh_ui()

    def move_tx_to_trash(tx: dict[str, Any]) -> None:
        state.transactions = [t for t in state.transactions if t["id"] != tx["id"]]
        trashed = {**tx, "deleted_at": int(time.time())}
        state.trash_transactions.insert(0, trashed)
        state.pending_changes += 1
        refresh_ui()

    def restore_tx_from_trash(tx_id: str) -> dict[str, Any] | None:
        target = next((t for t in state.trash_transactions if t["id"] == tx_id), None)
        if not target:
            return None
        state.trash_transactions = [t for t in state.trash_transactions if t["id"] != tx_id]
        restored = {**target, "deleted_at": None}
        state.transactions.insert(0, restored)
        state.transactions.sort(key=lambda x: (x["date"], x.get("created_at", 0)), reverse=True)
        state.pending_changes += 1
        refresh_ui()
        return restored

    def handle_manual_save() -> None:
        state.save_to_sqlite()
        refresh_ui()
        ui.notify("Đã lưu toàn bộ thay đổi vào SQLite!", type="positive")

    def refresh_ledger_and_spending() -> None:
        update_spending_card()
        render_ledger_card.refresh()

    def switch_tab(tab_key: str) -> None:
        state.active_tab = tab_key
        render_nav_tabs.refresh()
        render_header_controls.refresh()
        render_mobile_bottom_nav.refresh()
        dashboard_container.set_visibility(tab_key == "dashboard")
        eda_container.set_visibility(tab_key == "eda")
        ai_fab_btn.set_visibility(tab_key == "dashboard")
        if tab_key == "eda":
            render_eda_workspace.refresh()

    # ---------- Modals / Dialogs ----------
    tx_dialog = ui.dialog()
    cat_dialog = ui.dialog()
    budget_dialog = ui.dialog()
    date_picker_dialog = ui.dialog()
    etl_dialog = ui.dialog()
    trash_dialog = ui.dialog()

    def open_tx_dialog(
        editing_tx: dict[str, Any] | None = None,
        preset_type: str | None = None,
        preset_cat: str | None = None,
    ) -> None:
        tx_dialog.clear()
        is_edit = editing_tx is not None
        tx_type_val = editing_tx["type"] if is_edit else (preset_type or "expense")

        with tx_dialog, ui.card().classes("w-full max-w-[460px] p-0 rounded-2xl overflow-hidden"):
            with ui.row().classes("w-full items-center justify-between px-6 py-4 bg-[#F6F8FB] border-b border-[#E0E5F0]"):
                with ui.column().classes("gap-0"):
                    ui.label("Chỉnh sửa giao dịch" if is_edit else "Ghi giao dịch mới").classes(
                        "font-display text-[20px] font-semibold text-[#1A1B23]"
                    )
                ui.button(icon="close", on_click=tx_dialog.close).props("flat round dense").classes("text-[#434655]")

            with ui.column().classes("w-full px-6 py-5 gap-3.5"):
                default_cat_list = state.expense_categories if tx_type_val == "expense" else state.income_categories
                form_state = {
                    "type": tx_type_val,
                    "category": (
                        editing_tx["category"]
                        if is_edit
                        else (preset_cat or (default_cat_list[0]["id"] if default_cat_list else ""))
                    ),
                }

                type_toggle = ui.toggle(
                    {"expense": "Chi tiêu", "income": "Thu nhập"},
                    value=form_state["type"],
                ).props("no-caps spread unelevated toggle-color=primary").classes("w-full border border-[#E0E5F0] rounded-lg")

                amount_input = ui.number(
                    label="Số tiền (VNĐ) *",
                    value=editing_tx["amount"] if is_edit else None,
                    min=1000,
                    step=10000,
                    placeholder="Ví dụ: 150000",
                ).props("outlined dense").classes("w-full font-mono-num")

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
                    cat_select.value = next(iter(opts.keys()), "")
                    cat_select.update()

                type_toggle.on_value_change(on_type_change)

                with ui.row().classes("w-full gap-2 no-wrap"):
                    date_input = ui.input(
                        label="Ngày giao dịch *",
                        value=editing_tx["date"] if is_edit else state.default_drawer_date(),
                    ).props("outlined dense type=date").classes("flex-1")

                    mode_select = ui.select(
                        options=db.PAYMENT_MODES,
                        value=(editing_tx.get("payment_mode") if is_edit else db.PAYMENT_MODES[0]),
                        label="Phương thức",
                    ).props("outlined dense").classes("flex-1")

                desc_input = ui.input(
                    label="Mô tả giao dịch *",
                    value=editing_tx["desc"] if is_edit else "",
                    placeholder="Ví dụ: Cà phê làm việc, đi siêu thị...",
                ).props("outlined dense").classes("w-full")

                note_input = ui.textarea(
                    label="Ghi chú (tùy chọn)",
                    value=editing_tx.get("note", "") if is_edit else "",
                    placeholder="Thông tin bổ sung...",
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
                        for i, t in enumerate(state.transactions):
                            if t["id"] == editing_tx["id"]:
                                state.transactions[i] = {
                                    **t,
                                    "type": form_state["type"],
                                    "category": cat_val,
                                    "amount": int(round(amt)),
                                    "date": dt_val,
                                    "desc": desc,
                                    "note": (note_input.value or "").strip(),
                                    "payment_mode": mode_select.value or db.PAYMENT_MODES[0],
                                }
                                break
                        state.transactions.sort(key=lambda x: (x["date"], x.get("created_at", 0)), reverse=True)
                        state.pending_changes += 1
                        ui.notify("Đã cập nhật giao dịch (nhấn Lưu ở góc phải để ghi vào SQLite).", type="info")
                    else:
                        new_tx = {
                            "id": f"tx_{int(time.time() * 1000)}",
                            "type": form_state["type"],
                            "category": cat_val,
                            "amount": int(round(amt)),
                            "date": dt_val,
                            "desc": desc,
                            "note": (note_input.value or "").strip(),
                            "payment_mode": mode_select.value or db.PAYMENT_MODES[0],
                            "created_at": int(time.time()),
                            "deleted_at": None,
                        }
                        state.transactions.insert(0, new_tx)
                        state.transactions.sort(key=lambda x: (x["date"], x.get("created_at", 0)), reverse=True)
                        state.pending_changes += 1
                        ui.notify("Đã thêm giao dịch tạm (nhấn Lưu ở góc phải để ghi vào SQLite).", type="info")
                    tx_dialog.close()
                    refresh_ui()

                def handle_delete() -> None:
                    if editing_tx:
                        move_tx_to_trash(editing_tx)
                        ui.notify(f"Đã chuyển “{editing_tx['desc']}” vào Thùng rác (lưu 30 ngày).", type="info")
                        tx_dialog.close()

                with ui.row().classes("w-full items-center justify-between pt-2 border-t border-[#E0E5F0]"):
                    if is_edit:
                        ui.button("Xóa giao dịch", icon="delete", on_click=handle_delete).props("flat no-caps color=negative")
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
                    placeholder="Ví dụ: Học tập, Du lịch, Thú cưng...",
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

                ui.label("Biểu tượng").classes("text-xs font-semibold text-[#434655] -mb-2")
                icon_buttons: dict[str, ui.button] = {}
                with ui.row().classes("w-full gap-1.5 flex-wrap"):
                    for ic in db.CAT_ICON_OPTIONS:
                        btn = ui.button(icon=ic).props("flat dense").classes("w-9 h-9 rounded-lg border")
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

                ui.label("Màu sắc nhận diện").classes("text-xs font-semibold text-[#434655] -mb-2")
                color_buttons: dict[str, ui.button] = {}
                with ui.row().classes("w-full gap-2.5 flex-wrap items-center"):
                    for col in db.CAT_COLOR_OPTIONS:
                        cbtn = ui.button().props("flat round dense").classes("w-8 h-8 rounded-full transition-transform").tooltip(
                            col["label"]
                        )
                        color_buttons[col["hex"]] = cbtn

                def select_color(chosen_hex: str) -> None:
                    cat_state["hex"] = chosen_hex
                    for hx, b in color_buttons.items():
                        if hx == chosen_hex:
                            b.props("icon=check")
                            b.style(f"background:{hx};color:#FFFFFF;box-shadow:0 0 0 2px #FFFFFF, 0 0 0 4px {hx};")
                        else:
                            b.props(remove="icon")
                            b.style(f"background:{hx};color:transparent;box-shadow:none;")

                for hx, b in color_buttons.items():
                    b.on_click(lambda _, x=hx: select_color(x))
                select_color(cat_state["hex"])

                def handle_save_cat() -> None:
                    nm = (name_input.value or "").strip()
                    if not nm:
                        ui.notify("Vui lòng nhập tên danh mục.", type="warning")
                        return
                    new_id = slugify_category_id(nm)
                    new_cat = {
                        "id": new_id,
                        "name": nm,
                        "type": cat_state["type"],
                        "icon": cat_state["icon"],
                        "hex": cat_state["hex"],
                        "is_custom": 1,
                    }
                    if cat_state["type"] == "expense":
                        state.expense_categories.append(new_cat)
                        state.budgets[new_id] = max(0, int(budget_input.value or 1_000_000))
                    else:
                        state.income_categories.append(new_cat)
                    state.pending_changes += 1
                    ui.notify(f"Đã tạo danh mục “{nm}” (nhấn Lưu để ghi vào SQLite).", type="info")
                    cat_dialog.close()
                    refresh_ui()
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
                    state.budgets[cat["id"]] = int(round(val))
                    state.pending_changes += 1
                    ui.notify(f"Đã chỉnh ngân sách “{cat['name']}” (nhấn Lưu để ghi vào SQLite).", type="info")
                    budget_dialog.close()
                    refresh_ui()

                with ui.row().classes("w-full justify-end gap-2 pt-2 border-t border-[#E0E5F0]"):
                    ui.button("Hủy", on_click=budget_dialog.close).props("flat no-caps").classes("text-[#434655]")
                    ui.button("Cập nhật", on_click=save_budget).props("unelevated no-caps").classes(
                        "bg-[#0037B0] text-white font-semibold px-4 rounded-lg"
                    )
        budget_dialog.open()

    def open_date_picker() -> None:
        date_picker_dialog.clear()

        if state.period.startswith("RANGE-"):
            init_mode = "range"
            r_parts = state.period[6:].split("_")
            init_start = r_parts[0] if len(r_parts) == 2 else state.default_drawer_date()
            init_end = r_parts[1] if len(r_parts) == 2 else state.default_drawer_date()
            init_year = int(init_start[:4])
            init_month = int(init_start[5:7])
        elif state.period.startswith("WEEK-"):
            init_mode = "week"
            init_start = state.period[5:]
            init_end = init_start
            init_year = int(init_start[:4])
            init_month = int(init_start[5:7])
        elif len(state.period) == 7:
            init_mode = "month"
            init_start = f"{state.period}-01"
            init_end = init_start
            init_year = int(init_start[:4])
            init_month = int(init_start[5:7])
        elif state.period.startswith("YEAR-"):
            init_mode = "year"
            init_year = int(state.period[5:])
            init_month = 12 if init_year == 2026 else 6
            init_start = f"{init_year}-{init_month:02d}-15"
            init_end = init_start
        else:
            init_mode = "day"
            init_start = state.default_drawer_date()
            init_end = init_start
            init_year = int(init_start[:4])
            init_month = int(init_start[5:7])

        picker_state = {
            "mode": init_mode,
            "date": init_start,
            "year": init_year,
            "month": init_month,
            "year_page_start": 2015,
            "range_start": init_start,
            "range_end": init_end,
        }

        active_event_dates = sorted({t["date"].replace("-", "/") for t in state.transactions})

        def compute_preview_period() -> str:
            m = picker_state["mode"]
            d = picker_state["date"] or "2026-12-15"
            if m == "week":
                return f"WEEK-{d}"
            if m == "month":
                return f"{picker_state['year']}-{picker_state['month']:02d}"
            if m == "year":
                return f"YEAR-{picker_state['year']}"
            if m == "range":
                rs = picker_state["range_start"] or d
                re_ = picker_state["range_end"] or d
                return f"RANGE-{min(rs, re_)}_{max(rs, re_)}"
            return d

        with date_picker_dialog, ui.card().classes("w-full max-w-[460px] p-0 rounded-2xl overflow-hidden"):
            # Top Header
            with ui.row().classes("w-full items-center justify-between px-5 py-3.5 bg-[#0037B0] text-white"):
                with ui.row().classes("items-center gap-2.5"):
                    ms_icon("calendar_month", 22, "#FFFFFF")
                    ui.label("Bộ chọn thời gian & Lịch").classes("font-display text-[17px] font-semibold")
                ui.button(icon="close", on_click=date_picker_dialog.close).props("flat round dense").classes("text-white")

            # Top Control Bar (Dropdown Chế độ lọc + Đang chọn) — full width above picker
            with ui.row().classes("w-full items-center justify-between gap-3 px-5 py-3 bg-[#F6F8FB] border-b border-[#E0E5F0] flex-wrap"):
                mode_select = ui.select(
                    options={
                        "day": "Theo ngày (24h)",
                        "week": "Theo tuần (7 ngày)",
                        "month": "Theo tháng",
                        "year": "Theo năm",
                        "range": "Khoảng ngày",
                    },
                    value=picker_state["mode"],
                    label="Chế độ lọc",
                ).props("outlined dense").classes("w-[175px] bg-white text-xs")

                preview_box = ui.column().classes("gap-0 items-end flex-1 min-w-[140px]")

            # Full-width Adaptive Picker Area underneath
            picker_panel = ui.column().classes("w-full p-5 bg-white items-center justify-center min-h-[300px]")

            # Footer
            with ui.row().classes("w-full items-center justify-end gap-2 px-5 py-3 bg-[#F6F8FB] border-t border-[#E0E5F0]"):
                ui.button("Hủy", on_click=date_picker_dialog.close).props("flat no-caps").classes("text-xs text-[#434655]")

                def confirm_apply() -> None:
                    state.period = compute_preview_period()
                    date_picker_dialog.close()
                    refresh_ui()

                ui.button("Áp dụng bộ lọc", icon="check", on_click=confirm_apply).props("unelevated no-caps").classes(
                    "bg-[#0037B0] text-white font-semibold px-4 rounded-lg text-xs"
                )

            def render_preview() -> None:
                p_lbl = analytics.format_period_label(compute_preview_period())
                preview_box.clear()
                with preview_box:
                    ui.label("ĐANG CHỌN").classes("text-[10px] font-bold tracking-wider text-[#747686]")
                    ui.label(p_lbl).classes("text-sm font-bold text-[#0037B0] text-right")

            def render_picker_panel() -> None:
                cur_m = picker_state["mode"]
                picker_panel.clear()
                with picker_panel:
                    if cur_m in ("day", "week"):
                        if cur_m == "week":
                            ui.label("Chọn một ngày bất kỳ để xem cả tuần (T2 – CN)").classes("text-xs text-[#747686] mb-1")
                        cal = ui.date(value=picker_state["date"]).props("minimal color=primary event-color=teal-7").classes("w-full shadow-none")
                        cal._props["events"] = active_event_dates
                        cal.on_value_change(
                            lambda e: (picker_state.__setitem__("date", e.value), render_preview()) if e.value else None
                        )

                    elif cur_m == "month":
                        with ui.row().classes("w-full items-center justify-between mb-3 px-2"):
                            ui.button(
                                icon="chevron_left",
                                on_click=lambda: (picker_state.__setitem__("year", picker_state["year"] - 1), render_picker_panel(), render_preview()),
                            ).props("flat round dense").classes("text-[#434655]")
                            ui.label(f"Năm {picker_state['year']}").classes("font-display text-lg font-semibold text-[#1A1B23]")
                            ui.button(
                                icon="chevron_right",
                                on_click=lambda: (picker_state.__setitem__("year", picker_state["year"] + 1), render_picker_panel(), render_preview()),
                            ).props("flat round dense").classes("text-[#434655]")

                        with ui.element("div").classes("w-full grid grid-cols-3 gap-2.5"):
                            for m_idx in range(1, 13):
                                is_sel = picker_state["month"] == m_idx
                                cls = (
                                    "h-11 rounded-xl text-xs font-semibold border border-[#0037B0] bg-[#0037B0] text-white"
                                    if is_sel
                                    else "h-11 rounded-xl text-xs font-semibold border border-[#E0E5F0] bg-[#F6F8FB] text-[#1A1B23] hover:bg-[#DCE1FF]/50"
                                )
                                ui.button(
                                    f"Tháng {m_idx}",
                                    on_click=lambda _, mm=m_idx: (picker_state.__setitem__("month", mm), render_picker_panel(), render_preview()),
                                ).props("flat no-caps dense").classes(cls)

                    elif cur_m == "year":
                        ys = picker_state["year_page_start"]
                        ye = ys + 11
                        with ui.row().classes("w-full items-center justify-between mb-3 px-2"):
                            ui.button(
                                icon="chevron_left",
                                on_click=lambda: (picker_state.__setitem__("year_page_start", ys - 12), render_picker_panel()),
                            ).props("flat round dense").classes("text-[#434655]")
                            ui.label(f"Giai đoạn {ys} – {ye}").classes("font-display text-base font-semibold text-[#1A1B23]")
                            ui.button(
                                icon="chevron_right",
                                on_click=lambda: (picker_state.__setitem__("year_page_start", ys + 12), render_picker_panel()),
                            ).props("flat round dense").classes("text-[#434655]")

                        with ui.element("div").classes("w-full grid grid-cols-3 gap-2.5"):
                            for yr in range(ys, ye + 1):
                                is_sel = picker_state["year"] == yr
                                cls = (
                                    "h-12 rounded-xl text-sm font-bold border border-[#0037B0] bg-[#0037B0] text-white"
                                    if is_sel
                                    else "h-12 rounded-xl text-sm font-semibold border border-[#E0E5F0] bg-[#F6F8FB] text-[#1A1B23] hover:bg-[#DCE1FF]/50"
                                )
                                ui.button(
                                    str(yr),
                                    on_click=lambda _, yv=yr: (picker_state.__setitem__("year", yv), render_picker_panel(), render_preview()),
                                ).props("flat no-caps dense").classes(cls)

                    elif cur_m == "range":
                        ui.label("Chọn ngày bắt đầu & kết thúc (nhấn biểu tượng lịch để mở lịch mini)").classes(
                            "text-xs text-[#747686] mb-3 text-center"
                        )
                        with ui.column().classes("w-full gap-4"):
                            # Từ ngày + Mini Calendar Popup
                            with ui.input(label="Từ ngày", value=picker_state["range_start"]).props("outlined dense").classes("w-full") as rs_in:
                                with ui.menu().props("no-parent-event") as rs_menu:
                                    rs_cal = ui.date(value=picker_state["range_start"]).props("minimal color=primary event-color=teal-7")
                                    rs_cal._props["events"] = active_event_dates

                                    def on_rs_pick(e: Any) -> None:
                                        if e.value:
                                            picker_state["range_start"] = e.value
                                            rs_in.value = e.value
                                            rs_menu.close()
                                            render_preview()

                                    rs_cal.on_value_change(on_rs_pick)
                                with rs_in.add_slot("append"):
                                    ui.icon("calendar_month").on("click", rs_menu.open).classes("cursor-pointer text-[#0037B0]")
                            rs_in.on_value_change(lambda e: (picker_state.__setitem__("range_start", e.value or ""), render_preview()))

                            # Đến ngày + Mini Calendar Popup
                            with ui.input(label="Đến ngày", value=picker_state["range_end"]).props("outlined dense").classes("w-full") as re_in:
                                with ui.menu().props("no-parent-event") as re_menu:
                                    re_cal = ui.date(value=picker_state["range_end"]).props("minimal color=primary event-color=teal-7")
                                    re_cal._props["events"] = active_event_dates

                                    def on_re_pick(e: Any) -> None:
                                        if e.value:
                                            picker_state["range_end"] = e.value
                                            re_in.value = e.value
                                            re_menu.close()
                                            render_preview()

                                    re_cal.on_value_change(on_re_pick)
                                with re_in.add_slot("append"):
                                    ui.icon("calendar_month").on("click", re_menu.open).classes("cursor-pointer text-[#0037B0]")
                            re_in.on_value_change(lambda e: (picker_state.__setitem__("range_end", e.value or ""), render_preview()))

            def on_mode_change(e: Any) -> None:
                if e.value:
                    picker_state["mode"] = e.value
                    render_picker_panel()
                    render_preview()

            mode_select.on_value_change(on_mode_change)
            render_picker_panel()
            render_preview()

        date_picker_dialog.open()

    def open_trash_dialog() -> None:
        trash_dialog.clear()
        now = int(time.time())
        cutoff = now - 30 * 86400
        # Filter out items older than 30 days
        state.trash_transactions = [
            t for t in state.trash_transactions if int(t.get("deleted_at") or now) >= cutoff
        ]

        with trash_dialog, ui.card().classes("w-full max-w-[560px] p-0 rounded-2xl overflow-hidden"):
            with ui.row().classes("w-full items-center justify-between px-5 py-4 bg-[#F6F8FB] border-b border-[#E0E5F0]"):
                with ui.row().classes("items-center gap-2"):
                    ms_icon("delete_outline", 22, "#BA1A1A")
                    with ui.column().classes("gap-0"):
                        ui.label(f"Thùng rác ({len(state.trash_transactions)})").classes(
                            "font-display text-[19px] font-semibold text-[#1A1B23]"
                        )
                        ui.label("Giao dịch đã xóa được giữ tối đa 30 ngày trước khi tự động xóa vĩnh viễn").classes(
                            "text-[11px] text-[#747686]"
                        )
                ui.button(icon="close", on_click=trash_dialog.close).props("flat round dense").classes("text-[#434655]")

            trash_body = ui.column().classes("w-full px-5 py-4 gap-3")

            def render_trash_items() -> None:
                trash_body.clear()
                with trash_body:
                    if not state.trash_transactions:
                        with ui.column().classes("w-full items-center justify-center py-10 gap-2 text-center"):
                            ms_icon("delete_sweep", 40, "#C4C5D7")
                            ui.label("Thùng rác đang trống").classes("text-sm font-semibold text-[#434655]")
                            ui.label("Các giao dịch bạn xóa sẽ xuất hiện tại đây và có thể hoàn tác trong 30 ngày.").classes(
                                "text-xs text-[#747686]"
                            )
                        return

                    with ui.scroll_area().classes("w-full max-h-[380px] pr-2"):
                        with ui.column().classes("w-full gap-2"):
                            for tx in state.trash_transactions:
                                cat_meta = analytics.get_category_meta(
                                    tx["category"], state.expense_categories, state.income_categories
                                )
                                del_ts = int(tx.get("deleted_at") or now)
                                days_passed = max(0, (now - del_ts) // 86400)
                                days_left = max(0, 30 - days_passed)

                                with ui.row().classes(
                                    "w-full items-center justify-between gap-2 p-3 rounded-xl border border-[#E0E5F0] bg-[#F6F8FB]/70 no-wrap"
                                ):
                                    with ui.column().classes("gap-0.5 min-w-0 flex-1"):
                                        ui.label(tx["desc"]).classes("text-sm font-semibold text-[#1A1B23] truncate w-full")
                                        ui.label(
                                            f"{analytics.format_date_vn(tx['date'])} · {cat_meta['name']} · Còn {days_left} ngày"
                                        ).classes("text-[11px] text-[#747686] truncate w-full")
                                    with ui.row().classes("items-center gap-1.5 shrink-0 no-wrap"):
                                        ui.label(analytics.format_vnd(tx["amount"])).classes(
                                            "font-mono-num text-xs font-semibold text-[#1A1B23]"
                                        )

                                        def do_restore(tid: str = tx["id"]) -> None:
                                            restored = restore_tx_from_trash(tid)
                                            if restored:
                                                ui.notify(f"Đã hoàn tác “{restored['desc']}” (nhấn Lưu để ghi vào SQLite).", type="positive")
                                            render_trash_items()

                                        def do_perm_delete(tid: str = tx["id"]) -> None:
                                            state.trash_transactions = [x for x in state.trash_transactions if x["id"] != tid]
                                            state.pending_changes += 1
                                            refresh_ui()
                                            render_trash_items()

                                        ui.button("Hoàn tác", icon="undo", on_click=do_restore).props(
                                            "unelevated no-caps dense"
                                        ).classes("bg-[#DCE1FF] text-[#0037B0] text-[11px] font-semibold px-2.5 rounded-lg")
                                        ui.button(icon="delete_forever", on_click=do_perm_delete).props(
                                            "flat round dense size=sm color=negative"
                                        ).tooltip("Xóa vĩnh viễn")

                    with ui.row().classes("w-full items-center justify-between pt-2 border-t border-[#E0E5F0]"):
                        def empty_all_trash() -> None:
                            state.trash_transactions.clear()
                            state.pending_changes += 1
                            refresh_ui()
                            render_trash_items()
                            ui.notify("Đã dọn sạch thùng rác (nhấn Lưu để xác nhận).", type="info")

                        ui.button("Dọn sạch thùng rác", icon="delete_forever", on_click=empty_all_trash).props(
                            "flat no-caps dense color=negative"
                        ).classes("text-xs font-semibold")
                        ui.button("Đóng", on_click=trash_dialog.close).props("flat no-caps").classes("text-xs text-[#434655]")

            render_trash_items()
        trash_dialog.open()

    def open_etl_dialog() -> None:
        etl_dialog.clear()
        with etl_dialog, ui.card().classes("w-full max-w-[440px] p-5 rounded-2xl gap-3"):
            with ui.row().classes("items-center gap-2"):
                ms_icon("cloud_download", 22, "#0037B0")
                ui.label("Nạp & Làm sạch dữ liệu thực tế (ETL)").classes("font-display text-[18px] font-semibold text-[#1A1B23]")
            ui.label(
                "Chạy lại quy trình ETL từ file thực tế Daily Household Transactions (Kaggle / GitHub Open Data): "
                "lấy tỷ giá INR → VNĐ mới nhất qua API open.er-api.com, loại bỏ dòng trùng & chuyển khoản nội bộ, "
                "xử lý giá trị thiếu và nạp lại vào SQLite."
            ).classes("text-sm text-[#434655] leading-relaxed")

            def confirm_etl() -> None:
                audit = etl.run_etl_pipeline(force_download=False)
                state.period = "YEAR-2026"
                state.search = ""
                state.type_filter = "all"
                state.category_filter = "all"
                state.ledger_limit = 80
                etl_dialog.close()
                refresh_all()
                ui.notify(
                    f"ETL thành công: {audit['clean_rows']}/{audit['raw_rows']} dòng sạch (1 INR = {audit['fx_rate']} ₫)!",
                    type="positive",
                )

            with ui.row().classes("w-full justify-end gap-2 pt-2 border-t border-[#E0E5F0]"):
                ui.button("Hủy", on_click=etl_dialog.close).props("flat no-caps").classes("text-[#434655]")
                ui.button("Chạy ETL ngay", icon="sync", on_click=confirm_etl).props("unelevated no-caps").classes(
                    "bg-[#0037B0] text-white font-semibold px-4 rounded-lg"
                )
        etl_dialog.open()

    # ---------- Sticky Top Header ----------
    with ui.header().classes("bg-white/95 backdrop-blur border-b border-[#E0E5F0] text-[#1A1B23] px-4 lg:px-6 py-2.5 shadow-none"):
        with ui.row().classes("w-full max-w-[1320px] mx-auto items-center justify-between gap-3 flex-wrap"):
            # Brand + Workspace Tabs
            with ui.row().classes("items-center gap-5 flex-wrap"):
                with ui.row().classes("items-center gap-2.5"):
                    with ui.element("div").classes(
                        "w-9 h-9 rounded-xl bg-[#0037B0] text-white flex items-center justify-center shadow-sm"
                    ):
                        ms_icon("account_balance_wallet", 20, "#FFFFFF")
                    with ui.column().classes("gap-0"):
                        ui.label("Sổ Chi Tiêu").classes("font-display text-[19px] font-semibold leading-tight text-[#1A1B23]")
                        ui.label("Ứng dụng hỗ trợ quản lý thu chi cá nhân").classes("text-[11px] font-semibold tracking-wide text-[#4D5B94]")

                @ui.refreshable
                def render_nav_tabs() -> None:
                    with ui.row().classes("flex bg-[#F0F3F9] p-1 rounded-xl gap-1"):
                        for tk, tlbl, tic in [
                            ("dashboard", "Tổng quan", "dashboard"),
                            ("eda", "EDA & Phân tích", "analytics"),
                        ]:
                            active = state.active_tab == tk
                            cls = (
                                "px-3 py-1.5 rounded-lg text-xs font-semibold bg-white text-[#0037B0] shadow-xs"
                                if active
                                else "px-3 py-1.5 rounded-lg text-xs font-semibold text-[#434655] hover:bg-white/60"
                            )
                            ui.button(tlbl, icon=tic, on_click=lambda _, k=tk: switch_tab(k)).props(
                                "flat no-caps dense"
                            ).classes(cls)

                render_nav_tabs()

            # Period Controls + CTA (hide period/calendar filter in "EDA trên Dữ liệu gốc")
            @ui.refreshable
            def render_header_controls() -> None:
                presets = analytics.get_available_period_presets(state.transactions)
                hide_period_filter = state.active_tab == "eda" and state.eda_scope == "original"

                with ui.row().classes("w-full lg:w-auto items-center justify-between lg:justify-end gap-2 flex-wrap"):
                    if not hide_period_filter:
                        with ui.row().classes("items-center bg-[#F0F3F9] p-1 rounded-xl gap-0.5 flex-wrap"):
                            for p_code, p_label in presets:
                                active = state.period == p_code
                                btn_cls = (
                                    "px-2.5 py-1 rounded-lg text-xs font-semibold bg-white text-[#0037B0] shadow-xs"
                                    if active
                                    else "px-2.5 py-1 rounded-lg text-xs font-semibold text-[#434655] hover:bg-white/60"
                                )
                                ui.button(
                                    p_label,
                                    on_click=lambda _, pc=p_code: (setattr(state, "period", pc), refresh_ui()),
                                ).props("flat no-caps dense").classes(btn_cls)

                    with ui.row().classes("items-center gap-1.5 flex-wrap"):
                        if not hide_period_filter:
                            preset_codes = {p[0] for p in presets}
                            is_custom_cal = state.period not in preset_codes
                            day_lbl = analytics.format_period_label(state.period, compact=True) if is_custom_cal else "Lịch"
                            ui.button(day_lbl, icon="calendar_month", on_click=open_date_picker).props("outline no-caps dense").classes(
                                "px-2.5 h-8 rounded-lg text-xs font-semibold "
                                + ("border-[#0037B0] text-[#0037B0] bg-[#DCE1FF]/40" if is_custom_cal else "border-[#C4C5D7] text-[#434655]")
                            ).tooltip("Chọn ngày cụ thể và xem theo Ngày / Tuần / Tháng / Quý / Năm / Khoảng")

                        trash_n = len(state.trash_transactions)
                        trash_lbl = f"{trash_n}" if trash_n > 0 else ""
                        ui.button(trash_lbl, icon="delete_outline", on_click=open_trash_dialog).props("outline no-caps dense").classes(
                            "px-2 h-8 rounded-lg text-xs font-semibold "
                            + ("border-[#BA1A1A]/50 text-[#BA1A1A] bg-[#FFDAD6]/40" if trash_n > 0 else "border-[#C4C5D7] text-[#434655]")
                        ).tooltip(f"Thùng rác ({trash_n} mục · lưu tối đa 30 ngày)")

                        has_unsaved = state.pending_changes > 0
                        save_lbl = f"Lưu ({state.pending_changes})" if has_unsaved else "Lưu"
                        ui.button(save_lbl, icon="save", on_click=handle_manual_save).props(
                            "unelevated no-caps dense" if has_unsaved else "outline no-caps dense"
                        ).classes(
                            "px-2.5 h-8 rounded-lg text-xs font-semibold "
                            + (
                                "bg-[#15803D] hover:bg-[#14532D] text-white shadow-xs"
                                if has_unsaved
                                else "border-[#C4C5D7] text-[#434655]"
                            )
                        ).tooltip("Lưu các thay đổi vào cơ sở dữ liệu SQLite")

                        ui.button(icon="add", on_click=lambda: open_tx_dialog()).props("unelevated round dense").classes(
                            "w-8 h-8 bg-[#0037B0] hover:bg-[#1D4ED8] text-white shadow-sm"
                        ).tooltip("Ghi giao dịch mới")

            render_header_controls()

    # =========================================================================
    # TAB 1: DASHBOARD TỔNG QUAN THU - CHI
    # =========================================================================
    dashboard_container = ui.column().classes("w-full max-w-[1320px] mx-auto px-3 sm:px-4 lg:px-6 pt-4 sm:pt-6 pb-24 lg:pb-8 gap-4 sm:gap-6")
    with dashboard_container:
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

            with ui.element("div").classes("w-full grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4"):
                with ui.element("div").classes("app-card p-3.5 sm:p-5 flex flex-col gap-1.5 sm:gap-2"):
                    with ui.row().classes("w-full items-center justify-between"):
                        ui.label(f"Thu nhập · {period_lbl}").classes("text-[11px] sm:text-xs font-semibold text-[#434655] truncate")
                        with ui.element("div").classes("w-7 h-7 sm:w-8 sm:h-8 rounded-lg bg-[#DCFCE7] flex items-center justify-center shrink-0"):
                            ms_icon("south_west", 16, "#15803D")
                    ui.label(analytics.format_vnd(metrics["total_income"])).classes(
                        "font-mono-num text-[16px] sm:text-[21px] font-semibold text-[#15803D] truncate"
                    )
                    with ui.row().classes("items-center justify-between w-full flex-wrap gap-1"):
                        delta_badge(metrics["income_delta_pct"], good_when_up=True)
                        ui.label(f"{metrics['income_count']} khoản").classes("text-[11px] sm:text-xs text-[#747686]")

                with ui.element("div").classes("app-card p-3.5 sm:p-5 flex flex-col gap-1.5 sm:gap-2"):
                    with ui.row().classes("w-full items-center justify-between"):
                        ui.label(f"Chi tiêu · {period_lbl}").classes("text-[11px] sm:text-xs font-semibold text-[#434655] truncate")
                        with ui.element("div").classes("w-7 h-7 sm:w-8 sm:h-8 rounded-lg bg-[#FFDAD6] flex items-center justify-center shrink-0"):
                            ms_icon("north_east", 16, "#BA1A1A")
                    ui.label(analytics.format_vnd(metrics["total_expense"])).classes(
                        "font-mono-num text-[16px] sm:text-[21px] font-semibold text-[#1A1B23] truncate"
                    )
                    with ui.row().classes("items-center justify-between w-full flex-wrap gap-1"):
                        delta_badge(metrics["expense_delta_pct"], good_when_up=False)
                        ui.label(f"{metrics['expense_count']} khoản").classes("text-[11px] sm:text-xs text-[#747686]")

                net = metrics["net_balance"]
                net_color = "#0037B0" if net >= 0 else "#BA1A1A"
                with ui.element("div").classes("app-card p-3.5 sm:p-5 flex flex-col gap-1.5 sm:gap-2"):
                    with ui.row().classes("w-full items-center justify-between"):
                        ui.label("Số dư ròng").classes("text-[11px] sm:text-xs font-semibold text-[#434655] truncate")
                        with ui.element("div").classes("w-7 h-7 sm:w-8 sm:h-8 rounded-lg bg-[#DCE1FF] flex items-center justify-center shrink-0"):
                            ms_icon("savings", 16, "#0037B0")
                    ui.label(analytics.format_vnd(net)).classes(
                        "font-mono-num text-[16px] sm:text-[21px] font-semibold truncate"
                    ).style(f"color:{net_color};")
                    with ui.row().classes("items-center justify-between w-full flex-wrap gap-1"):
                        ui.label(f"Tiết kiệm: {metrics['savings_rate']}%").classes(
                            "text-[10px] sm:text-[11px] font-semibold px-2 py-0.5 rounded-full bg-[#F0F3F9] text-[#1D2C63]"
                        )
                        ui.label("Thu − Chi").classes("hidden sm:inline text-xs text-[#747686]")

                b_pct = metrics["budget_used_pct"]
                b_color = "#BA1A1A" if b_pct >= 100 else ("#B45309" if b_pct >= 80 else "#15803D")
                with ui.element("div").classes("app-card p-3.5 sm:p-5 flex flex-col gap-1.5 sm:gap-2"):
                    with ui.row().classes("w-full items-center justify-between"):
                        ui.label("Chi TB/ngày").classes("text-[11px] sm:text-xs font-semibold text-[#434655] truncate")
                        with ui.element("div").classes("w-7 h-7 sm:w-8 sm:h-8 rounded-lg bg-[#FEF3C7] flex items-center justify-center shrink-0"):
                            ms_icon("speed", 16, "#B45309")
                    ui.label(f"{analytics.format_vnd(metrics['avg_daily_expense'])}").classes(
                        "font-mono-num text-[16px] sm:text-[19px] font-semibold text-[#1A1B23] truncate"
                    )
                    with ui.row().classes("items-center justify-between w-full flex-wrap gap-1"):
                        ui.label(f"Ngân sách: {b_pct}%").classes("text-[10px] sm:text-[11px] font-semibold").style(f"color:{b_color};")
                        ui.label(analytics.format_short_vnd(metrics["total_budget"])).classes("text-[11px] font-mono-num text-[#747686]")

        render_kpi_strip()

        # 2. Main 12-Column Grid (mobile: display:contents reorders Lịch sử thu chi right under Xu hướng Thu - Chi)
        with ui.element("div").classes("w-full grid grid-cols-1 lg:grid-cols-12 gap-6 items-start"):
            # LEFT 7 COLUMNS on desktop
            with ui.element("div").classes("contents lg:flex lg:flex-col lg:col-span-7 w-full gap-6"):
                # 2A. Trend Chart Card (auto-adapts to selected period: 24h / 7d / 4w / 12m / years)
                def build_trend_chart_options() -> tuple[str, dict[str, Any]]:
                    trend_data = analytics.compute_trend_buckets(state.transactions, state.period)
                    buckets = trend_data["buckets"]
                    max_val = max((max(b["income"], b["expense"]) for b in buckets), default=0)
                    use_k = max_val < 2_000_000
                    div = 1_000 if use_k else 1_000_000
                    unit = "nghìn ₫" if use_k else "triệu ₫"
                    unit_short = "k" if use_k else "tr"

                    income_vals = [round(b["income"] / div, 2 if not use_k else 0) for b in buckets]
                    expense_vals = [round(b["expense"] / div, 2 if not use_k else 0) for b in buckets]
                    opts = {
                        "animationDuration": 350,
                        "tooltip": {
                            "trigger": "axis",
                            "axisPointer": {"type": "shadow"},
                            "backgroundColor": "#1A1B23",
                            "borderWidth": 0,
                            "textStyle": {"color": "#F6F8FB", "fontFamily": "Source Sans 3"},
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
                            "axisLabel": {
                                "color": "#434655",
                                "fontSize": 10 if len(buckets) > 12 else 11,
                                "interval": 1 if len(buckets) >= 24 else 0,
                            },
                        },
                        "yAxis": {
                            "type": "value",
                            "name": unit,
                            "nameTextStyle": {"color": "#747686", "fontSize": 11, "padding": [0, 0, 0, 8]},
                            "splitLine": {"lineStyle": {"color": "#F0F3F9", "type": "dashed"}},
                            "axisLabel": {"color": "#747686", "fontSize": 11, "formatter": f"{{value}}{unit_short}"},
                        },
                        "series": [
                            {
                                "name": f"Thu nhập ({unit_short})",
                                "type": "bar",
                                "barMaxWidth": 24,
                                "itemStyle": {"color": "#15803D", "borderRadius": [6, 6, 0, 0]},
                                "data": income_vals,
                            },
                            {
                                "name": f"Chi tiêu ({unit_short})",
                                "type": "bar",
                                "barMaxWidth": 24,
                                "itemStyle": {"color": "#0037B0", "borderRadius": [6, 6, 0, 0]},
                                "data": expense_vals,
                            },
                        ],
                    }
                    return trend_data["subtitle"], opts

                with ui.element("div").classes("app-card w-full p-5 flex flex-col gap-4 order-1 lg:order-none"):
                    with ui.column().classes("gap-0.5"):
                        ui.label("Xu hướng Thu – Chi").classes("font-display text-[19px] font-semibold text-[#1A1B23]")
                        trend_subtitle_lbl = ui.label("").classes("text-xs text-[#747686]")

                    init_sub, init_opts = build_trend_chart_options()
                    trend_subtitle_lbl.set_text(init_sub)
                    trend_chart = ui.echart(init_opts).classes("w-full h-[270px]")

                def update_trend_card() -> None:
                    sub, new_opts = build_trend_chart_options()
                    trend_subtitle_lbl.set_text(sub)
                    trend_chart.options.clear()
                    trend_chart.options.update(new_opts)
                    trend_chart.update()

                # 2B. Spending Structure Card (persistent EChart instance for smooth live updates)
                def build_spending_chart_options() -> tuple[list[dict[str, Any]], dict[str, Any]]:
                    period_txs = analytics.get_period_transactions(state.transactions, state.period)
                    breakdown = analytics.compute_category_breakdown(
                        period_txs, state.period, state.budgets, state.expense_categories
                    )
                    total_exp = sum(c["amount"] for c in breakdown)
                    sel_cat = next((c for c in breakdown if c["id"] == state.category_filter), None)

                    pie_data = []
                    for c in breakdown:
                        if c["amount"] <= 0:
                            continue
                        is_sel = state.category_filter == c["id"]
                        dimmed = state.category_filter != "all" and not is_sel
                        pie_data.append(
                            {
                                "name": c["name"],
                                "value": round(c["amount"] / 1_000_000, 2),
                                "selected": is_sel,
                                "itemStyle": {
                                    "color": c["hex"],
                                    "opacity": 0.28 if dimmed else 1.0,
                                },
                            }
                        )
                    if not pie_data:
                        pie_data = [{"name": "Chưa có chi tiêu", "value": 1, "itemStyle": {"color": "#E0E5F0"}}]

                    center_text = (
                        f"{sel_cat['name'].split('&')[0].strip()}\n{analytics.format_short_vnd(sel_cat['amount'])} ({sel_cat['pct']}%)"
                        if sel_cat
                        else f"Tổng chi\n{analytics.format_short_vnd(total_exp)}"
                    )

                    donut_opts = {
                        "animationDuration": 300,
                        "tooltip": {"trigger": "item", "formatter": "{b}: {c} tr ₫ ({d}%)"},
                        "series": [
                            {
                                "name": "Chi tiêu",
                                "type": "pie",
                                "radius": ["56%", "84%"],
                                "selectedMode": "single",
                                "selectedOffset": 8,
                                "avoidLabelOverlap": True,
                                "itemStyle": {"borderRadius": 6, "borderColor": "#FFFFFF", "borderWidth": 2},
                                "label": {
                                    "show": True,
                                    "position": "center",
                                    "formatter": center_text,
                                    "fontSize": 13,
                                    "fontWeight": 600,
                                    "color": "#1A1B23",
                                    "lineHeight": 19,
                                },
                                "data": pie_data,
                            }
                        ],
                    }
                    return breakdown, donut_opts

                with ui.element("div").classes("app-card w-full p-5 flex flex-col gap-4 order-3 lg:order-none"):
                    with ui.row().classes("w-full items-center justify-between gap-2 flex-wrap"):
                        with ui.column().classes("gap-0.5"):
                            ui.label("Cơ cấu chi tiêu").classes("font-display text-[19px] font-semibold text-[#1A1B23]")
                            ui.label("Nhấn vào danh mục để làm nổi bật biểu đồ & lọc sổ giao dịch").classes("text-xs text-[#747686]")

                        @ui.refreshable
                        def render_spending_header_actions() -> None:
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

                        render_spending_header_actions()

                    def handle_donut_click(e: Any) -> None:
                        clicked_name = getattr(e, "name", None)
                        if not clicked_name:
                            return
                        matched = next((c for c in state.expense_categories if c["name"] == clicked_name), None)
                        if not matched:
                            return
                        cid = matched["id"]
                        state.category_filter = "all" if state.category_filter == cid else cid
                        refresh_ledger_and_spending()

                    init_breakdown, init_donut_opts = build_spending_chart_options()
                    with ui.element("div").classes("w-full grid grid-cols-1 md:grid-cols-12 gap-4 items-center"):
                        with ui.element("div").classes("md:col-span-5"):
                            spending_chart = ui.echart(
                                init_donut_opts,
                                on_point_click=handle_donut_click,
                            ).classes("w-full h-[230px] cursor-pointer")

                        @ui.refreshable
                        def render_spending_list() -> None:
                            period_txs = analytics.get_period_transactions(state.transactions, state.period)
                            breakdown = analytics.compute_category_breakdown(
                                period_txs, state.period, state.budgets, state.expense_categories
                            )
                            with ui.column().classes("w-full gap-2"):
                                for c in breakdown:
                                    selected = state.category_filter == c["id"]
                                    row_cls = (
                                        "w-full px-3 py-2 rounded-xl border transition cursor-pointer "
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

                        with ui.element("div").classes("md:col-span-7 w-full"):
                            render_spending_list()

                def update_spending_card() -> None:
                    _, new_donut_opts = build_spending_chart_options()
                    spending_chart.options.clear()
                    spending_chart.options.update(new_donut_opts)
                    spending_chart.update()
                    render_spending_header_actions.refresh()
                    render_spending_list.refresh()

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

                                    fill_w = min(100, pct)
                                    with ui.element("div").classes("w-full h-2 rounded-full bg-[#E8ECF5] overflow-hidden"):
                                        ui.element("div").classes("h-full rounded-full transition-all").style(
                                            f"width:{fill_w}%;background:{bar_color};"
                                        )

                with ui.element("div").classes("w-full order-4 lg:order-none"):
                    render_budget_card()

            # RIGHT 5 COLUMNS on desktop
            with ui.element("div").classes("contents lg:flex lg:flex-col lg:col-span-5 w-full gap-6"):
                # 2D. Smart Insights Card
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
                            ui.button(
                                "Xem báo cáo EDA →",
                                on_click=lambda: switch_tab("eda"),
                            ).props("flat no-caps dense").classes("text-xs font-semibold text-[#0037B0]")

                        with ui.column().classes("w-full gap-2.5"):
                            for ins in insights:
                                bg, fg, ic_col = tone_styles.get(ins["tone"], tone_styles["primary"])
                                with ui.row().classes("w-full items-start gap-3 p-3 rounded-xl").style(f"background:{bg}66;"):
                                    ms_icon(ins["icon"], 19, ic_col, "mt-0.5")
                                    with ui.column().classes("gap-0.5 flex-1"):
                                        ui.label(ins["title"]).classes("text-xs font-bold").style(f"color:{fg};")
                                        ui.label(ins["body"]).classes("text-xs text-[#434655] leading-relaxed")

                with ui.element("div").classes("w-full order-5 lg:order-none"):
                    render_insights_card()

                # 2E. Transaction Ledger Card ("Lịch sử thu chi" + calendar filter)
                ledger_cal_dialog = ui.dialog()

                def open_ledger_calendar() -> None:
                    ledger_cal_dialog.clear()
                    with ledger_cal_dialog, ui.card().classes("p-4 rounded-2xl"):
                        ui.label("Lọc lịch sử thu chi theo ngày").classes("font-display text-base font-semibold text-[#1A1B23] mb-2")
                        dt_pick = ui.date(value=state.date_filter or state.default_drawer_date())

                        def apply_ledger_date() -> None:
                            state.date_filter = dt_pick.value or ""
                            ledger_cal_dialog.close()
                            render_ledger_card.refresh()

                        def clear_ledger_date() -> None:
                            state.date_filter = ""
                            ledger_cal_dialog.close()
                            render_ledger_card.refresh()

                        with ui.row().classes("w-full justify-between gap-2 mt-2"):
                            ui.button("Xóa lọc ngày", on_click=clear_ledger_date).props("flat no-caps color=negative")
                            with ui.row().classes("gap-1"):
                                ui.button("Đóng", on_click=ledger_cal_dialog.close).props("flat no-caps")
                                ui.button("Áp dụng", on_click=apply_ledger_date).props("unelevated no-caps").classes(
                                    "bg-[#0037B0] text-white"
                                )
                    ledger_cal_dialog.open()

                @ui.refreshable
                def render_ledger_card() -> None:
                    period_txs = analytics.get_period_transactions(state.transactions, state.period)

                    filtered = []
                    q = state.search.strip().lower()
                    for tx in period_txs:
                        if state.date_filter and tx["date"] != state.date_filter:
                            continue
                        if state.type_filter != "all" and tx["type"] != state.type_filter:
                            continue
                        if state.category_filter != "all" and tx["category"] != state.category_filter:
                            continue
                        if q:
                            cat_meta = analytics.get_category_meta(tx["category"], state.expense_categories, state.income_categories)
                            haystack = f"{tx['desc']} {tx.get('note', '')} {tx.get('payment_mode', '')} {cat_meta['name']}".lower()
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
                                ui.label("Lịch sử thu chi").classes("font-display text-[19px] font-semibold text-[#1A1B23]")
                                ui.label(f"{len(filtered)} / {len(period_txs)} giao dịch trong kỳ").classes("text-xs text-[#747686]")
                            with ui.row().classes("items-center gap-1"):
                                if state.trash_transactions:
                                    def undo_last_delete() -> None:
                                        if not state.trash_transactions:
                                            return
                                        restored = restore_tx_from_trash(state.trash_transactions[0]["id"])
                                        if restored:
                                            ui.notify(f"Đã hoàn tác: {restored['desc']} (nhấn Lưu để ghi vào SQLite).", type="positive")

                                    ui.button(
                                        f"Hoàn tác ({len(state.trash_transactions)})",
                                        icon="undo",
                                        on_click=undo_last_delete,
                                    ).props("unelevated no-caps dense").classes(
                                        "bg-[#FEF3C7] text-[#78350F] font-semibold text-xs px-2.5 py-1 rounded-lg border border-[#F59E0B]/40"
                                    ).tooltip("Khôi phục giao dịch vừa xóa")
                                if state.search or state.date_filter or state.type_filter != "all" or state.category_filter != "all":
                                    ui.button(
                                        "Đặt lại",
                                        on_click=lambda: (
                                            setattr(state, "search", ""),
                                            setattr(state, "date_filter", ""),
                                            setattr(state, "type_filter", "all"),
                                            setattr(state, "category_filter", "all"),
                                            refresh_ledger_and_spending(),
                                        ),
                                    ).props("flat no-caps dense").classes("text-xs font-semibold text-[#0037B0]")

                        if state.trash_transactions:
                            last_del = state.trash_transactions[0]
                            with ui.row().classes(
                                "w-full items-center justify-between gap-2 px-3 py-2 rounded-xl bg-[#FEF3C7]/80 border border-[#F59E0B]/30"
                            ):
                                with ui.row().classes("items-center gap-2 min-w-0 flex-1 no-wrap"):
                                    ms_icon("history", 18, "#B45309")
                                    ui.label(
                                        f"Trong thùng rác: {last_del['desc']} ({analytics.format_vnd(last_del['amount'])})"
                                    ).classes("text-xs font-semibold text-[#78350F] truncate")
                                with ui.row().classes("items-center gap-1 shrink-0"):
                                    ui.button("Hoàn tác", icon="undo", on_click=undo_last_delete).props(
                                        "flat no-caps dense"
                                    ).classes("text-xs font-bold text-[#0037B0]")
                                    ui.button("Mở thùng rác", on_click=open_trash_dialog).props(
                                        "flat no-caps dense"
                                    ).classes("text-xs font-semibold text-[#78350F]")

                        with ui.column().classes("w-full gap-2.5"):
                            with ui.row().classes("w-full items-center gap-2 no-wrap"):
                                search_box = ui.input(
                                    value=state.search,
                                    placeholder="Tìm mô tả, ghi chú, danh mục...",
                                ).props("outlined dense clearable").classes("flex-1")
                                search_box.on_value_change(
                                    lambda e: (setattr(state, "search", e.value or ""), render_ledger_card.refresh())
                                )
                                cal_lbl = analytics.format_date_vn(state.date_filter) if state.date_filter else "Lọc lịch"
                                ui.button(
                                    cal_lbl,
                                    icon="calendar_today",
                                    on_click=open_ledger_calendar,
                                ).props("outline no-caps dense").classes(
                                    "h-10 px-3 rounded-lg text-xs font-semibold shrink-0 "
                                    + (
                                        "border-[#0037B0] text-[#0037B0] bg-[#DCE1FF]/40"
                                        if state.date_filter
                                        else "border-[#C4C5D7] text-[#434655]"
                                    )
                                ).tooltip("Chọn ngày trên lịch để lọc giao dịch")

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
                                cat_sel = ui.select(options=cat_opts, value=state.category_filter).props("outlined dense").classes(
                                    "min-w-[110px] flex-1 text-xs"
                                )
                                cat_sel.on_value_change(
                                    lambda e: (setattr(state, "category_filter", e.value or "all"), refresh_ledger_and_spending())
                                )

                                sort_sel = ui.select(
                                    options={"date-desc": "Mới nhất", "amount-desc": "Số tiền ↓", "amount-asc": "Số tiền ↑"},
                                    value=state.sort_by,
                                ).props("outlined dense").classes("w-[106px] text-xs")
                                sort_sel.on_value_change(
                                    lambda e: (setattr(state, "sort_by", e.value or "date-desc"), render_ledger_card.refresh())
                                )

                        if not filtered:
                            with ui.column().classes("w-full items-center justify-center py-10 gap-2 text-center"):
                                ms_icon("receipt_long", 36, "#C4C5D7")
                                ui.label("Không tìm thấy giao dịch phù hợp").classes("text-sm font-semibold text-[#434655]")
                        else:
                            visible_txs = filtered[: state.ledger_limit]
                            has_more = len(filtered) > len(visible_txs)

                            with ui.scroll_area().classes("w-full h-[540px] pr-2"):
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
                                                            sub = f"{cat_meta['name']} · {tx.get('payment_mode', 'Tiền mặt')}"
                                                            if group_key == "all":
                                                                sub = f"{analytics.format_date_vn(tx['date'])} · {sub}"
                                                            ui.label(sub).classes("text-[11px] text-[#747686] truncate w-full")

                                                    with ui.row().classes("items-center gap-1 shrink-0 no-wrap"):
                                                        ui.label(f"{amt_prefix}{analytics.format_vnd(tx['amount'])}").classes(
                                                            "font-mono-num text-sm font-semibold whitespace-nowrap"
                                                        ).style(f"color:{amt_color};")

                                                        def quick_delete(item: dict[str, Any] = tx) -> None:
                                                            move_tx_to_trash(item)
                                                            ui.notify(
                                                                f"Đã chuyển “{item['desc']}” vào Thùng rác (nhấn Lưu để ghi vào SQLite).",
                                                                type="info",
                                                            )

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

                with ui.element("div").classes("w-full order-2 lg:order-none"):
                    render_ledger_card()

    # =========================================================================
    # TAB 2: PHÂN TÍCH EDA & BÁO CÁO LÀM SẠCH DỮ LIỆU THỰC TẾ
    # =========================================================================
    eda_container = ui.column().classes("w-full max-w-[1320px] mx-auto px-3 sm:px-4 lg:px-6 pt-4 sm:pt-6 pb-24 lg:pb-8 gap-4 sm:gap-6")
    eda_container.set_visibility(False)

    with eda_container:
        @ui.refreshable
        def render_eda_workspace() -> None:
            # Sub-tab switcher: 1) Dữ liệu gốc (GitHub + mô tả), 2) Dữ liệu gốc + Cập nhật
            with ui.row().classes("w-full items-center justify-between flex-wrap gap-3"):
                with ui.row().classes("bg-white border border-[#E0E5F0] p-1 rounded-xl gap-1 shadow-xs"):
                    for sc_key, sc_lbl, sc_ic in [
                        ("original", "1. EDA trên Dữ liệu gốc (2015–2018)", "source"),
                        ("combined", "2. EDA Dữ liệu gốc + Cập nhật (đến 2026)", "update"),
                    ]:
                        active = state.eda_scope == sc_key
                        cls = (
                            "px-3.5 py-1.5 rounded-lg text-xs font-semibold bg-[#0037B0] text-white shadow-xs"
                            if active
                            else "px-3.5 py-1.5 rounded-lg text-xs font-semibold text-[#434655] hover:bg-[#F0F3F9]"
                        )
                        ui.button(
                            sc_lbl,
                            icon=sc_ic,
                            on_click=lambda _, k=sc_key: (
                                setattr(state, "eda_scope", k),
                                render_header_controls.refresh(),
                                render_eda_workspace.refresh(),
                            ),
                        ).props("flat no-caps dense").classes(cls)

                scope_badge = (
                    "Chỉ tính trên 2.298 giao dịch thực tế từ CSV gốc"
                    if state.eda_scope == "original"
                    else f"Tính trên toàn bộ dữ liệu đã cập nhật ({analytics.format_period_label(state.period)})"
                )
                ui.label(scope_badge).classes("text-xs font-semibold px-3 py-1 rounded-full bg-[#DCE1FF] text-[#1D2C63]")

            if state.eda_scope == "original":
                eda_txs = [t for t in state.transactions if str(t["id"]).startswith("real_")]
                eda_period_lbl = "Dữ liệu gốc (2015–2018)"
            else:
                eda_txs = analytics.get_period_transactions(state.transactions, state.period)
                eda_period_lbl = f"Gốc + Cập nhật · {analytics.format_period_label(state.period)}"

            eda = analytics.compute_eda_summary(eda_txs, state.expense_categories)
            es = eda["expense_stats"]
            ins = eda["income_stats"]
            audit = state.etl_run

            # 1. Data Source & ETL Cleaning Audit Banner (ONLY shown in "Dữ liệu gốc" mode)
            if state.eda_scope == "original":
                with ui.element("div").classes("app-card w-full p-5 flex flex-col gap-4"):
                    with ui.row().classes("w-full items-start justify-between gap-3 flex-wrap"):
                        with ui.column().classes("gap-1 flex-1"):
                            with ui.row().classes("items-center gap-2"):
                                ms_icon("fact_check", 22, "#0037B0")
                                ui.label("Nguồn dữ liệu gốc & Báo cáo Làm sạch (ETL)").classes(
                                    "font-display text-[20px] font-semibold text-[#1A1B23]"
                                )
                            ui.label(
                                "Bộ dữ liệu Daily Household Transactions (Kaggle) ghi nhận nhật ký thu–chi hộ gia đình thực tế "
                                "từ 01/01/2015 đến 20/09/2018 gồm 8 thuộc tính (Date, Mode, Category, Subcategory, Note, Amount, "
                                "Income/Expense, Currency = INR), được chuẩn hóa ngày tháng, xử lý thiếu/trùng và quy đổi sang VNĐ qua API tỷ giá thực tế."
                            ).classes("text-xs text-[#434655] leading-relaxed")
                            with ui.row().classes("items-center gap-4 flex-wrap pt-1"):
                                ui.link(
                                    "GitHub Repository (Rayyan9477/Household-Transactions-Analysis-and-Clustering)",
                                    "https://github.com/Rayyan9477/Household-Transactions-Analysis-and-Clustering",
                                    new_tab=True,
                                ).classes("text-xs font-semibold text-[#0037B0] underline")
                                ui.link(
                                    "File CSV gốc (Raw GitHub)",
                                    etl.SOURCE_URL,
                                    new_tab=True,
                                ).classes("text-xs font-semibold text-[#0D9488] underline")
                                if audit:
                                    ui.label(f"Tỷ giá API: 1 INR = {audit['fx_rate']} ₫ ({audit['fx_source']})").classes(
                                        "text-xs font-mono-num text-[#434655]"
                                    )

                        ui.button("Chạy lại ETL (CSV + API)", icon="sync", on_click=open_etl_dialog).props(
                            "outline no-caps dense"
                        ).classes("text-xs font-semibold text-[#0037B0] border-[#C4C5D7] px-3 rounded-lg")

                    if audit:
                        orig_clean_count = len(eda_txs)
                        with ui.element("div").classes("w-full grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3"):
                            audit_items = [
                                ("Dữ liệu gốc (CSV)", f"{audit['raw_rows']:,}", "#1A1B23", "#F0F3F9", "Tổng số dòng đọc từ file CSV gốc"),
                                ("Loại trùng lặp", f"-{audit['duplicates_removed']}", "#BA1A1A", "#FFDAD6", "Các dòng bị ghi trùng hoàn toàn tất cả các cột"),
                                (
                                    "Lọc chuyển nội bộ",
                                    f"-{audit['transfers_filtered']}",
                                    "#B45309",
                                    "#FEF3C7",
                                    "Loại các dòng Transfer-Out (chuyển tiền giữa các tài khoản của chính mình, không phải chi tiêu thực tế)",
                                ),
                                ("Điền thiếu Subcategory", f"{audit['missing_subcategory_filled']}", "#4D5B94", "#DCE1FF", "Các dòng trống Subcategory được gán mặc định 'Chung'"),
                                ("Điền thiếu Note", f"{audit['missing_note_filled']}", "#0D9488", "#CCFBF1", "Các dòng trống Note được bổ sung mô tả từ Category"),
                                ("Dữ liệu gốc sạch", f"{orig_clean_count:,}", "#15803D", "#DCFCE7", "Số giao dịch thu–chi hợp lệ sau khi làm sạch"),
                            ]
                            for lbl, val, fg, bg, tip in audit_items:
                                with ui.element("div").classes("p-3 rounded-xl flex flex-col gap-0.5 cursor-help").style(
                                    f"background:{bg}80;"
                                ).tooltip(tip):
                                    ui.label(lbl).classes("text-[11px] font-semibold text-[#434655]")
                                    ui.label(val).classes("font-mono-num text-lg font-bold").style(f"color:{fg};")

            # 2. Descriptive Statistics Table
            with ui.element("div").classes("app-card w-full p-5 flex flex-col gap-3"):
                with ui.row().classes("w-full items-center justify-between flex-wrap gap-2"):
                    with ui.column().classes("gap-0"):
                        ui.label(f"Thống kê mô tả (Descriptive Statistics) · {eda_period_lbl}").classes(
                            "font-display text-[19px] font-semibold text-[#1A1B23]"
                        )
                        ui.label(
                            f"Độ lệch phân phối chi tiêu (Skewness) = {es['skew']} "
                            + ("→ Phân phối lệch phải mạnh (nhiều khoản nhỏ, ít khoản lớn)" if es["skew"] > 1 else "→ Phân phối tương đối cân đối")
                        ).classes("text-xs text-[#747686]")

                stat_cols = [
                    {"name": "group", "label": "Nhóm", "field": "group", "align": "left"},
                    {"name": "count", "label": "Số GD", "field": "count", "align": "right"},
                    {"name": "mean", "label": "Trung bình", "field": "mean", "align": "right"},
                    {"name": "median", "label": "Trung vị", "field": "median", "align": "right"},
                    {"name": "iqr_range", "label": "Q1 – Q3 (IQR)", "field": "iqr_range", "align": "right"},
                    {"name": "max", "label": "Lớn nhất", "field": "max", "align": "right"},
                ]
                stat_rows = [
                    {
                        "group": "Chi tiêu",
                        "count": f"{es['count']:,}",
                        "mean": analytics.format_vnd(es["mean"]),
                        "median": analytics.format_vnd(es["median"]),
                        "iqr_range": f"{analytics.format_short_vnd(es['q1'])} – {analytics.format_short_vnd(es['q3'])} ({analytics.format_short_vnd(es['iqr'])})",
                        "max": analytics.format_vnd(es["max"]),
                    },
                    {
                        "group": "Thu nhập",
                        "count": f"{ins['count']:,}",
                        "mean": analytics.format_vnd(ins["mean"]),
                        "median": analytics.format_vnd(ins["median"]),
                        "iqr_range": f"{analytics.format_short_vnd(ins['q1'])} – {analytics.format_short_vnd(ins['q3'])} ({analytics.format_short_vnd(ins['iqr'])})",
                        "max": analytics.format_vnd(ins["max"]),
                    },
                ]
                ui.table(columns=stat_cols, rows=stat_rows, row_key="group").props("flat bordered dense").classes(
                    "w-full font-mono-num text-xs"
                )

                # Key EDA Takeaways Box
                if eda["takeaways"]:
                    with ui.column().classes("w-full gap-1.5 p-3.5 rounded-xl bg-[#F0F3F9] border border-[#DCE1FF] mt-1"):
                        with ui.row().classes("items-center gap-1.5"):
                            ms_icon("lightbulb", 18, "#0037B0")
                            ui.label("Nhận xét").classes("text-xs font-bold text-[#1D2C63]")
                        for note in eda["takeaways"]:
                            ui.label(f"• {note}").classes("text-xs text-[#1A1B23] leading-relaxed")

            # 2B. Row of 2 Charts: Category Pie Chart + Pareto 80/20
            with ui.element("div").classes("w-full grid grid-cols-1 lg:grid-cols-12 gap-6"):
                # Pie / Donut Chart
                with ui.element("div").classes("app-card lg:col-span-6 p-5 flex flex-col gap-3"):
                    ui.label("Sơ đồ cơ cấu chi tiêu (Biểu đồ tròn)").classes(
                        "font-display text-[18px] font-semibold text-[#1A1B23]"
                    )
                    ui.label("Tỷ trọng chi tiêu từng danh mục trên tổng chi tiêu (đơn vị: triệu ₫)").classes("text-xs text-[#747686]")
                    pie_eda_data = [
                        {
                            "name": c["short_name"],
                            "value": round(c["amount"] / 1_000_000, 2),
                            "itemStyle": {"color": c["hex"]},
                        }
                        for c in eda["treemap"]
                    ]
                    pie_eda_opts = {
                        "tooltip": {"trigger": "item", "formatter": "{b}: {c} tr ₫ ({d}%)"},
                        "legend": {"bottom": 0, "textStyle": {"fontSize": 11, "color": "#434655"}, "icon": "circle"},
                        "series": [
                            {
                                "name": "Cơ cấu chi tiêu",
                                "type": "pie",
                                "radius": ["40%", "72%"],
                                "center": ["50%", "44%"],
                                "itemStyle": {"borderRadius": 6, "borderColor": "#FFFFFF", "borderWidth": 2},
                                "label": {"show": True, "formatter": "{b}\n{d}%", "fontSize": 11, "color": "#1A1B23"},
                                "data": pie_eda_data,
                            }
                        ],
                    }
                    ui.echart(pie_eda_opts).classes("w-full h-[290px]")

                # Pareto 80/20 Chart
                with ui.element("div").classes("app-card lg:col-span-6 p-5 flex flex-col gap-3"):
                    ui.label("Phân tích Pareto (Quy luật 80/20)").classes(
                        "font-display text-[18px] font-semibold text-[#1A1B23]"
                    )
                    ui.label("Cột: tổng chi (tr ₫) · Đường đỏ: % tích lũy giúp xác định nhóm chi trọng yếu").classes("text-xs text-[#747686]")
                    pr = eda["pareto"]
                    pareto_opts = {
                        "tooltip": {"trigger": "axis"},
                        "legend": {"top": 0, "right": 0, "textStyle": {"fontSize": 11}},
                        "grid": {"left": "3%", "right": "5%", "bottom": "10%", "top": "16%", "containLabel": True},
                        "xAxis": {
                            "type": "category",
                            "data": [p["short_name"] for p in pr],
                            "axisLabel": {"fontSize": 11, "rotate": 20},
                        },
                        "yAxis": [
                            {"type": "value", "name": "tr ₫", "splitLine": {"lineStyle": {"type": "dashed", "color": "#F0F3F9"}}},
                            {"type": "value", "name": "% tích lũy", "min": 0, "max": 100, "axisLabel": {"formatter": "{value}%"}, "splitLine": {"show": False}},
                        ],
                        "series": [
                            {
                                "name": "Chi tiêu (tr ₫)",
                                "type": "bar",
                                "barMaxWidth": 28,
                                "itemStyle": {"color": "#0037B0", "borderRadius": [6, 6, 0, 0]},
                                "data": [round(p["amount"] / 1_000_000, 2) for p in pr],
                            },
                            {
                                "name": "% tích lũy",
                                "type": "line",
                                "yAxisIndex": 1,
                                "smooth": True,
                                "symbol": "circle",
                                "symbolSize": 7,
                                "itemStyle": {"color": "#E11D48"},
                                "lineStyle": {"width": 2.5},
                                "markLine": {
                                    "silent": True,
                                    "symbol": "none",
                                    "lineStyle": {"type": "dashed", "color": "#B45309"},
                                    "data": [{"yAxis": 80, "name": "Mốc 80%"}],
                                },
                                "data": [p["cum_pct"] for p in pr],
                            },
                        ],
                    }
                    ui.echart(pareto_opts).classes("w-full h-[270px]")

            # 2C. Row of 2 Charts: Monthly Cashflow Time-Series + Weekday x Category Heatmap
            with ui.element("div").classes("w-full grid grid-cols-1 lg:grid-cols-12 gap-6"):
                # Monthly Cashflow Time-Series
                with ui.element("div").classes("app-card lg:col-span-6 p-5 flex flex-col gap-3"):
                    ui.label("Chuỗi thời gian Dòng tiền theo tháng").classes(
                        "font-display text-[18px] font-semibold text-[#1A1B23]"
                    )
                    ui.label("Diễn biến Thu nhập, Chi tiêu và Số dư ròng theo từng tháng (tr ₫)").classes("text-xs text-[#747686]")
                    ms = eda["monthly_series"]
                    ts_opts = {
                        "tooltip": {"trigger": "axis"},
                        "legend": {"top": 0, "right": 0, "textStyle": {"fontSize": 11}},
                        "grid": {"left": "3%", "right": "3%", "bottom": "8%", "top": "16%", "containLabel": True},
                        "xAxis": {"type": "category", "data": [m["label"] for m in ms], "axisLabel": {"fontSize": 10, "rotate": 30}},
                        "yAxis": {"type": "value", "name": "tr ₫", "splitLine": {"lineStyle": {"type": "dashed", "color": "#F0F3F9"}}},
                        "series": [
                            {
                                "name": "Thu nhập",
                                "type": "line",
                                "smooth": True,
                                "itemStyle": {"color": "#15803D"},
                                "areaStyle": {"color": "rgba(21,128,61,0.10)"},
                                "data": [round(m["income"] / 1_000_000, 2) for m in ms],
                            },
                            {
                                "name": "Chi tiêu",
                                "type": "line",
                                "smooth": True,
                                "itemStyle": {"color": "#BA1A1A"},
                                "areaStyle": {"color": "rgba(186,26,26,0.08)"},
                                "data": [round(m["expense"] / 1_000_000, 2) for m in ms],
                            },
                        ],
                    }
                    ui.echart(ts_opts).classes("w-full h-[270px]")

                # Heatmap: Weekday x Category (Average per transaction in nghìn ₫)
                with ui.element("div").classes("app-card lg:col-span-6 p-5 flex flex-col gap-3"):
                    ui.label("Ma trận nhiệt: Thứ trong tuần × Danh mục (Heatmap)").classes(
                        "font-display text-[18px] font-semibold text-[#1A1B23]"
                    )
                    ui.label("Chi tiêu trung bình mỗi giao dịch theo thứ và nhóm chi (đơn vị: nghìn ₫)").classes("text-xs text-[#747686]")
                    hm_opts = {
                        "tooltip": {"position": "top", "formatter": "{a}<br/>{b}"},
                        "grid": {"left": "3%", "right": "4%", "bottom": "14%", "top": "6%", "containLabel": True},
                        "xAxis": {"type": "category", "data": analytics.VN_WEEKDAYS_SHORT, "splitArea": {"show": True}},
                        "yAxis": {"type": "category", "data": eda["heatmap_cats"], "splitArea": {"show": True}, "axisLabel": {"fontSize": 11}},
                        "visualMap": {
                            "min": 0,
                            "max": eda["heatmap_max"],
                            "calculable": False,
                            "orient": "horizontal",
                            "left": "center",
                            "bottom": 0,
                            "inRange": {"color": ["#F0F3F9", "#B7C4FF", "#1D4ED8", "#0037B0"]},
                            "textStyle": {"fontSize": 10},
                        },
                        "series": [
                            {
                                "name": "Chi TB / giao dịch (nghìn ₫)",
                                "type": "heatmap",
                                "data": eda["heatmap_data"],
                                "label": {"show": True, "fontSize": 10, "formatter": "{@[2]}k"},
                                "emphasis": {"itemStyle": {"shadowBlur": 6, "shadowColor": "rgba(0, 0, 0, 0.25)"}},
                            }
                        ],
                    }
                    ui.echart(hm_opts).classes("w-full h-[270px]")

            # 3. Row of 2 Charts: Histogram + Boxplot
            with ui.element("div").classes("w-full grid grid-cols-1 lg:grid-cols-12 gap-6"):
                # Histogram
                with ui.element("div").classes("app-card lg:col-span-6 p-5 flex flex-col gap-3"):
                    ui.label("Phân phối giá trị giao dịch chi tiêu (Histogram)").classes(
                        "font-display text-[18px] font-semibold text-[#1A1B23]"
                    )
                    ui.label("Số lượng giao dịch theo từng khoảng giá trị (VNĐ)").classes("text-xs text-[#747686]")
                    hist_opts = {
                        "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
                        "grid": {"left": "3%", "right": "3%", "bottom": "6%", "top": "10%", "containLabel": True},
                        "xAxis": {
                            "type": "category",
                            "data": [h["label"] for h in eda["histogram"]],
                            "axisLabel": {"color": "#434655", "fontSize": 11, "rotate": 20},
                        },
                        "yAxis": {"type": "value", "name": "Số GD", "splitLine": {"lineStyle": {"type": "dashed", "color": "#F0F3F9"}}},
                        "series": [
                            {
                                "name": "Số giao dịch",
                                "type": "bar",
                                "itemStyle": {"color": "#0037B0", "borderRadius": [6, 6, 0, 0]},
                                "data": [h["count"] for h in eda["histogram"]],
                            }
                        ],
                    }
                    ui.echart(hist_opts).classes("w-full h-[260px]")

                # Boxplot per category
                with ui.element("div").classes("app-card lg:col-span-6 p-5 flex flex-col gap-3"):
                    ui.label("Phân bố chi tiêu theo danh mục (Boxplot · nghìn ₫)").classes(
                        "font-display text-[18px] font-semibold text-[#1A1B23]"
                    )
                    ui.label("Hiển thị 5 chỉ số [Min, Q1, Median, Q3, Max] (đã lọc râu 1.5×IQR)").classes("text-xs text-[#747686]")
                    box_opts = {
                        "tooltip": {"trigger": "item"},
                        "grid": {"left": "4%", "right": "3%", "bottom": "10%", "top": "10%", "containLabel": True},
                        "xAxis": {
                            "type": "category",
                            "data": eda["boxplot_labels"],
                            "axisLabel": {"color": "#434655", "fontSize": 11, "rotate": 20},
                        },
                        "yAxis": {
                            "type": "value",
                            "name": "nghìn ₫",
                            "splitLine": {"lineStyle": {"type": "dashed", "color": "#F0F3F9"}},
                        },
                        "series": [
                            {
                                "name": "Chi tiêu (nghìn ₫)",
                                "type": "boxplot",
                                "itemStyle": {"color": "#DCE1FF", "borderColor": "#0037B0", "borderWidth": 1.5},
                                "data": eda["boxplot_data"],
                            }
                        ],
                    }
                    ui.echart(box_opts).classes("w-full h-[260px]")

            # 4. Row of 2 Charts: Day-of-week + Payment Modes
            with ui.element("div").classes("w-full grid grid-cols-1 lg:grid-cols-12 gap-6"):
                with ui.element("div").classes("app-card lg:col-span-6 p-5 flex flex-col gap-3"):
                    ui.label("Hành vi chi tiêu theo Thứ trong tuần").classes("font-display text-[18px] font-semibold text-[#1A1B23]")
                    ui.label("Tổng chi tiêu (tr ₫) và số lượng giao dịch từ Thứ 2 đến Chủ nhật").classes("text-xs text-[#747686]")
                    dow = eda["day_of_week"]
                    dow_opts = {
                        "tooltip": {"trigger": "axis"},
                        "legend": {"top": 0, "right": 0, "textStyle": {"fontSize": 11}},
                        "grid": {"left": "3%", "right": "4%", "bottom": "5%", "top": "16%", "containLabel": True},
                        "xAxis": {"type": "category", "data": [d["label"] for d in dow]},
                        "yAxis": [
                            {"type": "value", "name": "tr ₫", "splitLine": {"lineStyle": {"type": "dashed", "color": "#F0F3F9"}}},
                            {"type": "value", "name": "Số GD", "splitLine": {"show": False}},
                        ],
                        "series": [
                            {
                                "name": "Tổng chi (tr ₫)",
                                "type": "bar",
                                "barMaxWidth": 28,
                                "itemStyle": {"color": "#4D5B94", "borderRadius": [6, 6, 0, 0]},
                                "data": [round(d["total"] / 1_000_000, 2) for d in dow],
                            },
                            {
                                "name": "Số giao dịch",
                                "type": "line",
                                "yAxisIndex": 1,
                                "smooth": True,
                                "itemStyle": {"color": "#E11D48"},
                                "data": [d["count"] for d in dow],
                            },
                        ],
                    }
                    ui.echart(dow_opts).classes("w-full h-[250px]")

                with ui.element("div").classes("app-card lg:col-span-6 p-5 flex flex-col gap-3"):
                    ui.label("Phân tích theo Phương thức thanh toán").classes("font-display text-[18px] font-semibold text-[#1A1B23]")
                    ui.label("So sánh tổng giá trị chi tiêu (tr ₫) giữa các kênh thanh toán thực tế").classes("text-xs text-[#747686]")
                    pm = eda["payment_modes"]
                    pm_opts = {
                        "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
                        "grid": {"left": "3%", "right": "6%", "bottom": "5%", "top": "8%", "containLabel": True},
                        "xAxis": {"type": "value", "name": "tr ₫", "splitLine": {"lineStyle": {"type": "dashed", "color": "#F0F3F9"}}},
                        "yAxis": {"type": "category", "data": [p["mode"] for p in reversed(pm)], "axisLabel": {"fontSize": 11}},
                        "series": [
                            {
                                "name": "Tổng chi (tr ₫)",
                                "type": "bar",
                                "barMaxWidth": 22,
                                "itemStyle": {"color": "#0D9488", "borderRadius": [0, 6, 6, 0]},
                                "data": [round(p["amount"] / 1_000_000, 2) for p in reversed(pm)],
                            }
                        ],
                    }
                    ui.echart(pm_opts).classes("w-full h-[250px]")

            # 5. Outlier Detection Table (IQR)
            with ui.element("div").classes("app-card w-full p-5 flex flex-col gap-3"):
                with ui.row().classes("w-full items-center justify-between flex-wrap gap-2"):
                    with ui.column().classes("gap-0"):
                        ui.label("Phát hiện giao dịch ngoại lai (Outlier Detection · Quy tắc 1.5 × IQR)").classes(
                            "font-display text-[19px] font-semibold text-[#1A1B23]"
                        )
                        ui.label(
                            f"Ngưỡng trên (Upper Fence = Q3 + 1.5×IQR): {analytics.format_vnd(eda['upper_fence'])} · "
                            f"Phát hiện {eda['outlier_count']} ngoại lai ({eda['outlier_pct']}% tổng giao dịch chi)"
                        ).classes("text-xs text-[#BA1A1A] font-semibold")

                out_cols = [
                    {"name": "date", "label": "Ngày", "field": "date", "align": "left"},
                    {"name": "category", "label": "Danh mục", "field": "category", "align": "left"},
                    {"name": "desc", "label": "Mô tả", "field": "desc", "align": "left"},
                    {"name": "mode", "label": "Phương thức", "field": "mode", "align": "left"},
                    {"name": "amount", "label": "Số tiền", "field": "amount", "align": "right"},
                ]
                out_rows = [
                    {
                        "id": t["id"],
                        "date": analytics.format_date_vn(t["date"]),
                        "category": analytics.get_category_meta(t["category"], state.expense_categories, state.income_categories)["name"],
                        "desc": t["desc"],
                        "mode": t.get("payment_mode", "Tiền mặt"),
                        "amount": analytics.format_vnd(t["amount"]),
                    }
                    for t in eda["top_outliers"]
                ]
                ui.table(columns=out_cols, rows=out_rows, row_key="id").props("flat bordered dense").classes("w-full text-xs")

            # 6. K-MEANS CLUSTERING (moved into EDA)
            ml_txs = eda_txs if len([t for t in eda_txs if t["type"] == "expense"]) >= 30 else state.transactions
            km_res = ml_models.run_kmeans_clustering(ml_txs, state.expense_categories, n_clusters=state.kmeans_k)
            iso_res = ml_models.run_isolation_forest(ml_txs, state.expense_categories, contamination=0.05)

            with ui.element("div").classes("app-card w-full p-5 flex flex-col gap-4"):
                with ui.row().classes("w-full items-center justify-between flex-wrap gap-2"):
                    with ui.column().classes("gap-0"):
                        ui.label("Phân cụm hành vi chi tiêu (K-Means Clustering + PCA 2D)").classes(
                            "font-display text-[19px] font-semibold text-[#1A1B23]"
                        )
                        ui.label(
                            f"Đặc trưng: log(Số tiền), Thứ, Cuối tuần, Ngày trong tháng, Phương thức thanh toán · "
                            f"Silhouette = {km_res.get('silhouette', '-')} · PCA 2D giữ lại {km_res.get('pca_variance_pct', 0)}% phương sai"
                        ).classes("text-xs text-[#747686]")
                    with ui.row().classes("items-center gap-1 bg-[#F0F3F9] p-1 rounded-xl"):
                        for k_opt in (3, 4, 5):
                            active = state.kmeans_k == k_opt
                            cls = (
                                "px-3 py-1 rounded-lg text-xs font-semibold bg-white text-[#0037B0] shadow-xs"
                                if active
                                else "px-3 py-1 rounded-lg text-xs font-semibold text-[#434655]"
                            )
                            ui.button(
                                f"k = {k_opt}",
                                on_click=lambda _, kv=k_opt: (setattr(state, "kmeans_k", kv), render_eda_workspace.refresh()),
                            ).props("flat no-caps dense").classes(cls)

                if km_res.get("ok"):
                    with ui.element("div").classes("w-full grid grid-cols-1 lg:grid-cols-12 gap-5"):
                        with ui.element("div").classes("lg:col-span-7"):
                            scatter_opts = {
                                "tooltip": {"trigger": "item", "formatter": "{a}<br/>{b}"},
                                "legend": {"top": 0, "textStyle": {"fontSize": 11}},
                                "grid": {"left": "6%", "right": "4%", "bottom": "10%", "top": "20%", "containLabel": True},
                                "xAxis": {"type": "value", "name": "PCA 1", "splitLine": {"lineStyle": {"type": "dashed", "color": "#F0F3F9"}}},
                                "yAxis": {"type": "value", "name": "PCA 2", "splitLine": {"lineStyle": {"type": "dashed", "color": "#F0F3F9"}}},
                                "series": [
                                    {
                                        "name": s["name"],
                                        "type": "scatter",
                                        "symbolSize": 7,
                                        "itemStyle": {"color": s["color"], "opacity": 0.78},
                                        "data": s["data"],
                                    }
                                    for s in km_res["scatter_series"]
                                ],
                            }
                            ui.echart(scatter_opts).classes("w-full h-[290px]")

                        with ui.element("div").classes("lg:col-span-5"):
                            elbow_opts = {
                                "tooltip": {"trigger": "axis"},
                                "legend": {"top": 0, "textStyle": {"fontSize": 11}},
                                "grid": {"left": "6%", "right": "8%", "bottom": "10%", "top": "20%", "containLabel": True},
                                "xAxis": {"type": "category", "name": "k", "data": [f"k={k}" for k in km_res["k_range"]]},
                                "yAxis": [
                                    {"type": "value", "name": "Inertia", "splitLine": {"lineStyle": {"type": "dashed", "color": "#F0F3F9"}}},
                                    {"type": "value", "name": "Silhouette", "min": 0, "max": 1, "splitLine": {"show": False}},
                                ],
                                "series": [
                                    {
                                        "name": "Elbow (Inertia)",
                                        "type": "line",
                                        "smooth": True,
                                        "itemStyle": {"color": "#0037B0"},
                                        "data": km_res["inertias"],
                                    },
                                    {
                                        "name": "Silhouette Score",
                                        "type": "bar",
                                        "yAxisIndex": 1,
                                        "barMaxWidth": 20,
                                        "itemStyle": {"color": "#0D9488", "borderRadius": [4, 4, 0, 0], "opacity": 0.75},
                                        "data": km_res["silhouettes"],
                                    },
                                ],
                            }
                            ui.echart(elbow_opts).classes("w-full h-[290px]")

                    km_cols = [
                        {"name": "name", "label": "Cụm hành vi", "field": "name", "align": "left"},
                        {"name": "count", "label": "Số GD", "field": "count", "align": "right"},
                        {"name": "pct", "label": "Tỷ lệ", "field": "pct", "align": "right"},
                        {"name": "mean", "label": "Chi TB", "field": "mean", "align": "right"},
                        {"name": "median", "label": "Trung vị", "field": "median", "align": "right"},
                        {"name": "top_cat", "label": "Danh mục nổi bật", "field": "top_cat", "align": "left"},
                        {"name": "wknd", "label": "Cuối tuần", "field": "wknd", "align": "right"},
                    ]
                    km_rows = [
                        {
                            "name": p["name"],
                            "count": f"{p['count']:,}",
                            "pct": f"{p['pct']}%",
                            "mean": analytics.format_vnd(p["mean_amount"]),
                            "median": analytics.format_vnd(p["median_amount"]),
                            "top_cat": p["top_category"],
                            "wknd": f"{p['weekend_pct']}%",
                        }
                        for p in km_res["profiles"]
                    ]
                    ui.table(columns=km_cols, rows=km_rows, row_key="name").props("flat bordered dense").classes("w-full text-xs")

            # 7. ISOLATION FOREST ANOMALY DETECTION (moved into EDA)
            if iso_res.get("ok"):
                with ui.element("div").classes("app-card w-full p-5 flex flex-col gap-3"):
                    ui.label("Phát hiện bất thường đa chiều (Isolation Forest)").classes(
                        "font-display text-[19px] font-semibold text-[#1A1B23]"
                    )
                    ui.label(
                        f"Phát hiện {iso_res['count']} giao dịch bất thường ({iso_res['pct']}%) dựa trên tổ hợp đa chiều (Số tiền, Thứ, Ngày, Danh mục) — Top 8 điểm nổi bật:"
                    ).classes("text-xs text-[#747686]")
                    iso_cols = [
                        {"name": "date", "label": "Ngày", "field": "date", "align": "left"},
                        {"name": "cat", "label": "Danh mục", "field": "cat", "align": "left"},
                        {"name": "desc", "label": "Mô tả", "field": "desc", "align": "left"},
                        {"name": "mode", "label": "Phương thức", "field": "mode", "align": "left"},
                        {"name": "amount", "label": "Số tiền", "field": "amount", "align": "right"},
                        {"name": "score", "label": "Anomaly Score", "field": "score", "align": "right"},
                    ]
                    iso_rows = [
                        {
                            "id": a["id"],
                            "date": analytics.format_date_vn(a["date"]),
                            "cat": a["category_name"],
                            "desc": a["desc"],
                            "mode": a["payment_mode"],
                            "amount": analytics.format_vnd(a["amount"]),
                            "score": f"{a['score']:.3f}",
                        }
                        for a in iso_res["anomalies"]
                    ]
                    ui.table(columns=iso_cols, rows=iso_rows, row_key="id").props("flat bordered dense").classes("w-full text-xs")

        render_eda_workspace()

    # =========================================================================
    # FLOATING AI CHAT BUTTON (BOTTOM-RIGHT ON OVERVIEW PAGE) + RAG-LLM DIALOG
    # =========================================================================
    ai_chat_dialog = ui.dialog()

    def open_ai_chat_dialog() -> None:
        ai_chat_dialog.clear()
        period_txs = analytics.get_period_transactions(state.transactions, state.period)
        ml_txs = period_txs if len([t for t in period_txs if t["type"] == "expense"]) >= 30 else state.transactions
        eda = analytics.compute_eda_summary(ml_txs, state.expense_categories)
        km_res = ml_models.run_kmeans_clustering(ml_txs, state.expense_categories, n_clusters=state.kmeans_k)
        iso_res = ml_models.run_isolation_forest(ml_txs, state.expense_categories, contamination=0.05)

        rag_engine = rag_llm.FinancialRagEngine()
        kb_count = rag_engine.build_index(
            period=state.period,
            transactions=state.transactions,
            budgets=state.budgets,
            expense_categories=state.expense_categories,
            income_categories=state.income_categories,
            etl_run=state.etl_run,
            eda=eda,
            kmeans_res=km_res,
            knn_res={"ok": False},
            iso_res=iso_res,
        )

        ollama_online, ollama_models = rag_llm.list_ollama_models()
        if state.ollama_model not in ollama_models and ollama_models:
            state.ollama_model = ollama_models[0]

        with ai_chat_dialog, ui.card().classes("w-full max-w-[680px] p-0 rounded-2xl overflow-hidden flex flex-col"):
            # Header
            with ui.row().classes("w-full items-center justify-between px-5 py-3.5 bg-[#0037B0] text-white"):
                with ui.row().classes("items-center gap-2.5"):
                    ms_icon("auto_awesome", 22, "#FFFFFF")
                    with ui.column().classes("gap-0"):
                        ui.label("Trợ lý Tài chính AI (RAG + LLM)").classes("font-display text-[17px] font-semibold leading-tight")
                        status_txt = "Ollama sẵn sàng" if ollama_online else "Ollama chưa bật (dùng Gemini hoặc Local RAG)"
                        ui.label(f"Kho RAG: {kb_count} tài liệu · {status_txt}").classes("text-[11px] text-[#DCE1FF]")
                ui.button(icon="close", on_click=ai_chat_dialog.close).props("flat round dense").classes("text-white")

            # Provider & Model/Key Config Bar
            with ui.row().classes("w-full items-center justify-between gap-2 px-5 py-2.5 bg-[#F6F8FB] border-b border-[#E0E5F0] flex-wrap"):
                prov_sel = ui.select(
                    options={
                        "ollama": "Ollama (Local LLM)",
                        "gemini": "Gemini 2.5 Flash",
                        "local": "Local RAG (Offline)",
                    },
                    value=state.llm_provider,
                    label="Nguồn AI",
                ).props("outlined dense").classes("w-[165px] bg-white text-xs")

                ollama_sel = ui.select(
                    options=ollama_models,
                    value=state.ollama_model,
                    label="Model Ollama",
                ).props("outlined dense").classes("flex-1 min-w-[150px] bg-white text-xs")
                ollama_sel.on_value_change(lambda e: setattr(state, "ollama_model", e.value or "qwen2.5:3b"))

                key_in = ui.input(
                    value=state.gemini_api_key,
                    password=True,
                    password_toggle_button=True,
                    placeholder="Nhập Gemini API Key (AIza...)",
                ).props("outlined dense").classes("flex-1 min-w-[160px] bg-white text-xs")
                key_in.on_value_change(lambda e: setattr(state, "gemini_api_key", e.value or ""))

                def sync_provider_inputs() -> None:
                    p = state.llm_provider
                    ollama_sel.set_visibility(p == "ollama")
                    key_in.set_visibility(p == "gemini")

                prov_sel.on_value_change(lambda e: (setattr(state, "llm_provider", e.value or "ollama"), sync_provider_inputs()))
                sync_provider_inputs()

                ui.button(
                    icon="delete_sweep",
                    on_click=lambda: (state.chat_history.clear(), render_chat_messages()),
                ).props("flat round dense").classes("text-[#747686]").tooltip("Xóa lịch sử hội thoại")

            # Messages area
            chat_scroll = ui.scroll_area().classes("w-full h-[380px] px-5 py-4 bg-white")
            chat_messages_box = ui.column().classes("w-full gap-3")
            chat_messages_box.move(chat_scroll)

            def render_chat_messages() -> None:
                chat_messages_box.clear()
                with chat_messages_box:
                    if not state.chat_history:
                        with ui.column().classes("w-full items-center justify-center py-8 gap-2 text-center"):
                            ms_icon("forum", 36, "#B7C4FF")
                            ui.label("Hỏi trợ lý AI về tình hình thu chi của bạn").classes("text-sm font-semibold text-[#1A1B23]")
                            ui.label("Chọn nhanh một câu hỏi gợi ý bên dưới hoặc nhập câu hỏi bất kỳ.").classes("text-xs text-[#747686]")
                    for turn in state.chat_history:
                        # User bubble
                        with ui.row().classes("w-full justify-end"):
                            with ui.element("div").classes(
                                "max-w-[82%] px-3.5 py-2.5 rounded-2xl rounded-br-sm bg-[#0037B0] text-white text-xs leading-relaxed"
                            ):
                                ui.label(turn["query"])
                        # Assistant bubble
                        res = turn["response"]
                        with ui.column().classes("w-full max-w-[95%] gap-1.5"):
                            with ui.element("div").classes(
                                "w-full p-3.5 rounded-2xl rounded-bl-sm bg-[#F6F8FB] border border-[#E0E5F0] flex flex-col gap-1.5"
                            ):
                                ui.label(res["mode"]).classes(
                                    "text-[10px] font-bold px-2 py-0.5 rounded-full bg-[#DCE1FF] text-[#1D2C63] w-fit"
                                )
                                ui.markdown(res["answer"]).classes("text-xs text-[#1A1B23] leading-relaxed")
                            with ui.expansion(
                                f"Ngữ cảnh RAG đã truy xuất (Top-{len(res['retrieved'])})", icon="manage_search"
                            ).classes("w-full border border-[#E0E5F0] rounded-xl bg-white text-[11px]"):
                                with ui.column().classes("w-full gap-1.5 p-2"):
                                    for ch in res["retrieved"]:
                                        with ui.element("div").classes("w-full p-2 rounded-lg bg-[#F6F8FB]"):
                                            with ui.row().classes("w-full items-center justify-between"):
                                                ui.label(f"[{ch['id']}] {ch['tag']} · {ch['title']}").classes("text-[11px] font-bold text-[#0037B0]")
                                                ui.label(f"sim = {ch['score']}").classes("font-mono-num text-[10px] font-semibold text-[#15803D]")
                                            ui.label(ch["content"]).classes("text-[11px] text-[#434655]")
                chat_scroll.scroll_to(percent=1.0)

            # Quick suggestion chips + Input bar
            with ui.column().classes("w-full px-5 py-3 bg-[#F6F8FB] border-t border-[#E0E5F0] gap-2"):
                suggestions = [
                    "Phân tích sức khỏe tài chính & đề xuất tiết kiệm",
                    "Nhóm chi nào lớn nhất theo Pareto 80/20?",
                    "Phân tích các cụm hành vi K-Means & khoản chi ngoại lai",
                ]
                with ui.row().classes("w-full gap-1.5 flex-wrap"):
                    for s_txt in suggestions:
                        ui.button(
                            s_txt,
                            on_click=lambda _, q=s_txt: send_chat(q),
                        ).props("outline no-caps dense").classes(
                            "text-[11px] text-[#1D2C63] border-[#C4C5D7] bg-white px-2.5 py-0.5 rounded-full"
                        )

                with ui.row().classes("w-full items-center gap-2 no-wrap"):
                    chat_input = ui.input(placeholder="Nhập câu hỏi về thu chi, ngân sách, phân cụm...").props(
                        "outlined dense"
                    ).classes("flex-1 bg-white")

                    async def send_chat(custom_q: str | None = None) -> None:
                        q_val = (custom_q if custom_q is not None else (chat_input.value or "")).strip()
                        if not q_val:
                            return
                        chat_input.value = ""
                        placeholder_turn = {
                            "query": q_val,
                            "response": {
                                "mode": f"Đang sinh phản hồi ({state.llm_provider})...",
                                "answer": "_Đang truy xuất ngữ cảnh RAG và phân tích..._",
                                "retrieved": [],
                            },
                        }
                        state.chat_history.append(placeholder_turn)
                        render_chat_messages()

                        res = await run.io_bound(
                            rag_llm.ask_rag_llm,
                            q_val,
                            rag_engine,
                            state.llm_provider,
                            state.gemini_api_key,
                            state.ollama_model,
                            5,
                        )
                        placeholder_turn["response"] = res
                        render_chat_messages()

                    chat_input.on("keydown.enter", send_chat)
                    ui.button(icon="send", on_click=lambda: send_chat()).props("unelevated round").classes(
                        "bg-[#0037B0] text-white"
                    )

            render_chat_messages()
        ai_chat_dialog.open()

    # Floating round AI button at bottom-right corner (always visible on Overview page)
    ai_fab_btn = ui.button(icon="auto_awesome", on_click=open_ai_chat_dialog).props("fab").classes(
        "fixed bottom-20 md:bottom-6 right-6 z-50 bg-[#0037B0] hover:bg-[#1D4ED8] text-white shadow-xl"
    ).tooltip("Mở hội thoại Trợ lý AI (RAG + LLM)")

    # Mobile Fixed Bottom Navigation Bar (< 768px)
    @ui.refreshable
    def render_mobile_bottom_nav() -> None:
        with ui.element("nav").classes(
            "md:hidden fixed bottom-0 left-0 right-0 z-50 bg-white/95 backdrop-blur "
            "border-t border-[#E0E5F0] px-2 py-1.5 shadow-[0_-2px_10px_rgba(26,27,35,0.06)]"
        ):
            with ui.row().classes("w-full items-center justify-around no-wrap"):
                def nav_btn(label: str, icon_name: str, active: bool, handler: Any, accent: bool = False) -> None:
                    if accent:
                        with ui.column().classes("items-center gap-0.5 cursor-pointer").on("click", handler):
                            with ui.element("div").classes(
                                "w-10 h-10 -mt-3 rounded-full bg-[#0037B0] text-white flex items-center justify-center shadow-md"
                            ):
                                ms_icon(icon_name, 22, "#FFFFFF")
                            ui.label(label).classes("text-[10px] font-bold text-[#0037B0]")
                    else:
                        color = "#0037B0" if active else "#747686"
                        with ui.column().classes("items-center gap-0.5 px-3 py-1 rounded-xl cursor-pointer").style(
                            "background:#DCE1FF55;" if active else ""
                        ).on("click", handler):
                            ms_icon(icon_name, 21, color)
                            ui.label(label).classes("text-[10px] font-semibold").style(f"color:{color};")

                nav_btn("Tổng quan", "dashboard", state.active_tab == "dashboard", lambda: switch_tab("dashboard"))
                nav_btn("EDA", "analytics", state.active_tab == "eda", lambda: switch_tab("eda"))
                nav_btn("Ghi mới", "add", False, lambda: open_tx_dialog(), accent=True)
                nav_btn("Trợ lý AI", "auto_awesome", False, open_ai_chat_dialog)

    render_mobile_bottom_nav()


def main() -> None:
    db.init_db()
    if not db.get_transactions():
        etl.run_etl_pipeline(force_download=False)
    ui.run(
        title="Sổ Chi Tiêu — Quản lý & Phân tích EDA thu chi",
        host="127.0.0.1",
        port=8080,
        reload=False,
        show=False,
    )


if __name__ in {"__main__", "__mp_main__"}:
    main()
