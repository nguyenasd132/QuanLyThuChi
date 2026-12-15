"""Module Machine Learning cho bài toán Quản Lý Thu Chi:
1. K-Means Clustering (Phân cụm hành vi chi tiêu + PCA 2D + Elbow/Silhouette)
2. KNN Classification (Phân loại tự động danh mục giao dịch + Confusion Matrix + Dự đoán trực tiếp)
3. Isolation Forest (Phát hiện giao dịch bất thường đa chiều)
"""

from __future__ import annotations

from datetime import date
from typing import Any

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix, hstack
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, silhouette_score
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.preprocessing import OneHotEncoder, StandardScaler


def _build_expense_df(
    transactions: list[dict[str, Any]],
    expense_categories: list[dict[str, Any]],
) -> pd.DataFrame:
    cat_map = {c["id"]: c["name"] for c in expense_categories}
    rows = []
    for t in transactions:
        if t["type"] != "expense":
            continue
        try:
            dt = date.fromisoformat(t["date"])
            dow = dt.weekday()
            dom = dt.day
            month = dt.month
        except ValueError:
            dow, dom, month = 0, 15, 1
        rows.append(
            {
                "id": t["id"],
                "date": t["date"],
                "desc": t.get("desc", ""),
                "note": t.get("note", ""),
                "category": t["category"],
                "category_name": cat_map.get(t["category"], t["category"]),
                "payment_mode": t.get("payment_mode", "Tiền mặt"),
                "amount": float(t["amount"]),
                "log_amount": float(np.log1p(t["amount"])),
                "dow": dow,
                "is_weekend": 1 if dow >= 5 else 0,
                "dom": dom,
                "month": month,
            }
        )
    return pd.DataFrame(rows)


def run_kmeans_clustering(
    transactions: list[dict[str, Any]],
    expense_categories: list[dict[str, Any]],
    n_clusters: int = 4,
) -> dict[str, Any]:
    """Chạy K-Means trên các giao dịch chi tiêu, tính Elbow/Silhouette và chiếu PCA 2D."""
    df = _build_expense_df(transactions, expense_categories)
    if len(df) < max(12, n_clusters * 3):
        return {"ok": False, "error": "Cần ít nhất 12 giao dịch chi tiêu để phân cụm K-Means."}

    # Feature matrix: log_amount (weighted x2 for financial relevance), dow, is_weekend, dom, payment_mode one-hot
    num_feats = df[["log_amount", "dow", "is_weekend", "dom"]].to_numpy(dtype=float)
    scaler = StandardScaler()
    num_scaled = scaler.fit_transform(num_feats)
    num_scaled[:, 0] *= 1.8  # emphasize transaction size

    ohe = OneHotEncoder(sparse_output=False, handle_unknown="ignore")
    mode_oh = ohe.fit_transform(df[["payment_mode"]]) * 0.6
    X = np.hstack([num_scaled, mode_oh])

    # Elbow & Silhouette for k = 2..6
    k_range = list(range(2, min(7, len(df) // 3)))
    inertias: list[float] = []
    silhouettes: list[float] = []
    sample_size = min(len(df), 800)
    for k in k_range:
        km_tmp = KMeans(n_clusters=k, random_state=42, n_init=10)
        lbl_tmp = km_tmp.fit_predict(X)
        inertias.append(round(float(km_tmp.inertia_), 1))
        silhouettes.append(round(float(silhouette_score(X, lbl_tmp, sample_size=sample_size, random_state=42)), 3))

    # Final K-Means model
    km = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    labels = km.fit_predict(X)
    df["cluster_raw"] = labels
    sil_final = round(float(silhouette_score(X, labels, sample_size=sample_size, random_state=42)), 3)

    # Order clusters by mean amount ascending so names are intuitive & deterministic
    order = df.groupby("cluster_raw")["amount"].mean().sort_values().index.tolist()
    remap = {old_c: new_i for new_i, old_c in enumerate(order)}
    df["cluster"] = df["cluster_raw"].map(remap)

    cluster_colors = ["#0D9488", "#0037B0", "#B45309", "#E11D48", "#7C3AED", "#15803D"]
    default_names = [
        "Cụm 1: Chi nhỏ hằng ngày",
        "Cụm 2: Sinh hoạt phổ biến",
        "Cụm 3: Chi trung bình / Định kỳ",
        "Cụm 4: Khoản chi lớn / Đầu tư",
        "Cụm 5: Chi đặc biệt",
        "Cụm 6: Chi đột xuất",
    ]

    profiles = []
    for cid in range(n_clusters):
        sub = df[df["cluster"] == cid]
        top_cat = sub["category_name"].mode().iloc[0] if not sub.empty else "Khác"
        top_mode = sub["payment_mode"].mode().iloc[0] if not sub.empty else "Tiền mặt"
        wknd_pct = round(float(sub["is_weekend"].mean() * 100), 1) if not sub.empty else 0.0
        profiles.append(
            {
                "cluster_id": cid,
                "name": default_names[cid % len(default_names)],
                "color": cluster_colors[cid % len(cluster_colors)],
                "count": int(len(sub)),
                "pct": round(len(sub) / len(df) * 100, 1),
                "mean_amount": round(float(sub["amount"].mean())),
                "median_amount": round(float(sub["amount"].median())),
                "total_amount": round(float(sub["amount"].sum())),
                "top_category": top_cat,
                "top_mode": top_mode,
                "weekend_pct": wknd_pct,
            }
        )

    # PCA 2D for scatter visualization (cap at 500 sampled points for smooth browser rendering)
    pca = PCA(n_components=2, random_state=42)
    coords = pca.fit_transform(X)
    df["pca1"] = coords[:, 0]
    df["pca2"] = coords[:, 1]
    var_explained = round(float(sum(pca.explained_variance_ratio_) * 100), 1)

    scatter_series = []
    for prof in profiles:
        cid = prof["cluster_id"]
        sub = df[df["cluster"] == cid]
        if len(sub) > 160:
            sub = sub.sample(n=160, random_state=42)
        pts = [
            {
                "value": [round(float(r.pca1), 2), round(float(r.pca2), 2)],
                "name": f"{r.desc[:40]} ({round(r.amount):,} ₫)".replace(",", "."),
            }
            for r in sub.itertuples()
        ]
        scatter_series.append(
            {
                "name": prof["name"],
                "color": prof["color"],
                "data": pts,
            }
        )

    return {
        "ok": True,
        "n_clusters": n_clusters,
        "total_samples": int(len(df)),
        "silhouette": sil_final,
        "pca_variance_pct": var_explained,
        "k_range": k_range,
        "inertias": inertias,
        "silhouettes": silhouettes,
        "profiles": profiles,
        "scatter_series": scatter_series,
    }


class KnnCategoryModel:
    """Mô hình KNN phân loại danh mục giao dịch tự động từ mô tả + số tiền + phương thức."""

    def __init__(self) -> None:
        self.trained = False
        self.vectorizer: TfidfVectorizer | None = None
        self.scaler: StandardScaler | None = None
        self.mode_encoder: OneHotEncoder | None = None
        self.model: KNeighborsClassifier | None = None
        self.df_train: pd.DataFrame | None = None
        self.cat_id_to_name: dict[str, str] = {}
        self.metrics: dict[str, Any] = {}

    def fit(
        self,
        transactions: list[dict[str, Any]],
        expense_categories: list[dict[str, Any]],
        n_neighbors: int = 5,
    ) -> dict[str, Any]:
        df = _build_expense_df(transactions, expense_categories)
        self.cat_id_to_name = {c["id"]: c["name"] for c in expense_categories}
        # Keep categories with at least 4 samples for stratified split
        counts = df["category"].value_counts()
        valid_cats = counts[counts >= 4].index.tolist()
        df = df[df["category"].isin(valid_cats)].reset_index(drop=True)

        if len(df) < 20 or len(valid_cats) < 2:
            self.trained = False
            self.metrics = {"ok": False, "error": "Không đủ dữ liệu để huấn luyện mô hình KNN."}
            return self.metrics

        text_corpus = (df["desc"].fillna("") + " " + df["note"].fillna("")).tolist()
        self.vectorizer = TfidfVectorizer(max_features=350, ngram_range=(1, 2), lowercase=True)
        X_text = self.vectorizer.fit_transform(text_corpus)

        self.scaler = StandardScaler()
        X_num = self.scaler.fit_transform(df[["log_amount", "dow", "is_weekend"]].to_numpy(dtype=float)) * 0.45

        self.mode_encoder = OneHotEncoder(sparse_output=True, handle_unknown="ignore")
        X_mode = self.mode_encoder.fit_transform(df[["payment_mode"]]) * 0.35

        X_all = hstack([X_text, csr_matrix(X_num), X_mode]).tocsr()
        y = df["category"].to_numpy()

        X_tr, X_te, y_tr, y_te, idx_tr, _ = train_test_split(
            X_all, y, np.arange(len(df)), test_size=0.2, random_state=42, stratify=y
        )

        # Evaluate accuracy across k = 1, 3, 5, 7, 9
        k_candidates = [1, 3, 5, 7, 9]
        k_accs = []
        for k in k_candidates:
            clf_k = KNeighborsClassifier(n_neighbors=min(k, len(y_tr)), weights="distance", metric="cosine")
            clf_k.fit(X_tr, y_tr)
            k_accs.append(round(float(accuracy_score(y_te, clf_k.predict(X_te)) * 100), 1))

        best_k = min(n_neighbors, len(y_tr))
        self.model = KNeighborsClassifier(n_neighbors=best_k, weights="distance", metric="cosine")
        self.model.fit(X_tr, y_tr)
        y_pred = self.model.predict(X_te)

        acc = round(float(accuracy_score(y_te, y_pred) * 100), 1)
        f1_w = round(float(f1_score(y_te, y_pred, average="weighted", zero_division=0) * 100), 1)
        f1_m = round(float(f1_score(y_te, y_pred, average="macro", zero_division=0) * 100), 1)

        # Confusion matrix for top 6 categories
        top6_ids = df["category"].value_counts().head(6).index.tolist()
        cm = confusion_matrix(y_te, y_pred, labels=top6_ids)
        cm_labels = [self.cat_id_to_name.get(cid, cid).split("&")[0].strip() for cid in top6_ids]
        cm_data = []
        cm_max = 1
        for i in range(len(top6_ids)):
            for j in range(len(top6_ids)):
                val = int(cm[i, j])
                if val > cm_max:
                    cm_max = val
                cm_data.append([j, i, val])

        # Refit on full dataset for live predictions
        self.model.fit(X_all, y)
        self.df_train = df
        self.trained = True
        self.metrics = {
            "ok": True,
            "k": best_k,
            "train_size": int(len(y_tr)),
            "test_size": int(len(y_te)),
            "accuracy": acc,
            "f1_weighted": f1_w,
            "f1_macro": f1_m,
            "k_candidates": k_candidates,
            "k_accs": k_accs,
            "cm_labels": cm_labels,
            "cm_data": cm_data,
            "cm_max": cm_max,
        }
        return self.metrics

    def predict(self, desc: str, amount: float, payment_mode: str = "Tiền mặt", dow: int = 2) -> dict[str, Any]:
        if not self.trained or self.model is None or self.vectorizer is None or self.scaler is None or self.mode_encoder is None or self.df_train is None:
            return {"ok": False, "error": "Mô hình KNN chưa được huấn luyện."}

        X_t = self.vectorizer.transform([desc])
        num_arr = np.array([[float(np.log1p(max(0.0, amount))), float(dow), 1.0 if dow >= 5 else 0.0]])
        X_n = self.scaler.transform(num_arr) * 0.45
        X_m = self.mode_encoder.transform(pd.DataFrame({"payment_mode": [payment_mode]})) * 0.35
        X_q = hstack([X_t, csr_matrix(X_n), X_m]).tocsr()

        pred_id = str(self.model.predict(X_q)[0])
        proba = self.model.predict_proba(X_q)[0]
        classes = list(self.model.classes_)
        conf = round(float(proba[classes.index(pred_id)] * 100), 1)

        dists, indices = self.model.kneighbors(X_q, n_neighbors=min(3, len(self.df_train)))
        neighbors = []
        for dist, idx in zip(dists[0], indices[0]):
            row = self.df_train.iloc[int(idx)]
            neighbors.append(
                {
                    "desc": row["desc"],
                    "category_name": row["category_name"],
                    "amount": round(float(row["amount"])),
                    "similarity": round(max(0.0, (1.0 - float(dist)) * 100), 1),
                }
            )

        return {
            "ok": True,
            "category_id": pred_id,
            "category_name": self.cat_id_to_name.get(pred_id, pred_id),
            "confidence": conf,
            "neighbors": neighbors,
        }


def run_isolation_forest(
    transactions: list[dict[str, Any]],
    expense_categories: list[dict[str, Any]],
    contamination: float = 0.05,
) -> dict[str, Any]:
    """Phát hiện giao dịch bất thường đa chiều bằng Isolation Forest."""
    df = _build_expense_df(transactions, expense_categories)
    if len(df) < 20:
        return {"ok": False, "anomalies": [], "count": 0}

    cat_codes = pd.Categorical(df["category"]).codes.astype(float).reshape(-1, 1)
    num_feats = df[["log_amount", "dow", "is_weekend", "dom"]].to_numpy(dtype=float)
    X = StandardScaler().fit_transform(np.hstack([num_feats, cat_codes]))

    iso = IsolationForest(contamination=contamination, random_state=42)
    preds = iso.fit_predict(X)
    scores = iso.decision_function(X)

    df["is_anomaly"] = preds == -1
    df["anomaly_score"] = scores
    anoms = df[df["is_anomaly"]].sort_values("amount", ascending=False).head(8)

    return {
        "ok": True,
        "count": int(df["is_anomaly"].sum()),
        "pct": round(float(df["is_anomaly"].mean() * 100), 1),
        "anomalies": [
            {
                "id": r.id,
                "date": r.date,
                "category_name": r.category_name,
                "desc": r.desc,
                "payment_mode": r.payment_mode,
                "amount": round(float(r.amount)),
                "score": round(float(r.anomaly_score), 3),
            }
            for r in anoms.itertuples()
        ],
    }
