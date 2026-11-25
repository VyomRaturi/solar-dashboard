# ☀️ Solar Collector Performance Dashboard

An interactive performance analysis and monitoring dashboard for Solar Collectors (Circular vs. Flat designs), built with **Streamlit**, **Pandas**, and **Plotly**.

---

## 🚀 Features

- **Automated Data Ingestion**: Loads and parses multi-sheet Excel data (`FINAL_OPEN_LOOP_DATA_DASHBOARD.xlsx`) across months and flow rates.
- **Comparative Analysis**: Compares Circular vs. Flat solar collectors across key metrics:
  - Outlet Temperatures ($T_{out}$)
  - Temperature Differences ($\Delta T$)
  - Useful Heat Gain ($Q_u$)
  - Solar Fraction & Thermal Efficiency
  - Pressure Drop ($\Delta P$)
- **Interactive Visualizations**: Time-series plots, correlation heatmaps, and metric breakdowns powered by Plotly.
- **Custom Filtering**: Dynamic sidebar controls for flow rates (LPM) and aggregation modes (mean/sum).

---

## 📦 Project Structure

```
solar-dashboard/
├── FINAL_OPEN_LOOP_DATA_DASHBOARD.xlsx  # Dataset
├── secondDASHBOARD.py                   # Core Streamlit dashboard script
├── app.py                             # Streamlit Cloud entry point
├── requirements.txt                   # Python dependencies
├── .gitignore                         # Files ignored by git
└── README.md                          # Project documentation
```

---

## 🛠️ Local Setup

1. **Clone the repository**:
   ```bash
   git clone https://github.com/<your-username>/solar-dashboard.git
   cd solar-dashboard
   ```

2. **Create and activate a virtual environment**:
   ```bash
   # Windows
   python -m venv venv
   venv\Scripts\activate

   # macOS / Linux
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the dashboard**:
   ```bash
   streamlit run app.py
   ```

---

## 🌐 Free Cloud Deployment (Streamlit Community Cloud)

Since Streamlit apps require a running Python backend, the easiest and 100% free way to deploy is **Streamlit Community Cloud**:

1. Push this repository to your GitHub account (instructions below).
2. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub.
3. Click **"New app"**.
4. Select your repository: `<your-username>/solar-dashboard`.
5. Set Main file path: `app.py` (or `secondDASHBOARD.py`).
6. Click **Deploy!** Your app will be live with a shareable URL.
