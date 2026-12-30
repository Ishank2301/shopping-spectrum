"""Shared local training pipeline for Streamlit and the hosted service builder."""
from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

REQUIRED_COLUMNS = {
    "InvoiceNo",
    "StockCode",
    "Description",
    "Quantity",
    "InvoiceDate",
    "UnitPrice",
    "CustomerID",
    "Country",
}

def load_and_clean_data(source) -> tuple[pd.DataFrame | None, dict]:
    """Load, validate, and clean an Online Retail compatible CSV."""
    try:
        raw = pd.read_csv(source, encoding="ISO-8859-1")
    except Exception as exc:
        return None, {"error": f"Could not read the CSV: {exc}"}

    missing_columns = sorted(REQUIRED_COLUMNS.difference(raw.columns))
    if missing_columns:
        return None, {
            "error": "The CSV is missing required columns: "
            + ", ".join(missing_columns)
        }

    data = raw.copy()
    starting_rows = len(data)
    duplicate_rows = int(data.duplicated().sum())
    missing_customer_rows = int(data["CustomerID"].isna().sum())

    data["InvoiceDate"] = pd.to_datetime(data["InvoiceDate"], errors="coerce")
    data["Quantity"] = pd.to_numeric(data["Quantity"], errors="coerce")
    data["UnitPrice"] = pd.to_numeric(data["UnitPrice"], errors="coerce")
    data = data.dropna(subset=["InvoiceNo"])
    data["InvoiceNo"] = data["InvoiceNo"].astype(str)
    data["Description"] = data["Description"].astype("string").str.strip()

    cancelled_rows = int(data["InvoiceNo"].str.startswith("C", na=False).sum())
    data = data.drop_duplicates()
    data = data.dropna(
        subset=[
            "CustomerID",
            "Description",
            "InvoiceDate",
            "Quantity",
            "UnitPrice",
        ]
    )
    data = data[~data["InvoiceNo"].str.startswith("C", na=False)]
    data = data[(data["Quantity"] > 0) & (data["UnitPrice"] > 0)]
    data = data[data["Description"].str.len() > 1]

    data["CustomerID"] = data["CustomerID"].astype(str).str.replace(
        r"\.0$", "", regex=True
    )
    data["TotalAmount"] = data["Quantity"] * data["UnitPrice"]
    data = data[np.isfinite(data["TotalAmount"])].copy()
    data["Month"] = data["InvoiceDate"].dt.to_period("M").dt.to_timestamp()

    report = {
        "starting_rows": starting_rows,
        "clean_rows": len(data),
        "duplicate_rows": duplicate_rows,
        "missing_customer_rows": missing_customer_rows,
        "cancelled_rows": cancelled_rows,
        "removed_rows": starting_rows - len(data),
    }
    return data, report


def create_rfm(data: pd.DataFrame) -> pd.DataFrame:
    """Create one Recency, Frequency, and Monetary row per customer."""
    snapshot_date = data["InvoiceDate"].max() + dt.timedelta(days=1)
    rfm = (
        data.groupby("CustomerID")
        .agg(
            Recency=("InvoiceDate", lambda values: (snapshot_date - values.max()).days),
            Frequency=("InvoiceNo", "nunique"),
            Monetary=("TotalAmount", "sum"),
        )
        .astype({"Recency": float, "Frequency": float, "Monetary": float})
    )
    return rfm


def trim_rfm_outliers(rfm: pd.DataFrame) -> pd.DataFrame:
    """Trim extreme RFM values using broad percentile limits."""
    mask = pd.Series(True, index=rfm.index)
    for column in ("Recency", "Frequency", "Monetary"):
        lower, upper = rfm[column].quantile([0.01, 0.99])
        mask &= rfm[column].between(lower, upper)
    return rfm.loc[mask].copy()


def assign_business_labels(profile: pd.DataFrame) -> dict[int, str]:
    """Map arbitrary K-Means IDs to stable business-friendly segment names."""
    remaining = set(profile.index)
    labels: dict[int, str] = {}

    high_value = (
        profile["MonetaryRank"]
        + profile["FrequencyRank"]
        + profile["RecencyRank"]
    ).idxmax()
    labels[int(high_value)] = "High-Value"
    remaining.remove(high_value)

    if remaining:
        at_risk = profile.loc[list(remaining), "Recency"].idxmax()
        labels[int(at_risk)] = "At-Risk"
        remaining.remove(at_risk)

    if remaining:
        regular = (
            profile.loc[list(remaining), "FrequencyRank"]
            + profile.loc[list(remaining), "MonetaryRank"]
        ).idxmax()
        labels[int(regular)] = "Regular"
        remaining.remove(regular)

    for cluster_id in remaining:
        labels[int(cluster_id)] = "Occasional"
    return labels


def train_segmentation_model(rfm: pd.DataFrame) -> dict:
    """Select a sensible K and train the final RFM segmentation model."""
    model_data = trim_rfm_outliers(rfm)
    unique = len(model_data.drop_duplicates())
    if len(model_data) < 4 or unique < 3:
        raise ValueError("Please provide at least four customers with three distinct RFM profiles after trimming.")
    transformed = np.log1p(model_data[["Recency", "Frequency", "Monetary"]])
    scaler = StandardScaler()
    scaled = scaler.fit_transform(transformed)

    evaluations = []
    for k in range(2, min(7, len(model_data), unique + 1)):
        candidate = KMeans(n_clusters=k, random_state=42, n_init=20)
        labels = candidate.fit_predict(scaled)
        evaluations.append(
            {
                "k": k,
                "inertia": candidate.inertia_,
                "silhouette": silhouette_score(scaled, labels),
            }
        )

    evaluation_df = pd.DataFrame(evaluations)
    eligible = evaluation_df[evaluation_df["k"].between(3, 4)]
    best_k = int(eligible.loc[eligible["silhouette"].idxmax(), "k"])

    model = KMeans(n_clusters=best_k, random_state=42, n_init=30)
    model_data["Cluster"] = model.fit_predict(scaled)
    profile = model_data.groupby("Cluster")[
        ["Recency", "Frequency", "Monetary"]
    ].mean()
    profile["RecencyRank"] = profile["Recency"].rank(ascending=False)
    profile["FrequencyRank"] = profile["Frequency"].rank()
    profile["MonetaryRank"] = profile["Monetary"].rank()
    label_map = assign_business_labels(profile)
    model_data["Segment"] = model_data["Cluster"].map(label_map)

    return {
        "rfm": model_data,
        "scaler": scaler,
        "model": model,
        "label_map": label_map,
        "evaluation": evaluation_df,
        "silhouette": float(
            evaluation_df.loc[evaluation_df["k"] == best_k, "silhouette"].iloc[0]
        ),
    }
