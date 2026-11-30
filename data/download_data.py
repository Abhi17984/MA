
import pandas as pd
import requests
from io import StringIO
from pathlib import Path

# Project directories
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"

RAW_DIR.mkdir(parents=True, exist_ok=True)

# FRED series mapping
SERIES = {
    "USD_INR": "EXINUS",
    "INDIA_3M_RATE": "INDIR3TIB01STM",
    "US_3M_RATE": "IR3TIB01USM156N",
    "INDIA_CPI": "INDCPIALLMINMEI",
    "US_CPI": "CPIAUCNS"
}

def download_fred_series(series_id):
    url = (
        "https://fred.stlouisfed.org/graph/"
        f"fredgraph.csv?id={series_id}"
    )

    response = requests.get(
        url,
        timeout=60,
        headers={"User-Agent": "Mozilla/5.0"}
    )
    response.raise_for_status()

    df = pd.read_csv(StringIO(response.text))

    # FRED CSV contains date and observation columns
    df = df.iloc[:, :2].copy()
    df.columns = ["date", series_id]

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df[series_id] = pd.to_numeric(
        df[series_id], errors="coerce"
    )

    df = df.dropna().sort_values("date")

    return df


def main():
    downloaded = {}

    print("\nDownloading data from FRED...\n")

    for name, series_id in SERIES.items():
        try:
            df = download_fred_series(series_id)

            downloaded[name] = df

            # Save original downloaded series
            df.to_csv(
                RAW_DIR / f"{name}_{series_id}.csv",
                index=False
            )

            print(
                f"SUCCESS: {name} | "
                f"{len(df)} observations | "
                f"{df['date'].min().date()} to "
                f"{df['date'].max().date()}"
            )

        except Exception as error:
            print(f"FAILED: {name} - {error}")
            raise

    # Combine all five monthly series
    merged = None

    for name, df in downloaded.items():
        series_id = SERIES[name]

        temp = df.copy()
        temp["date"] = (
            temp["date"].dt.to_period("M").dt.to_timestamp()
        )
        temp = temp.set_index("date")

        if merged is None:
            merged = temp
        else:
            merged = merged.join(temp, how="inner")

    merged = merged.sort_index().dropna()

    # Rename columns for easier analysis
    merged.columns = list(SERIES.keys())
    merged.index.name = "date"

    # Save compiled dataset
    csv_path = DATA_DIR / "INR_USD_FRED_Dataset.csv"
    excel_path = DATA_DIR / "INR_USD_FRED_Dataset.xlsx"

    merged.to_csv(csv_path)

    # Save Excel workbook with compiled and raw data
    with pd.ExcelWriter(excel_path, engine="openpyxl") as writer:
        merged.to_excel(writer, sheet_name="Combined Monthly")

        for name, df in downloaded.items():
            df.to_excel(
                writer,
                sheet_name=name[:31],
                index=False
            )

    print("\n--------------------------------")
    print("FRED DATA DOWNLOAD COMPLETED")
    print("--------------------------------")
    print(f"Common observations: {len(merged)}")
    print(f"Starting date: {merged.index.min().date()}")
    print(f"Ending date: {merged.index.max().date()}")
    print(f"\nCSV saved: {csv_path}")
    print(f"Excel saved: {excel_path}")
    print(f"Raw files saved in: {RAW_DIR}")


if __name__ == "__main__":
    main()

