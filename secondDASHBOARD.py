import os
import glob
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# ---------------------------------------------------------
# 1. PAGE CONFIGURATION
# ---------------------------------------------------------
st.set_page_config(
    page_title="Solar Collector Performance Dashboard",
    page_icon="☀️",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
    <style>
    div[data-testid="metric-container"] {
        background-color: rgba(128, 128, 128, 0.08);
        border: 1px solid rgba(128, 128, 128, 0.2);
        padding: 15px;
        border-radius: 10px;
    }
    </style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# 2. DATA LOADING & PREPROCESSING
# ---------------------------------------------------------
@st.cache_data
def load_excel_data(file_source):
    xls = pd.ExcelFile(file_source)
    flow_sheets = [s for s in xls.sheet_names if s != "Notes"]
    all_frames = []

    for sheet in flow_sheets:
        df = pd.read_excel(xls, sheet_name=sheet)
        df.columns = df.columns.str.strip()

        # Each sheet stacks Sep, Oct, Nov sequentially (19 rows per month)
        months = ["September", "October", "November"]
        df["Month"] = [months[i // 19] for i in range(len(df))]
        df["Flow_Rate"] = sheet

        # Rename duplicate columns (.1) to explicit Circular vs Flat names
        rename_map = {
            "Tout (Circular)": "Tout_Circular",
            "Temp diff (°C)": "Temp_diff_Circular",
            "Qu_W (Useful heat)": "Qu_W_Circular",
            "Input heat (W)": "Input_heat_Circular",
            "Efficiency": "Efficiency_Circular",
            "Solar fraction": "Solar_fraction_Circular",
            "Pressure diff (Pa)": "Pressure_diff_Circular",
            "Tout (Flat)": "Tout_Flat",
            "Temp diff (°C).1": "Temp_diff_Flat",
            "Qu_W (Useful heat).1": "Qu_W_Flat",
            "Input heat (W).1": "Input_heat_Flat",
            "Efficiency.1": "Efficiency_Flat",
            "Solar fraction.1": "Solar_fraction_Flat",
            "Pressure diff (Pa).1": "Pressure_diff_Flat",
        }
        df = df.rename(columns=rename_map)
        df["Time_Str"] = df["Time"].astype(str).str[:5]
        all_frames.append(df)

    combined_df = pd.concat(all_frames, ignore_index=True)
    notes_df = pd.read_excel(xls, sheet_name="Notes").dropna(how="all")
    return combined_df, notes_df

def find_excel_file():
    user_home = os.path.expanduser("~")
    script_dir = os.path.dirname(os.path.abspath(__file__))
    search_dirs = [
        os.path.join(user_home, "Downloads"),
        os.path.join(user_home, "OneDrive", "Downloads"),
        script_dir,
    ]
    for folder in search_dirs:
        if os.path.exists(folder):
            matches = glob.glob(os.path.join(folder, "FINAL_OPEN_LOOP_DATA_DASHBOARD*.xlsx"))
            if matches:
                return matches[0]
    return None

found_path = find_excel_file()

st.sidebar.header("📂 Data Source")
uploaded_file = st.sidebar.file_uploader(
    "Upload Excel File (optional):",
    type=["xlsx"]
)

data_source = uploaded_file if uploaded_file is not None else found_path

if data_source is None:
    st.warning(
        "Could not find `FINAL_OPEN_LOOP_DATA_DASHBOARD.xlsx` in your Downloads folder.\n\n"
        "👈 Click **Browse files** in the left sidebar to select your Excel file."
    )
    st.stop()

df_all, df_notes = load_excel_data(data_source)
flow_rates = df_all["Flow_Rate"].unique().tolist()

# ---------------------------------------------------------
# 3. SIDEBAR FILTERS & CONTROLS
# ---------------------------------------------------------
st.sidebar.header("⚙️ Dashboard Controls")

selected_flows = st.sidebar.multiselect(
    "Select Flow Rate(s) [LPM]:",
    options=flow_rates,
    default=flow_rates
)

agg_mode = st.sidebar.radio(
    "Aggregation Metric:",
    options=["Mean (Average)", "Sum (Cumulative)"],
    index=0
)

if not selected_flows:
    st.warning("Please select at least one Flow Rate from the sidebar.")
    st.stop()

flow_filtered_df = df_all[df_all["Flow_Rate"].isin(selected_flows)]

agg_func = "mean" if "Mean" in agg_mode else "sum"
agg_label = "Avg" if "Mean" in agg_mode else "Sum"

numeric_cols = [
    "Mass Flow rate (kg/s)",
    "Tambient",
    "Tin",
    "Heat flux W/m2",
    "Tout_Circular",
    "Temp_diff_Circular",
    "Qu_W_Circular",
    "Input_heat_Circular",
    "Efficiency_Circular",
    "Solar_fraction_Circular",
    "Pressure_diff_Circular",
    "Tout_Flat",
    "Temp_diff_Flat",
    "Qu_W_Flat",
    "Input_heat_Flat",
    "Efficiency_Flat",
    "Solar_fraction_Flat",
    "Pressure_diff_Flat"
]

all_selectable_cols = [
    "Time_Str",
    "Flow_Rate",
    "Month"
] + numeric_cols

# ---------------------------------------------------------
# 4. REUSABLE CHART & KPI RENDERER FUNCTION
# ---------------------------------------------------------
def apply_clean_layout(fig, title, x_title, y_title):
    fig.update_layout(
        title=dict(text=title, font=dict(size=16)),
        xaxis_title=x_title,
        yaxis_title=y_title,
        hovermode="x unified",
        height=390,
        margin=dict(l=20, r=20, t=50, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=-0.30, xanchor="left", x=0)
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(showgrid=True, gridcolor="rgba(128, 128, 128, 0.15)")
    return fig

def render_custom_graph_builder(sub_df, scope_label, key_prefix):
    st.subheader(f"🎛️ Custom Multi-Column Graph Builder ({scope_label})")
    st.caption(
        "Select one or more columns for both the X-axis and Y-axis. "
        "Filter specific LPM sheets below or use the sidebar LPM selection."
    )

    c_lpm, c_chart, c_x, c_y = st.columns([1.2, 1.1, 1.6, 1.8])

    with c_lpm:
        local_lpms = st.multiselect(
            "Filter LPM(s) for Custom Plot:",
            options=flow_rates,
            default=selected_flows,
            key=f"{key_prefix}_custom_lpm"
        )

    with c_chart:
        chart_type = st.selectbox(
            "Chart Type:",
            options=["Line (Smooth)", "Line + Markers", "Bar (Grouped)", "Scatter"],
            index=0,
            key=f"{key_prefix}_custom_type"
        )

    with c_x:
        x_cols = st.multiselect(
            "X-Axis Column(s) (1 or more):",
            options=all_selectable_cols,
            default=["Time_Str"],
            key=f"{key_prefix}_custom_x"
        )

    with c_y:
        y_cols = st.multiselect(
            "Y-Axis Column(s) (1 or more):",
            options=numeric_cols,
            default=["Tout_Circular", "Tout_Flat"],
            key=f"{key_prefix}_custom_y"
        )

    if not local_lpms:
        st.info("Select at least one LPM flow rate to render the custom chart.")
        return
    if not x_cols or not y_cols:
        st.info("Select at least one column for both the X-Axis and Y-Axis.")
        return

    custom_df = sub_df[sub_df["Flow_Rate"].isin(local_lpms)].copy()

    # Build combined X-axis series if multiple X columns are selected
    if len(x_cols) == 1:
        x_col = x_cols[0]
        if x_col in ["Time_Str", "Flow_Rate", "Month"]:
            grouped_df = (
                custom_df.groupby(x_col, as_index=False)[y_cols]
                .agg(agg_func)
                .sort_values(x_col)
            )
            x_values = grouped_df[x_col]
            x_axis_label = x_col
        else:
            # Numeric X-axis: group by Time_Str & Flow_Rate so points align cleanly
            grouped_df = (
                custom_df.groupby(["Time_Str", "Flow_Rate"], as_index=False)[[x_col] + y_cols]
                .agg(agg_func)
                .sort_values(x_col)
            )
            x_values = grouped_df[x_col]
            x_axis_label = f"{agg_label} of {x_col}"
    else:
        # Multiple X-axis columns selected: create composite X label or multi-series pairing
        has_categorical = any(c in ["Time_Str", "Flow_Rate", "Month"] for c in x_cols)
        if has_categorical:
            cat_cols = [c for c in x_cols if c in ["Time_Str", "Flow_Rate", "Month"]]
            num_x_cols = [c for c in x_cols if c not in cat_cols]
            group_keys = cat_cols
            agg_targets = list(dict.fromkeys(num_x_cols + y_cols))
            grouped_df = (
                custom_df.groupby(group_keys, as_index=False)[agg_targets]
                .agg(agg_func)
                .sort_values(group_keys)
            )
            grouped_df["Combined_X"] = grouped_df[x_cols].astype(str).agg(" | ".join, axis=1)
            x_values = grouped_df["Combined_X"]
            x_axis_label = " | ".join(x_cols)
        else:
            # Multiple numeric X columns: plot each (X, Y) pair as a trace
            grouped_df = (
                custom_df.groupby(["Time_Str", "Flow_Rate"], as_index=False)[list(dict.fromkeys(x_cols + y_cols))]
                .agg(agg_func)
            )
            x_values = None
            x_axis_label = " / ".join(x_cols)

    color_palette = [
        "#0d6efd", "#e86f2c", "#0a2472", "#6f1d7a", "#198754",
        "#d63384", "#fd7e14", "#20c997", "#6610f2", "#dc3545"
    ]

    fig_custom = go.Figure()
    trace_idx = 0

    if x_values is not None:
        for y_col in y_cols:
            color = color_palette[trace_idx % len(color_palette)]
            trace_name = f"{agg_label} of {y_col}"
            if chart_type == "Line (Smooth)":
                fig_custom.add_trace(go.Scatter(
                    x=x_values, y=grouped_df[y_col], mode="lines",
                    name=trace_name, line=dict(color=color, width=3, shape="spline")
                ))
            elif chart_type == "Line + Markers":
                fig_custom.add_trace(go.Scatter(
                    x=x_values, y=grouped_df[y_col], mode="lines+markers",
                    name=trace_name, line=dict(color=color, width=2.5), marker=dict(size=6)
                ))
            elif chart_type == "Bar (Grouped)":
                fig_custom.add_trace(go.Bar(
                    x=x_values, y=grouped_df[y_col],
                    name=trace_name, marker_color=color
                ))
            elif chart_type == "Scatter":
                fig_custom.add_trace(go.Scatter(
                    x=x_values, y=grouped_df[y_col], mode="markers",
                    name=trace_name, marker=dict(color=color, size=8, opacity=0.85)
                ))
            trace_idx += 1
    else:
        # Multiple numeric X columns paired against multiple Y columns
        for x_col in x_cols:
            sorted_sub = grouped_df.sort_values(x_col)
            for y_col in y_cols:
                color = color_palette[trace_idx % len(color_palette)]
                trace_name = f"{y_col} vs {x_col}"
                if chart_type == "Line (Smooth)":
                    fig_custom.add_trace(go.Scatter(
                        x=sorted_sub[x_col], y=sorted_sub[y_col], mode="lines",
                        name=trace_name, line=dict(color=color, width=3, shape="spline")
                    ))
                elif chart_type == "Line + Markers":
                    fig_custom.add_trace(go.Scatter(
                        x=sorted_sub[x_col], y=sorted_sub[y_col], mode="lines+markers",
                        name=trace_name, line=dict(color=color, width=2.5), marker=dict(size=6)
                    ))
                elif chart_type == "Bar (Grouped)":
                    fig_custom.add_trace(go.Bar(
                        x=sorted_sub[x_col], y=sorted_sub[y_col],
                        name=trace_name, marker_color=color
                    ))
                elif chart_type == "Scatter":
                    fig_custom.add_trace(go.Scatter(
                        x=sorted_sub[x_col], y=sorted_sub[y_col], mode="markers",
                        name=trace_name, marker=dict(color=color, size=8, opacity=0.85)
                    ))
                trace_idx += 1

    if chart_type == "Bar (Grouped)":
        fig_custom.update_layout(barmode="group")

    y_axis_label = ", ".join(y_cols) if len(y_cols) <= 3 else f"{len(y_cols)} Selected Metrics"
    apply_clean_layout(
        fig_custom,
        title=f"Custom Plot ({scope_label} | LPM: {', '.join(local_lpms)}): {y_axis_label} vs. {x_axis_label}",
        x_title=x_axis_label,
        y_title=y_axis_label
    )
    st.plotly_chart(fig_custom, use_container_width=True, key=f"{key_prefix}_custom_chart")


def render_dashboard_view(sub_df, scope_label, key_prefix):
    st.caption(
        f"Scope: **{scope_label}** | Metric: **{agg_label}** | "
        f"Flow Rates: **{', '.join(selected_flows)}**"
    )

    plot_df = (
        sub_df.groupby("Time_Str", as_index=False)[numeric_cols]
        .agg(agg_func)
        .sort_values("Time_Str")
    )

    # --- KPI Summary Row ---
    kpi1, kpi2, kpi3, kpi4, kpi5 = st.columns(5)

    with kpi1:
        st.metric(
            label="Peak Outlet Temp (Circular)",
            value=f"{sub_df['Tout_Circular'].max():.1f} °C",
            delta=f"{sub_df['Tout_Circular'].max() - sub_df['Tout_Flat'].max():.1f} °C vs Flat"
        )
    with kpi2:
        st.metric(
            label="Peak Outlet Temp (Flat)",
            value=f"{sub_df['Tout_Flat'].max():.1f} °C"
        )
    with kpi3:
        eff_c = sub_df["Efficiency_Circular"].mean() * 100
        eff_f = sub_df["Efficiency_Flat"].mean() * 100
        st.metric(
            label="Avg Efficiency (Circular)",
            value=f"{eff_c:.1f}%",
            delta=f"{eff_c - eff_f:.1f}% vs Flat"
        )
    with kpi4:
        st.metric(
            label="Avg Useful Heat (Circular)",
            value=f"{sub_df['Qu_W_Circular'].mean():.0f} W",
            delta=f"{sub_df['Qu_W_Circular'].mean() - sub_df['Qu_W_Flat'].mean():.0f} W vs Flat"
        )
    with kpi5:
        p_c = sub_df["Pressure_diff_Circular"].mean()
        p_f = sub_df["Pressure_diff_Flat"].mean()
        st.metric(
            label="Avg Pressure Drop (Circular)",
            value=f"{p_c:.2f} Pa",
            delta=f"{p_c - p_f:.2f} Pa vs Flat",
            delta_color="inverse"
        )

    st.divider()

    # --- Custom Interactive Graph Builder ---
    render_custom_graph_builder(sub_df, scope_label, key_prefix)

    st.divider()

    # --- Row 1: Environmental Conditions ---
    col1, col2 = st.columns(2)

    with col1:
        fig_tamb = go.Figure()
        fig_tamb.add_trace(go.Scatter(
            x=plot_df["Time_Str"],
            y=plot_df["Tambient"],
            mode="lines",
            name="Tambient",
            line=dict(color="#0d6efd", width=3, shape="spline")
        ))
        apply_clean_layout(fig_tamb, f"{agg_label} of Tambient (°C) by Time", "Time", "Temperature (°C)")
        st.plotly_chart(fig_tamb, use_container_width=True, key=f"{key_prefix}_tamb")

    with col2:
        fig_flux = go.Figure()
        fig_flux.add_trace(go.Scatter(
            x=plot_df["Time_Str"],
            y=plot_df["Heat flux W/m2"],
            mode="lines",
            name="Heat flux W/m2",
            line=dict(color="#0d6efd", width=3, shape="spline")
        ))
        apply_clean_layout(fig_flux, f"{agg_label} of Heat Flux (W/m²) by Time", "Time", "Heat Flux (W/m²)")
        st.plotly_chart(fig_flux, use_container_width=True, key=f"{key_prefix}_flux")

    # --- Row 2: Hydraulics & Thermal Temperatures ---
    col3, col4 = st.columns(2)

    with col3:
        fig_press = go.Figure()
        fig_press.add_trace(go.Bar(
            x=plot_df["Time_Str"],
            y=plot_df["Pressure_diff_Circular"],
            name="Pressure diff (Pa)_Circular",
            marker_color="#0d6efd"
        ))
        fig_press.add_trace(go.Bar(
            x=plot_df["Time_Str"],
            y=plot_df["Pressure_diff_Flat"],
            name="Pressure diff (Pa)_Flat",
            marker_color="#0a2472"
        ))
        fig_press.update_layout(barmode="group")
        apply_clean_layout(fig_press, f"{agg_label} of Pressure Diff (Pa): Circular vs. Flat", "Time", "Pressure Diff (Pa)")
        st.plotly_chart(fig_press, use_container_width=True, key=f"{key_prefix}_press")

    with col4:
        fig_temp = go.Figure()
        fig_temp.add_trace(go.Scatter(
            x=plot_df["Time_Str"],
            y=plot_df["Tout_Circular"],
            mode="lines",
            name="Tout_Circular",
            line=dict(color="#0d6efd", width=3, shape="spline")
        ))
        fig_temp.add_trace(go.Scatter(
            x=plot_df["Time_Str"],
            y=plot_df["Tin"],
            mode="lines",
            name="Tin",
            line=dict(color="#0a2472", width=3, shape="spline")
        ))
        fig_temp.add_trace(go.Scatter(
            x=plot_df["Time_Str"],
            y=plot_df["Tout_Flat"],
            mode="lines",
            name="Tout_Flat",
            line=dict(color="#e86f2c", width=3, shape="spline")
        ))
        apply_clean_layout(fig_temp, f"{agg_label} of Tout_Circular, Tin, and Tout_Flat by Time", "Time", "Temperature (°C)")
        st.plotly_chart(fig_temp, use_container_width=True, key=f"{key_prefix}_temp")

    # --- Row 3: Efficiency & Dual-Axis Useful Heat + Efficiency ---
    col5, col6 = st.columns(2)

    with col5:
        fig_eff = go.Figure()
        fig_eff.add_trace(go.Scatter(
            x=plot_df["Time_Str"],
            y=plot_df["Efficiency_Flat"],
            mode="lines",
            name="Efficiency_Flat",
            line=dict(color="#0d6efd", width=3, shape="spline")
        ))
        fig_eff.add_trace(go.Scatter(
            x=plot_df["Time_Str"],
            y=plot_df["Efficiency_Circular"],
            mode="lines",
            name="Efficiency_Circular",
            line=dict(color="#0a2472", width=3, shape="spline")
        ))
        apply_clean_layout(fig_eff, f"{agg_label} of Efficiency: Flat vs. Circular by Time", "Time", "Thermal Efficiency")
        st.plotly_chart(fig_eff, use_container_width=True, key=f"{key_prefix}_eff")

    with col6:
        fig_combo = make_subplots(specs=[[{"secondary_y": True}]])

        fig_combo.add_trace(
            go.Bar(
                x=plot_df["Time_Str"],
                y=plot_df["Qu_W_Circular"],
                name="Qu_W (Useful heat)_Circular",
                marker_color="#0d6efd"
            ),
            secondary_y=False
        )
        fig_combo.add_trace(
            go.Bar(
                x=plot_df["Time_Str"],
                y=plot_df["Qu_W_Flat"],
                name="Qu_W (Useful heat)_Flat",
                marker_color="#0a2472"
            ),
            secondary_y=False
        )

        fig_combo.add_trace(
            go.Scatter(
                x=plot_df["Time_Str"],
                y=plot_df["Efficiency_Circular"],
                name="Efficiency_Circular",
                mode="lines",
                line=dict(color="#e86f2c", width=3, shape="spline")
            ),
            secondary_y=True
        )
        fig_combo.add_trace(
            go.Scatter(
                x=plot_df["Time_Str"],
                y=plot_df["Efficiency_Flat"],
                name="Efficiency_Flat",
                mode="lines",
                line=dict(color="#6f1d7a", width=3, shape="spline")
            ),
            secondary_y=True
        )

        fig_combo.update_layout(
            title=dict(text=f"{agg_label} of Useful Heat (W) & Efficiency by Time", font=dict(size=16)),
            barmode="group",
            hovermode="x unified",
            height=390,
            margin=dict(l=20, r=20, t=50, b=20),
            legend=dict(orientation="h", yanchor="bottom", y=-0.32, xanchor="left", x=0)
        )
        fig_combo.update_xaxes(title_text="Time", showgrid=False)
        fig_combo.update_yaxes(title_text="Useful Heat Qu (W)", secondary_y=False, showgrid=True, gridcolor="rgba(128, 128, 128, 0.15)")
        fig_combo.update_yaxes(title_text="Efficiency", secondary_y=True, showgrid=False)

        st.plotly_chart(fig_combo, use_container_width=True, key=f"{key_prefix}_combo")

    # --- Expandable Data Drawer for this Tab ---
    with st.expander(f"📋 View Raw Data ({scope_label}) & Collector Constants"):
        t_data, t_notes = st.tabs(["Filtered Dataset", "System Parameters (Notes Sheet)"])
        with t_data:
            st.dataframe(sub_df, use_container_width=True)
        with t_notes:
            st.table(df_notes)

# ---------------------------------------------------------
# 5. MAIN DASHBOARD HEADER & TABS
# ---------------------------------------------------------
st.title("☀️ Solar Thermal Collector Comparison: Circular vs. Flat")

tab_all, tab_sep, tab_oct, tab_nov = st.tabs([
    "📊 All 3 Months (Cumulative)",
    "☀️ September",
    "🍂 October",
    "❄️ November"
])

with tab_all:
    render_dashboard_view(
        flow_filtered_df,
        scope_label="All 3 Months Combined (Sep + Oct + Nov)",
        key_prefix="all"
    )

with tab_sep:
    render_dashboard_view(
        flow_filtered_df[flow_filtered_df["Month"] == "September"],
        scope_label="September",
        key_prefix="sep"
    )

with tab_oct:
    render_dashboard_view(
        flow_filtered_df[flow_filtered_df["Month"] == "October"],
        scope_label="October",
        key_prefix="oct"
    )

with tab_nov:
    render_dashboard_view(
        flow_filtered_df[flow_filtered_df["Month"] == "November"],
        scope_label="November",
        key_prefix="nov"
    )