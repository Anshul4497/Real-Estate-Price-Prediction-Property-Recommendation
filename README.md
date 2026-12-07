# Real Estate Intelligence — Gurgaon

A starter end-to-end project built around the supplied `gurgaon_properties_cleaned_v2.csv` dataset.

## Modules
1. **Price prediction:** regression pipeline with imputation, scaling and one-hot encoding.
2. **Analytics:** descriptive market KPIs and sector/property visualizations.
3. **Recommendations:** transparent filter-and-rank similar-listing recommendations based on budget, BHK, sector and property type.
4. **FastAPI + frontend:** JSON API and a simple HTML/CSS/JavaScript dashboard.

## Important dataset notes
- The supplied file has 3,803 rows and 23 columns.
- `price_per_sqft` is excluded from model predictors because it is derived from `price` and `area` and would leak target information.
- `areaWithType` is excluded as free text in this starter pipeline.
- Verify the unit of `price` before displaying predictions. Sample values such as `0.82` may represent crore, but confirm this from your original source.
- Investigate unusual area/price-per-sqft values before production use. Do not automatically assume they are valid or invalid.
- The recommendation module ranks listings in the supplied dataset; it is not a collaborative-filtering model and does not assess legal title, construction quality or investment suitability.

## Setup (Windows PowerShell)
```powershell
cd Real_Estate_Intelligence_Project
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run notebooks
```powershell
jupyter notebook
```
Run in order:
1. `notebooks/01_dataset_audit_eda.ipynb`
2. `notebooks/02_price_prediction.ipynb` — creates model artifacts in `models/`
3. `notebooks/03_analytics.ipynb`
4. `notebooks/04_recommendation_system.ipynb`

## Start API
After running notebook 02:
```powershell
uvicorn backend.main:app --reload
```
API docs: http://127.0.0.1:8000/docs

## Start frontend
Open `frontend/index.html` in a browser. The API must be running at `http://127.0.0.1:8000`.
If the browser blocks local file requests, serve the frontend:
```powershell
cd frontend
python -m http.server 5500
```
Then open http://127.0.0.1:5500.

## API endpoints
- `GET /`
- `GET /health`
- `GET /model-info`
- `POST /predict`
- `GET /analytics`
- `GET /analytics/sectors`
- `GET /recommend?budget_min=0.7&budget_max=1.0&bedrooms=3`

## Prediction input
The API accepts a JSON object with dataset feature names. The frontend provides a subset of common fields; omitted model fields are imputed by the trained preprocessing pipeline. For best results, supply the full feature set used by the model.

## Limitations
This is a learning/portfolio starter, not a production valuation service. It does not include authentication, database persistence, listing verification, geospatial distance calculations, live market feeds, monitoring, or legal/financial due diligence.\n