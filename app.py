"""Shopper Spectrum Streamlit application.

The app provides the two deliverables from the project brief:
1. Item-based product recommendations.
2. RFM-based customer segment prediction.
"""

from __future__ import annotations

import datetime as dt
from html import escape
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.metrics.pairwise import cosine_similarity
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

SEGMENT_DETAILS = {
    "High-Value": {
        "color": "#0f766e",
        "summary": "Recent, frequent customers with the strongest spending value.",
        "action": "Protect loyalty with VIP benefits, early access, and premium support.",
    },
    "Regular": {
        "color": "#2563eb",
        "summary": "Consistent customers with healthy purchasing activity.",
        "action": "Use cross-selling, bundles, and loyalty milestones to grow basket value.",
    },
    "Occasional": {
        "color": "#d97706",
        "summary": "Lower-frequency customers with room to become regular shoppers.",
        "action": "Use product education, relevant offers, and second-purchase incentives.",
    },
    "At-Risk": {
        "color": "#dc2626",
        "summary": "Customers whose last purchase was long ago and need re-engagement.",
        "action": "Launch a time-bound win-back campaign based on past product interests.",
    },
}

st.set_page_config(
    page_title="Shopper Spectrum",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    :root {
        --ink: #111827;
        --muted: #475569;
        --surface: #ffffff;
        --border: #cbd5e1;
        --accent: #0f766e;
        --accent-dark: #115e59;
    }
    .stApp {
        background: #f1f5f9;
        color: var(--ink);
    }
    .block-container {max-width: 1220px; padding-top: 2rem;}

    /* Force readable text in the main area, regardless of browser theme. */
    [data-testid="stAppViewContainer"] .main h1,
    [data-testid="stAppViewContainer"] .main h2,
    [data-testid="stAppViewContainer"] .main h3,
    [data-testid="stAppViewContainer"] .main h4,
    [data-testid="stAppViewContainer"] .main p,
    [data-testid="stAppViewContainer"] .main label {
        color: var(--ink);
    }
    [data-testid="stAppViewContainer"] .main [data-testid="stCaptionContainer"] p {
        color: var(--muted);
    }

    [data-testid="stSidebar"] {background: #101828;}
    [data-testid="stSidebar"] * {color: #f8fafc;}

    .hero {
        padding: 1.6rem 1.8rem;
        border-radius: 18px;
        color: white;
        background: linear-gradient(120deg, #172554, #0f766e);
        margin-bottom: 1rem;
        box-shadow: 0 12px 35px rgba(15, 23, 42, .16);
    }
    .hero h1 {
        margin: 0;
        color: #ffffff !important;
        font-size: 2.25rem;
    }
    .hero p {
        margin: .55rem 0 0;
        color: #dbeafe !important;
        font-size: 1.02rem;
    }

    /* Make the two main modules visually distinct. */
    button[data-baseweb="tab"] {
        min-height: 48px;
        border-radius: 10px 10px 0 0;
    }
    button[data-baseweb="tab"] p {
        color: #334155 !important;
        font-size: 1rem;
        font-weight: 750;
    }
    button[data-baseweb="tab"][aria-selected="true"] {
        background: #ccfbf1;
    }
    button[data-baseweb="tab"][aria-selected="true"] p {
        color: var(--accent-dark) !important;
    }

    /* High-contrast select boxes, menus, and number inputs. */
    [data-baseweb="select"] > div,
    [data-testid="stNumberInput"] input {
        background: var(--surface) !important;
        border-color: var(--border) !important;
        color: var(--ink) !important;
    }
    [data-baseweb="select"] span,
    [data-baseweb="select"] input,
    [data-testid="stNumberInput"] input {
        color: var(--ink) !important;
        -webkit-text-fill-color: var(--ink) !important;
        font-weight: 650;
    }
    [data-baseweb="popover"] li,
    [role="option"] {
        background: #ffffff !important;
        color: var(--ink) !important;
    }
    [role="option"]:hover,
    [role="option"][aria-selected="true"] {
        background: #ccfbf1 !important;
        color: var(--accent-dark) !important;
    }

    /* Stronger action buttons. */
    .stButton > button[kind="primary"] {
        min-height: 48px;
        background: var(--accent) !important;
        border: 2px solid var(--accent) !important;
        color: #ffffff !important;
        font-weight: 750;
        box-shadow: 0 5px 14px rgba(15, 118, 110, .22);
    }
    .stButton > button[kind="primary"] p {
        color: #ffffff !important;
        font-weight: 750;
    }
    .stButton > button[kind="primary"]:hover {
        background: var(--accent-dark) !important;
        border-color: var(--accent-dark) !important;
    }

    .info-card {
        background: var(--surface);
        color: var(--ink) !important;
        border: 1px solid var(--border);
        border-radius: 14px;
        padding: 1rem 1.15rem;
        min-height: 150px;
        box-shadow: 0 4px 14px rgba(15, 23, 42, .05);
    }
    .info-card p,
    .info-card strong {
        color: var(--ink) !important;
    }

    .recommendation-card {
        background: var(--surface);
        color: var(--ink) !important;
        border: 1px solid #dbe4ee;
        border-left: 6px solid var(--accent);
        border-radius: 12px;
        padding: 1rem 1.15rem;
        margin: .7rem 0;
        box-shadow: 0 5px 16px rgba(15, 23, 42, .08);
    }
    .recommendation-card strong {
        color: #172554 !important;
        font-size: 1.02rem;
        font-weight: 800;
        letter-spacing: .01em;
    }
    .recommendation-card .small-note {
        display: inline-block;
        margin-top: .35rem;
        color: #475569 !important;
        font-size: .92rem;
        font-weight: 600;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def locate_default_dataset() -> Path | None:
    """Return the first local retail CSV found in common project locations."""
    candidates = (
        Path("online_retail.csv"),
        Path("data/online_retail.csv"),
        Path(__file__).with_name("sample.csv"),
    )
    return next((path for path in candidates if path.exists()), None)


@st.cache_data(show_spinner=False)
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


@st.cache_data(show_spinner=False)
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


@st.cache_resource(show_spinner=False)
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


@st.cache_data(show_spinner=False)
def build_product_customer_matrix(data: pd.DataFrame) -> pd.DataFrame:
    """Build a binary product-by-customer matrix for item similarity."""
    popular_products = data.groupby("Description")["CustomerID"].nunique()
    popular_products = popular_products[popular_products >= 2].index
    recommendation_data = data[data["Description"].isin(popular_products)]
    matrix = pd.crosstab(
        recommendation_data["Description"],
        recommendation_data["CustomerID"],
    )
    return (matrix > 0).astype("uint8")


def recommend_products(
    product_name: str, product_customer: pd.DataFrame, top_n: int = 5
) -> pd.DataFrame:
    """Return the products with the closest customer purchase pattern."""
    target = product_customer.loc[[product_name]]
    scores = cosine_similarity(target, product_customer)[0]
    recommendations = pd.DataFrame(
        {"Product": product_customer.index, "Similarity": scores}
    )
    recommendations = recommendations[recommendations["Product"] != product_name]
    return recommendations.nlargest(top_n, "Similarity").reset_index(drop=True)


def render_dataset_summary(data: pd.DataFrame, report: dict) -> None:
    """Show concise dataset quality and business metrics."""
    metric_columns = st.columns(5)
    metrics = (
        ("Transactions", f"{data['InvoiceNo'].nunique():,}"),
        ("Customers", f"{data['CustomerID'].nunique():,}"),
        ("Products", f"{data['Description'].nunique():,}"),
        ("Countries", f"{data['Country'].nunique():,}"),
        ("Revenue", f"£{data['TotalAmount'].sum():,.0f}"),
    )
    for column, (label, value) in zip(metric_columns, metrics):
        column.metric(label, value)

    with st.expander("Data quality report"):
        st.write(
            f"Cleaned **{report['starting_rows']:,}** raw rows to "
            f"**{report['clean_rows']:,}** valid purchase rows. "
            f"Removed **{report['removed_rows']:,}** rows, including duplicate, "
            "anonymous, cancelled, invalid-price, and invalid-quantity records."
        )


st.markdown(
    """
    <section class="hero">
      <h1>Shopper Spectrum</h1>
      <p>Customer segmentation and item-based product recommendations for online retail.</p>
    </section>
    """,
    unsafe_allow_html=True,
)

st.sidebar.header("Dataset")
uploaded_file = st.sidebar.file_uploader(
    "Upload Online Retail CSV",
    type="csv",
    help="Required columns: InvoiceNo, StockCode, Description, Quantity, "
    "InvoiceDate, UnitPrice, CustomerID, Country.",
)
default_dataset = locate_default_dataset()
source = uploaded_file if uploaded_file is not None else default_dataset

if uploaded_file is None and default_dataset and default_dataset.name == "sample.csv":
    st.info("Using synthetic sample purchases. Upload your own Online Retail CSV to replace them.")

if source is None:
    st.info(
        "Upload the Online Retail CSV to activate both modules. You can also place "
        "`online_retail.csv` in the project root or `data/` folder."
    )
    st.subheader("Required CSV structure")
    st.dataframe(
        pd.DataFrame(
            [
                ["InvoiceNo", "Transaction or invoice identifier"],
                ["StockCode", "Unique product code"],
                ["Description", "Product name"],
                ["Quantity", "Units purchased"],
                ["InvoiceDate", "Transaction date and time"],
                ["UnitPrice", "Price per unit"],
                ["CustomerID", "Unique customer identifier"],
                ["Country", "Customer country"],
            ],
            columns=["Column", "Description"],
        ),
        hide_index=True,
        use_container_width=True,
    )
    st.stop()

data, cleaning_report = load_and_clean_data(source)
if data is None:
    st.error(cleaning_report["error"])
    st.stop()
if data.empty:
    st.error("No valid purchase records remain after cleaning the uploaded CSV.")
    st.stop()

render_dataset_summary(data, cleaning_report)
st.divider()

recommendation_tab, segmentation_tab = st.tabs(
    ["Product Recommendations", "Customer Segmentation"]
)

with recommendation_tab:
    st.subheader("Find five products customers buy in similar patterns")
    st.caption(
        "Item-based collaborative filtering compares products using shared customer "
        "purchase history and cosine similarity."
    )

    with st.spinner("Preparing the product similarity data..."):
        product_customer_matrix = build_product_customer_matrix(data)

    if len(product_customer_matrix) < 6:
        st.warning(
            "The dataset needs at least six products purchased by multiple customers "
            "to generate five reliable recommendations."
        )
    else:
        selected_product = st.selectbox(
            "Product name",
            options=product_customer_matrix.index.tolist(),
            index=None,
            placeholder="Search for a product...",
        )
        get_recommendations = st.button(
            "Get recommendations",
            type="primary",
            disabled=selected_product is None,
        )

        if get_recommendations and selected_product:
            results = recommend_products(
                selected_product, product_customer_matrix, top_n=5
            )
            st.markdown(f"#### Similar to: {selected_product}")
            for rank, row in results.iterrows():
                st.markdown(
                    f"""
                    <div class="recommendation-card">
                      <strong>{rank + 1}. {escape(str(row['Product']))}</strong><br>
                      <span class="small-note">Similarity score: {row['Similarity']:.3f}</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            fig, ax = plt.subplots(figsize=(9, 4.2))
            chart_data = results.sort_values("Similarity")
            ax.barh(
                chart_data["Product"].str.slice(0, 48),
                chart_data["Similarity"],
                color="#0f766e",
            )
            ax.set_xlabel("Cosine similarity")
            ax.set_title("Top recommended products")
            ax.spines[["top", "right"]].set_visible(False)
            ax.grid(axis="x", alpha=0.2)
            st.pyplot(fig, use_container_width=True)
            plt.close(fig)

with segmentation_tab:
    st.subheader("Predict a customer segment from RFM behavior")
    st.caption(
        "The model tests candidate cluster counts, scales log-transformed RFM "
        "features, and assigns business-friendly labels from cluster profiles."
    )

    rfm = create_rfm(data)
    with st.spinner("Training the customer segmentation model..."):
        try:
            segmentation = train_segmentation_model(rfm)
        except ValueError as exc:
            st.warning(str(exc))
            st.stop()

    segment_data = segmentation["rfm"]
    overview_left, overview_right = st.columns([1.15, 1])

    with overview_left:
        profile = (
            segment_data.groupby("Segment")
            .agg(
                Customers=("Segment", "size"),
                Avg_Recency=("Recency", "mean"),
                Avg_Frequency=("Frequency", "mean"),
                Avg_Monetary=("Monetary", "mean"),
            )
            .round(1)
            .sort_values("Avg_Monetary", ascending=False)
        )
        st.markdown("#### Segment profile")
        st.dataframe(
            profile.style.format(
                {
                    "Customers": "{:,.0f}",
                    "Avg_Recency": "{:,.1f}",
                    "Avg_Frequency": "{:,.1f}",
                    "Avg_Monetary": "£{:,.1f}",
                }
            ),
            use_container_width=True,
        )

    with overview_right:
        st.markdown("#### Model quality")
        quality_a, quality_b = st.columns(2)
        quality_a.metric("Selected clusters", segmentation["model"].n_clusters)
        quality_b.metric("Silhouette score", f"{segmentation['silhouette']:.3f}")

        evaluation = segmentation["evaluation"]
        fig, ax = plt.subplots(figsize=(6.5, 3.4))
        ax.plot(
            evaluation["k"],
            evaluation["silhouette"],
            marker="o",
            color="#2563eb",
            linewidth=2.2,
        )
        ax.axvline(
            segmentation["model"].n_clusters,
            color="#0f766e",
            linestyle="--",
            alpha=0.8,
        )
        ax.set_xlabel("Number of clusters (k)")
        ax.set_ylabel("Silhouette score")
        ax.set_title("Cluster selection")
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(alpha=0.2)
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)

    st.divider()
    st.markdown("#### Enter customer behavior")
    input_a, input_b, input_c = st.columns(3)
    max_recency = max(365, int(rfm["Recency"].quantile(0.99)))
    max_frequency = max(25, int(rfm["Frequency"].quantile(0.99)))
    max_monetary = max(1000, int(rfm["Monetary"].quantile(0.99)))

    recency = input_a.number_input(
        "Recency (days)",
        min_value=0,
        max_value=max_recency * 2,
        value=min(30, max_recency),
        step=1,
        help="Days since the customer's latest purchase. Lower is better.",
    )
    frequency = input_b.number_input(
        "Frequency (orders)",
        min_value=1,
        max_value=max_frequency * 3,
        value=min(5, max_frequency),
        step=1,
        help="Number of unique invoices or purchase occasions.",
    )
    monetary = input_c.number_input(
        "Monetary value (£)",
        min_value=0.01,
        max_value=float(max_monetary * 5),
        value=min(500.0, float(max_monetary)),
        step=10.0,
        help="Total historical customer spend.",
    )

    if st.button("Predict customer segment", type="primary"):
        customer = pd.DataFrame(
            [[recency, frequency, monetary]],
            columns=["Recency", "Frequency", "Monetary"],
        )
        scaled_customer = segmentation["scaler"].transform(np.log1p(customer))
        cluster_id = int(segmentation["model"].predict(scaled_customer)[0])
        segment = segmentation["label_map"][cluster_id]
        details = SEGMENT_DETAILS[segment]

        st.markdown(
            f"""
            <div class="info-card" style="border-top: 5px solid {details['color']};">
              <h3 style="margin-top: 0; color: {details['color']};">{segment} Customer</h3>
              <p>{details['summary']}</p>
              <strong>Recommended action:</strong> {details['action']}
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.divider()
    st.markdown("#### Customer landscape")
    sample = segment_data.sample(min(2500, len(segment_data)), random_state=42)
    fig, ax = plt.subplots(figsize=(10, 5.5))
    for segment, group in sample.groupby("Segment"):
        ax.scatter(
            group["Frequency"],
            group["Monetary"],
            label=segment,
            alpha=0.55,
            s=28,
            color=SEGMENT_DETAILS[segment]["color"],
        )
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Frequency (log scale)")
    ax.set_ylabel("Monetary value (log scale)")
    ax.set_title("RFM customer segments")
    ax.legend(frameon=False, ncols=2)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(alpha=0.15)
    st.pyplot(fig, use_container_width=True)
    plt.close(fig)

st.caption(
    "Shopper Spectrum | RFM segmentation and item-based collaborative filtering"
)
