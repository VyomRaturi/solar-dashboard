"""
☀️ Solar Collector Performance Dashboard  (Circular vs Flat collector, open-loop)
=================================================================================
Run with:   streamlit run app.py

Data      : FINAL_OPEN_LOOP_DATA_DASHBOARD.xlsx  (5 flow-rate sheets + Notes)
Libraries : streamlit, plotly, pandas, numpy, openpyxl, scikit-learn

Unit conventions used everywhere in this app
- Temperatures in °C, heat flux in W/m², Qu / input heat in W, pressure drop in Pa
- Efficiency and Solar fraction are shown in PERCENT (the workbook stores fractions)
"""
from __future__ import annotations

import datetime as dt
import io
import math
import re
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.preprocessing import StandardScaler

import ui_themes
from ui_themes import THEMES

# =============================================================================
# 0.  CONSTANTS
# =============================================================================
FILE_NAME = "FINAL_OPEN_LOOP_DATA_DASHBOARD.xlsx"
ROWS_PER_MONTH = 19                                   # 07:00 … 16:00, every 30 min
HIST_MONTHS = ["September", "October", "November"]
HIST_MONTH_NOS = [9, 10, 11]
CAL_MONTHS = ["January", "February", "March", "April", "May", "June", "July",
              "August", "September", "October", "November", "December"]

# Defaults – overwritten by whatever is found on the Notes sheet
DEFAULT_PARAMS = dict(cp=4180.0, area_circ=math.pi, area_flat=2.16,
                      t_target=60.0, k_circ=58350.0, k_flat=283250.0)

# Forecast & LPM regression settings
PHASE_MIN, PHASE_MAX = 5.5, 6.5   # seasonal peak must fall between mid-May and mid-June
ETA_MAX = 0.85                    # physical ceiling for collector efficiency
T_OUT_MAX = 95.0                  # open loop: water cannot exceed ~boiling
EXACT_EXCEL_LPMS = (0.5, 0.75, 1.0, 1.5, 2.0)

# ---- UI design --------------------------------------------------------------------------------
DEFAULT_DESIGN = 3            # 1 Daylight · 2 Sunrise · 3 Editorial · 4 Aurora Glass · 5 Eco Fresh
SHOW_DESIGN_SWITCHER = False  # set False once you have picked your favourite design

CIRC_COLOR, FLAT_COLOR = "#EF553B", "#636EFA"
TIN_COLOR, AMB_COLOR, FLUX_COLOR = "#00CC96", "#FFA15A", "#AB63FA"
CIRC_DARK, FLAT_DARK = "#B22222", "#1F2FB5"
PALETTE = px.colors.qualitative.Plotly + px.colors.qualitative.D3
THEME: dict = THEMES[DEFAULT_DESIGN]


def apply_theme(n: int) -> None:
    """Point every colour constant used by the charts at the chosen design."""
    global THEME, CIRC_COLOR, FLAT_COLOR, TIN_COLOR, AMB_COLOR, FLUX_COLOR, CIRC_DARK, FLAT_DARK, PALETTE
    THEME = THEMES[n]
    CIRC_COLOR, FLAT_COLOR = THEME["circ"], THEME["flat"]
    TIN_COLOR, AMB_COLOR, FLUX_COLOR = THEME["tin"], THEME["amb"], THEME["flux"]
    CIRC_DARK, FLAT_DARK = ui_themes.darker(CIRC_COLOR), ui_themes.darker(FLAT_COLOR)
    PALETTE = ui_themes.palette(THEME)


COLLECTORS = ("Circular", "Flat")
PERF_BASES = ["TempDiff", "Qu_W", "InputHeat", "Efficiency", "SolarFraction", "PressureDrop"]

CHART_TYPES = ["Smooth Line", "Line + Markers", "Grouped Bar", "Scatter"]
AGG_X = {"Time", "Hour", "Month", "Month_No", "Months_Ahead"}   # x columns that get aggregated

# Independent variables for X-axis dropdown
INDEPENDENT_X_COLS = [
    "Time",
    "Month",
    "Hour",
    "LPM",
    "Mass_Flow",
    "Tambient",
    "Tin",
    "Heat_Flux",
    "Months_Ahead",
]

# Dependent variables (+ Heat_Flux) for Y-axis dropdown
DEPENDENT_Y_COLS = (
    ["Heat_Flux"]
    + [
        f"{b}_{c}" if b != "Tout" else f"Tout_{c}"
        for c in COLLECTORS
        for b in ["Tout"] + PERF_BASES
    ]
)


def _build_labels() -> dict:
    lab = {
        "Time": "Time (hh:mm)", "Hour": "Hour of day (h)", "Month": "Month",
        "Month_No": "Calendar month no.", "Months_Ahead": "Months ahead (n)",
        "LPM": "Flow rate (LPM)", "Mass_Flow": "Mass flow (kg/s)",
        "Tambient": "Ambient temp (°C)", "Tin": "Inlet temp Tin (°C)",
        "Heat_Flux": "Heat flux (W/m²)",
    }
    for c in COLLECTORS:
        lab.update({
            f"Tout_{c}": f"Tout – {c} (°C)",
            f"TempDiff_{c}": f"ΔT – {c} (°C)",
            f"Qu_W_{c}": f"Useful heat Qu – {c} (W)",
            f"InputHeat_{c}": f"Input heat – {c} (W)",
            f"Efficiency_{c}": f"Efficiency – {c} (%)",
            f"SolarFraction_{c}": f"Solar fraction – {c} (%)",
            f"PressureDrop_{c}": f"Pressure drop – {c} (Pa)",
        })
    return lab


LABELS = _build_labels()
TABLE_ORDER = (["Flow_Rate", "LPM", "Data_Source", "Month", "Month_No", "Months_Ahead", "Time", "Hour",
                "Mass_Flow", "Tambient", "Tin", "Heat_Flux"]
               + [f"{b}_{c}" if b != "Tout" else f"Tout_{c}"
                  for c in COLLECTORS for b in ["Tout"] + PERF_BASES])


def lab(col: str) -> str:
    return LABELS.get(col, col)


def format_lpm_label(lpm: float) -> str:
    return f"{lpm:.2f} lpm".rstrip("0").rstrip(".") if "." in f"{lpm:.2f}" else f"{lpm} lpm"


def clean_lpm_str(lpm: float) -> str:
    val = round(float(lpm), 3)
    if val.is_integer():
        return f"{int(val)} lpm"
    return f"{val:g} lpm"


# =============================================================================
# 1.  DATA LOADING
# =============================================================================
def find_local_file() -> Path | None:
    """Look for the workbook next to app.py, in the working directory, then ~/Downloads."""
    try:
        here = Path(__file__).resolve().parent
    except NameError:
        here = Path.cwd()
    dirs = [here, Path.cwd(), Path.home() / "Downloads"]
    for d in dirs:
        p = d / FILE_NAME
        if p.is_file():
            return p
    for d in dirs:
        if d.is_dir():
            for p in sorted(d.glob("FINAL_OPEN_LOOP*.xls*")):
                return p
    return None


def _norm(h) -> str:
    return re.sub(r"\s+", " ", str(h)).strip().lower()


def _std_name(col) -> str | None:
    """Map a raw header to a standard column name."""
    raw = str(col)
    is_second_block = bool(re.search(r"\.1$", raw))
    n = _norm(re.sub(r"\.\d+$", "", raw))
    simple = [("mass flow", "Mass_Flow"), ("time", "Time"), ("tambient", "Tambient"),
              ("heat flux", "Heat_Flux")]
    if n == "tin":
        return "Tin"
    for key, new in simple:
        if n.startswith(key):
            return new
    if n.startswith("tout"):
        return "Tout_Flat" if "flat" in n else "Tout_Circular"
    perf = [("temp diff", "TempDiff"), ("qu", "Qu_W"), ("input heat", "InputHeat"),
            ("efficiency", "Efficiency"), ("solar fraction", "SolarFraction"),
            ("pressure", "PressureDrop")]
    for key, base in perf:
        if n.startswith(key):
            return f"{base}_{'Flat' if is_second_block else 'Circular'}"
    return None


def _to_time(v) -> dt.time | None:
    if v is None:
        return None
    if isinstance(v, (float, int, np.floating, np.integer)) and not isinstance(v, bool):
        if pd.isna(v):
            return None
        secs = int(round((float(v) % 1.0) * 86400))
        return dt.time((secs // 3600) % 24, (secs % 3600) // 60)
    if isinstance(v, dt.datetime):
        return v.time()
    if isinstance(v, dt.time):
        return v
    try:
        return pd.to_datetime(str(v)).time()
    except Exception:
        return None


def _month_index(times: list[dt.time]) -> np.ndarray:
    """Month number 0,1,2 … – a new month starts whenever the clock time resets."""
    mins = [t.hour * 60 + t.minute for t in times]
    idx, cur = [], 0
    for i, m in enumerate(mins):
        if i > 0 and m <= mins[i - 1]:
            cur += 1
        idx.append(cur)
    idx = np.array(idx)
    if idx.max() + 1 != len(HIST_MONTHS):
        idx = np.minimum(np.arange(len(times)) // ROWS_PER_MONTH, len(HIST_MONTHS) - 1)
    return idx


def vogel_viscosity(t_c):
    """Dynamic viscosity of water (Pa·s) – reproduces the Notes-sheet pressure-drop column."""
    return 2.414e-5 * 10 ** (247.8 / (np.asarray(t_c, float) + 273.15 - 140.0))


def add_derived(df: pd.DataFrame, p: dict, overwrite: bool) -> pd.DataFrame:
    """Qu, input heat, efficiency, solar fraction and pressure drop using Notes-sheet equations."""
    df = df.copy()
    for coll, area, k in (("Circular", p["area_circ"], p["k_circ"]),
                          ("Flat", p["area_flat"], p["k_flat"])):
        tout = df[f"Tout_{coll}"]
        dtemp = tout - df["Tin"]
        qu = df["Mass_Flow"] * p["cp"] * dtemp
        inp = df["Heat_Flux"] * area
        denom = (p["t_target"] - df["Tin"]).where(lambda s: s > 0)
        calc = {
            f"TempDiff_{coll}": dtemp,
            f"Qu_W_{coll}": qu,
            f"InputHeat_{coll}": inp,
            f"Efficiency_{coll}": (qu / inp.where(inp > 0) * 100.0).fillna(0.0),
            f"SolarFraction_{coll}": (dtemp / denom).clip(lower=0.0, upper=1.0) * 100.0,
            f"PressureDrop_{coll}": k * df["Mass_Flow"] * vogel_viscosity((df["Tin"] + tout) / 2.0),
        }
        for col, series in calc.items():
            if overwrite or col not in df.columns:
                df[col] = series
            else:
                df[col] = df[col].fillna(series)
    return df


def parse_notes(raw: pd.DataFrame):
    params = dict(DEFAULT_PARAMS)
    rows, text = [], []
    for _, r in raw.iterrows():
        a = r.iloc[0]
        b = r.iloc[1] if len(r) > 1 else np.nan
        c = r.iloc[2] if len(r) > 2 else ""
        if isinstance(a, str) and isinstance(b, (int, float, np.number)) and pd.notna(b):
            rows.append({"Parameter": a, "Value": float(b), "Meaning": c if isinstance(c, str) else ""})
            k = a.lower()
            if k.startswith("cp"):
                params["cp"] = float(b)
            elif "circular area" in k:
                params["area_circ"] = float(b)
            elif "flat area" in k:
                params["area_flat"] = float(b)
            elif "target" in k:
                params["t_target"] = float(b)
            elif k.startswith("k circ"):
                params["k_circ"] = float(b)
            elif k.startswith("k flat"):
                params["k_flat"] = float(b)
        elif isinstance(a, str) and (pd.isna(b) or b == "") and a.strip():
            text.append(a.strip())
    return params, pd.DataFrame(rows), text


@st.cache_data(show_spinner="Reading workbook …")
def load_data(data: bytes):
    xf = pd.ExcelFile(io.BytesIO(data), engine="openpyxl")
    notes_sheet = next((s for s in xf.sheet_names if s.strip().lower() == "notes"), None)
    if notes_sheet:
        params, notes_tbl, notes_text = parse_notes(xf.parse(notes_sheet, header=None))
    else:
        params, notes_tbl, notes_text = dict(DEFAULT_PARAMS), pd.DataFrame(), []

    frames = []
    for sheet in xf.sheet_names:
        m = re.match(r"^\s*([\d.]+)\s*lpm\s*$", sheet, flags=re.I)
        if not m:
            continue
        lpm = float(m.group(1))
        raw = xf.parse(sheet, header=0)
        mapping = {c: _std_name(c) for c in raw.columns}
        mapping = {c: n for c, n in mapping.items() if n}
        d = raw[list(mapping)].rename(columns=mapping)
        d = d.loc[:, ~d.columns.duplicated()]
        missing = {"Time", "Tambient", "Tin", "Heat_Flux", "Tout_Circular", "Tout_Flat"} - set(d.columns)
        if missing:
            raise ValueError(f"Sheet '{sheet}' is missing columns: {sorted(missing)}")
        t_obj = d["Time"].map(_to_time)
        d = d[t_obj.notna()].copy()
        t_obj = t_obj[t_obj.notna()]
        d["Time"] = t_obj.map(lambda t: t.strftime("%H:%M"))
        d["Hour"] = t_obj.map(lambda t: t.hour + t.minute / 60.0)
        midx = _month_index(list(t_obj))
        d["Month"] = [HIST_MONTHS[i] for i in midx]
        d["Month_No"] = [HIST_MONTH_NOS[i] for i in midx]
        for c in d.columns:
            if c not in ("Time", "Month"):
                d[c] = pd.to_numeric(d[c], errors="coerce")
        d["Flow_Rate"] = clean_lpm_str(lpm)
        d["LPM"] = lpm
        d["Data_Source"] = "Excel (Measured)"
        if "Mass_Flow" not in d.columns:
            d["Mass_Flow"] = np.nan
        d["Mass_Flow"] = d["Mass_Flow"].fillna(lpm / 60.0)
        frames.append(d)
    if not frames:
        raise ValueError("No flow-rate sheets (e.g. '0.5 lpm') were found in the workbook.")

    df = pd.concat(frames, ignore_index=True)
    for coll in COLLECTORS:
        for base in ("Efficiency", "SolarFraction"):
            if f"{base}_{coll}" in df.columns:
                df[f"{base}_{coll}"] *= 100.0
    df = add_derived(df, params, overwrite=False)
    df = df.sort_values(["LPM", "Month_No", "Hour"]).reset_index(drop=True)
    df = df.reindex(columns=[c for c in TABLE_ORDER if c in df.columns])
    return df, notes_tbl, notes_text, params


# =============================================================================
# 2.  CONTINUOUS LPM REGRESSION & SEASONAL FORECAST MODEL
# =============================================================================
class ContinuousLPMRegressor:
    """
    Regression model trained across all 5 Excel flow-rate sheets (0.5 to 2.0 LPM)
    to generate synthetic collector performance rows for ANY arbitrary flow rate
    in [0.00, 2.50] LPM that is not present in the Excel workbook.
    """

    def __init__(self, hist: pd.DataFrame, params: dict):
        self.p = params
        self.hist = hist
        self.slots = sorted(hist["Hour"].unique())
        self.slot_map = {h: i for i, h in enumerate(self.slots)}

        # Base weather template averaged across flow rates per (Month_No, Time)
        group_cols = ["Month", "Month_No", "Time", "Hour"]
        if "Months_Ahead" in hist.columns:
            group_cols.append("Months_Ahead")
        self.weather_template = (
            hist.groupby(group_cols, as_index=False)[["Tambient", "Tin", "Heat_Flux"]]
            .mean()
            .sort_values(["Month_No", "Hour"])
            .reset_index(drop=True)
        )

        # Fit Ridge regression for Tout_Circular & Tout_Flat using nonlinear flow-rate basis
        X = self._features(hist)
        self.scaler = StandardScaler().fit(X)
        Xs = self.scaler.transform(X)
        self.reg_circ = Ridge(alpha=1.0).fit(Xs, hist["Tout_Circular"].values)
        self.reg_flat = Ridge(alpha=1.0).fit(Xs, hist["Tout_Flat"].values)

    def _features(self, d: pd.DataFrame) -> np.ndarray:
        m = d["Mass_Flow"].to_numpy(dtype=float)
        slot_idx = d["Hour"].map(self.slot_map).fillna(0).to_numpy(dtype=float)
        n_slots = max(1, len(self.slots))
        inv_m = 1.0 / (m + 0.005)
        return np.column_stack([
            m,
            m ** 2,
            inv_m,
            d["Tambient"].to_numpy(dtype=float),
            d["Tin"].to_numpy(dtype=float),
            d["Heat_Flux"].to_numpy(dtype=float),
            d["Heat_Flux"].to_numpy(dtype=float) * inv_m,
            np.sin(2.0 * np.pi * slot_idx / n_slots),
            np.cos(2.0 * np.pi * slot_idx / n_slots),
        ])

    def predict_for_lpm(self, lpm: float, weather_df: pd.DataFrame | None = None) -> pd.DataFrame:
        """Return exact Excel rows if lpm matches a sheet; otherwise synthesize via regression."""
        lpm_val = round(float(lpm), 4)
        base_weather = self.weather_template if weather_df is None else weather_df

        # Check if exact Excel sheet exists (only when using historical weather)
        if weather_df is None:
            for exact in EXACT_EXCEL_LPMS:
                if abs(lpm_val - exact) < 1e-4:
                    sub = self.hist[np.isclose(self.hist["LPM"], exact, atol=1e-4)].copy()
                    sub["Data_Source"] = "Excel (Measured)"
                    return sub

        d = base_weather.copy()
        d["LPM"] = lpm_val
        d["Flow_Rate"] = clean_lpm_str(lpm_val)
        d["Mass_Flow"] = lpm_val / 60.0
        d["Data_Source"] = "Regression (Predicted)"

        Xp = self.scaler.transform(self._features(d))
        tout_c = self.reg_circ.predict(Xp)
        tout_f = self.reg_flat.predict(Xp)

        # Apply physical bounds: outlet >= inlet and <= 95 °C (open-loop boiling ceiling)
        tin = d["Tin"].to_numpy(dtype=float)
        d["Tout_Circular"] = np.clip(tout_c, tin, T_OUT_MAX)
        d["Tout_Flat"] = np.clip(tout_f, tin, T_OUT_MAX)

        d = add_derived(d, self.p, overwrite=True)
        return d.reindex(columns=[c for c in TABLE_ORDER if c in d.columns])


@st.cache_resource(show_spinner="Fitting continuous LPM regression model …")
def get_lpm_regressor(hist: pd.DataFrame, params: dict) -> ContinuousLPMRegressor:
    return ContinuousLPMRegressor(hist, params)


def build_dataset_for_lpms(
    hist: pd.DataFrame,
    params: dict,
    target_lpms: list[float],
    weather_df: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Assemble dataset for one or many LPMs (combining exact Excel rows & regression predictions)."""
    reg = get_lpm_regressor(hist, params)
    unique_lpms = sorted({round(float(x), 4) for x in target_lpms})
    if not unique_lpms:
        return pd.DataFrame(columns=[c for c in TABLE_ORDER if c in hist.columns])
    parts = [reg.predict_for_lpm(val, weather_df=weather_df) for val in unique_lpms]
    out = pd.concat(parts, ignore_index=True)
    sort_keys = [c for c in ("Months_Ahead", "LPM", "Month_No", "Hour") if c in out.columns]
    return out.sort_values(sort_keys).reset_index(drop=True)


def _cos_feat(t, phase) -> np.ndarray:
    return np.cos(2 * np.pi * (np.asarray(t, float) - phase) / 12.0)[:, None]


def fit_seasonal(t_hist, Y):
    """Fit y(t) = a + A·cos(2π(t − φ)/12) by linear regression (sklearn)."""
    t = np.asarray(t_hist, float)
    Y = np.asarray(Y, float)
    if Y.ndim == 1:
        Y = Y[:, None]
    best = None
    for ph in np.arange(PHASE_MIN, PHASE_MAX + 1e-9, 0.05):
        X = _cos_feat(t, ph)
        lr = LinearRegression().fit(X, Y)
        sse = float(((lr.predict(X) - Y) ** 2).sum())
        if best is None or sse < best[0] - 1e-12:
            best = (sse, ph, np.atleast_1d(lr.intercept_).copy(), lr.coef_.reshape(-1).copy())
    return best[1], best[2], best[3]


def season(t, phase, a, A):
    return a + A * np.cos(2 * np.pi * (t - phase) / 12.0)


class SolarForecaster:
    """Seasonal weather + Hottel-Whillier / continuous LPM forecaster for months +1..+H."""

    def __init__(self, hist: pd.DataFrame, params: dict):
        self.p = params
        self.hist = hist
        self.t_hist = sorted(hist["Month_No"].unique())
        self.t_last = max(self.t_hist)
        self.slots = hist[["Time", "Hour"]].drop_duplicates().sort_values("Hour")["Time"].tolist()
        self.hours = dict(zip(hist["Time"], hist["Hour"]))
        self.lpm_reg = get_lpm_regressor(hist, params)

        w = hist.groupby(["Month_No", "Time"])[["Tambient", "Tin", "Heat_Flux"]].mean()

        def mat(col):
            M = w[col].unstack("Time").reindex(index=self.t_hist, columns=self.slots)
            return M.fillna(M.mean())

        self.fit_rows = []
        self.temp = {}
        for col in ("Tambient", "Tin"):
            M = mat(col)
            monthly = M.mean(axis=1)
            ph, a, A = fit_seasonal(self.t_hist, monthly.values)
            diurnal = M.sub(monthly, axis=0).mean(axis=0).values
            fitted = season(np.array(self.t_hist, float), ph, a[0], A[0])
            rmse = float(np.sqrt(np.mean((fitted - monthly.values) ** 2)))
            self.temp[col] = (ph, a[0], A[0], diurnal)
            self.fit_rows.append({"Variable": col, "Seasonal mean (a)": a[0], "Amplitude (A)": A[0],
                                  "Peak month (φ)": ph, "Train RMSE of monthly mean": rmse})

        M = mat("Heat_Flux")
        ph, a, A = fit_seasonal(self.t_hist, M.values)
        self.flux = (ph, a, A)
        fitted = np.vstack([season(t, ph, a, A) for t in self.t_hist])
        self.fit_rows.append({"Variable": "Heat_Flux (per slot)", "Seasonal mean (a)": float(a.mean()),
                              "Amplitude (A)": float(A.mean()), "Peak month (φ)": ph,
                              "Train RMSE of monthly mean": float(np.sqrt(np.mean((fitted - M.values) ** 2)))})

    def weather(self, t_abs: float) -> pd.DataFrame:
        out = {}
        for col in ("Tambient", "Tin"):
            ph, a, A, diurnal = self.temp[col]
            out[col] = season(t_abs, ph, a, A) + diurnal
        ph, a, A = self.flux
        out["Heat_Flux"] = np.maximum(season(t_abs, ph, a, A), 0.0)
        w = pd.DataFrame(out)
        w.insert(0, "Time", self.slots)
        w.insert(1, "Hour", [self.hours[s] for s in self.slots])
        return w

    def seasonal_curve(self) -> pd.DataFrame:
        rows = []
        for m in range(1, 13):
            w = self.weather(m)
            rows.append({"Month_No": m, "Month": CAL_MONTHS[m - 1][:3],
                         "Tambient": w["Tambient"].mean(), "Tin": w["Tin"].mean(),
                         "Heat_Flux": w["Heat_Flux"].mean()})
        return pd.DataFrame(rows)

    def predict_month_for_lpms(self, n: int, target_lpms: list[float]) -> pd.DataFrame:
        t_abs = self.t_last + n
        cal = (t_abs - 1) % 12 + 1
        w = self.weather(t_abs)
        w["Month"] = f"{CAL_MONTHS[cal - 1]} (+{n})"
        w["Month_No"] = cal
        w["Months_Ahead"] = n
        parts = [self.lpm_reg.predict_for_lpm(val, weather_df=w) for val in sorted(set(target_lpms))]
        df = pd.concat(parts, ignore_index=True)
        df["Data_Source"] = "Forecast + Regression"
        return df.reindex(columns=[c for c in TABLE_ORDER if c in df.columns])


@st.cache_data(show_spinner="Training forecast model …")
def run_forecast(hist: pd.DataFrame, params: dict, horizon: int, target_lpms: tuple[float, ...]):
    model = SolarForecaster(hist, params)
    fc = pd.concat([model.predict_month_for_lpms(n, list(target_lpms)) for n in range(1, horizon + 1)],
                   ignore_index=True)
    fc = fc.sort_values(["Months_Ahead", "LPM", "Hour"]).reset_index(drop=True)
    diag = {"weather": pd.DataFrame(model.fit_rows), "curve": model.seasonal_curve()}
    return fc, diag


# =============================================================================
# 3.  CHART HELPERS
# =============================================================================
_NEW_ST = tuple(int(x) for x in re.findall(r"\d+", st.__version__)[:2]) >= (1, 50)


def show_fig(fig: go.Figure, key: str):
    ui_themes.plotly_style(fig, THEME)
    if _NEW_ST:
        st.plotly_chart(fig, width="stretch", key=key, theme=None)
    else:
        st.plotly_chart(fig, use_container_width=True, key=key, theme=None)


def show_df(df: pd.DataFrame, **kw):
    if _NEW_ST:
        st.dataframe(df, width="stretch", hide_index=True, **kw)
    else:
        st.dataframe(df, use_container_width=True, hide_index=True, **kw)


def _style(fig: go.Figure, title: str, ytitle: str, xtitle: str, order=None, height=390):
    fig.update_layout(title=dict(text=title, font=dict(size=15)), hovermode="x unified",
                      height=height, margin=dict(l=8, r=8, t=55, b=8),
                      legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="right", x=1),
                      xaxis_title=None, yaxis_title=ytitle)
    if order is not None:
        fig.update_xaxes(type="category", categoryorder="array", categoryarray=order, tickangle=-90)
    return fig


def standard_figures(df: pd.DataFrame, xcol: str, agg: str, sort_col: str) -> list[tuple[str, go.Figure]]:
    """Six standard interactive charts."""
    cols = ["Tambient", "Tin", "Heat_Flux", "Tout_Circular", "Tout_Flat", "Qu_W_Circular", "Qu_W_Flat",
            "Efficiency_Circular", "Efficiency_Flat", "PressureDrop_Circular", "PressureDrop_Flat"]
    d = df.sort_values([sort_col, "Hour"] if xcol == "Month" else ["Hour"])
    g = d.groupby(xcol, sort=False)[cols].agg("sum" if agg == "Sum" else "mean").reset_index()
    x, order = g[xcol].tolist(), g[xcol].tolist()
    xt = "Time (hh:mm)" if xcol == "Time" else "Predicted month"
    w = "Sum" if agg == "Sum" else "Mean"
    figs = []

    f = go.Figure(go.Scatter(x=x, y=g["Tambient"], mode="lines+markers", name="Ambient",
                             line=dict(color=AMB_COLOR, width=3)))
    figs.append(("amb", _style(f, f"Ambient Temperature vs {xt} ({w})", "Temperature (°C)", xt, order)))

    f = go.Figure(go.Scatter(x=x, y=g["Heat_Flux"], mode="lines+markers", name="Heat flux",
                             line=dict(color=FLUX_COLOR, width=3), fill="tozeroy",
                             fillcolor="rgba(171,99,250,0.12)"))
    figs.append(("flux", _style(f, f"Heat Flux vs {xt} ({w})", "Heat flux (W/m²)", xt, order)))

    f = go.Figure([go.Bar(x=x, y=g["PressureDrop_Circular"], name="Circular", marker_color=CIRC_COLOR),
                   go.Bar(x=x, y=g["PressureDrop_Flat"], name="Flat", marker_color=FLAT_COLOR)])
    f.update_layout(barmode="group")
    figs.append(("dp", _style(f, f"Pressure Drop vs {xt} ({w})", "Pressure drop (Pa)", xt, order)))

    f = go.Figure([
        go.Scatter(x=x, y=g["Tout_Circular"], mode="lines+markers", name="Tout Circular", line=dict(color=CIRC_COLOR, width=3)),
        go.Scatter(x=x, y=g["Tin"], mode="lines+markers", name="Tin", line=dict(color=TIN_COLOR, width=3, dash="dot")),
        go.Scatter(x=x, y=g["Tout_Flat"], mode="lines+markers", name="Tout Flat", line=dict(color=FLAT_COLOR, width=3)),
    ])
    figs.append(("temps", _style(f, f"Tout (Circular), Tin, Tout (Flat) vs {xt} ({w})", "Temperature (°C)", xt, order)))

    f = go.Figure([
        go.Scatter(x=x, y=g["Efficiency_Circular"], mode="lines+markers", name="Circular", line=dict(color=CIRC_COLOR, width=3)),
        go.Scatter(x=x, y=g["Efficiency_Flat"], mode="lines+markers", name="Flat", line=dict(color=FLAT_COLOR, width=3)),
    ])
    figs.append(("eff", _style(f, f"Thermal Efficiency vs {xt} ({w})", "Efficiency (%)", xt, order)))

    f = make_subplots(specs=[[{"secondary_y": True}]])
    f.add_trace(go.Bar(x=x, y=g["Qu_W_Circular"], name="Qu Circular (W)", marker_color=CIRC_COLOR, opacity=0.85), secondary_y=False)
    f.add_trace(go.Bar(x=x, y=g["Qu_W_Flat"], name="Qu Flat (W)", marker_color=FLAT_COLOR, opacity=0.85), secondary_y=False)
    f.add_trace(go.Scatter(x=x, y=g["Efficiency_Circular"], mode="lines+markers", name="Eff Circular (%)",
                           line=dict(color=CIRC_DARK, width=3, dash="dash")), secondary_y=True)
    f.add_trace(go.Scatter(x=x, y=g["Efficiency_Flat"], mode="lines+markers", name="Eff Flat (%)",
                           line=dict(color=FLAT_DARK, width=3, dash="dash")), secondary_y=True)
    f.update_layout(barmode="group")
    _style(f, f"Useful Heat (bars) & Efficiency (lines) vs {xt} ({w})", "Useful heat Qu (W)", xt, order)
    f.update_yaxes(title_text="Useful heat Qu (W)", secondary_y=False)
    f.update_yaxes(title_text="Efficiency (%)", secondary_y=True, showgrid=False)
    figs.append(("combo", f))
    return figs


def build_custom_figure(d: pd.DataFrame, ctype: str, xs: list[str], ys: list[str], agg: str, normalize: bool, sort_col: str):
    nx = len(xs)
    ncols = 1 if nx == 1 else 2
    nrows = math.ceil(nx / ncols)
    fig = make_subplots(rows=nrows, cols=ncols, subplot_titles=[lab(x) for x in xs] if nx > 1 else None,
                        horizontal_spacing=0.08, vertical_spacing=0.16 if nrows > 1 else 0.1)
    lpm_order = d[["Flow_Rate", "LPM"]].drop_duplicates().sort_values("LPM")["Flow_Rate"].tolist()
    colour = {}
    for fl in lpm_order:
        for y in ys:
            colour[(fl, y)] = PALETTE[len(colour) % len(PALETTE)]

    for p, xcol in enumerate(xs):
        r, c = p // ncols + 1, p % ncols + 1
        y_here = [y for y in ys if y != xcol]
        if not y_here:
            continue
        if xcol in AGG_X:
            dd = d.sort_values(["LPM", sort_col, "Hour"])
            g = (dd.groupby(["Flow_Rate", xcol], sort=False)[y_here]
                 .agg("sum" if agg == "Sum" else "mean").reset_index())
        elif xcol in ("LPM", "Mass_Flow"):
            dd = d.sort_values(["LPM", sort_col, "Hour"])
            g = (dd.groupby(["Flow_Rate", xcol], sort=False)[y_here]
                 .agg("sum" if agg == "Sum" else "mean").reset_index())
        else:
            g = d.sort_values(["LPM", xcol])[["Flow_Rate", xcol] + y_here]

        # If X is LPM or Mass_Flow, connect across flow rates as a single curve per Y variable
        if xcol in ("LPM", "Mass_Flow"):
            g_sorted = g.sort_values(xcol)
            for idx_y, y in enumerate(y_here):
                yv = g_sorted[y].astype(float)
                if normalize:
                    rng = yv.max() - yv.min()
                    yv = (yv - yv.min()) / rng if rng > 0 else yv * 0
                name = lab(y)
                col = PALETTE[idx_y % len(PALETTE)]
                kw = dict(x=g_sorted[xcol], y=yv, name=name, legendgroup=name, showlegend=(p == 0))
                if ctype == "Grouped Bar":
                    tr = go.Bar(marker_color=col, **kw)
                elif ctype == "Scatter":
                    tr = go.Scatter(mode="markers", marker=dict(color=col, size=9, opacity=0.85), **kw)
                elif ctype == "Line + Markers":
                    tr = go.Scatter(mode="lines+markers", line=dict(color=col, width=2.5), **kw)
                else:
                    tr = go.Scatter(mode="lines", line=dict(color=col, width=3, shape="spline", smoothing=1.0), **kw)
                fig.add_trace(tr, row=r, col=c)
        else:
            for fl in lpm_order:
                sub = g[g["Flow_Rate"] == fl]
                for y in y_here:
                    yv = sub[y].astype(float)
                    if normalize:
                        rng = yv.max() - yv.min()
                        yv = (yv - yv.min()) / rng if rng > 0 else yv * 0
                    name = lab(y) + (f" · {fl}" if len(lpm_order) > 1 else "")
                    kw = dict(x=sub[xcol], y=yv, name=name, legendgroup=name, showlegend=(p == 0))
                    col = colour[(fl, y)]
                    if ctype == "Grouped Bar":
                        tr = go.Bar(marker_color=col, **kw)
                    elif ctype == "Scatter":
                        tr = go.Scatter(mode="markers", marker=dict(color=col, size=9, opacity=0.85), **kw)
                    elif ctype == "Line + Markers":
                        tr = go.Scatter(mode="lines+markers", line=dict(color=col, width=2.5), **kw)
                    else:
                        tr = go.Scatter(mode="lines", line=dict(color=col, width=3, shape="spline", smoothing=1.0), **kw)
                    fig.add_trace(tr, row=r, col=c)

        fig.update_xaxes(title_text=lab(xcol), row=r, col=c)
        if xcol in ("Time", "Month"):
            fig.update_xaxes(type="category", categoryorder="array",
                             categoryarray=g[xcol].drop_duplicates().tolist(), row=r, col=c)
        ytitle = "Normalised value (0–1)" if normalize else (lab(y_here[0]) if len(ys) == 1 else "Value")
        fig.update_yaxes(title_text=ytitle, row=r, col=c)

    fig.update_layout(barmode="group", height=max(430, 400 * nrows),
                      hovermode="closest" if ctype == "Scatter" else "x unified",
                      margin=dict(l=8, r=8, t=60, b=8),
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0))
    return fig


# =============================================================================
# 4.  UI BUILDING BLOCKS
# =============================================================================


def _card(title: str, big: str, sub: str, accent: str, icon: str = "") -> str:
    return (f'<div class="kpi" style="--kc:{accent}"><div class="kpi-top"><span class="kpi-ico">{icon}</span>'
            f'<span class="kpi-t">{title}</span></div><div class="kpi-v">{big}</div><div class="kpi-s">{sub}</div></div>')


def kpi_cards(df: pd.DataFrame):
    ic, iff = df["Tout_Circular"].idxmax(), df["Tout_Flat"].idxmax()
    rc, rf = df.loc[ic], df.loc[iff]
    pair = lambda a, b, fmt: (f'<span style="color:{CIRC_COLOR}">{a:{fmt}}</span><small>vs</small>'
                              f'<span style="color:{FLAT_COLOR}">{b:{fmt}}</span>')
    m = df.mean(numeric_only=True)
    cards = [
        _card("Peak Outlet Temp – Circular", f"{rc['Tout_Circular']:.1f} °C",
              f"{rc['Time']} · {rc['Flow_Rate']} · {str(rc['Month']).split(' ')[0]}", CIRC_COLOR, "🌡️"),
        _card("Peak Outlet Temp – Flat", f"{rf['Tout_Flat']:.1f} °C",
              f"{rf['Time']} · {rf['Flow_Rate']} · {str(rf['Month']).split(' ')[0]}", FLAT_COLOR, "🌡️"),
        _card("Avg Thermal Efficiency", pair(m["Efficiency_Circular"], m["Efficiency_Flat"], ".1f") + " %",
              "Circular vs Flat", TIN_COLOR, "⚡"),
        _card("Avg Useful Heat", pair(m["Qu_W_Circular"], m["Qu_W_Flat"], ".0f") + " W",
              "Circular vs Flat", AMB_COLOR, "☀️"),
        _card("Avg Pressure Drop", pair(m["PressureDrop_Circular"], m["PressureDrop_Flat"], ".2f") + " Pa",
              "Circular vs Flat", FLUX_COLOR, "💧"),
    ]
    for col, html in zip(st.columns(5), cards):
        col.markdown(html, unsafe_allow_html=True)


def _custom_builder_inner(
    df_scope: pd.DataFrame,
    hist: pd.DataFrame,
    params: dict,
    sidebar_lpms: list[float],
    prefix: str,
    agg: str,
    sort_col: str,
    weather_override: pd.DataFrame | None = None,
):
    c_type, c_norm, c_lpm = st.columns([1, 0.8, 1.8])
    ctype = c_type.selectbox("Chart type", CHART_TYPES, key=f"{prefix}_bt")
    normalize = c_norm.toggle("Normalise 0–1", key=f"{prefix}_bn")
    sweep_str = c_lpm.text_input(
        "Flow rates to plot (optional)", value="", placeholder="Leave empty to use the sidebar · or e.g. 0.5, 1, 1.5",
        help="Any values between 0 and 2.5 LPM. Values without a measured sheet are predicted by regression.",
        key=f"{prefix}_custom_lpm_text")
    parsed = []
    for tok in sweep_str.split(","):
        try:
            v = float(tok.strip())
            if 0.0 <= v <= 2.5:
                parsed.append(round(v, 4))
        except ValueError:
            pass
    local_lpms = sorted(set(parsed)) if parsed else list(sidebar_lpms)

    x_opts = [c for c in INDEPENDENT_X_COLS if c in df_scope.columns]
    y_opts = [c for c in DEPENDENT_Y_COLS if c in df_scope.columns]

    c4, c5 = st.columns(2)
    xs = c4.multiselect(
        "X-axis",
        x_opts,
        default=["Time"],
        format_func=lab,
        key=f"{prefix}_bx",
    )
    ys = c5.multiselect(
        "Y-axis (one or more)",
        y_opts,
        default=["Tout_Circular", "Tout_Flat"],
        format_func=lab,
        key=f"{prefix}_by",
    )

    if not (local_lpms and xs and ys):
        st.info("Pick at least one X variable and one Y variable.")
        return

    # Build data for local_lpms using exact Excel rows or regression interpolation/extrapolation
    if weather_override is not None:
        reg = get_lpm_regressor(hist, params)
        d_plot = pd.concat(
            [reg.predict_for_lpm(v, weather_df=weather_override) for v in local_lpms],
            ignore_index=True,
        )
    else:
        d_all_local = build_dataset_for_lpms(hist, params, local_lpms)
        if "Month" in df_scope.columns and set(df_scope["Month"].unique()) != set(d_all_local["Month"].unique()):
            d_plot = d_all_local[d_all_local["Month"].isin(df_scope["Month"].unique())].copy()
        else:
            d_plot = d_all_local

    fig = build_custom_figure(d_plot, ctype, xs, ys, agg, normalize, sort_col)
    show_fig(fig, f"{prefix}_custom_fig")

    reg_lpms = [v for v in local_lpms if not any(abs(v - ex) < 1e-4 for ex in EXACT_EXCEL_LPMS)]
    st.caption(("Predicted by regression: " + ", ".join(f"{v:g} lpm" for v in reg_lpms) + ". ") if reg_lpms
               else "All plotted flow rates are measured. ")


def custom_builder(*args, **kwargs):
    with st.expander("🛠️  Build your own chart", expanded=False):
        _custom_builder_inner(*args, **kwargs)


def notes_section(notes_tbl: pd.DataFrame, notes_text: list[str]):
    st.markdown("**Notes sheet – system constants**")
    if len(notes_tbl):
        show_df(notes_tbl)
    if notes_text:
        st.markdown("**Notes sheet – how the data were generated**")
        for line in notes_text:
            st.caption(line)


def context_strip(selected_lpms: list[float], agg: str, scope: pd.DataFrame):
    """One line that always says WHAT the charts below are showing."""
    flows = ", ".join(f"{v:g}" for v in selected_lpms)
    measured = all(any(abs(v - ex) < 1e-4 for ex in EXACT_EXCEL_LPMS) for v in selected_lpms)
    src = "Measured data" if measured else "Includes regression-predicted flow"
    st.markdown(
        f'<div class="ctx"><span>Flow rate <b>{flows} lpm</b></span><span><b>{src}</b></span>'
        f'<span>Aggregation <b>{"Mean" if agg == "Mean" else "Sum"}</b></span>'
        f'<span><b>{len(scope):,}</b> rows</span></div>', unsafe_allow_html=True)


def render_dashboard(
    scope: pd.DataFrame,
    hist: pd.DataFrame,
    params: dict,
    selected_lpms: list[float],
    prefix: str,
    agg: str,
    notes_tbl,
    notes_text,
    xcol="Time",
    sort_col="Month_No",
    weather_override: pd.DataFrame | None = None,
    extra_expander=None,
):
    """Context strip → KPI cards → standard charts → (collapsed) chart builder → (collapsed) data."""
    if scope.empty:
        st.info("No data available for this selection.")
        return
    context_strip(selected_lpms, agg, scope)
    st.subheader("Key indicators")
    kpi_cards(scope)
    st.subheader("Performance charts")
    figs = standard_figures(scope, xcol, agg, sort_col)
    for i in range(0, 6, 2):
        for col, (name, fig) in zip(st.columns(2), figs[i:i + 2]):
            with col:
                show_fig(fig, f"{prefix}_std_{name}")
    st.subheader("Explore")
    custom_builder(scope, hist, params, selected_lpms, prefix, agg, sort_col, weather_override=weather_override)
    with st.expander("📋  Data table & system constants"):
        show_df(scope.round(4))
        if extra_expander:
            extra_expander()
        notes_section(notes_tbl, notes_text)


# =============================================================================
# 5.  FORECAST TAB
# =============================================================================
def forecast_tab(hist, params, horizon, selected_lpms, agg, notes_tbl, notes_text):
    if st.session_state.get("_prev_horizon") != int(horizon):
        st.session_state["fc_target_n"] = int(horizon)
        st.session_state["_prev_horizon"] = int(horizon)

    c1, c2, c3 = st.columns([1, 2.4, 1])
    n = int(c1.number_input("Months ahead (n)", min_value=1, max_value=24, value=int(horizon), step=1,
                            key="fc_target_n", help="1 = December, 7 = June …"))
    view = c2.radio("View", ["Single month", "All months (cumulative)", "Month-by-month trajectory"], horizontal=True)
    H = max(int(horizon), n)
    fc, diag = run_forecast(hist, params, H, tuple(sorted(selected_lpms)))
    cal = (max(HIST_MONTH_NOS) + n - 1) % 12

    if view.startswith("Single"):
        scope, xcol, tag = fc[fc["Months_Ahead"] == n].copy(), "Time", f"month_{n}"
    elif view.startswith("All"):
        scope, xcol, tag = fc.copy(), "Time", f"months_1_to_{H}"
    else:
        scope, xcol, tag = fc.copy(), "Month", f"trajectory_1_to_{H}"

    with c3.popover("⬇️  Download CSV", use_container_width=True):
        st.download_button("Current view", scope.to_csv(index=False).encode("utf-8"),
                           file_name=f"solar_forecast_{tag}.csv", mime="text/csv", key="dl_view")
        st.download_button(f"All months +1…+{H}", fc.to_csv(index=False).encode("utf-8"),
                           file_name=f"solar_forecast_all_months_1_to_{H}.csv", mime="text/csv", key="dl_all")
    st.caption(f"Showing **{CAL_MONTHS[cal]}** (n = {n}). Trained on measured Sep–Nov data: a seasonal sinusoid for "
               "weather plus the continuous flow-rate regression. Efficiency and solar fraction are in %.")

    weather_override = (
        scope[["Month", "Month_No", "Months_Ahead", "Time", "Hour", "Tambient", "Tin", "Heat_Flux"]]
        .drop_duplicates()
        .reset_index(drop=True)
    )

    def model_details():
        st.markdown("**Seasonal model fit (Sep–Nov training data)**")
        show_df(diag["weather"].round(3))
        cur = diag["curve"]
        obs = hist.groupby("Month_No")[["Tambient", "Tin", "Heat_Flux"]].mean()
        f = make_subplots(specs=[[{"secondary_y": True}]])
        f.add_trace(go.Scatter(x=cur["Month"], y=cur["Tambient"], name="Ambient (fit)", line=dict(color=AMB_COLOR, width=3)))
        f.add_trace(go.Scatter(x=cur["Month"], y=cur["Tin"], name="Tin (fit)", line=dict(color=TIN_COLOR, width=3)))
        f.add_trace(go.Scatter(x=cur["Month"], y=cur["Heat_Flux"], name="Heat flux (fit)",
                               line=dict(color=FLUX_COLOR, width=3, dash="dot")), secondary_y=True)
        for col, colr, sec in (("Tambient", AMB_COLOR, False), ("Tin", TIN_COLOR, False), ("Heat_Flux", FLUX_COLOR, True)):
            f.add_trace(go.Scatter(x=[CAL_MONTHS[m - 1][:3] for m in obs.index], y=obs[col], mode="markers",
                                   marker=dict(size=12, color=colr, line=dict(width=2, color="white")),
                                   name=f"{col} (observed)"), secondary_y=sec)
        f.update_layout(title="Fitted 12-month seasonal curve (daytime mean, 07:00–16:00) vs observed Sep–Nov",
                        hovermode="x unified", height=400, margin=dict(l=8, r=8, t=55, b=8),
                        legend=dict(orientation="h", y=-0.15))
        f.update_yaxes(title_text="Temperature (°C)", secondary_y=False)
        f.update_yaxes(title_text="Heat flux (W/m²)", secondary_y=True, showgrid=False)
        show_fig(f, "fc_seasonal_curve")

    render_dashboard(
        scope,
        hist,
        params,
        selected_lpms,
        "fc",
        agg,
        notes_tbl,
        notes_text,
        xcol=xcol,
        sort_col="Months_Ahead",
        weather_override=weather_override,
        extra_expander=model_details,
    )


# =============================================================================
# 6.  MAIN APP
# =============================================================================
def main():
    st.set_page_config(page_title="Solar Collector Dashboard", page_icon="☀️", layout="wide")

    # ---------------- design selection (light themes) ----------------------------------------
    design = DEFAULT_DESIGN
    try:
        design = int(st.query_params.get("design", DEFAULT_DESIGN)) if SHOW_DESIGN_SWITCHER else DEFAULT_DESIGN
    except (TypeError, ValueError):
        pass
    design = design if design in THEMES else DEFAULT_DESIGN
    if SHOW_DESIGN_SWITCHER:
        st.sidebar.header("🎨 Design")
        design = st.sidebar.selectbox(
            "Interface theme", list(THEMES), index=list(THEMES).index(design),
            format_func=lambda k: f"{k} · {THEMES[k]['name']}", key="design_choice",
            label_visibility="collapsed")
        st.sidebar.markdown(f'<div class="design-note">{THEMES[design]["tagline"]}</div>', unsafe_allow_html=True)
    apply_theme(design)
    st.markdown(ui_themes.theme_css(THEME), unsafe_allow_html=True)
    st.markdown(ui_themes.hero_html(THEME, design), unsafe_allow_html=True)

    # ---------------- sidebar: flow rate -------------------------------------------------
    st.sidebar.header("Flow rate")
    compare = st.sidebar.toggle("Compare several flow rates", value=False,
                                help="Off: one flow rate, any value 0 – 2.5 LPM (values without a measured sheet are "
                                     "predicted by regression). On: pick multiple flow rates to overlay.")
    if not compare:
        c_s1, c_s2 = st.sidebar.columns([2, 1])
        if "sidebar_lpm_val" not in st.session_state:
            st.session_state["sidebar_lpm_val"] = 1.00

        def _sync_from_slider():
            st.session_state["sidebar_lpm_val"] = st.session_state["sb_lpm_slider"]

        def _sync_from_num():
            st.session_state["sidebar_lpm_val"] = st.session_state["sb_lpm_num"]

        c_s1.slider("LPM", min_value=0.00, max_value=2.50, value=float(st.session_state["sidebar_lpm_val"]),
                    step=0.01, key="sb_lpm_slider", on_change=_sync_from_slider, label_visibility="collapsed")
        c_s2.number_input("Exact", min_value=0.00, max_value=2.50, value=float(st.session_state["sidebar_lpm_val"]),
                          step=0.01, key="sb_lpm_num", on_change=_sync_from_num, label_visibility="collapsed")
        selected_lpms = [round(float(st.session_state["sidebar_lpm_val"]), 4)]
        if any(abs(selected_lpms[0] - ex) < 1e-4 for ex in EXACT_EXCEL_LPMS):
            st.sidebar.caption("● Measured data for this flow rate")
        else:
            st.sidebar.caption("◌ Predicted by regression (no measured sheet)")
    else:
        preset_lpms = [0.0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0, 2.25, 2.5]
        selected_lpms = st.sidebar.multiselect(
            "Flow rates (LPM)", options=preset_lpms, default=list(EXACT_EXCEL_LPMS),
            format_func=lambda v: f"{v:g}" + ("" if v in EXACT_EXCEL_LPMS else "  (predicted)"),
            label_visibility="collapsed")
        if not selected_lpms:
            st.warning("Select at least one flow rate in the sidebar.")
            st.stop()

    st.sidebar.header("Display")
    agg_label = st.sidebar.radio("Aggregate values by", ["Mean", "Sum"], horizontal=True,
                                 help="How half-hourly readings are combined when grouped by month or hour.")
    agg = "Sum" if agg_label.startswith("Sum") else "Mean"
    horizon = st.sidebar.slider("Forecast horizon (months)", 1, 12, 6)

    # ---------------- sidebar: data source (tucked away) -----------------------------------
    st.sidebar.header("Data")
    with st.sidebar.expander("Workbook", expanded=False):
        up = st.file_uploader("Upload a different workbook", type=["xlsx", "xlsm"])
    data, src_name = None, ""
    if up is not None:
        data, src_name = up.getvalue(), up.name
    else:
        local = find_local_file()
        if local is not None:
            data, src_name = local.read_bytes(), local.name
    if data is None:
        st.warning(f"`{FILE_NAME}` was not found next to app.py or in your Downloads folder. "
                   "Open **Data → Workbook** in the sidebar and upload it.")
        st.stop()
    try:
        df_hist, notes_tbl, notes_text, params = load_data(data)
    except Exception as e:                                  # noqa: BLE001
        st.error(f"Could not read the workbook: {e}")
        st.stop()
    st.sidebar.caption(f"✓ {src_name}")

    # Assemble active dataset for selected LPM(s) (Excel where available, Regression otherwise)
    df_active = build_dataset_for_lpms(df_hist, params, selected_lpms)

    # ---------------- tabs ----------------------------------------------------------------
    tabs = st.tabs([
        "All months",
        "September",
        "October",
        "November",
        f"Forecast  (+{horizon} mo)",
    ])
    scopes = [
        ("all", df_active),
        ("sep", df_active[df_active["Month"] == "September"]),
        ("oct", df_active[df_active["Month"] == "October"]),
        ("nov", df_active[df_active["Month"] == "November"]),
    ]
    for tab, (prefix, scope) in zip(tabs[:4], scopes):
        with tab:
            render_dashboard(
                scope, df_hist, params, selected_lpms, prefix, agg, notes_tbl, notes_text
            )
    with tabs[4]:
        forecast_tab(df_hist, params, horizon, selected_lpms, agg, notes_tbl, notes_text)


if __name__ == "__main__":
    main()
