from pathlib import Path
from typing import Dict, List

from flask import Flask, jsonify, render_template
import pandas as pd


ROOT = Path(__file__).resolve().parent
DATASET_PATH = ROOT / "data_exports" / "megacity_multipass_dataset.csv"

app = Flask(__name__, template_folder=str(ROOT / "templates"))


CITY_COORDS: Dict[str, List[float]] = {
    "New York": [40.7128, -74.0060],
    "Los Angeles": [34.0522, -118.2437],
    "Chicago": [41.8781, -87.6298],
    "Mexico City": [19.4326, -99.1332],
    "Sao Paulo": [-23.5505, -46.6333],
    "Buenos Aires": [-34.6037, -58.3816],
    "Rio de Janeiro": [-22.9068, -43.1729],
    "London": [51.5074, -0.1278],
    "Paris": [48.8566, 2.3522],
    "Amsterdam": [52.3676, 4.9041],
    "Istanbul": [41.0082, 28.9784],
    "Moscow": [55.7558, 37.6173],
    "Delhi": [28.7041, 77.1025],
    "Mumbai": [19.0760, 72.8777],
    "Bangkok": [13.7563, 100.5018],
    "Jakarta": [-6.2088, 106.8456],
    "Manila": [14.5995, 120.9842],
    "Shanghai": [31.2304, 121.4737],
    "Beijing": [39.9042, 116.4074],
    "Tokyo": [35.6762, 139.6503],
    "Lagos": [6.5244, 3.3792],
    "Cairo": [30.0444, 31.2357],
    "Johannesburg": [-26.2041, 28.0473],
    "Kinshasa": [-4.4419, 15.2663],
    "Sydney": [-33.8688, 151.2093],
}


def _safe_city(value: str) -> str:
    if not value:
        return "Unknown"
    txt = str(value).strip()
    txt = txt.replace("Translated copy of ", "")
    txt = txt.replace("RegionalDevelopment", "")
    txt = txt.replace("Kolkota", "Kolkata")
    return txt.strip() or "Unknown"


def load_city_summary() -> List[Dict]:
    if not DATASET_PATH.exists():
        return []

    df = pd.read_csv(DATASET_PATH)
    if df.empty:
        return []

    score_cols = [c for c in [
        "Infra_Elec_Grid", "Infra_DWT", "Infra_WWT", "Infra_T_PT", "Infra_EV", "Infra_C/H", "Infra_Green", "Infra_WM", "Infra_BU",
        "Fin_NG", "Fin_SNG", "Fin_LG", "Fin_PSC", "Fin_C/N", "Fin_I/P", "Fin_In_N/G",
        "SH_NG", "SH_SNG", "SH_LG", "SH_PSC", "SH_C/N-I", "SH_C/N-L/S", "SH_I/C", "SH_I-N/G", "SH-A/S",
    ] if c in df.columns]

    df = df.copy()
    df["city_clean"] = df["city"].map(_safe_city)
    df["resilience_score"] = df[score_cols].sum(axis=1) if score_cols else 0

    grouped = (
        df.groupby("city_clean", dropna=False)
        .agg(chunks=("chunk_id", "count"), avg_resilience=("resilience_score", "mean"))
        .reset_index()
    )

    rows: List[Dict] = []
    for _, r in grouped.iterrows():
        city = str(r["city_clean"])
        coords = CITY_COORDS.get(city)
        if not coords:
            continue
        rows.append(
            {
                "city": city,
                "chunks": int(r["chunks"]),
                "avg_resilience": round(float(r["avg_resilience"]), 3),
                "lat": coords[0],
                "lng": coords[1],
            }
        )

    return rows


@app.get("/")
def index():
    return render_template("leaflet_dashboard.html")


@app.get("/api/cities")
def api_cities():
    return jsonify({"cities": load_city_summary()})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5050, debug=True)
