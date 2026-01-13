"""Modeling utilities for clustering and visitor predictions.

This file handles the "math" part of the project:
- grouping nearby attractions (clustering)
- estimating visitor numbers (prediction)
"""

from __future__ import annotations

from typing import Dict, Tuple

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import GridSearchCV, train_test_split
from sklearn.preprocessing import LabelEncoder


def encode_attraction_types(data: pd.DataFrame) -> Tuple[pd.DataFrame, LabelEncoder]:
    """Convert attraction types into numeric labels.

    Models like KMeans and regressors work with numbers, not text.
    """
    encoder = LabelEncoder()
    data["Encoded Attraction Type"] = encoder.fit_transform(
        data["Attraction Type"].astype(str)
    )
    return data, encoder


def find_optimal_kmeans_k(data: pd.DataFrame, k_range=(2, 10)) -> int:
    """Estimate a reasonable K using a simple elbow heuristic.

    The idea: as K grows, SSE drops fast at first, then slows down.
    We pick the point where the drop starts to slow.
    """
    lat_long = data[["Latitude", "Longitude"]]
    sse = []
    possible_k = list(range(k_range[0], k_range[1] + 1))
    for k in possible_k:
        kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
        kmeans.fit(lat_long)
        sse.append(kmeans.inertia_)

    # If we do not have enough points for a diff, just return the first K.
    if len(sse) < 2:
        return possible_k[0]

    # Look for the biggest drop between SSE values (simple elbow idea).
    diffs = np.diff(sse)
    best_index = int(np.argmin(diffs)) + 1
    return possible_k[min(best_index, len(possible_k) - 1)]


def cluster_data(data: pd.DataFrame, n_clusters: int) -> Tuple[pd.DataFrame, KMeans]:
    """Assign a cluster label to each attraction.

    Clusters help group nearby spots for visual structure.
    """
    lat_long = data[["Latitude", "Longitude"]]
    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    data["Cluster"] = kmeans.fit_predict(lat_long)
    return data, kmeans


def train_best_model(X: pd.DataFrame, y: pd.Series) -> Tuple[object, Dict[str, float]]:
    """Train candidate regressors and return the best performer.

    We compare a linear model against a random forest and keep the stronger one.
    """
    scores = {}
    if len(X) < 10:
        # Very small datasets do not support complex models well.
        model = LinearRegression()
        model.fit(X, y)
        scores["model"] = "LinearRegression"
        return model, scores

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    lin_reg = LinearRegression()
    lin_reg.fit(X_train, y_train)
    scores["linear_r2"] = float(lin_reg.score(X_test, y_test))

    rf = RandomForestRegressor(random_state=42)
    param_grid = {
        "n_estimators": [80, 120],
        "max_depth": [6, 10, None],
    }
    rf_grid = GridSearchCV(rf, param_grid, cv=3, n_jobs=-1)
    rf_grid.fit(X_train, y_train)
    best_rf = rf_grid.best_estimator_
    scores["rf_r2"] = float(best_rf.score(X_test, y_test))

    if scores.get("rf_r2", -1) >= scores.get("linear_r2", -1):
        best_rf.fit(X, y)
        scores["model"] = "RandomForestRegressor"
        return best_rf, scores

    lin_reg.fit(X, y)
    scores["model"] = "LinearRegression"
    return lin_reg, scores


def attach_predictions(data: pd.DataFrame, model) -> pd.DataFrame:
    """Attach model predictions as a new column.

    Predictions are clamped to zero so we do not display negative visitors.
    """
    # Use the same feature set as training for consistent predictions.
    features = data[["Latitude", "Longitude", "Encoded Attraction Type"]]
    predictions = model.predict(features)
    predictions = np.clip(predictions, a_min=0, a_max=None)
    data["Predicted Visitors"] = predictions
    return data
