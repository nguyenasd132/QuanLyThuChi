# Sổ Chi Tiêu — Ứng dụng Hỗ trợ Quản lý & Phân tích Thu Chi Cá nhân

Ứng dụng Web thuần **Python** kết hợp **SQLite**, quy trình thu thập & làm sạch dữ liệu thực tế (**ETL + API tỷ giá**), phân tích dữ liệu khám phá (**EDA**), học máy (**K-Means Clustering**, **Isolation Forest**) và trợ lý hỏi đáp tài chính **RAG + Gemini LLM**.

![Sơ đồ kiến trúc & quy trình hệ thống](./docs/so_do_quy_trinh.png)

---

## 1. Tính năng nổi bật

### Trang Tổng quan (Dashboard)
- **4 thẻ chỉ số KPI:** Tổng thu nhập, Tổng chi tiêu, Số dư ròng & Tỷ lệ tiết kiệm, Chi tiêu TB/ngày & Tiến độ ngân sách (có so sánh `%` với kỳ trước).
- **Bộ lọc thời gian & Lịch tài chính:** Hỗ trợ chọn nhanh theo năm (`Tất cả · 2026 · 2025 · 2018 · 2017`) hoặc mở **Lịch** chọn linh hoạt theo **Ngày (24h)**, **Tuần (7 ngày)**, **Tháng**, **Năm** và **Khoảng ngày** (có lịch mini & chấm đánh dấu ngày có giao dịch).
- **Biểu đồ Xu hướng Thu – Chi:** Tự động điều chỉnh trục thời gian theo kỳ đang lọc (`24 giờ` / `7 ngày` / `4 tuần` / `12 tháng` / `các năm`).
- **Biểu đồ Cơ cấu chi tiêu (Donut tương tác):** Nhấn trực tiếp vào từng lát màu hoặc tên danh mục để làm nổi bật và lọc nhanh Lịch sử thu chi; hỗ trợ thêm danh mục tùy chỉnh kèm chọn biểu tượng & màu sắc.
- **Theo dõi ngân sách:** Thanh tiến độ theo 3 trạng thái (*Trong tầm kiểm soát*, *Sắp chạm mức*, *Vượt hạn mức*) và chỉnh sửa hạn mức trực tiếp.
- **Lịch sử thu chi:** Tìm kiếm, lọc theo lịch, lọc Thu/Chi, lọc danh mục, sắp xếp, thêm/sửa/xóa giao dịch.
- **Lưu thủ công & Thùng rác 30 ngày:**
  - Nút **Lưu** trên góc phải ghi đồng bộ thay đổi xuống SQLite khi người dùng xác nhận.
  - **Thùng rác** giữ các giao dịch đã xóa tối đa **30 ngày** (tự động xóa vĩnh viễn sau 30 ngày), cho phép **Hoàn tác (Undo)** nhanh hoặc khôi phục từng mục.
- **Trợ lý Tài chính AI (RAG + Gemini LLM):** Nút tròn nổi ở góc dưới bên phải mở hộp thoại hỏi đáp nhiều lượt, truy xuất ngữ cảnh bằng **TF-IDF + Cosine Similarity** (hiển thị Top-5 đoạn ngữ cảnh đã truy xuất) và sinh câu trả lời bằng **Gemini 2.5 Flash** (có chế độ *Local RAG* dự phòng khi chưa nhập API Key).
- **Giao diện Responsive:** Tối ưu cho cả máy tính và điện thoại (thanh điều hướng dưới đáy cho mobile, không có thanh cuộn ngang).

### Trang EDA & Phân tích (2 chế độ riêng biệt)
1. **EDA trên Dữ liệu gốc (2015–2018):** Phân tích riêng trên **2.298 giao dịch thực tế** đã làm sạch từ file CSV gốc, kèm link GitHub, mô tả nguồn dữ liệu và báo cáo kiểm kê ETL.
2. **EDA Dữ liệu gốc + Cập nhật (đến 2026):** Phân tích trên toàn bộ tập dữ liệu đã bổ sung & cập nhật theo thời gian thực.

Các biểu đồ & mô hình trong mục EDA:
- **Thống kê mô tả (Descriptive Statistics)** & **Nhận xét** tự động (*Mean, Median, Q1–Q3, IQR, Max, Skewness*).
- **Sơ đồ cơ cấu chi tiêu (Biểu đồ tròn)** & **Biểu đồ Pareto (Quy luật 80/20)**.
- **Chuỗi thời gian Dòng tiền theo tháng** & **Ma trận nhiệt Heatmap (Thứ × Danh mục)** hiển thị chi tiêu trung bình mỗi giao dịch (`nghìn ₫`).
- **Histogram phân phối giá trị chi tiêu** & **Boxplot 5 chỉ số theo danh mục**.
- **Hành vi chi tiêu theo Thứ trong tuần** & **Phân tích theo Phương thức thanh toán**.
- **Phát hiện ngoại lai (Outlier Detection)** theo quy tắc **1.5 × IQR** và **Isolation Forest** đa chiều.
- **Phân cụm hành vi chi tiêu (K-Means Clustering + PCA 2D)** hỗ trợ chọn `k = 3, 4, 5` kèm biểu đồ **Elbow (Inertia) & Silhouette Score** và bảng hồ sơ từng cụm.

---

## 2. Nguồn dữ liệu & Quy trình ETL

- **Nguồn dữ liệu thực tế:** [Daily Household Transactions](https://github.com/Rayyan9477/Household-Transactions-Analysis-and-Clustering) (từ Kaggle, lưu tại [`data/daily_household_transactions.csv`](./data/daily_household_transactions.csv)) gồm **2.461 giao dịch** từ `01/01/2015` đến `20/09/2018` với 8 cột (`Date`, `Mode`, `Category`, `Subcategory`, `Note`, `Amount`, `Income/Expense`, `Currency`).
- **API tỷ giá thực tế:** Gọi `https://open.er-api.com/v6/latest/INR` để quy đổi đơn vị `INR → VNĐ` theo tỷ giá thực tế (có tỷ giá dự phòng nếu chạy offline).
- **Các bước làm sạch trong [`etl.py`](./etl.py):**
  - Chuẩn hóa hỗn hợp định dạng ngày (`DD/MM/YYYY HH:MM:SS` và `DD/MM/YYYY`) về chuẩn ISO `YYYY-MM-DD`.
  - Loại **9 dòng trùng lặp** hoàn toàn.
  - Lọc **154 dòng `Transfer-Out`** (chuyển tiền nội bộ giữa các tài khoản của chính mình để tránh tính nhầm thành chi tiêu).
  - Xử lý giá trị thiếu (**475 `Subcategory`** và **369 `Note`**).
  - Bổ sung dữ liệu mô phỏng cho **Năm 2025 – 2026** (đến `15/12/2026`, có gắn nhãn rõ trong `note`) giúp trình bày bài toán theo dõi thời gian thực → tổng cộng **3.494 giao dịch** trong SQLite.

---

## 3. Cấu trúc thư mục

```text
QuanLyThuChi/
├── main.py                              # Giao diện Web App (NiceGUI) & điều phối tương tác
├── database.py                          # Lược đồ SQLite (categories, budgets, transactions, etl_runs) & Thùng rác 30 ngày
├── etl.py                               # Tải CSV thực tế, gọi API tỷ giá, làm sạch dữ liệu & nạp SQLite
├── analytics.py                         # Tính toán KPI, bộ lọc kỳ/lịch, thống kê mô tả & chỉ số EDA
├── ml_models.py                         # K-Means Clustering (PCA 2D, Elbow/Silhouette) & Isolation Forest
├── rag_llm.py                           # Kho tri thức RAG (TF-IDF + Cosine) & tích hợp Gemini 2.5 Flash
├── data/
│   └── daily_household_transactions.csv # Dữ liệu gốc thực tế (2.461 dòng)
├── docs/
│   ├── so_do_quy_trinh.svg              # Sơ đồ kiến trúc & quy trình (Vector SVG)
│   └── so_do_quy_trinh.png              # Sơ đồ kiến trúc & quy trình (PNG độ phân giải cao)
├── quan_ly_thu_chi.db                   # Cơ sở dữ liệu SQLite (tự tạo khi chạy)
├── requirements.txt                     # Danh sách thư viện Python
└── README.md                            # Tài liệu hướng dẫn dự án
```

---

## 4. Cài đặt & Chạy ứng dụng

### Yêu cầu môi trường
- **Python 3.10+** (khuyến nghị Python 3.11 – 3.14)

### Bước 1: Cài đặt thư viện
```bash
pip install -r requirements.txt
```

### Bước 2: (Tùy chọn) Cấu hình Gemini API Key cho Trợ lý AI
Tạo file `.env` ở thư mục gốc (hoặc nhập trực tiếp ngay trong cửa sổ Hội thoại AI trên giao diện web):
```env
GEMINI_API_KEY=your_gemini_api_key_here
```
> Nếu không cấu hình API Key, hệ thống vẫn hoạt động bình thường với chế độ **Local RAG Synthesis**.

### Bước 3: Chạy ETL nạp dữ liệu (tùy chọn — app sẽ tự chạy nếu DB trống)
```bash
python etl.py
```

### Bước 4: Khởi chạy ứng dụng Web
```bash
python main.py
```
Mở trình duyệt và truy cập: **http://127.0.0.1:8080**

---

## 5. Công nghệ sử dụng

| Thành phần | Công nghệ |
| :--- | :--- |
| **Ngôn ngữ & Web UI** | Python, NiceGUI (Tailwind CSS, Quasar, Apache ECharts) |
| **Cơ sở dữ liệu** | SQLite (`sqlite3`) |
| **Xử lý & Phân tích dữ liệu** | Pandas, NumPy, Python ETL + Open ExchangeRate API |
| **Machine Learning** | Scikit-learn (`KMeans`, `PCA`, `IsolationForest`, `TfidfVectorizer`) |
| **AI / LLM** | RAG (TF-IDF + Cosine Similarity) + Google Gemini API (`google-genai`) |
