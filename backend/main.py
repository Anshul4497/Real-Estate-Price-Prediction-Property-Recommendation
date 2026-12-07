from pathlib import Path
import json
import joblib
import pandas as pd
import numpy as np

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware


# =====================================================
# 1. PROJECT PATHS
# =====================================================

ROOT = Path(__file__).resolve().parents[1]

DATA_PATH = ROOT / "dataset" / "gurgaon_properties_cleaned_v2.csv"
MODEL_PATH = ROOT / "models" / "price_model.joblib"
FEATURES_PATH = ROOT / "models" / "feature_columns.joblib"
METRICS_PATH = ROOT / "models" / "model_metrics.json"


# =====================================================
# 2. FASTAPI INITIALIZATION
# =====================================================

app = FastAPI(
    title="Real Estate Intelligence API",
    description="Property Price Prediction, Analytics and Recommendations",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"]
)


# =====================================================
# 3. LOAD DATA AND MODEL
# =====================================================

df = pd.read_csv(DATA_PATH) if DATA_PATH.exists() else pd.DataFrame()

model = joblib.load(MODEL_PATH) if MODEL_PATH.exists() else None

feature_columns = (
    joblib.load(FEATURES_PATH)
    if FEATURES_PATH.exists()
    else []
)

metrics = (
    json.loads(METRICS_PATH.read_text())
    if METRICS_PATH.exists()
    else {}
)


# =====================================================
# 4. HELPER FUNCTIONS
# =====================================================

def clean_data(data):
    """Convert NaN and infinite values to JSON-safe values."""

    return (
        data.replace([np.inf, -np.inf], np.nan)
        .astype(object)
        .where(pd.notna(data), None)
    )


def get_filtered_data(
    sector=None,
    property_type=None,
    bedrooms=None
):
    """Apply optional filters to the property dataset."""

    if df.empty:
        raise HTTPException(503, "Dataset unavailable")

    data = df.copy()

    if sector and "sector" in data.columns:
        data = data[
            data["sector"].astype(str).str.strip().str.lower()
            == str(sector).strip().lower()
        ]

    if property_type and "property_type" in data.columns:
        data = data[
            data["property_type"].astype(str).str.strip().str.lower()
            == str(property_type).strip().lower()
        ]

    if bedrooms is not None and "bedRoom" in data.columns:
        data = data[pd.to_numeric(data["bedRoom"], errors="coerce") == bedrooms]

    return data


# =====================================================
# 5. BASIC API
# =====================================================

@app.get("/")
def root():
    return {
        "message": "Real Estate Intelligence API",
        "docs": "/docs"
    }


@app.get("/health")
def health():
    return {
        "status": "ok",
        "model_loaded": model is not None,
        "dataset_loaded": not df.empty
    }


@app.get("/model-info")
def model_info():

    if not metrics:
        return {
            "status": "Model not trained yet",
            "instruction": "Run notebooks/02_price_prediction.ipynb"
        }

    return metrics


# =====================================================
# 6. PRICE PREDICTION
# =====================================================

@app.post("/predict")
def predict(payload: dict):

    if model is None:
        raise HTTPException(
            503,
            "Model not found. Run notebooks/02_price_prediction.ipynb first."
        )

    row = {k: None for k in feature_columns}
    row.update(payload)

    X = pd.DataFrame([row], columns=feature_columns)

    for col in ["balcony", "furnishing_type"]:
        if col in X.columns and X.iloc[0][col] is not None:
            X[col] = X[col].astype("string")

    try:
        value = float(model.predict(X)[0])

    except Exception as exc:
        raise HTTPException(400, f"Prediction input error: {exc}")

    return {
        "predicted_price": value,
        "unit": "same as dataset price column",
        "model": metrics.get("model_name")
    }


# =====================================================
# 7. MAIN ANALYTICS DASHBOARD
# =====================================================

@app.get("/analytics")
def analytics(
    sector: str | None = None,
    property_type: str | None = None,
    bedrooms: int | None = None
):

    data = get_filtered_data(sector, property_type, bedrooms)

    valid_price = pd.to_numeric(
        data.get("price", pd.Series(dtype=float)),
        errors="coerce"
    ).dropna()

    valid_area = pd.to_numeric(
        data.get("area", pd.Series(dtype=float)),
        errors="coerce"
    ).dropna()

    valid_ppsf = pd.to_numeric(
        data.get("price_per_sqft", pd.Series(dtype=float)),
        errors="coerce"
    ).dropna()

    return {
        "property_count": int(len(data)),

        "average_price": (
            round(float(valid_price.mean()), 2)
            if not valid_price.empty else None
        ),

        "median_price": (
            round(float(valid_price.median()), 2)
            if not valid_price.empty else None
        ),

        "average_price_per_sqft": (
            round(float(valid_ppsf.mean()), 2)
            if not valid_ppsf.empty else None
        ),

        "median_price_per_sqft": (
            round(float(valid_ppsf.median()), 2)
            if not valid_ppsf.empty else None
        ),

        "average_area": (
            round(float(valid_area.mean()), 2)
            if not valid_area.empty else None
        ),

        "sector_count": (
            int(data["sector"].nunique())
            if "sector" in data.columns else 0
        )
    }


# =====================================================
# 8. SECTOR-WISE ANALYTICS
# =====================================================

@app.get("/analytics/sectors")
def sector_analytics(limit: int = 15):

    if df.empty or "sector" not in df.columns:
        raise HTTPException(503, "Dataset unavailable")

    data = df.copy()

    data["price"] = pd.to_numeric(data["price"], errors="coerce")

    result = (
        data.groupby("sector")
        .agg(
            property_count=("price", "count"),
            average_price=("price", "mean"),
            median_price=("price", "median")
        )
        .query("property_count >= 3")
        .sort_values("median_price", ascending=False)
        .head(min(max(limit, 1), 100))
        .reset_index()
    )

    result[["average_price", "median_price"]] = (
        result[["average_price", "median_price"]].round(2)
    )

    return clean_data(result).to_dict(orient="records")


# =====================================================
# 9. PROPERTY TYPE DISTRIBUTION
# =====================================================

@app.get("/analytics/property-types")
def property_type_analytics(
    sector: str | None = None,
    bedrooms: int | None = None
):

    data = get_filtered_data(sector, None, bedrooms)

    if "property_type" not in data.columns:
        return []

    result = (
        data["property_type"]
        .value_counts()
        .reset_index()
    )

    result.columns = ["property_type", "count"]

    return clean_data(result).to_dict(orient="records")


# =====================================================
# 10. BEDROOM DISTRIBUTION
# =====================================================

@app.get("/analytics/bedrooms")
def bedroom_analytics(
    sector: str | None = None,
    property_type: str | None = None
):

    data = get_filtered_data(sector, property_type, None)

    if "bedRoom" not in data.columns:
        return []

    data["bedRoom"] = pd.to_numeric(
        data["bedRoom"], errors="coerce"
    )

    result = (
        data["bedRoom"]
        .dropna()
        .value_counts()
        .sort_index()
        .reset_index()
    )

    result.columns = ["bedrooms", "count"]

    return clean_data(result).to_dict(orient="records")


# =====================================================
# 11. FURNISHING DISTRIBUTION
# =====================================================

@app.get("/analytics/furnishing")
def furnishing_analytics(
    sector: str | None = None,
    property_type: str | None = None,
    bedrooms: int | None = None
):

    data = get_filtered_data(sector, property_type, bedrooms)

    if "furnishing_type" not in data.columns:
        return []

    result = (
        data["furnishing_type"]
        .fillna("Unknown")
        .value_counts()
        .reset_index()
    )

    result.columns = ["furnishing_type", "count"]

    return clean_data(result).to_dict(orient="records")


# =====================================================
# 12. PRICE DISTRIBUTION
# =====================================================

@app.get("/analytics/price-distribution")
def price_distribution(
    sector: str | None = None,
    property_type: str | None = None,
    bedrooms: int | None = None
):

    data = get_filtered_data(sector, property_type, bedrooms)

    if "price" not in data.columns:
        return []

    prices = pd.to_numeric(data["price"], errors="coerce").dropna()

    if prices.empty:
        return []

    counts, edges = np.histogram(prices, bins=10)

    result = []

    for i in range(len(counts)):
        result.append({
            "price_range": (
                f"{edges[i]:.2f} - {edges[i + 1]:.2f}"
            ),
            "count": int(counts[i])
        })

    return result


# =====================================================
# 13. AREA VS PRICE ANALYTICS
# =====================================================

@app.get("/analytics/area-price")
def area_price_analytics(
    sector: str | None = None,
    property_type: str | None = None,
    bedrooms: int | None = None,
    limit: int = 500
):

    data = get_filtered_data(sector, property_type, bedrooms)

    if not {"area", "price"}.issubset(data.columns):
        return []

    data["area"] = pd.to_numeric(data["area"], errors="coerce")
    data["price"] = pd.to_numeric(data["price"], errors="coerce")

    result = data[["area", "price"]].dropna().head(
        min(max(limit, 1), 2000)
    )

    return clean_data(result).to_dict(orient="records")


# =====================================================
# 14. AVAILABLE FILTER OPTIONS
# =====================================================

@app.get("/analytics/filters")
def analytics_filters():

    if df.empty:
        raise HTTPException(503, "Dataset unavailable")

    return {
        "sectors": (
            sorted(df["sector"].dropna().astype(str).unique().tolist())
            if "sector" in df.columns else []
        ),

        "property_types": (
            sorted(df["property_type"].dropna().astype(str).unique().tolist())
            if "property_type" in df.columns else []
        ),

        "bedrooms": (
            sorted(
                pd.to_numeric(
                    df["bedRoom"], errors="coerce"
                ).dropna().unique().tolist()
            )
            if "bedRoom" in df.columns else []
        )
    }


# =====================================================
# 15. PROPERTY RECOMMENDATION
# =====================================================

@app.get("/recommend")
def recommend(
    budget_min: float,
    budget_max: float,
    bedrooms: int | None = None,
    sector: str | None = None,
    property_type: str | None = None,
    limit: int = 5
):

    if df.empty:
        raise HTTPException(503, "Dataset unavailable")

    if budget_min < 0 or budget_max < budget_min:
        raise HTTPException(400, "Invalid budget range")

    candidates = df.dropna(
        subset=["price", "area"]
    ).copy()

    candidates = candidates[
        candidates.price.between(budget_min, budget_max)
    ]

    if bedrooms is not None:
        candidates = candidates[
            candidates.bedRoom == bedrooms
        ]

    if sector:
        candidates = candidates[
            candidates.sector.astype(str).str.strip().str.lower()
            == sector.strip().lower()
        ]

    if property_type:
        candidates = candidates[
            candidates.property_type.astype(str).str.strip().str.lower()
            == property_type.strip().lower()
        ]

    if candidates.empty:
        return {
            "count": 0,
            "recommendations": []
        }

    midpoint = (budget_min + budget_max) / 2

    half_range = max(
        (budget_max - budget_min) / 2,
        1e-9
    )

    candidates["budget_match"] = (
        1 - (candidates.price - midpoint).abs() / half_range
    ).clip(0, 1)

    columns = [
        c for c in [
            "property_type",
            "society",
            "sector",
            "price",
            "price_per_sqft",
            "area",
            "bedRoom",
            "bathroom",
            "balcony",
            "furnishing_type",
            "luxury_score",
            "budget_match"
        ]
        if c in candidates.columns
    ]

    result = (
        candidates.sort_values(
            "budget_match",
            ascending=False
        )
        .head(min(max(limit, 1), 50))[columns]
        .copy()
    )

    result["budget_match"] = result["budget_match"].round(2)

    return {
        "count": len(result),
        "recommendations": clean_data(result).to_dict(
            orient="records"
        )
    }