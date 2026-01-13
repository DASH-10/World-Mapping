"""Data loading and feature preparation for the map pipeline.

Beginner friendly note:
This module is only about reading the CSV and preparing columns so the rest
of the project can work without surprises.
"""

from __future__ import annotations

from typing import Tuple

import pandas as pd


REQUIRED_COLUMNS = [
    "Location Name",
    "Latitude",
    "Longitude",
    "Attraction Type",
    "Annual Visitors",
    "Country",
    "Popularity Rating",
]

TEXT_COLUMNS = [
    "Location Name",
    "Country",
    "Continent",
    "Region",
    "Attraction Type",
    "Nearby Transport Links",
    "Operating Hours",
    "Seasonality",
    "Nearby Accommodations",
    "Activities Offered",
    "Environmental Factors",
    "Nearby Airports",
    "State/Territory",
]

NUMERIC_COLUMNS = [
    "Latitude",
    "Longitude",
    "Annual Visitors",
    "Popularity Rating",
    "Entry Fee (USD)",
    "City Latitude",
    "City Longitude",
]


def load_data(csv_path) -> pd.DataFrame:
    """Read the CSV and normalize key columns.

    - Strips column name spacing
    - Converts numeric columns to numbers
    - Fills missing text with "Unknown"
    - Drops rows that are missing critical fields
    """
    data = pd.read_csv(csv_path)
    data.columns = [col.strip() for col in data.columns]

    for col in NUMERIC_COLUMNS:
        if col in data.columns:
            # Remove commas first (ex: "1,000,000") before numeric conversion.
            data[col] = (
                data[col]
                .astype(str)
                .str.replace(",", "", regex=False)
                .str.strip()
            )
            data[col] = pd.to_numeric(data[col], errors="coerce")

    for col in TEXT_COLUMNS:
        if col in data.columns:
            # Text fields are easier to display if they are always strings.
            data[col] = data[col].fillna("Unknown").astype(str)

    # Drop rows that cannot be placed on the map (missing critical columns).
    data = data.dropna(subset=REQUIRED_COLUMNS)
    return data


def add_popularity_flags(
    data: pd.DataFrame,
    popularity_quantile: float,
    visitor_quantile: float,
) -> Tuple[pd.DataFrame, float, float]:
    """Flag rows as popular using quantile thresholds.

    We call something popular if it ranks high by rating or by visitors.
    """
    # Quantiles give a flexible cutoff even when the dataset grows.
    popularity_threshold = data["Popularity Rating"].quantile(popularity_quantile)
    visitor_threshold = data["Annual Visitors"].quantile(visitor_quantile)

    data["Is Popular"] = (
        (data["Popularity Rating"] >= popularity_threshold)
        | (data["Annual Visitors"] >= visitor_threshold)
    )
    return data, float(popularity_threshold), float(visitor_threshold)


def add_visitor_weights(data: pd.DataFrame) -> pd.DataFrame:
    """Scale visitors to [0, 1] for heatmap intensity.

    This keeps heatmap values consistent even if the raw visitor numbers
    are very large.
    """
    # Scale visitors for a balanced heatmap intensity.
    max_visitors = data["Annual Visitors"].max()
    if pd.notna(max_visitors) and max_visitors > 0:
        data["Visitors Weight"] = data["Annual Visitors"] / max_visitors
    else:
        data["Visitors Weight"] = 0
    return data
