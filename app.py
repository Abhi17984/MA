
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="INR/USD International Parity Dashboard",
    page_icon="💱",
    layout="wide"
)

# --------------------------------------------------
# FILE PATHS AND DATA LOADING
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "outputs" / "INR_USD_Parity_Dataset.csv"
EXCEL_FILE = BASE_DIR / "outputs" / "INR_USD_Parity_Dataset.xlsx"


@st.cache_data
def load_data():
    df = pd.read_csv(DATA_FILE)
    df["Date"] = pd.to_datetime(df["Date"])
    df = df.sort_values("Date").reset_index(drop=True)
    return df


try:
    df = load_data()
except FileNotFoundError:
    st.error(
        "Dataset not found. Please check that "
        "'outputs/INR_USD_Parity_Dataset.csv' exists."
    )
    st.stop()
except Exception as error:
    st.error(f"Unable to load the dataset: {error}")
    st.stop()


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def available_column(column):
    return column in df.columns and df[column].notna().any()


def format_value(value, suffix=""):
    if pd.isna(value):
        return "N/A"
    return f"{value:,.2f}{suffix}"


def latest_value(column):
    if not available_column(column):
        return None
    values = df[column].dropna()
    if values.empty:
        return None
    return values.iloc[-1]


def show_chart(data, x, y, title, y_title=None):
    if y not in data.columns or data[y].dropna().empty:
        st.info(f"No available data to display for {y}.")
        return

    fig = px.line(
        data,
        x=x,
        y=y,
        title=title,
        markers=False
    )
    fig.update_layout(
        xaxis_title="Date",
        yaxis_title=y_title or y,
        hovermode="x unified",
        template="plotly_white"
    )
    st.plotly_chart(fig, use_container_width=True)


def show_missing_notice(columns):
    missing = [
        col for col in columns
        if col in df.columns and df[col].isna().any()
    ]
    if missing:
        st.caption(
            "Some observations are unavailable in the original source "
            "data. Missing values are not replaced with zero."
        )


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.title("💱 INR/USD International Parity Dashboard")

st.markdown(
    """
    **An empirical analysis of the Indian Rupee and US Dollar**

    This dashboard examines exchange-rate behaviour through
    Purchasing Power Parity (PPP), interest-rate differentials,
    carry-trade returns and the International Fisher Effect (IFE).
    """
)

st.divider()


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

st.sidebar.title("Dashboard Controls")

min_date = df["Date"].min().date()
max_date = df["Date"].max().date()

date_range = st.sidebar.date_input(
    "Select analysis period",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

if isinstance(date_range, tuple) and len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date, end_date = min_date, max_date

filtered = df[
    (df["Date"].dt.date >= start_date)
    & (df["Date"].dt.date <= end_date)
].copy()

if filtered.empty:
    st.warning("No observations available for this date range.")
    st.stop()

st.sidebar.caption(
    f"Available observations: {len(filtered)} months"
)

st.sidebar.caption(
    f"Dataset coverage: {min_date} to {max_date}"
)


# --------------------------------------------------
# KEY INDICATORS
# --------------------------------------------------

latest = filtered.iloc[-1]

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        "Latest USD/INR",
        format_value(latest.get("USD_INR"))
    )

with col2:
    st.metric(
        "India Interest Rate",
        format_value(latest.get("India_Interest_Rate"), "%")
    )

with col3:
    st.metric(
        "US Interest Rate",
        format_value(latest.get("US_Interest_Rate"), "%")
    )

with col4:
    st.metric(
        "PPP Misalignment",
        format_value(latest.get("PPP_Misalignment_pct"), "%")
    )

st.caption(
    f"Indicators reflect the latest available observations "
    f"within the selected period: {latest['Date'].strftime('%B %Y')}."
)

st.divider()


# --------------------------------------------------
# TABS
# --------------------------------------------------

tab1, tab2, tab3, tab4 = st.tabs([
    "📊 PPP Analysis",
    "📈 Interest Rate Parity",
    "🌍 International Fisher Effect",
    "📁 Data & Sources"
])


# ==================================================
# TAB 1: PURCHASING POWER PARITY
# ==================================================

with tab1:

    st.header("Purchasing Power Parity Analysis")

    st.markdown(
        """
        Purchasing Power Parity compares the actual exchange rate
        with an exchange rate implied by relative price levels
        in India and the United States.
        """
    )

    c1, c2 = st.columns(2)

    with c1:
        st.subheader("Actual vs PPP Exchange Rate")
        if "PPP_INR_per_USD" in filtered.columns:
            fig = go.Figure()

            fig.add_trace(go.Scatter(
                x=filtered["Date"],
                y=filtered["USD_INR"],
                name="Actual USD/INR",
                mode="lines"
            ))

            fig.add_trace(go.Scatter(
                x=filtered["Date"],
                y=filtered["PPP_INR_per_USD"],
                name="PPP-implied USD/INR",
                mode="lines"
            ))

            fig.update_layout(
                template="plotly_white",
                xaxis_title="Date",
                yaxis_title="INR per USD",
                hovermode="x unified"
            )

            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("PPP exchange-rate data is unavailable.")

    with c2:
        st.subheader("PPP Misalignment")

        show_chart(
            filtered,
            "Date",
            "PPP_Misalignment_pct",
            "Actual Exchange Rate vs PPP Benchmark",
            "Misalignment (%)"
        )

    misalignment = latest_value("PPP_Misalignment_pct")

    if misalignment is not None:
        st.metric(
            "Latest PPP Misalignment",
            f"{misalignment:.2f}%"
        )

        if misalignment > 0:
            st.info(
                "The actual USD/INR rate is above the PPP benchmark. "
                "The US Dollar is more expensive in INR terms than "
                "the PPP benchmark suggests."
            )
        elif misalignment < 0:
            st.info(
                "The actual USD/INR rate is below the PPP benchmark. "
                "The US Dollar is cheaper in INR terms than "
                "the PPP benchmark suggests."
            )
        else:
            st.info("The actual rate equals the PPP benchmark.")

    st.subheader("PPP Methodology")

    st.latex(
        r"PPP_t = S_0 \\times "
        r"\\frac{CPI_{India,t}/CPI_{India,0}}"
        r"{CPI_{US,t}/CPI_{US,0}}"
    )

    st.latex(
        r"Misalignment(\\%) = "
        r"\\left(\\frac{Actual\\ Rate}{PPP\\ Rate}-1\\right)"
        r"\\times 100"
    )

    st.caption(
        "A positive misalignment indicates that the actual INR-per-USD "
        "rate is above the PPP benchmark. This is a relative PPP "
        "benchmark, not a direct measure of fair value."
    )

    show_missing_notice([
        "India_CPI",
        "US_CPI",
        "PPP_INR_per_USD",
        "PPP_Misalignment_pct"
    ])


# ==================================================
# TAB 2: INTEREST RATE PARITY AND CARRY TRADE
# ==================================================

with tab2:

    st.header("Interest Rate Parity & Carry Trade Tracker")

    st.markdown(
        """
        This section examines the difference between Indian and
        US interest rates and estimates a simplified 12-month
        currency carry return.
        """
    )

    c1, c2 = st.columns(2)

    with c1:
        st.subheader("Interest Rate Comparison")

        if (
            "India_Interest_Rate" in filtered.columns
            and "US_Interest_Rate" in filtered.columns
        ):
            fig = go.Figure()

            fig.add_trace(go.Scatter(
                x=filtered["Date"],
                y=filtered["India_Interest_Rate"],
                name="India Interest Rate",
                mode="lines"
            ))

            fig.add_trace(go.Scatter(
                x=filtered["Date"],
                y=filtered["US_Interest_Rate"],
                name="US Interest Rate",
                mode="lines"
            ))

            fig.update_layout(
                template="plotly_white",
                xaxis_title="Date",
                yaxis_title="Interest Rate (%)",
                hovermode="x unified"
            )

            st.plotly_chart(fig, use_container_width=True)

    with c2:
        show_chart(
            filtered,
            "Date",
            "Interest_Differential_pp",
            "India-US Interest Rate Differential",
            "Percentage points"
        )

    st.subheader("Estimated Carry Trade Return")

    show_chart(
        filtered,
        "Date",
        "Carry_Return_12M_pct",
        "Estimated 12-Month INR-Funded Carry Return",
        "Return (%)"
    )

    carry = latest_value("Carry_Return_12M_pct")
    differential = latest_value("Interest_Differential_pp")

    m1, m2 = st.columns(2)

    with m1:
        st.metric(
            "Latest Interest Rate Differential",
            format_value(differential, " pp")
        )

    with m2:
        st.metric(
            "Estimated 12-Month Carry Return",
            format_value(carry, "%")
        )

    st.subheader("Methodology")

    st.markdown("**Interest Rate Differential**")

    st.latex(
        r"IRD = i_{India} - i_{US}"
    )

    st.markdown(
        "**Approximate INR-funded, USD-investing carry return**"
    )

    st.latex(
        r"Carry\\ Return = "
        r"\\left[\\frac{S_{t+12}}{S_t}"
        r"\\times\\frac{1+i_{US}/100}{1+i_{India}/100}"
        r"-1\\right]\\times100"
    )

    st.caption(
        """
        The carry-return estimate assumes an investor borrows INR
        and invests in USD. It is an approximate calculation using
        annual interest rates at the start of the period and the
        subsequent 12-month spot exchange rate. It excludes
        transaction costs, taxes, compounding differences and
        capital controls.
        """
    )

    st.warning(
        "Covered Interest Rate Parity (CIP) cannot be directly tested "
        "with this dataset because forward exchange-rate observations "
        "are not included."
    )

    show_missing_notice([
        "India_Interest_Rate",
        "US_Interest_Rate",
        "Interest_Differential_pp",
        "Carry_Return_12M_pct"
    ])


# ==================================================
# TAB 3: INTERNATIONAL FISHER EFFECT
# ==================================================

with tab3:

    st.header("International Fisher Effect")

    st.markdown(
        """
        The International Fisher Effect links interest-rate
        differentials with expected exchange-rate movements.
        This dashboard uses observed year-on-year inflation as
        an ex-post proxy, not as a measure of expected inflation.
        """
    )

    c1, c2 = st.columns(2)

    with c1:
        st.subheader("Inflation Rate Comparison")

        if (
            "India_Inflation_YoY_pct" in filtered.columns
            and "US_Inflation_YoY_pct" in filtered.columns
        ):
            fig = go.Figure()

            fig.add_trace(go.Scatter(
                x=filtered["Date"],
                y=filtered["India_Inflation_YoY_pct"],
                name="India Inflation",
                mode="lines"
            ))

            fig.add_trace(go.Scatter(
                x=filtered["Date"],
                y=filtered["US_Inflation_YoY_pct"],
                name="US Inflation",
                mode="lines"
            ))

            fig.update_layout(
                template="plotly_white",
                xaxis_title="Date",
                yaxis_title="Inflation (%)",
                hovermode="x unified"
            )

            st.plotly_chart(fig, use_container_width=True)

    with c2:
        show_chart(
            filtered,
            "Date",
            "Inflation_Differential_pp",
            "India-US Inflation Differential",
            "Percentage points"
        )

    st.subheader("International Fisher Effect Gap")

    show_chart(
        filtered,
        "Date",
        "IFE_Gap_pp",
        "Interest Differential vs Inflation Differential",
        "Percentage points"
    )

    inflation_diff = latest_value("Inflation_Differential_pp")
    ife_gap = latest_value("IFE_Gap_pp")

    m1, m2 = st.columns(2)

    with m1:
        st.metric(
            "Latest Inflation Differential",
            format_value(inflation_diff, " pp")
        )

    with m2:
        st.metric(
            "Latest IFE Gap",
            format_value(ife_gap, " pp")
        )

    st.subheader("Methodology")

    st.markdown("**Inflation Differential**")

    st.latex(
        r"\\pi_{diff} = \\pi_{India} - \\pi_{US}"
    )

    st.markdown("**IFE Gap**")

    st.latex(
        r"IFE\\ Gap = "
        r"(i_{India}-i_{US})-(\\pi_{India}-\\pi_{US})"
    )

    st.caption(
        """
        A gap close to zero indicates that the interest-rate
        differential is close to the observed inflation differential.
        This is an ex-post diagnostic only. A strict IFE test would
        require expected inflation and suitable exchange-rate
        expectations or realised exchange-rate changes.
        """
    )

    show_missing_notice([
        "India_Inflation_YoY_pct",
        "US_Inflation_YoY_pct",
        "Inflation_Differential_pp",
        "IFE_Gap_pp"
    ])


# ==================================================
# TAB 4: DATA AND SOURCES
# ==================================================

with tab4:

    st.header("Data & Sources")

    st.markdown(
        """
        This section provides the complete compiled dataset,
        original source series, data definitions and limitations
        for transparency and reproducibility.
        """
    )

    # Dataset overview

    st.subheader("Dataset Overview")

    c1, c2, c3 = st.columns(3)

    with c1:
        st.metric("Total Observations", len(df))

    with c2:
        st.metric("Total Variables", len(df.columns))

    with c3:
        st.metric(
            "Coverage",
            f"{df['Date'].min():%Y} – {df['Date'].max():%Y}"
        )

    st.divider()

    # Complete dataset

    st.subheader("Complete Compiled Dataset")

    st.caption(
        "The table below contains all compiled monthly observations "
        "and analytical variables. Use the controls to explore the data."
    )

    st.dataframe(
        df,
        use_container_width=True,
        height=450,
        hide_index=True
    )

    # Downloads

    st.subheader("Download Dataset")

    c1, c2 = st.columns(2)

    with c1:
        csv_data = df.to_csv(index=False).encode("utf-8")

        st.download_button(
            label="⬇ Download Complete Dataset (CSV)",
            data=csv_data,
            file_name="INR_USD_Parity_Dataset.csv",
            mime="text/csv",
            use_container_width=True
        )

    with c2:
        if EXCEL_FILE.exists():
            st.download_button(
                label="⬇ Download Original Excel Dataset",
                data=EXCEL_FILE.read_bytes(),
                file_name="INR_USD_Parity_Dataset.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True
            )
        else:
            st.info(
                "Excel file not found in the outputs folder. "
                "The CSV download is available."
            )

    st.divider()

    # Sources

    st.subheader("Original Data Sources")

    sources = pd.DataFrame([
        {
            "Variable": "USD/INR Exchange Rate",
            "FRED Series ID": "EXINUS",
            "Source": "Federal Reserve Bank of St. Louis",
            "Frequency": "Monthly",
            "Link": "https://fred.stlouisfed.org/series/EXINUS"
        },
        {
            "Variable": "India Consumer Price Index",
            "FRED Series ID": "INDCPIALLMINMEI",
            "Source": "Federal Reserve Bank of St. Louis",
            "Frequency": "Monthly",
            "Link": "https://fred.stlouisfed.org/series/INDCPIALLMINMEI"
        },
        {
            "Variable": "US Consumer Price Index",
            "FRED Series ID": "CPIAUCNS",
            "Source": "Federal Reserve Bank of St. Louis",
            "Frequency": "Monthly",
            "Link": "https://fred.stlouisfed.org/series/CPIAUCNS"
        },
        {
            "Variable": "India Interest Rate",
            "FRED Series ID": "INDIR3TIB01STM",
            "Source": "Federal Reserve Bank of St. Louis",
            "Frequency": "Monthly",
            "Link": "https://fred.stlouisfed.org/series/INDIR3TIB01STM"
        },
        {
            "Variable": "US Interest Rate",
            "FRED Series ID": "IR3TIB01USM156N",
            "Source": "Federal Reserve Bank of St. Louis",
            "Frequency": "Monthly",
            "Link": "https://fred.stlouisfed.org/series/IR3TIB01USM156N"
        }
    ])

    st.dataframe(
        sources[["Variable", "FRED Series ID", "Source", "Frequency"]],
        use_container_width=True,
        hide_index=True
    )

    for _, source in sources.iterrows():
        st.markdown(
            f"- **{source['Variable']}** "
            f"({source['FRED Series ID']}): "
            f"[Open original FRED source]({source['Link']})"
        )

    st.caption(
        "Source: Federal Reserve Bank of St. Louis (FRED). "
        "The original source series are listed above."
    )

    st.divider()

    # Data dictionary

    st.subheader("Data Dictionary")

    dictionary = pd.DataFrame([
        ["Date", "Monthly observation date", "Date"],
        ["USD_INR", "INR required to purchase one USD", "INR per USD"],
        ["India_Interest_Rate", "Indian interest-rate series", "%"],
        ["US_Interest_Rate", "US interest-rate series", "%"],
        ["India_CPI", "Indian Consumer Price Index", "Index"],
        ["US_CPI", "US Consumer Price Index", "Index"],
        ["India_Inflation_YoY_pct", "India year-on-year CPI inflation", "%"],
        ["US_Inflation_YoY_pct", "US year-on-year CPI inflation", "%"],
        ["PPP_INR_per_USD", "Relative PPP-implied exchange rate", "INR per USD"],
        ["PPP_Misalignment_pct", "Actual rate relative to PPP benchmark", "%"],
        ["Interest_Differential_pp", "India interest rate minus US interest rate", "Percentage points"],
        ["Spot_Change_12M_pct", "12-month change in USD/INR", "%"],
        ["Inflation_Differential_pp", "India inflation minus US inflation", "Percentage points"],
        ["IFE_Gap_pp", "Interest differential minus inflation differential", "Percentage points"],
        ["Carry_Return_12M_pct", "Approximate INR-funded carry return over 12 months", "%"]
    ], columns=["Variable", "Definition", "Unit"])

    st.dataframe(
        dictionary,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    # Missing data and limitations

    st.subheader("Data Coverage & Limitations")

    st.markdown(
        """
        - The compiled dataset contains monthly observations from
          January 2016 to October 2026.
        - The Indian CPI source series ends in March 2025 in the
          downloaded data. Consequently, India CPI-dependent
          calculations are unavailable for later observations.
        - Missing observations are retained as missing values;
          they are not replaced with zero or fabricated.
        - PPP estimates depend on the selected base period and
          the quality and coverage of the CPI series.
        - The IFE calculation uses realised year-on-year inflation
          as an ex-post proxy, not expected inflation.
        - Carry returns are simplified estimates and exclude
          transaction costs, taxes and other real-world frictions.
        - Forward exchange rates are not included, so Covered
          Interest Rate Parity cannot be directly tested.
        """
    )

    st.subheader("Missing Values by Variable")

    missing_data = pd.DataFrame({
        "Variable": df.columns,
        "Missing Observations": df.isna().sum().values,
        "Missing Percentage": (
            df.isna().mean().values * 100
        ).round(2)
    })

    st.dataframe(
        missing_data,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    st.subheader("Data Processing Notes")

    st.markdown(
        """
        1. Original monthly series were downloaded from FRED.
        2. Series were combined using monthly dates.
        3. The common analytical dataset was restricted to the
           selected study period.
        4. Inflation, PPP, interest differentials, IFE gap and
           carry-return variables were calculated from the source
           series.
        5. The final dataset was exported in CSV and Excel formats.
        """
    )


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "INR/USD International Parity Dashboard | "
    "Academic Research Project | "
    "Data source: Federal Reserve Bank of St. Louis (FRED)"
)
