# Execution Results — Real Estate Intelligence Project

All four supplied notebooks executed successfully in the provided project environment, and the FastAPI endpoints were smoke-tested successfully.

## Dataset
- Rows: 3,803
- Columns: 23
- Rows with non-null `price` used for training: 3,785
- Exact duplicate rows reported by EDA: 126
- Unique sectors: 113
- Average `price`: 2.5058 (source units; verify whether the dataset uses crore)
- Median `price`: 1.5 (source units; verify whether the dataset uses crore)
- Median `price_per_sqft`: 9,000

## Price model results
Random 80/20 train/test split, `random_state=42`. `price_per_sqft` and `areaWithType` excluded from predictors. Missing predictor values are imputed inside the sklearn pipeline.

| Model | MAE | RMSE | R² |
|---|---:|---:|---:|
| ExtraTrees | 0.589376 | 1.308372 | 0.809649 |
| RandomForest | 0.598643 | 1.319039 | 0.806532 |
| GradientBoosting | 0.681887 | 1.290709 | 0.814754 |
| Ridge | 0.910328 | 1.704081 | 0.677096 |

The saved model is **ExtraTrees**, selected by lowest MAE. GradientBoosting has the best R² and lowest RMSE in this run. Values are in the same unit as the dataset's `price` target. Verify the unit before translating errors into rupees/lakhs/crores.

## Example held-out row
- Actual target: 1.30
- ExtraTrees prediction: 1.08154

## Analytics
- Property count: 3,803
- Average price: 2.505804
- Median price: 1.5
- Median price per sq. ft.: 9,000
- Unique sectors: 113
- Property types: flat 2,943; house 860

## API smoke tests
The following endpoints returned HTTP 200:
- `GET /`
- `GET /health`
- `GET /model-info`
- `GET /analytics`
- `GET /analytics/sectors?limit=3`
- `GET /recommend?budget_min=0.7&budget_max=1.0&bedrooms=3&limit=3`
- `POST /predict` with a sample property payload

## Important limitations before presenting this as a final project
1. EDA reports 126 exact duplicate rows. The current training notebook does not remove them; deduplicate and rerun evaluation before trusting the scores.
2. The current split is random, not grouped by society/sector or time. Performance on unseen locations/listings may be lower.
3. The dataset price unit must be confirmed from the source. Do not label predictions as INR/crore until verified.
4. The notebook compares four models (Ridge, RandomForest, ExtraTrees, GradientBoosting); XGBoost/CatBoost/LightGBM are not yet included in this executed training notebook.
5. The current recommendation endpoint is transparent filter-and-budget ranking, not true KNN/cosine similarity yet. The notebook fits a nearest-neighbor index but its displayed recommendation function uses filtering and budget-midpoint ranking.
6. The prediction endpoint uses a dict payload and the model's stored preprocessing pipeline; the frontend form exposes only a subset of all trained features, so missing fields are imputed. Add a complete validated schema and feature descriptions before deployment.
7. This is a portfolio prototype, not a professional property valuation or investment recommendation service.
