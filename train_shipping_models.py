
"""Shipping lead-time modelling pipeline.
IMPORTANT: This dataset currently contains suspicious multi-year order-to-ship gaps.
The pipeline flags these records and trains only when the user explicitly enables
training after validating the source dates. Do not treat factory counterfactuals as
causal estimates: historical data has no observed factory-origin field.
"""
from pathlib import Path
import argparse, json
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "Nassau_Candy_Processed.csv"
OUT = ROOT / "outputs" / "tables"
OUT.mkdir(parents=True, exist_ok=True)

def main(allow_suspicious_dates=False):
    df = pd.read_csv(DATA)
    df["Order Date parsed"] = pd.to_datetime(df["Order Date parsed"], errors="coerce")
    df["Ship Date parsed"] = pd.to_datetime(df["Ship Date parsed"], errors="coerce")
    df["Lead Time Days"] = (df["Ship Date parsed"] - df["Order Date parsed"]).dt.days
    valid = df.dropna(subset=["Lead Time Days"]).copy()
    # A conservative anomaly screen: multi-year durations are flagged, not silently deleted.
    suspicious = valid[valid["Lead Time Days"] > 365]
    suspicious.to_csv(OUT / "date_anomalies_over_365_days.csv", index=False)
    if len(suspicious) and not allow_suspicious_dates:
        print(f"STOP: {len(suspicious)} rows have lead time >365 days. Verify date format/source before modelling.")
        print("No model was trained. To proceed for exploratory demonstration only, rerun with --allow-suspicious-dates.")
        return
    features = ["Product Name", "Division", "Region", "Ship Mode", "Units", "Sales", "Cost", "Gross Profit"]
    X, y = valid[features], valid["Lead Time Days"]
    cat = ["Product Name", "Division", "Region", "Ship Mode"]
    num = ["Units", "Sales", "Cost", "Gross Profit"]
    prep = ColumnTransformer([
        ("cat", Pipeline([("impute", SimpleImputer(strategy="most_frequent")),
                          ("encode", OneHotEncoder(handle_unknown="ignore"))]), cat),
        ("num", Pipeline([("impute", SimpleImputer(strategy="median")),
                          ("scale", StandardScaler())]), num)
    ])
    models = {
        "Linear Regression": LinearRegression(),
        "Random Forest": RandomForestRegressor(n_estimators=250, random_state=42, min_samples_leaf=2),
        "Gradient Boosting": GradientBoostingRegressor(random_state=42)
    }
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=.2, random_state=42)
    rows=[]
    for name, estimator in models.items():
        pipe=Pipeline([("prep", prep), ("model", estimator)])
        pipe.fit(Xtr,ytr)
        pred=pipe.predict(Xte)
        rows.append({"Model":name, "MAE":mean_absolute_error(yte,pred),
                     "RMSE":mean_squared_error(yte,pred)**.5, "R2":r2_score(yte,pred)})
    pd.DataFrame(rows).sort_values("RMSE").to_csv(OUT/"model_evaluation.csv",index=False)
    print(pd.DataFrame(rows).sort_values("RMSE").to_string(index=False))

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--allow-suspicious-dates", action="store_true")
    main(p.parse_args().allow_suspicious_dates)
