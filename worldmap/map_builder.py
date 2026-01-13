"""Folium map construction and UI styling.

This module is only about the HTML map that users see in the browser.
It converts rows into markers, popups, and small UI panels.
"""

from __future__ import annotations

import html
from typing import Dict, Tuple

import folium
import pandas as pd
from folium.plugins import (
    Fullscreen,
    HeatMap,
    LocateControl,
    MarkerCluster,
    MeasureControl,
    MiniMap,
    Search,
)

from .config import DEFAULT_TILES


def _format_int(value) -> str:
    """Format a value as an integer string with commas."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return "Unknown"
    try:
        return f"{int(round(float(value))):,}"
    except (TypeError, ValueError):
        return "Unknown"


def _format_money(value) -> str:
    """Format a number as USD with a simple "Free" rule for zero."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return "Unknown"
    try:
        value = float(value)
    except (TypeError, ValueError):
        return "Unknown"
    if value <= 0:
        return "Free"
    return f"${value:,.0f}"


def _safe_text(value) -> str:
    """Escape text so it is safe to place inside HTML."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return "Unknown"
    return html.escape(str(value))


def _build_popup_html(row: pd.Series) -> str:
    """Build the HTML for a single popup card."""
    name = _safe_text(row.get("Location Name"))
    country = _safe_text(row.get("Country"))
    region = _safe_text(row.get("Region"))
    attraction_type = _safe_text(row.get("Attraction Type"))
    rating = row.get("Popularity Rating")
    rating_text = f"{float(rating):.1f}" if pd.notna(rating) else "Unknown"
    actual = row.get("Annual Visitors")
    predicted = row.get("Predicted Visitors")

    actual_value = float(actual) if pd.notna(actual) else 0.0
    predicted_value = float(predicted) if pd.notna(predicted) else 0.0
    max_value = max(actual_value, predicted_value, 1.0)
    actual_pct = (actual_value / max_value) * 100
    predicted_pct = (predicted_value / max_value) * 100

    badge = ""
    if bool(row.get("Is Popular")):
        badge = '<span class="badge">Popular</span>'

    return f"""
    <div class="popup-card">
        <div class="popup-title">{name} {badge}</div>
        <div class="popup-sub">{country} - {region}</div>
        <div class="popup-meta">
            <div><span class="label">Type</span><span>{attraction_type}</span></div>
            <div><span class="label">Rating</span><span>{rating_text}</span></div>
            <div><span class="label">Entry</span><span>{_format_money(row.get("Entry Fee (USD)"))}</span></div>
            <div><span class="label">Hours</span><span>{_safe_text(row.get("Operating Hours"))}</span></div>
        </div>
        <div class="popup-bars">
            <div class="bar-row">
                <span class="bar-label">Actual</span>
                <div class="bar-track">
                    <div class="bar-fill actual" style="width:{actual_pct:.1f}%"></div>
                </div>
                <span class="bar-value">{_format_int(actual)}</span>
            </div>
            <div class="bar-row">
                <span class="bar-label">Predicted</span>
                <div class="bar-track">
                    <div class="bar-fill predicted" style="width:{predicted_pct:.1f}%"></div>
                </div>
                <span class="bar-value">{_format_int(predicted)}</span>
            </div>
        </div>
        <div class="popup-notes">
            <div><span class="label">Activities</span><span>{_safe_text(row.get("Activities Offered"))}</span></div>
            <div><span class="label">Transport</span><span>{_safe_text(row.get("Nearby Transport Links"))}</span></div>
            <div><span class="label">Airports</span><span>{_safe_text(row.get("Nearby Airports"))}</span></div>
        </div>
    </div>
    """


def _add_custom_css(map_obj: folium.Map) -> None:
    """Inject CSS to style the map and popups."""
    css = """
    <style>
    @import url("https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;600&display=swap");
    :root {
        --ink: #1f2430;
        --paper: #f7f4ef;
        --accent: #f05a28;
        --accent-2: #1a9aa8;
        --accent-3: #2f6fed;
        --muted: #6b7280;
    }
    .leaflet-container {
        font-family: "Space Grotesk", "Segoe UI", sans-serif;
        background: #efe9e1;
    }
    .leaflet-popup-content {
        margin: 10px 14px;
        width: 280px !important;
    }
    .popup-card { color: var(--ink); }
    .popup-title {
        font-size: 16px;
        font-weight: 600;
        display: flex;
        align-items: center;
        gap: 6px;
        margin-bottom: 4px;
    }
    .popup-sub { color: var(--muted); font-size: 12px; margin-bottom: 8px; }
    .popup-meta, .popup-notes {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 6px 10px;
        font-size: 12px;
        margin-bottom: 8px;
    }
    .label { color: var(--muted); display: block; font-size: 10px; letter-spacing: 0.02em; }
    .popup-bars { display: grid; gap: 6px; margin-bottom: 8px; }
    .bar-row { display: grid; grid-template-columns: 64px 1fr 70px; gap: 6px; align-items: center; }
    .bar-label { font-size: 11px; color: var(--muted); }
    .bar-track {
        height: 8px;
        background: #e5e7eb;
        border-radius: 999px;
        overflow: hidden;
    }
    .bar-fill { height: 100%; border-radius: 999px; }
    .bar-fill.actual { background: var(--accent); }
    .bar-fill.predicted { background: var(--accent-2); }
    .bar-value { font-size: 11px; text-align: right; color: var(--ink); }
    .badge {
        font-size: 10px;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        padding: 2px 6px;
        border-radius: 999px;
        background: rgba(240, 90, 40, 0.15);
        color: var(--accent);
    }
    #map-info {
        position: fixed;
        top: 18px;
        left: 18px;
        background: rgba(247, 244, 239, 0.9);
        border: 1px solid rgba(31, 36, 48, 0.1);
        border-radius: 14px;
        padding: 14px 16px;
        width: 260px;
        z-index: 9999;
        box-shadow: 0 12px 30px rgba(31, 36, 48, 0.15);
    }
    .map-title { font-size: 16px; font-weight: 600; margin-bottom: 4px; }
    .map-sub { font-size: 12px; color: var(--muted); margin-bottom: 10px; }
    .stat-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px; }
    .stat-card { background: white; border-radius: 10px; padding: 8px; }
    .stat-label { font-size: 10px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.08em; }
    .stat-value { font-size: 14px; font-weight: 600; }
    #type-legend {
        position: fixed;
        right: 18px;
        top: 18px;
        background: rgba(247, 244, 239, 0.95);
        border: 1px solid rgba(31, 36, 48, 0.1);
        border-radius: 14px;
        padding: 12px 14px;
        z-index: 9999;
        max-width: 220px;
        box-shadow: 0 12px 30px rgba(31, 36, 48, 0.1);
    }
    .legend-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        font-weight: 600;
        margin-bottom: 6px;
    }
    .legend-toggle {
        border: none;
        background: transparent;
        font-size: 14px;
        cursor: pointer;
        color: var(--muted);
    }
    .legend-items { display: grid; gap: 6px; font-size: 12px; }
    .legend-item { display: flex; align-items: center; gap: 8px; }
    .legend-swatch { width: 12px; height: 12px; border-radius: 4px; }
    </style>
    """
    map_obj.get_root().html.add_child(folium.Element(css))


def _add_info_panel(
    map_obj: folium.Map,
    stats: Dict[str, float],
    popularity_thresholds: Tuple[float, float],
    model_info: Dict[str, float],
) -> None:
    """Add the top-left info panel with quick stats."""
    popularity_threshold, visitor_threshold = popularity_thresholds
    model_name = model_info.get("model", "Regression")
    html_block = f"""
    <div id="map-info">
        <div class="map-title">World Popular Attractions</div>
        <div class="map-sub">Highlighting top destinations for travelers.</div>
        <div class="stat-grid">
            <div class="stat-card">
                <div class="stat-label">Attractions</div>
                <div class="stat-value">{int(stats["total"]):,}</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Countries</div>
                <div class="stat-value">{int(stats["countries"]):,}</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Popular Spots</div>
                <div class="stat-value">{int(stats["popular"]):,}</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Avg Rating</div>
                <div class="stat-value">{stats["avg_rating"]:.1f}</div>
            </div>
        </div>
        <div class="map-sub" style="margin-top:10px;">
            Popular = rating >= {popularity_threshold:.1f} or visitors >= {int(visitor_threshold):,}
        </div>
        <div class="map-sub">Prediction model: {html.escape(model_name)}</div>
    </div>
    """
    map_obj.get_root().html.add_child(folium.Element(html_block))


def _add_type_legend(map_obj: folium.Map, type_colors: Dict[str, str]) -> None:
    """Add a small legend so users can understand marker colors."""
    items = "\n".join(
        f'<div class="legend-item"><span class="legend-swatch" '
        f'style="background:{color}"></span>{html.escape(atype)}</div>'
        for atype, color in type_colors.items()
    )
    html_block = f"""
    <div id="type-legend">
        <div class="legend-header">
            <span>Attraction Types</span>
            <button class="legend-toggle" onclick="toggleLegend()">Hide</button>
        </div>
        <div class="legend-items" id="legend-items">
            {items}
        </div>
    </div>
    <script>
        function toggleLegend() {{
            var items = document.getElementById('legend-items');
            var btn = document.querySelector('.legend-toggle');
            if (items.style.display === 'none') {{
                items.style.display = 'grid';
                btn.innerText = 'Hide';
            }} else {{
                items.style.display = 'none';
                btn.innerText = 'Show';
            }}
        }}
    </script>
    """
    map_obj.get_root().html.add_child(folium.Element(html_block))


def create_map(
    data: pd.DataFrame,
    model_info: Dict[str, float],
    popularity_thresholds: Tuple[float, float],
) -> folium.Map:
    """Build the interactive map with layers, popups, and overlays."""
    # Use the average coordinates as a simple global center.
    center = [data["Latitude"].mean(), data["Longitude"].mean()]
    map_obj = folium.Map(
        location=center,
        zoom_start=3,
        tiles=DEFAULT_TILES,
        prefer_canvas=True,
    )

    _add_custom_css(map_obj)

    # A small custom color palette for attraction types.
    palette = [
        "#f05a28",
        "#1a9aa8",
        "#2f6fed",
        "#f2b705",
        "#2f9d55",
        "#e33a6e",
        "#6a4c93",
        "#0f7b6c",
    ]
    unique_types = list(data["Attraction Type"].dropna().unique())
    type_colors = {
        atype: palette[i % len(palette)] for i, atype in enumerate(unique_types)
    }

    # Heatmap uses weighted visitors for stronger hotspots.
    heat_data = data[["Latitude", "Longitude", "Visitors Weight"]].values.tolist()
    HeatMap(
        heat_data,
        radius=12,
        blur=18,
        name="Visitor Heatmap",
        min_opacity=0.35,
    ).add_to(map_obj)

    # Cluster markers so the map stays readable when zoomed out.
    marker_cluster = MarkerCluster(name="All Attractions").add_to(map_obj)

    for _, row in data.iterrows():
        # Create the popup and tooltip for each attraction.
        popup_html = _build_popup_html(row)
        popup = folium.Popup(popup_html, max_width=320)
        tooltip = folium.Tooltip(_safe_text(row.get("Location Name")))

        rating = row.get("Popularity Rating")
        if pd.notna(rating):
            radius = max(4, min(10, 3 + float(rating) * 1.2))
        else:
            radius = 6

        is_popular = bool(row.get("Is Popular"))
        if is_popular:
            radius = min(radius + 2, 12)

        color = type_colors.get(row.get("Attraction Type"), "#6b7280")
        folium.CircleMarker(
            location=[row["Latitude"], row["Longitude"]],
            radius=radius,
            color=color,
            weight=2 if is_popular else 1,
            fill=True,
            fill_color=color,
            fill_opacity=0.95 if is_popular else 0.8,
            tooltip=tooltip,
            popup=popup,
        ).add_to(marker_cluster)

    avg_rating = data["Popularity Rating"].mean()
    if pd.isna(avg_rating):
        avg_rating = 0.0

    # Basic stats for the info panel at the top-left.
    stats = {
        "total": len(data),
        "countries": data["Country"].nunique(),
        "popular": int(data["Is Popular"].sum()),
        "avg_rating": float(avg_rating),
    }

    _add_info_panel(map_obj, stats, popularity_thresholds, model_info)
    _add_type_legend(map_obj, type_colors)

    MiniMap(toggle_display=True).add_to(map_obj)
    Fullscreen().add_to(map_obj)
    LocateControl(auto_start=False).add_to(map_obj)
    map_obj.add_child(MeasureControl())
    Search(
        layer=marker_cluster,
        search_label="Location Name",
        placeholder="Search attractions",
    ).add_to(map_obj)

    folium.LayerControl(collapsed=False).add_to(map_obj)
    return map_obj
