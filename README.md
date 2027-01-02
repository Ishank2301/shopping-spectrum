# 🛒 Shopper Spectrum - Customer Segmentation & Product Recommendations

**[Live Demo](https://ishank-shopper-spectrum.vercel.app/)** · [API health](https://ishank-shopper-spectrum.vercel.app/api/health)

The live FastAPI app queries a read-only SQLite catalog. The offline builder fits the same recency, frequency and monetary value pipeline as Streamlit. Server inference uses the fitted standardization parameters and nearest K-means centre. Product matches rank shared buyer groups by cosine similarity. The [Pages client](https://ishank2301.github.io/shopping-spectrum/) also calls the hosted API.

## Next-stage engineering plan

[Engineering roadmap](ROADMAP.md) · Planned work in delivery order

1. Validate catalog integrity and make missing products recoverable.
2. Gate FastAPI and Pages releases on a matching catalog.
3. Track segment drift, ranking quality and query time.
4. Compare dated cohorts and measure recommendation changes.

## Reproduce the full-stack app

Use Python 3.11 and a local Online Retail CSV. The export excludes customers, orders and source files. Each product has at least ten distinct buyers and each pair has five or more shared buyers. Profile inputs are processed in memory. No environment variables, database credentials or model API keys are required.

```sh
python -m pip install -r requirements.txt -r hosted/requirements.txt
python prepare_catalog.py online_retail.csv
python check_catalog.py online_retail.csv
python -m uvicorn hosted.main:app --no-access-log
```

Open [localhost](http://127.0.0.1:8000/). The build copies the three UI files from `demo/` and writes `hosted/retail.sqlite`. Deploy only the prepared `hosted/` directory as FastAPI. For a separate Pages host, adjust the API origin in `demo/app.js` and the allowed Pages origin in `hosted/main.py`, then rebuild.

This deployment used a local edition of [Online Retail by Daqing Chen](https://doi.org/10.24432/C5BW33) with dates in 2022–2023. The resulting four clusters cover 4,195 training profiles. The catalog holds 2,853 products and 14,215 directed matches. Results depend on the CSV edition. `check_catalog.py` compares server predictions with a fresh scikit-learn fit and verifies the top item similarities.

## Local Streamlit app

For the Python 3.11 and Streamlit app, start in a clean virtual environment.

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

No environment variables are required. The local app opens with synthetic data unless an Online Retail CSV is supplied. Install dependencies into a fresh virtual environment.

An advanced e-commerce analytics platform that uses RFM (Recency, Frequency, Monetary) analysis combined with K-Means clustering to segment customers into distinct groups for targeted marketing and personalized recommendations.

## 🎯 Project Overview

Shopper Spectrum focuses on performing **Customer Segmentation** for online retail businesses by analyzing transactional data. This project identifies distinct groups of customers based on their purchasing behavior using unsupervised learning techniques like K-Means clustering. This enables businesses to:

- **Tailor marketing strategies** to different customer segments
- **Improve customer retention** by identifying at-risk customers
- **Maximize revenue** by focusing on high-value segments
- **Personalize product recommendations** based on behavior patterns

## 📊 Dataset

The project uses the Online Retail dataset containing transactional data from an e-commerce platform. Key attributes include:

- **InvoiceNo**: Unique transaction identifier
- **StockCode**: Product code
- **Description**: Product name
- **Quantity**: Number of items purchased
- **InvoiceDate**: Date and time of transaction
- **UnitPrice**: Product price per unit
- **CustomerID**: Unique customer identifier
- **Country**: Customer's country

**Data Download**: [UCI Machine Learning Repository - Online Retail Dataset](https://archive.ics.uci.edu/ml/datasets/online+retail)

## 🚀 Getting Started

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)
- Git

### Installation

1. **Clone the Repository**
   ```bash
   git clone https://github.com/Ishank2301/shopping-spectrum.git
   cd shopping-spectrum
   ```

2. **Create Virtual Environment** (Recommended)
   ```bash
   # Windows
   python -m venv venv
   venv\Scripts\activate

   # macOS/Linux
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Optional full dataset**
   - Download `online_retail.csv` from the UCI ML Repository
   - Place it in the project root directory or in a `data/` folder

### Running the Application

**Launch the Streamlit App**
```bash
streamlit run app.py
```

The app will open in your browser at `http://localhost:8501`

**Run the Jupyter Notebook**
```bash
jupyter notebook
```

Then open `🛒_Shopper_Spectrum.ipynb`

## 📁 Project Structure

```
shopper-spectrum/
├── app.py                                          # Main Streamlit application
├── 🛒_Shopper_Spectrum_Customer_Segmentation...  # Jupyter notebook with full analysis
├── requirements.txt                                # Python dependencies
├── .gitignore                                      # Git ignore rules
├── README.md                                       # This file
├── data/
│   └── online_retail.csv                          # Dataset (download separately)
└── models/
    ├── kmeans_model.pkl                           # Trained K-Means model
    └── scaler.pkl                                 # Feature scaler
```

## 🎓 Data Analysis & Methodology

### 1. Exploratory Data Analysis (EDA)
- Data cleaning and preprocessing
- Duplicate and missing value handling
- Feature engineering (extracting temporal features)
- Statistical analysis and visualizations

### 2. RFM Analysis
Three key metrics for customer segmentation:

- **Recency**: How recently did the customer make a purchase?
- **Frequency**: How often do they purchase?
- **Monetary**: How much money have they spent?

### 3. Data Preprocessing
- Outlier detection and treatment using IQR method
- Feature scaling using StandardScaler
- Filtering cancelled transactions
- Removing non-positive quantities and prices

### 4. Clustering methods

The offline builder fits K-means after a log transformation and standardization. It compares eligible cluster counts by silhouette score. The notebook also discusses hierarchical clustering and DBSCAN. Their metrics do not describe the hosted release.

## 📊 Customer segments

`retail.py` selects a cluster count using silhouette scores and assigns names from the cluster profiles. The current four groups are High-Value, At-Risk, Regular and Occasional. Never assume that a numeric cluster ID keeps the same meaning after a refit. The notebook explores additional methods. The deployed scorer uses K-means only.

## 🛠️ Technologies Used

| Category | Tools |
|----------|-------|
| **Language** | Python 3.8+ |
| **Web Framework** | Streamlit |
| **Data Processing** | Pandas, NumPy |
| **Visualization** | Matplotlib, Seaborn |
| **Machine Learning** | Scikit-learn |
| **Statistical Tests** | SciPy |
| **Notebook** | Jupyter |

## 📊 Visualizations Included

- 14+ exploratory charts including:
  - Unit price distributions
  - Top countries by revenue
  - Monthly revenue trends
  - Product popularity analysis
  - Day-of-week patterns
  - Customer segmentation scatter plots
  - Correlation heatmaps
  - Cluster analysis visualizations

## 🔍 Hypothesis Testing

The project includes statistical hypothesis testing:

1. **H0**: No significant difference in transaction values between UK and non-UK
   - **Test**: Independent T-test
   - **Result**: Significant difference exists (p < 0.05)

2. Additional hypothesis testing for:
   - Purchase pattern differences by region
   - Seasonal spending variations

## 🎯 Business Recommendations

1. **Segmented Marketing**: Create targeted campaigns for each segment
2. **Dynamic Pricing**: Implement segment-based pricing strategies
3. **Inventory Management**: Align stock levels with segment preferences
4. **Customer Service**: Allocate premium support to high-value segments
5. **Churn Prevention**: Proactive monitoring of at-risk customers
6. **Expansion Strategy**: Focus international growth on high-average-value countries

## 📝 Usage Examples

### In the Streamlit App

1. **Upload Data**: Click on the file uploader in the sidebar
2. **Explore Dashboard**: Navigate through different sections
3. **View Segments**: Check customer clustering results
4. **Get Recommendations**: Review business insights for each segment

### In Jupyter Notebook

Execute cells sequentially to:
- Load and clean data
- Perform EDA with visualizations
- Run statistical tests
- Apply clustering algorithms
- Generate insights

## ⚠️ Known Issues & Fixes

### Issue 1: Dataset Path Error
**Problem**: Original code referenced `/content/online_retail.csv` (Google Colab path)
**Solution**: Updated to check multiple common paths and provide helpful error messages

### Issue 2: Missing Saturday Data
**Problem**: Day-of-week analysis incomplete
**Solution**: Added 'Saturday' to day_order list for complete week analysis

## 🔒 Model persistence

The hosted service reads scaling parameters and cluster centers from `hosted/retail.sqlite`. Rebuild with `prepare_catalog.py` and rerun `check_catalog.py` for each input edition.

## 📊 Performance metrics

Report the input period, retained profile count, chosen cluster count and silhouette score from the same fit. Notebook scores can differ from the hosted snapshot.

## 🤝 Contributing

Contributions are welcome! To contribute:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/your-feature`)
3. Commit changes (`git commit -am 'Add your feature'`)
4. Push to branch (`git push origin feature/your-feature`)
5. Open a Pull Request

## 📄 License

This checkout has no standalone license file. Confirm reuse terms with the maintainer. The retail dataset has its own attribution and terms at the linked source.

## 🙏 Acknowledgments

- Dataset source: [UCI Machine Learning Repository](https://archive.ics.uci.edu/ml/datasets/online+retail)
- Built with [Streamlit](https://streamlit.io/)
- ML algorithms from [Scikit-learn](https://scikit-learn.org/)
- Visualizations with [Matplotlib](https://matplotlib.org/) and [Seaborn](https://seaborn.pydata.org/)

## 📧 Contact & Support

For questions or support, please:
- Open an issue on GitHub
- Check the documentation and comments in code
- Review the Jupyter notebook for detailed explanations

## 🗺️ Project Roadmap

- [x] Customer segmentation model
- [x] Streamlit web application
- [x] Exploratory data analysis
- [x] Hypothesis testing
- [ ] Advanced recommendation engine
- [x] Product recommendations by shared buyers
- [ ] Time-series forecasting
- [ ] Real-time dashboard
- [x] FastAPI deployment on Vercel

## Container release

Run `python fixture_catalog.py fixture.csv` in a fresh checkout. Install numpy, scipy, pandas, scikit-learn and the hosted requirements. Run `python prepare_catalog.py fixture.csv` then `docker compose up --build --wait` and `python smoke_catalog.py http://localhost:8000`. Stop with `docker compose down`.

Use an isolated production runner labelled private-ml for actual data. Set TRANSACTIONS to a protected CSV outside the checkout in the production environment. Build with `docker build --no-cache --secret id=transactions,src="$TRANSACTIONS" -t retail .`. Secret changes do not invalidate the cache. Publish Vercel first. The Pages client refreshes stale selections. The HTTP probe verifies the release digest using the Pages origin. Roll back the application and catalog together.

Push and pull requests run CI in GitHub Actions. To publish from the default branch, protect the production environment with reviewers, set VERCEL_TOKEN as a secret and VERCEL_ORG_ID and VERCEL_PROJECT_ID as environment variables, then manually dispatch Verify release. This builds a fresh allowlisted directory and checks Vercel preview health before production. Keep the client and SQLite catalog together. If a prediction or health probe fails, use Vercel rollback to restore the previous deployment.
