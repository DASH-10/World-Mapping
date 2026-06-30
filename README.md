# World Map: Popular Attractions

**What it does:** Turns a CSV into a shareable interactive HTML map with clustered markers, a heatmap layer, and location popups (Folium).

## Purpose (simple and clear)
I built this project to turn `World.csv` into an interactive world map. The map
highlights popular tourist attractions so a traveler can quickly spot the top
places in the country they are visiting.

## What you get
- `World.html` with an interactive map you can share.
- A heatmap that shows where visitor activity is strongest.
- Clustered markers so the map stays readable.
- Highlighted markers for popular destinations.
- Popups with details like type, rating, entry fee, and visitors.

## How the code works (step by step)
1. **Load and clean the CSV**
   - Reads `World.csv` from the project root.
   - Converts numeric columns like visitors and rating into numbers.
   - Fills missing text values with "Unknown" so popups do not break.
   - Drops rows that do not have required fields (like coordinates).

2. **Prepare extra features**
   - Creates a visitors weight (0 to 1) so the heatmap intensity is balanced.
   - Encodes the attraction type into a number for modeling.

3. **Clustering (optional but helpful)**
   - Uses KMeans to group nearby attractions.
   - This makes the map feel organized and helps with visual grouping.

4. **Visitor prediction**
   - Trains a simple model (Linear Regression vs Random Forest).
   - Keeps whichever model performs better on a test split.
   - Adds `Predicted Visitors` to each row for display in the popup.

5. **Popularity rule**
   - A location is marked as popular if it is in the top 20% for rating
     or in the top 20% for visitors (these thresholds are adjustable).

6. **Map rendering**
   - Builds a Folium map with layers, popups, and panels.
   - Highlights popular spots with larger, clearer markers.
   - Writes the final `World.html` file.

## Why the project is structured this way
I split the code into clear modules so each file does one job:
- One file for data loading
- One file for modeling
- One file for map rendering
- One file to run everything

This keeps the project easier to read and easier to change later.

## Project structure
```
World Mapping/
  World.csv
  World.html
  World_proje.py
  requirements.txt
  worldmap/
    __init__.py
    config.py
    data.py
    main.py
    map_builder.py
    modeling.py
```

## File responsibilities (quick guide)
- `World_proje.py`
  - Main entrypoint. Runs the full pipeline.

- `worldmap/config.py`
  - Settings like file paths and popularity thresholds.

- `worldmap/data.py`
  - Reads the CSV, cleans it, and adds popularity flags.

- `worldmap/modeling.py`
  - Encodes attraction types, clusters the data, and predicts visitors.

- `worldmap/map_builder.py`
  - Builds the map, popups, legend, and animation.

- `worldmap/main.py`
  - Orchestrates the full pipeline in order.

## Popularity rule (details)
The default rule is:
- Popular if `Popularity Rating` is in the top 20% **OR**
- Popular if `Annual Visitors` is in the top 20%

You can change this in `worldmap/config.py` by adjusting:
- `POPULARITY_QUANTILE`
- `VISITOR_QUANTILE`

## Installation
```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

## Run
```powershell
python World_proje.py
```
This generates `World.html` and opens it in your browser.

## Data expectations (World.csv)
Required columns (case-sensitive):
- `Location Name`
- `Latitude`
- `Longitude`
- `Attraction Type`
- `Annual Visitors`
- `Country`
- `Popularity Rating`

Extra columns are optional but improve the popup content.

## Troubleshooting
- Map is empty: check that `World.csv` is in the project root.
- Popups show "Unknown": the CSV might be missing values.
- Numbers look wrong: make sure numeric columns are not mixed with text.

## Notes
- Predictions are for display and comparison only, not official forecasts.
- The map uses a Google Font for style; offline use falls back to system fonts.
