"""Module RAG (Retrieval-Augmented Generation) + LLM (Gemini API) cho Phân tích Thu Chi.

Quy trình RAG thực tế:
1. Indexing: Tạo kho tri thức (Knowledge Base) từ SQLite + kết quả EDA + K-Means + KNN + Isolation Forest.
2. Embedding & Retrieval: Vector hóa bằng TF-IDF và truy xuất Top-K đoạn ngữ cảnh liên quan nhất bằng Cosine Similarity.
3. Generation: Ghép ngữ cảnh RAG vào Prompt gửi tới Gemini LLM (google-genai) để sinh phân tích & khuyến nghị tài chính.
   (Có cơ chế Local RAG Synthesis dự phòng nếu chưa nhập GEMINI_API_KEY).
"""

from __future__ import annotations

import json
import os
import urllib.request
from typing import Any

from dotenv import load_dotenv
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

import analytics

load_dotenv()

OLLAMA_BASE_URL = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
DEFAULT_OLLAMA_MODELS = ["qwen2.5:3b", "qwen2.5:7b", "gemma3:4b", "qwen2.5:1.5b"]


def list_ollama_models() -> tuple[bool, list[str]]:
    """Kiểm tra Ollama có đang chạy cục bộ không và lấy danh sách model đã tải."""
    try:
        req = urllib.request.Request(f"{OLLAMA_BASE_URL}/api/tags", method="GET")
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(req, timeout=1.5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        installed = [m["name"] for m in data.get("models", []) if m.get("name")]
        merged = list(dict.fromkeys(installed + DEFAULT_OLLAMA_MODELS))
        return True, merged
    except Exception:
        return False, list(DEFAULT_OLLAMA_MODELS)


class FinancialRagEngine:
    """Kho tri thức RAG động xây dựng từ SQLite + EDA + ML."""

    def __init__(self) -> None:
        self.docs: list[dict[str, str]] = []
        self.vectorizer: TfidfVectorizer | None = None
        self.doc_matrix = None

    def build_index(
        self,
        period: str,
        transactions: list[dict[str, Any]],
        budgets: dict[str, int],
        expense_categories: list[dict[str, Any]],
        income_categories: list[dict[str, Any]],
        etl_run: dict[str, Any] | None,
        eda: dict[str, Any],
        kmeans_res: dict[str, Any],
        knn_res: dict[str, Any],
        iso_res: dict[str, Any],
    ) -> int:
        docs: list[dict[str, str]] = []
        period_lbl = analytics.format_period_label(period)
        metrics = analytics.compute_period_metrics(transactions, period, budgets, expense_categories)
        period_txs = analytics.get_period_transactions(transactions, period)
        breakdown = analytics.compute_category_breakdown(period_txs, period, budgets, expense_categories)

        # 1. Tổng quan kỳ hiện tại
        docs.append(
            {
                "id": "KB-01",
                "tag": "Tổng quan KPI",
                "title": f"Tổng quan tài chính kỳ {period_lbl}",
                "content": (
                    f"Trong kỳ {period_lbl}, tổng thu nhập đạt {analytics.format_vnd(metrics['total_income'])} "
                    f"({metrics['income_count']} khoản), tổng chi tiêu là {analytics.format_vnd(metrics['total_expense'])} "
                    f"({metrics['expense_count']} khoản). Số dư ròng đạt {analytics.format_vnd(metrics['net_balance'])}, "
                    f"tỷ lệ tiết kiệm {metrics['savings_rate']}%, chi tiêu trung bình {analytics.format_vnd(metrics['avg_daily_expense'])}/ngày. "
                    f"Mức sử dụng ngân sách tổng thể là {metrics['budget_used_pct']}% trên hạn mức {analytics.format_vnd(metrics['total_budget'])}."
                ),
            }
        )

        # 2. Nguồn dữ liệu & ETL
        if etl_run:
            docs.append(
                {
                    "id": "KB-02",
                    "tag": "Nguồn dữ liệu & ETL",
                    "title": "Báo cáo làm sạch dữ liệu thực tế",
                    "content": (
                        f"Dữ liệu thực tế lấy từ {etl_run['source_name']}. Tỷ giá quy đổi {etl_run['fx_rate']} VNĐ/INR ({etl_run['fx_source']}). "
                        f"Tổng số dòng gốc {etl_run['raw_rows']}, đã loại {etl_run['duplicates_removed']} dòng trùng lặp, "
                        f"lọc {etl_run['transfers_filtered']} giao dịch chuyển khoản nội bộ (Transfer-Out), "
                        f"điền thiếu {etl_run['missing_subcategory_filled']} Subcategory và {etl_run['missing_note_filled']} Note. "
                        f"Tổng dữ liệu sạch lưu trong SQLite là {etl_run['clean_rows']} giao dịch."
                    ),
                }
            )

        # 3. Thống kê mô tả EDA & Skewness
        es = eda["expense_stats"]
        ins = eda["income_stats"]
        docs.append(
            {
                "id": "KB-03",
                "tag": "Thống kê EDA",
                "title": "Phân phối & thống kê mô tả chi tiêu",
                "content": (
                    f"Thống kê EDA trên {es['count']} giao dịch chi tiêu: Trung bình (Mean) = {analytics.format_vnd(es['mean'])}, "
                    f"Trung vị (Median) = {analytics.format_vnd(es['median'])}, Độ lệch chuẩn (Std) = {analytics.format_vnd(es['std'])}, "
                    f"Q1 = {analytics.format_vnd(es['q1'])}, Q3 = {analytics.format_vnd(es['q3'])}, IQR = {analytics.format_vnd(es['iqr'])}, "
                    f"Lớn nhất = {analytics.format_vnd(es['max'])}, Độ lệch Skewness = {es['skew']}. "
                    f"Thu nhập ({ins['count']} khoản) có Mean = {analytics.format_vnd(ins['mean'])}, Median = {analytics.format_vnd(ins['median'])}."
                ),
            }
        )

        # 4. Chi tiết từng danh mục & ngân sách
        for idx, c in enumerate(breakdown, start=1):
            if c["amount"] <= 0:
                continue
            status = "vượt ngân sách" if c["budget_pct"] >= 100 else ("sắp chạm ngân sách" if c["budget_pct"] >= 80 else "trong tầm kiểm soát")
            docs.append(
                {
                    "id": f"KB-CAT-{idx:02d}",
                    "tag": "Danh mục & Ngân sách",
                    "title": f"Danh mục {c['name']}",
                    "content": (
                        f"Danh mục chi tiêu '{c['name']}' có {c['count']} giao dịch, tổng chi {analytics.format_vnd(c['amount'])} "
                        f"(chiếm {c['pct']}% tổng chi tiêu). Hạn mức ngân sách kỳ là {analytics.format_vnd(c['limit'])}, "
                        f"đã sử dụng {c['budget_pct']}% ({status})."
                    ),
                }
            )

        # 5. Pareto & Thứ trong tuần & Phương thức thanh toán
        if eda["pareto"]:
            top_p = ", ".join(f"{p['name']} ({p['pct']}%)" for p in eda["pareto"][:3])
            docs.append(
                {
                    "id": "KB-PARETO",
                    "tag": "Pareto 80/20",
                    "title": "Phân tích Pareto & nhóm chi trọng yếu",
                    "content": (
                        f"Top 3 nhóm chi lớn nhất gồm: {top_p}. "
                        f"Tỷ lệ tích lũy của Top 2 nhóm đạt {eda['pareto'][min(1, len(eda['pareto'])-1)]['cum_pct']}% "
                        f"và Top 3 nhóm đạt {eda['pareto'][min(2, len(eda['pareto'])-1)]['cum_pct']}% tổng chi tiêu."
                    ),
                }
            )

        dow_txt = "; ".join(f"{d['label']}: {analytics.format_vnd(d['total'])} ({d['count']} GD)" for d in eda["day_of_week"])
        docs.append(
            {
                "id": "KB-DOW",
                "tag": "Hành vi theo tuần",
                "title": "Chi tiêu theo Thứ trong tuần (T2 đến CN)",
                "content": f"Phân bố chi tiêu theo thứ trong tuần: {dow_txt}.",
            }
        )

        pm_txt = "; ".join(f"{p['mode']}: {analytics.format_vnd(p['amount'])} ({p['count']} GD)" for p in eda["payment_modes"])
        docs.append(
            {
                "id": "KB-MODE",
                "tag": "Phương thức thanh toán",
                "title": "Phân tích kênh thanh toán",
                "content": f"Chi tiêu theo phương thức thanh toán: {pm_txt}.",
            }
        )

        # 6. Kết quả K-Means Clustering
        if kmeans_res.get("ok"):
            cl_lines = "; ".join(
                f"{p['name']} ({p['count']} GD, {p['pct']}%, TB {analytics.format_vnd(p['mean_amount'])}, "
                f"danh mục nổi bật: {p['top_category']}, cuối tuần {p['weekend_pct']}%)"
                for p in kmeans_res["profiles"]
            )
            docs.append(
                {
                    "id": "KB-KMEANS",
                    "tag": "ML · K-Means Clustering",
                    "title": f"Kết quả phân cụm K-Means (k={kmeans_res['n_clusters']})",
                    "content": (
                        f"Thuật toán K-Means phân cụm {kmeans_res['total_samples']} giao dịch chi tiêu thành {kmeans_res['n_clusters']} cụm "
                        f"với chỉ số Silhouette = {kmeans_res['silhouette']} (PCA 2D giải thích {kmeans_res['pca_variance_pct']}% phương sai). "
                        f"Chi tiết các cụm: {cl_lines}."
                    ),
                }
            )

        # 7. Bất thường & Ngoại lai (IQR + Isolation Forest)
        top_out_txt = "; ".join(
            f"{analytics.format_date_vn(t['date'])} - {t['desc']}: {analytics.format_vnd(t['amount'])}"
            for t in eda["top_outliers"][:5]
        )
        docs.append(
            {
                "id": "KB-OUTLIER",
                "tag": "Ngoại lai & Bất thường",
                "title": "Phát hiện giao dịch bất thường (IQR & Isolation Forest)",
                "content": (
                    f"Theo quy tắc 1.5×IQR (ngưỡng trên {analytics.format_vnd(eda['upper_fence'])}), phát hiện {eda['outlier_count']} "
                    f"giao dịch ngoại lai ({eda['outlier_pct']}%). Isolation Forest phát hiện {iso_res.get('count', 0)} điểm bất thường đa chiều "
                    f"({iso_res.get('pct', 0)}%). Top giao dịch chi lớn bất thường: {top_out_txt}."
                ),
            }
        )

        # 9. Chuỗi thời gian theo tháng (top 12 tháng gần nhất trong kỳ)
        for m in eda["monthly_series"][-12:]:
            docs.append(
                {
                    "id": f"KB-M-{m['ym']}",
                    "tag": "Dòng tiền tháng",
                    "title": f"Tổng hợp tháng {m['ym']}",
                    "content": (
                        f"Tháng {m['ym']}: Thu nhập {analytics.format_vnd(m['income'])}, "
                        f"Chi tiêu {analytics.format_vnd(m['expense'])}, "
                        f"Số dư ròng {analytics.format_vnd(m['net'])}."
                    ),
                }
            )

        self.docs = docs
        corpus = [f"{d['tag']} {d['title']} {d['content']}" for d in docs]
        self.vectorizer = TfidfVectorizer(lowercase=True, ngram_range=(1, 2))
        self.doc_matrix = self.vectorizer.fit_transform(corpus)
        return len(docs)

    def retrieve(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        if not self.docs or self.vectorizer is None or self.doc_matrix is None:
            return []
        q_vec = self.vectorizer.transform([query])
        sims = cosine_similarity(q_vec, self.doc_matrix).flatten()
        ranked_idx = sims.argsort()[::-1][:top_k]
        results = []
        for idx in ranked_idx:
            d = self.docs[int(idx)]
            results.append(
                {
                    **d,
                    "score": round(float(sims[int(idx)]), 3),
                }
            )
        return results


def _build_rag_prompt(query: str, context_block: str) -> str:
    return (
        "Bạn là chuyên gia phân tích tài chính cá nhân và khoa học dữ liệu (Data Scientist). "
        "Hãy trả lời câu hỏi của người dùng bằng tiếng Việt rõ ràng, súc tích, có gạch đầu dòng và "
        "CHỈ DỰA TRÊN ngữ cảnh RAG được truy xuất từ cơ sở dữ liệu SQLite + kết quả EDA/ML dưới đây. "
        "Trích dẫn con số cụ thể và đưa ra 2–3 khuyến nghị hành động thiết thực.\n\n"
        f"=== NGỮ CẢNH RAG ĐÃ TRUY XUẤT ===\n{context_block}\n\n"
        f"=== CÂU HỎI ===\n{query}"
    )


def _call_ollama_chat(prompt: str, model_name: str) -> str:
    payload = json.dumps(
        {
            "model": model_name,
            "messages": [
                {"role": "system", "content": "Bạn là trợ lý phân tích tài chính cá nhân chuyên nghiệp, trả lời tiếng Việt súc tích, chính xác số liệu."},
                {"role": "user", "content": prompt},
            ],
            "stream": False,
            "options": {"temperature": 0.3},
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        f"{OLLAMA_BASE_URL}/api/chat",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(req, timeout=90) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return (data.get("message", {}).get("content") or "").strip()


def ask_rag_llm(
    query: str,
    rag_engine: FinancialRagEngine,
    provider: str = "ollama",
    api_key: str = "",
    ollama_model: str = "qwen2.5:3b",
    top_k: int = 5,
) -> dict[str, Any]:
    """Chạy RAG Retrieval + gọi Ollama Local LLM / Gemini API / Local RAG Synthesis."""
    retrieved = rag_engine.retrieve(query, top_k=top_k)
    context_block = "\n\n".join(
        f"[{r['id']} | {r['tag']} | sim={r['score']}] {r['title']}:\n{r['content']}"
        for r in retrieved
    )
    prompt = _build_rag_prompt(query, context_block)

    # 1. Local LLM via Ollama
    if provider == "ollama":
        try:
            answer_text = _call_ollama_chat(prompt, ollama_model)
            if answer_text:
                return {
                    "mode": f"Ollama Local LLM ({ollama_model}) + RAG",
                    "answer": answer_text,
                    "retrieved": retrieved,
                }
        except Exception as exc:
            hint = (
                f"*(Chưa kết nối được Ollama `{ollama_model}` — hãy bật Ollama và chạy `ollama pull {ollama_model}`. "
                f"Lỗi: `{type(exc).__name__}`. Tự động dùng Local RAG)*\n\n"
            )
            return {
                "mode": "Local RAG Synthesis (Ollama Fallback)",
                "answer": hint + _local_rag_synthesis(query, retrieved),
                "retrieved": retrieved,
            }

    # 2. Gemini API
    if provider == "gemini":
        resolved_key = (api_key or "").strip() or os.getenv("GEMINI_API_KEY", "").strip()
        if resolved_key:
            try:
                from google import genai

                client = genai.Client(api_key=resolved_key)
                resp = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=prompt,
                )
                answer_text = (resp.text or "").strip()
                if answer_text:
                    return {
                        "mode": "Gemini 2.5 Flash (RAG + LLM)",
                        "answer": answer_text,
                        "retrieved": retrieved,
                    }
            except Exception as exc:
                fallback_note = f"*(Không gọi được Gemini API: `{type(exc).__name__}` — tự động dùng Local RAG)*\n\n"
                return {
                    "mode": "Local RAG Synthesis (Gemini Fallback)",
                    "answer": fallback_note + _local_rag_synthesis(query, retrieved),
                    "retrieved": retrieved,
                }
        return {
            "mode": "Local RAG Synthesis (Chưa nhập Gemini API Key)",
            "answer": _local_rag_synthesis(query, retrieved),
            "retrieved": retrieved,
        }

    # 3. Direct Local RAG Synthesis
    return {
        "mode": "Local RAG Synthesis (Offline)",
        "answer": _local_rag_synthesis(query, retrieved),
        "retrieved": retrieved,
    }


def _local_rag_synthesis(query: str, retrieved: list[dict[str, Any]]) -> str:
    if not retrieved:
        return "Chưa có ngữ cảnh dữ liệu phù hợp trong kho tri thức RAG."
    lines = [
        f"### Tổng hợp phân tích RAG cho câu hỏi: *“{query}”*",
        "",
        "**1. Các dữ kiện liên quan nhất đã truy xuất từ SQLite & mô hình ML:**",
    ]
    for r in retrieved[:4]:
        lines.append(f"- **[{r['tag']}] {r['title']}** *(độ tương đồng `{r['score']}`)*: {r['content']}")
    lines.extend(
        [
            "",
            "**2. Khuyến nghị nhanh:**",
            "- Tập trung rà soát các danh mục chiếm tỷ trọng lớn nhất theo **Pareto 80/20** và các khoản thuộc **Cụm chi lớn / Ngoại lai (IQR & Isolation Forest)**.",
            "- Nhập **Gemini API Key** ở ô phía trên (hoặc đặt biến môi trường `GEMINI_API_KEY`) để kích hoạt mô hình **Gemini 2.5 Flash** phân tích sâu và hỏi đáp tự do.",
        ]
    )
    return "\n".join(lines)
