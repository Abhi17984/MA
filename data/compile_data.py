
from pathlib import Path
import pandas as pd

# Project folders
BASE_DIR = Path(__file__).resolve().parent
RAW_DIR = BASE_DIR / "raw"
OUTPUT_DIR = BASE_DIR.parent / "outputs"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# FRED series and their local filenames
SERIES = {
    "USD_INR": "EXINUS",
    "India_Interest_Rate": "INDIR3TIB01STM",
    "US_Interest_Rate": "IR3TIB01USM156N",
    "India_CPI": "INDCPIALLMINMEI",
    "US_CPI": "CPIAUCNS",
}

START_DATE = "2016-01-01"


def load_fred_series(series_name, filename):
    file_path = RAW_DIR / f"{filename}.csv"

    if not file_path.exists():
        raise FileNotFoundError(f"Missing file: {file_path}")

    df = pd.read_csv(file_path, encoding="utf-8-sig")

    # Identify the date column
    date_col = next(
        (col for col in df.columns
         if col.strip().lower() in ["observation_date", "date"]),
        None
    )

    if date_col is None:
        raise ValueError(f"No date column found in {filename}.csv")

    # Identify the data column
    if filename in df.columns:
        value_col = filename
    else:
        value_cols = [col for col in df.columns if col != date_col]
        if len(value_cols) != 1:
            raise ValueError(
                f"Could not identify the value column in {filename}.csv"
            )
        value_col = value_cols[0]

    df = df[[date_col, value_col]].copy()
    df.columns = ["Date", series_name]

    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df[series_name] = pd.to_numeric(df[series_name], errors="coerce")

    df = df.dropna(subset=["Date"])
    df["Date"] = df["Date"].dt.to_period("M").dt.to_timestamp()

    return df.drop_duplicates(subset=["Date"]).sort_values("Date")


# Load and combine all five datasets
print("Reading the five FRED datasets...")

dataframes = []

for series_name, filename in SERIES.items():
    df = load_fred_series(series_name, filename)
    dataframes.append(df)
    print(f"Loaded: {filename}.csv ({len(df)} observations)")

print("\nMerging datasets...")

combined = dataframes[0]

for df in dataframes[1:]:
    combined = pd.merge(combined, df, on="Date", how="outer")

# Retain the selected research period
combined = combined[combined["Date"] >= START_DATE].copy()
combined = combined.sort_values("Date").reset_index(drop=True)

if combined.empty:
    raise ValueError("No common observations found across the five datasets.")

# Calculate year-on-year inflation
combined["India_Inflation_YoY_pct"] = (
    combined["India_CPI"].pct_change(periods=12) * 100
)

combined["US_Inflation_YoY_pct"] = (
    combined["US_CPI"].pct_change(periods=12) * 100
)

# Relative Purchasing Power Parity
base_spot = combined["USD_INR"].iloc[0]
base_india_cpi = combined["India_CPI"].iloc[0]
base_us_cpi = combined["US_CPI"].iloc[0]

combined["PPP_INR_per_USD"] = (
    base_spot
    * (combined["India_CPI"] / base_india_cpi)
    / (combined["US_CPI"] / base_us_cpi)
)

combined["PPP_Misalignment_pct"] = (
    (combined["USD_INR"] / combined["PPP_INR_per_USD"] - 1) * 100
)

# Interest Rate Differential
combined["Interest_Differential_pp"] = (
    combined["India_Interest_Rate"] - combined["US_Interest_Rate"]
)

# Actual 12-month exchange-rate change
combined["Spot_Change_12M_pct"] = (
    (combined["USD_INR"].shift(-12) / combined["USD_INR"] - 1) * 100
)

# International Fisher Effect diagnostic
combined["Inflation_Differential_pp"] = (
    combined["India_Inflation_YoY_pct"]
    - combined["US_Inflation_YoY_pct"]
)

combined["IFE_Gap_pp"] = (
    combined["Interest_Differential_pp"]
    - combined["Inflation_Differential_pp"]
)

# Approximate 12-month INR-funded, USD-investing carry return
combined["Carry_Return_12M_pct"] = (
    (
        (combined["USD_INR"].shift(-12) / combined["USD_INR"])
        * (1 + combined["US_Interest_Rate"] / 100)
        / (1 + combined["India_Interest_Rate"] / 100)
    ) - 1
) * 100

# Save compiled datasets
csv_path = OUTPUT_DIR / "INR_USD_Parity_Dataset.csv"
excel_path = OUTPUT_DIR / "INR_USD_Parity_Dataset.xlsx"

combined.to_csv(csv_path, index=False)
combined.to_excel(excel_path, index=False)

# Display results
print("\n" + "=" * 50)
print("DATA COMPILATION COMPLETED")
print("=" * 50)

print(f"Total observations: {len(combined)}")
print(f"First date: {combined['Date'].min().date()}")
print(f"Last date: {combined['Date'].max().date()}")

print("\nMissing values by column:")
print(combined.isna().sum())

print(f"\nCSV saved at: {csv_path}")
print(f"Excel saved at: {excel_path}")

print("\nPreview of compiled dataset:")
print(combined.tail(5).to_string(index=False))
print("\nPreview of compiled dataset:")
print(combined.tail(5).to_string(index=False))