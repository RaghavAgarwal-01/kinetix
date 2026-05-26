# kinetix/automl.py
import pandas as pd
import numpy as np
import pickle
import os
import json

from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor, GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression, LinearRegression
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    mean_squared_error, r2_score, confusion_matrix
)

DATA_DIR = "data"
os.makedirs(DATA_DIR, exist_ok=True)


def analyze_data(csv_path: str) -> dict:
    """
    Read a CSV and extract a summary for the LLM to reason about.
    Returns a dict with column info, dtypes, nulls, sample rows.
    """
    df = pd.read_csv(csv_path)

    summary = {
        "shape": {"rows": len(df), "cols": len(df.columns)},
        "columns": []
    }

    for col in df.columns:
        col_info = {
            "name": col,
            "dtype": str(df[col].dtype),
            "null_count": int(df[col].isnull().sum()),
            "unique_count": int(df[col].nunique()),
            "sample_values": df[col].dropna().head(5).tolist()
        }
        summary["columns"].append(col_info)

    return summary


def preprocess(csv_path: str, strategy: dict) -> dict:
    """
    Apply LLM-decided preprocessing strategy to the CSV.
    strategy = {
        target: str,
        problem: "classification" | "regression",
        drop: [col names to drop],
        encode: [categorical cols to label encode],
        scale: [numeric cols to standard scale]
    }
    Saves processed arrays to disk, returns metadata.
    """
    df = pd.read_csv(csv_path)

    target_col  = strategy["target"]
    drop_cols   = strategy.get("drop", [])
    encode_cols = strategy.get("encode", [])
    scale_cols  = strategy.get("scale", [])

    # Drop irrelevant columns
    df = df.drop(columns=[c for c in drop_cols if c in df.columns], errors='ignore')

    # Drop rows where target is null
    df = df.dropna(subset=[target_col])

    # Fill remaining nulls — median for numeric, mode for categorical
    for col in df.columns:
        if col == target_col:
            continue
        if df[col].dtype in ['float64', 'int64']:
            df[col] = df[col].fillna(df[col].median())
        else:
            df[col] = df[col].fillna(df[col].mode()[0])

    # Encode categorical columns
    encoders = {}
    for col in encode_cols:
        if col in df.columns:
            le = LabelEncoder()
            df[col] = le.fit_transform(df[col].astype(str))
            encoders[col] = le

    # Encode target if classification
    if strategy["problem"] == "classification":
        le_target = LabelEncoder()
        df[target_col] = le_target.fit_transform(df[target_col].astype(str))
        encoders["__target__"] = le_target

    # Separate features and target
    X = df.drop(columns=[target_col])
    y = df[target_col]

    # Drop any remaining non-numeric columns
    X = X.select_dtypes(include=[np.number])

    # Scale specified columns
    scaler = None
    if scale_cols:
        cols_to_scale = [c for c in scale_cols if c in X.columns]
        if cols_to_scale:
            scaler = StandardScaler()
            X[cols_to_scale] = scaler.fit_transform(X[cols_to_scale])

    # Train/test split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    # Save to disk so train() can pick up
    run_data = {
        "X_train": X_train.values.tolist(),
        "X_test":  X_test.values.tolist(),
        "y_train": y_train.tolist(),
        "y_test":  y_test.tolist(),
        "feature_names": X.columns.tolist(),
        "problem": strategy["problem"]
    }

    data_path = os.path.join(DATA_DIR, f"{strategy['run_id']}_data.json")
    with open(data_path, "w") as f:
        json.dump(run_data, f)

    return {
        "rows": len(df),
        "features": len(X.columns),
        "train_size": len(X_train),
        "test_size": len(X_test),
        "problem": strategy["problem"],
        "run_id": strategy["run_id"]
    }


def train(run_id: str, problem: str) -> dict:
    """
    Load preprocessed data, train the best model for the problem type.
    Saves model to disk.
    """
    data_path = os.path.join(DATA_DIR, f"{run_id}_data.json")
    with open(data_path) as f:
        data = json.load(f)

    X_train = np.array(data["X_train"])
    y_train = np.array(data["y_train"])

    # Pick model based on problem type
    if problem == "classification":
        model = RandomForestClassifier(n_estimators=100, random_state=42)
    else:
        model = RandomForestRegressor(n_estimators=100, random_state=42)

    model.fit(X_train, y_train)

    # Save model
    model_path = os.path.join(DATA_DIR, f"{run_id}_model.pkl")
    with open(model_path, "wb") as f:
        pickle.dump(model, f)

    return {"run_id": run_id, "problem": problem, "model": "RandomForest"}


def evaluate(run_id: str, problem: str) -> dict:
    """
    Load model + test data, compute metrics.
    """
    data_path  = os.path.join(DATA_DIR, f"{run_id}_data.json")
    model_path = os.path.join(DATA_DIR, f"{run_id}_model.pkl")

    with open(data_path) as f:
        data = json.load(f)

    with open(model_path, "rb") as f:
        model = pickle.load(f)

    X_test = np.array(data["X_test"])
    y_test = np.array(data["y_test"])
    features = data["feature_names"]

    y_pred = model.predict(X_test)

    if problem == "classification":
        metrics = {
            "accuracy":  round(float(accuracy_score(y_test, y_pred)), 4),
            "precision": round(float(precision_score(y_test, y_pred, average='weighted', zero_division=0)), 4),
            "recall":    round(float(recall_score(y_test, y_pred, average='weighted', zero_division=0)), 4),
            "f1":        round(float(f1_score(y_test, y_pred, average='weighted', zero_division=0)), 4),
            "confusion_matrix": confusion_matrix(y_test, y_pred).tolist()
        }
    else:
        metrics = {
            "mse":  round(float(mean_squared_error(y_test, y_pred)), 4),
            "rmse": round(float(np.sqrt(mean_squared_error(y_test, y_pred))), 4),
            "r2":   round(float(r2_score(y_test, y_pred)), 4)
        }

    # Feature importance
    importances = model.feature_importances_
    feature_importance = dict(sorted(
        zip(features, [round(float(i), 4) for i in importances]),
        key=lambda x: x[1],
        reverse=True
    ))

    return {
        "run_id": run_id,
        "problem": problem,
        "metrics": metrics,
        "feature_importance": feature_importance
    }