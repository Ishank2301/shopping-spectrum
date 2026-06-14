"""
Shopper Spectrum - Customer Segmentation and Recommendation System
A Streamlit application for online retail customer segmentation using RFM analysis and K-Means clustering
"""

import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import datetime as dt
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score
import warnings

warnings.filterwarnings("ignore")

# Set page configuration
st.set_page_config(
    page_title="Shopper Spectrum",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS
st.markdown(
    """
    <style>
    .main {
        padding: 0rem 0rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 20px;
        border-radius: 10px;
        margin: 10px 0px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_data(file_path):
    """Load and preprocess the retail data"""
    try:
        df = pd.read_csv(file_path, encoding="ISO-8859-1")

        # Data preprocessing
        df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])
        df["Year"] = df["InvoiceDate"].dt.year
        df["Month"] = df["InvoiceDate"].dt.month
        df["Day"] = df["InvoiceDate"].dt.day
        df["Hour"] = df["InvoiceDate"].dt.hour
        df["DayOfWeek"] = df["InvoiceDate"].dt.day_name()
        df["TotalAmount"] = df["Quantity"] * df["UnitPrice"]

        # Remove duplicates
        df.drop_duplicates(inplace=True)

        # Handle missing values
        df = df.dropna(subset=["CustomerID"])

        # Filter out cancelled transactions
        df = df[~df["InvoiceNo"].str.contains("C", na=False)]
        df = df[(df["Quantity"] > 0) & (df["UnitPrice"] > 0)]

        return df
    except Exception as e:
        st.error(f"Error loading data: {e}")
        return None


@st.cache_data
def calculate_rfm(df):
    """Calculate RFM metrics"""
    latest_date = df["InvoiceDate"].max() + dt.timedelta(days=1)

    rfm = df.groupby("CustomerID").agg(
        {
            "InvoiceDate": lambda x: (latest_date - x.max()).days,
            "InvoiceNo": "count",
            "TotalAmount": "sum",
        }
    )

    rfm.rename(
        columns={
            "InvoiceDate": "Recency",
            "InvoiceNo": "Frequency",
            "TotalAmount": "Monetary",
        },
        inplace=True,
    )

    return rfm


def remove_outliers(df, column):
    """Remove outliers using IQR method"""
    Q1 = df[column].quantile(0.05)
    Q3 = df[column].quantile(0.95)
    IQR = Q3 - Q1
    return df[(df[column] >= Q1 - 1.5 * IQR) & (df[column] <= Q3 + 1.5 * IQR)]


@st.cache_data
def apply_clustering(rfm):
    """Apply K-Means clustering"""
    # Remove outliers
    rfm_clean = rfm.copy()
    for col in ["Recency", "Frequency", "Monetary"]:
        rfm_clean = remove_outliers(rfm_clean, col)

    # Scale data
    scaler = StandardScaler()
    rfm_scaled = scaler.fit_transform(rfm_clean)

    # Apply K-Means
    kmeans = KMeans(n_clusters=3, init="k-means++", random_state=42, n_init=10)
    rfm_clean["Cluster"] = kmeans.fit_predict(rfm_scaled)

    # Calculate silhouette score
    silhouette = silhouette_score(rfm_scaled, rfm_clean["Cluster"])

    return rfm_clean, scaler, kmeans, silhouette


# Main app
st.title("🛒 Shopper Spectrum")
st.subtitle("Customer Segmentation and Product Recommendations in E-Commerce")

# Sidebar
st.sidebar.title("Navigation")
page = st.sidebar.radio(
    "Select a page:",
    [
        "🏠 Home",
        "📊 Data Overview",
        "📈 Exploratory Analysis",
        "🎯 Customer Segmentation",
        "💡 Insights & Recommendations",
    ],
)

# Data loading
st.sidebar.markdown("---")
st.sidebar.subheader("📁 Data Upload")
uploaded_file = st.sidebar.file_uploader("Upload CSV file", type=["csv"])

if uploaded_file is not None:
    file_path = uploaded_file
else:
    # Use default path or provide instructions
    file_path = None
    for path in [
        "./online_retail.csv",
        "../online_retail.csv",
        "data/online_retail.csv",
    ]:
        import os

        if os.path.exists(path):
            file_path = path
            break

# ===================== HOME PAGE =====================
if page == "🏠 Home":
    st.markdown("""
    # Welcome to Shopper Spectrum
    
    An advanced e-commerce analytics platform for customer segmentation and personalized recommendations.
    
    ## 🎯 Project Overview
    
    This application uses RFM (Recency, Frequency, Monetary) analysis combined with K-Means clustering 
    to segment customers into distinct groups. This enables:
    
    - **Targeted Marketing**: Customize campaigns for each segment
    - **Improved Retention**: Identify at-risk customers proactively
    - **Revenue Optimization**: Focus on high-value customer segments
    - **Personalized Recommendations**: Tailor product suggestions based on behavior
    
    ## 📊 What's Included
    
    1. **Data Overview**: Get insights into your raw transaction data
    2. **Exploratory Analysis**: Visualize patterns and trends in customer behavior
    3. **Customer Segmentation**: Discover distinct customer groups using advanced clustering
    4. **Insights & Recommendations**: Get actionable business recommendations
    
    ## 🚀 Getting Started
    
    1. Upload your e-commerce transaction data (CSV format)
    2. Navigate through the different sections using the sidebar
    3. Explore visualizations and customer segments
    4. Generate recommendations for business strategy
    
    ---
    **Data Format Required**: Your CSV should contain columns like InvoiceNo, StockCode, Description, 
    Quantity, InvoiceDate, UnitPrice, CustomerID, and Country.
    """)

# ===================== DATA OVERVIEW PAGE =====================
elif page == "📊 Data Overview":
    st.header("📊 Data Overview")

    if file_path is None and uploaded_file is None:
        st.warning("⚠️ Please upload a CSV file to proceed.")
    else:
        df = (
            load_data(file_path)
            if isinstance(file_path, str)
            else load_data(uploaded_file)
        )

        if df is not None:
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Transactions", f"{len(df):,}")
            with col2:
                st.metric("Unique Customers", f"{df['CustomerID'].nunique():,}")
            with col3:
                st.metric("Unique Products", f"{df['StockCode'].nunique():,}")
            with col4:
                st.metric("Total Revenue", f"£{df['TotalAmount'].sum():,.0f}")

            st.markdown("---")

            # Data Preview
            st.subheader("Data Preview")
            st.dataframe(df.head(10), use_container_width=True)

            # Data Statistics
            col1, col2 = st.columns(2)
            with col1:
                st.subheader("Dataset Shape")
                st.write(f"Rows: {df.shape[0]:,}")
                st.write(f"Columns: {df.shape[1]}")

            with col2:
                st.subheader("Null Values")
                null_counts = df.isnull().sum()
                if null_counts.sum() > 0:
                    st.dataframe(null_counts[null_counts > 0])
                else:
                    st.success("✅ No null values found!")

# ===================== EXPLORATORY ANALYSIS PAGE =====================
elif page == "📈 Exploratory Analysis":
    st.header("📈 Exploratory Analysis")

    if file_path is None and uploaded_file is None:
        st.warning("⚠️ Please upload a CSV file to proceed.")
    else:
        df = (
            load_data(file_path)
            if isinstance(file_path, str)
            else load_data(uploaded_file)
        )

        if df is not None:
            st.subheader("Select Analysis Type")
            analysis_type = st.selectbox(
                "Choose visualization:",
                [
                    "Top Countries by Revenue",
                    "Monthly Revenue Trend",
                    "Product Price Distribution",
                    "Top 10 Best Selling Products",
                    "Revenue by Day of Week",
                    "Hourly Order Quantity",
                    "Unit Price vs Quantity",
                    "Top Countries by Customer Count",
                    "Average Transaction Value by Country",
                ],
            )

            fig, ax = plt.subplots(figsize=(12, 6))

            if analysis_type == "Top Countries by Revenue":
                top_countries = (
                    df.groupby("Country")["TotalAmount"]
                    .sum()
                    .sort_values(ascending=False)
                    .head(10)
                )
                top_countries.plot(kind="bar", ax=ax, color="teal")
                ax.set_title("Top 10 Countries by Total Revenue")
                ax.set_ylabel("Revenue (£)")
                ax.set_xlabel("Country")
                plt.xticks(rotation=45, ha="right")

            elif analysis_type == "Monthly Revenue Trend":
                monthly_revenue = (
                    df.groupby(["Year", "Month"])["TotalAmount"].sum().reset_index()
                )
                monthly_revenue["Date"] = pd.to_datetime(
                    monthly_revenue[["Year", "Month"]].assign(Day=1)
                )
                monthly_revenue = monthly_revenue.sort_values("Date")
                ax.plot(
                    monthly_revenue["Date"],
                    monthly_revenue["TotalAmount"],
                    marker="o",
                    color="red",
                )
                ax.set_title("Monthly Total Revenue Trend")
                ax.set_ylabel("Revenue (£)")
                ax.set_xlabel("Date")
                plt.xticks(rotation=45, ha="right")

            elif analysis_type == "Product Price Distribution":
                ax.hist(df["UnitPrice"], bins=100, color="blue", edgecolor="black")
                ax.set_xlim(0, 50)
                ax.set_title("Distribution of Unit Price")
                ax.set_ylabel("Frequency")
                ax.set_xlabel("Unit Price (£)")

            elif analysis_type == "Top 10 Best Selling Products":
                top_products = (
                    df.groupby("Description")["Quantity"]
                    .sum()
                    .sort_values(ascending=True)
                    .tail(10)
                )
                ax.barh(range(len(top_products)), top_products.values, color="magma")
                ax.set_yticks(range(len(top_products)))
                ax.set_yticklabels(
                    [
                        desc[:40] + "..." if len(desc) > 40 else desc
                        for desc in top_products.index
                    ],
                    fontsize=9,
                )
                ax.set_title("Top 10 Best Selling Products by Quantity")
                ax.set_xlabel("Total Quantity Sold")

            elif analysis_type == "Revenue by Day of Week":
                day_order = [
                    "Monday",
                    "Tuesday",
                    "Wednesday",
                    "Thursday",
                    "Friday",
                    "Saturday",
                    "Sunday",
                ]
                day_revenue = (
                    df.groupby("DayOfWeek")["TotalAmount"].sum().reindex(day_order)
                )
                day_revenue.plot(kind="bar", ax=ax, color="viridis")
                ax.set_title("Total Revenue by Day of Week")
                ax.set_ylabel("Revenue (£)")
                ax.set_xlabel("Day of Week")
                plt.xticks(rotation=45, ha="right")

            elif analysis_type == "Hourly Order Quantity":
                hourly_qty = df.groupby("Hour")["Quantity"].mean()
                ax.plot(hourly_qty.index, hourly_qty.values, marker="s", color="orange")
                ax.set_title("Average Order Quantity by Hour of Day")
                ax.set_ylabel("Mean Quantity")
                ax.set_xlabel("Hour of Day")
                ax.grid(True, alpha=0.3)

            elif analysis_type == "Unit Price vs Quantity":
                ax.scatter(
                    df[df["UnitPrice"] < 50]["UnitPrice"],
                    df[df["UnitPrice"] < 50]["Quantity"],
                    alpha=0.3,
                    s=20,
                )
                ax.set_title("Unit Price vs Quantity (Clipped at Price < 50)")
                ax.set_xlabel("Unit Price (£)")
                ax.set_ylabel("Quantity")

            elif analysis_type == "Top Countries by Customer Count":
                country_counts = (
                    df.groupby("Country")["CustomerID"]
                    .nunique()
                    .sort_values(ascending=False)
                    .head(10)
                )
                country_counts.plot(kind="barh", ax=ax, color="green")
                ax.set_title("Top 10 Countries by Unique Customer Count")
                ax.set_xlabel("Number of Unique Customers")

            elif analysis_type == "Average Transaction Value by Country":
                avg_monetary = (
                    df.groupby("Country")["TotalAmount"]
                    .mean()
                    .sort_values(ascending=False)
                    .head(10)
                )
                avg_monetary.plot(kind="bar", ax=ax, color="coolwarm")
                ax.set_title("Average Transaction Value by Country (Top 10)")
                ax.set_ylabel("Avg Transaction Value (£)")
                ax.set_xlabel("Country")
                plt.xticks(rotation=45, ha="right")

            plt.tight_layout()
            st.pyplot(fig)

# ===================== SEGMENTATION PAGE =====================
elif page == "🎯 Customer Segmentation":
    st.header("🎯 Customer Segmentation Analysis")

    if file_path is None and uploaded_file is None:
        st.warning("⚠️ Please upload a CSV file to proceed.")
    else:
        with st.spinner("Loading and processing data..."):
            df = (
                load_data(file_path)
                if isinstance(file_path, str)
                else load_data(uploaded_file)
            )

            if df is not None:
                rfm = calculate_rfm(df)
                rfm_clean, scaler, kmeans, silhouette = apply_clustering(rfm)

                # Display clustering results
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Number of Clusters", 3)
                with col2:
                    st.metric("Silhouette Score", f"{silhouette:.4f}")
                with col3:
                    st.metric("Total Customers Analyzed", len(rfm_clean))

                st.markdown("---")

                # Cluster Statistics
                st.subheader("Cluster Statistics")
                cluster_stats = (
                    rfm_clean.groupby("Cluster")
                    .agg(
                        {
                            "Recency": ["mean", "median"],
                            "Frequency": ["mean", "median"],
                            "Monetary": ["mean", "median"],
                        }
                    )
                    .round(2)
                )
                st.dataframe(cluster_stats, use_container_width=True)

                st.markdown("---")

                # Visualizations
                col1, col2 = st.columns(2)

                with col1:
                    fig, ax = plt.subplots(figsize=(10, 6))
                    for cluster in rfm_clean["Cluster"].unique():
                        cluster_data = rfm_clean[rfm_clean["Cluster"] == cluster]
                        ax.scatter(
                            cluster_data["Frequency"],
                            cluster_data["Monetary"],
                            label=f"Cluster {cluster}",
                            alpha=0.6,
                            s=50,
                        )
                    ax.set_xlabel("Frequency")
                    ax.set_ylabel("Monetary Value (£)")
                    ax.set_title("Customer Segments: Frequency vs Monetary Value")
                    ax.legend()
                    ax.grid(True, alpha=0.3)
                    st.pyplot(fig)

                with col2:
                    fig, ax = plt.subplots(figsize=(10, 6))
                    for cluster in rfm_clean["Cluster"].unique():
                        cluster_data = rfm_clean[rfm_clean["Cluster"] == cluster]
                        ax.scatter(
                            cluster_data["Recency"],
                            cluster_data["Monetary"],
                            label=f"Cluster {cluster}",
                            alpha=0.6,
                            s=50,
                        )
                    ax.set_xlabel("Recency (days)")
                    ax.set_ylabel("Monetary Value (£)")
                    ax.set_title("Customer Segments: Recency vs Monetary Value")
                    ax.legend()
                    ax.grid(True, alpha=0.3)
                    st.pyplot(fig)

                st.markdown("---")

                # Cluster Size Distribution
                st.subheader("Cluster Size Distribution")
                cluster_counts = rfm_clean["Cluster"].value_counts().sort_index()
                fig, ax = plt.subplots(figsize=(10, 6))
                cluster_counts.plot(
                    kind="bar", ax=ax, color=["#1f77b4", "#ff7f0e", "#2ca02c"]
                )
                ax.set_title("Number of Customers per Cluster")
                ax.set_ylabel("Number of Customers")
                ax.set_xlabel("Cluster")
                ax.set_xticklabels(
                    [f"Cluster {i}" for i in cluster_counts.index], rotation=0
                )
                st.pyplot(fig)

# ===================== INSIGHTS PAGE =====================
elif page == "💡 Insights & Recommendations":
    st.header("💡 Insights & Recommendations")

    if file_path is None and uploaded_file is None:
        st.warning("⚠️ Please upload a CSV file to proceed.")
    else:
        with st.spinner("Generating insights..."):
            df = (
                load_data(file_path)
                if isinstance(file_path, str)
                else load_data(uploaded_file)
            )

            if df is not None:
                rfm = calculate_rfm(df)
                rfm_clean, scaler, kmeans, silhouette = apply_clustering(rfm)

                # Get cluster characteristics
                cluster_means = rfm_clean.groupby("Cluster")[
                    ["Recency", "Frequency", "Monetary"]
                ].mean()

                # Cluster interpretation
                st.subheader("Customer Segments Overview")

                for cluster_id in sorted(rfm_clean["Cluster"].unique()):
                    cluster_data = rfm_clean[rfm_clean["Cluster"] == cluster_id]

                    with st.expander(
                        f"📊 Cluster {cluster_id} - {len(cluster_data)} Customers",
                        expanded=True,
                    ):
                        col1, col2, col3 = st.columns(3)

                        avg_recency = cluster_data["Recency"].mean()
                        avg_frequency = cluster_data["Frequency"].mean()
                        avg_monetary = cluster_data["Monetary"].mean()

                        with col1:
                            st.metric("Avg Recency (days)", f"{avg_recency:.0f}")
                        with col2:
                            st.metric("Avg Frequency", f"{avg_frequency:.0f}")
                        with col3:
                            st.metric("Avg Monetary (£)", f"{avg_monetary:,.0f}")

                        # Segment Characterization
                        st.subheader("Segment Characteristics:")

                        if (
                            avg_recency < 100
                            and avg_frequency > 50
                            and avg_monetary > 1000
                        ):
                            segment_name = "🌟 VIP/Loyal Customers"
                            description = """
                            **Profile**: High-value, frequent, recent customers
                            - These are your best customers with consistent high spending
                            - Strong brand loyalty and engagement
                            
                            **Recommendations:**
                            - Create exclusive VIP loyalty programs
                            - Offer early access to new products
                            - Personalized shopping experiences
                            - Premium customer support
                            - Invite to exclusive events
                            """
                        elif avg_recency > 200:
                            segment_name = "⚠️ At-Risk/Inactive Customers"
                            description = """
                            **Profile**: Inactive customers with long time since last purchase
                            - These customers are at risk of churn
                            - May have switched to competitors
                            
                            **Recommendations:**
                            - Implement win-back campaigns with special discounts
                            - Send personalized re-engagement emails
                            - Survey to understand reasons for inactivity
                            - Offer exclusive incentives to re-activate
                            - Consider their historical preferences
                            """
                        elif avg_frequency > 20:
                            segment_name = "🚀 Regular/Loyal Customers"
                            description = """
                            **Profile**: Repeat customers with moderate spend
                            - Consistent order patterns
                            - Good engagement level
                            
                            **Recommendations:**
                            - Encourage higher spending through cross-selling
                            - Loyalty rewards program
                            - Subscription or membership benefits
                            - Personalized product recommendations
                            - Regular promotional campaigns
                            """
                        else:
                            segment_name = "💰 Potential Customers"
                            description = """
                            **Profile**: New or occasional customers
                            - Lower frequency and/or monetary value
                            - Opportunity for growth
                            
                            **Recommendations:**
                            - Nurture with educational content
                            - Upselling and cross-selling strategies
                            - Build habit through regular engagement
                            - Seasonal promotions
                            - Referral programs to increase spend
                            """

                        st.subheader(segment_name)
                        st.markdown(description)

                st.markdown("---")
                st.subheader("📈 Overall Business Recommendations")
                st.markdown("""
                1. **Segmented Marketing Strategy**: Use these clusters to create targeted campaigns with personalized messaging
                2. **Revenue Optimization**: Focus resources on VIP segment while implementing retention strategies for at-risk customers
                3. **Product Placement**: Stock products based on preferences of each segment
                4. **Pricing Strategy**: Consider dynamic pricing based on customer segments
                5. **Customer Service**: Allocate premium support to high-value segments
                6. **Inventory Management**: Align inventory with purchasing patterns of each segment
                7. **Email Marketing**: Create segment-specific email campaigns
                8. **Churn Prevention**: Proactive monitoring of segment migration
                """)

# Footer
st.markdown("---")
st.markdown(
    """
    <div style='text-align: center'>
    <p>Shopper Spectrum © 2024 | Customer Segmentation Analytics Platform</p>
    <p>Built with Streamlit | Powered by Python ML</p>
    </div>
    """,
    unsafe_allow_html=True,
)
