"""Entry point for the world map pipeline.

This is the "main script" that connects all steps together.
"""

from __future__ import annotations

import webbrowser

from .config import (
    DATA_PATH,
    K_RANGE,
    OUTPUT_HTML,
    POPULARITY_QUANTILE,
    VISITOR_QUANTILE,
)
from .data import add_popularity_flags, add_visitor_weights, load_data
from .map_builder import create_map
from .modeling import (
    attach_predictions,
    cluster_data,
    encode_attraction_types,
    find_optimal_kmeans_k,
    train_best_model,
)


def main(open_browser: bool = True) -> None:
    """Run the full pipeline and write the HTML map."""
    data = load_data(DATA_PATH)
    data = add_visitor_weights(data)
    data, _ = encode_attraction_types(data)

    # Clustering groups nearby locations to help the map feel organized.
    optimal_k = find_optimal_kmeans_k(data, k_range=K_RANGE)
    data, _ = cluster_data(data, n_clusters=optimal_k)

    # Train a model to estimate visitors and use it for the popup chart.
    features = data[["Latitude", "Longitude", "Encoded Attraction Type"]]
    target = data["Annual Visitors"]
    model, model_info = train_best_model(features, target)
    data = attach_predictions(data, model)

    # Decide which attractions should be marked as popular.
    data, popularity_threshold, visitor_threshold = add_popularity_flags(
        data, POPULARITY_QUANTILE, VISITOR_QUANTILE
    )

    map_obj = create_map(
        data,
        model_info=model_info,
        popularity_thresholds=(popularity_threshold, visitor_threshold),
    )
    map_obj.save(str(OUTPUT_HTML))

    if open_browser:
        webbrowser.open(OUTPUT_HTML.resolve().as_uri())


if __name__ == "__main__":
    main()
