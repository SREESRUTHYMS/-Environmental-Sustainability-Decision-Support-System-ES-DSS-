"""
ES-DSS Bangladesh (2015-2025)
Environmental Sustainability Decision Support System
Dash Dashboard - Stage 4 (Updated)
Changes:
  - GEE multi-layer map year syncs with main year slider
  - Legends displayed as colour gradient blocks (left to right)
  - GEE year dropdown removed (slider controls everything)
"""

import dash
from dash import dcc, html, Input, Output, State, dash_table
import dash_bootstrap_components as dbc
import dash_leaflet as dl
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import json
import os
import requests

from gee_layers import get_layer_tiles

# ════════════════════════════════════════════════════════════
# DATA LOADING
# ════════════════════════════════════════════════════════════
DATA_DIR  = os.path.join('..', 'data', 'statistics')
BOUND_DIR = os.path.join('..', 'data', 'boundaries')

master = pd.read_csv(os.path.join(DATA_DIR, 'master_dataset.csv'))
esi    = pd.read_csv(os.path.join(DATA_DIR, 'esi_results.csv'))
trends = pd.read_csv(os.path.join(DATA_DIR, 'trend_results.csv'))

df = master.merge(esi, on=['year', 'district'], how='left')

YEARS     = sorted(df['year'].unique())
DISTRICTS = sorted(df['district'].unique())

# ── Indicator metadata ────────────────────────────────────────
INDICATOR_LABELS = {
    'AQI_PM25_proxy'    : 'Air Quality Index (PM2.5 proxy)',
    'PM25_ug_m3'        : 'PM2.5 (µg/m³)',
    'NO2_ug_m3'         : 'NO2 (µg/m³)',
    'LST_degC'          : 'Land Surface Temperature (°C)',
    'UHI_degC'          : 'Urban Heat Island Intensity (°C)',
    'AirTemp_degC'      : 'Air Temperature (°C)',
    'Dewpoint_degC'     : 'Dewpoint / Humidity (°C)',
    'Rainfall_mm'       : 'Annual Rainfall (mm)',
    'Drought_Index'     : 'Drought Index (SPI proxy)',
    'NDVI'              : 'NDVI (Vegetation Index)',
    'EVI'               : 'EVI (Enhanced Vegetation Index)',
    'TreeCover_frac'    : 'Tree Cover Fraction',
    'MNDWI'             : 'MNDWI (Water Index)',
    'JRC_Water_pct'     : 'Surface Water Occurrence (%)',
    'NDBI'              : 'NDBI (Built-up Index)',
    'PopDensity_per_km2': 'Population Density (per km²)',
    'SoilOC_g_per_kg'   : 'Soil Organic Carbon (g/kg)',
    'Fire_T21_K'        : 'Forest Fire Brightness Temp (K)',
    'ESI'               : 'Environmental Sustainability Index (ESI)',
}

INDICATOR_COLORSCALES = {
    'AQI_PM25_proxy'    : 'Reds',
    'PM25_ug_m3'        : 'Reds',
    'NO2_ug_m3'         : 'Reds',
    'LST_degC'          : 'YlOrRd',
    'UHI_degC'          : 'YlOrRd',
    'AirTemp_degC'      : 'YlOrRd',
    'Dewpoint_degC'     : 'Blues',
    'Rainfall_mm'       : 'Blues',
    'Drought_Index'     : 'RdYlGn',
    'NDVI'              : 'Greens',
    'EVI'               : 'Greens',
    'TreeCover_frac'    : 'Greens',
    'MNDWI'             : 'Blues',
    'JRC_Water_pct'     : 'Blues',
    'NDBI'              : 'OrRd',
    'PopDensity_per_km2': 'Purples',
    'SoilOC_g_per_kg'   : 'YlOrBr',
    'Fire_T21_K'        : 'Hot',
    'ESI'               : 'RdYlGn',
}

INDICATOR_OPTIONS = [{'label': v, 'value': k} for k, v in INDICATOR_LABELS.items()]

# ── District name mapping ─────────────────────────────────────
NAME_MAP = {
    'Brahamanbaria': 'Brahmanbaria',
    'Maulvibazar'  : 'Moulvibazar',
    'Netrakona'    : 'Netrokona',
    'Nawabganj'    : 'Chapainawabganj',
    "Cox's Bazar"  : "Cox's Bazar",
}

# ════════════════════════════════════════════════════════════
# COLOUR GRADIENTS FOR LEGEND BLOCKS
# ════════════════════════════════════════════════════════════
LAYER_GRADIENTS = {
    'Land Surface Temperature' : 'linear-gradient(to right, #0000ff, #00ffff, #00ff00, #ffff00, #ff8c00, #ff0000)',
    'NDVI (Vegetation)'        : 'linear-gradient(to right, #ffffff, #ffff00, #90ee90, #008000, #006400)',
    'EVI (Enhanced Vegetation)': 'linear-gradient(to right, #ffffff, #ffff00, #90ee90, #008000, #006400)',
    'Built-up Index (NDBI)'    : 'linear-gradient(to right, #008000, #ffff00, #ff8c00, #ff0000, #8b0000)',
    'Water Bodies (MNDWI)'     : 'linear-gradient(to right, #ff0000, #ffffff, #00ffff, #0000ff, #00008b)',
    'Urban Heat Island'        : 'linear-gradient(to right, #ffffff, #ffff00, #ff8c00, #ff0000, #8b0000)',
    'Rainfall (Annual)'        : 'linear-gradient(to right, #ffffff, #add8e6, #0000ff, #00008b, #800080)',
    'Surface Water Occurrence' : 'linear-gradient(to right, #ffffff, #add8e6, #0000ff, #00008b)',
    'Forest Fires (FIRMS)'     : 'linear-gradient(to right, #ffff00, #ff8c00, #ff0000, #8b0000)',
    'Population Density'       : 'linear-gradient(to right, #ffffff, #ffff00, #ff8c00, #ff0000, #800080)',
    'Air Temperature'          : 'linear-gradient(to right, #0000ff, #00ffff, #00ff00, #ffff00, #ff8c00, #ff0000)',
    'Humidity (Dewpoint)'      : 'linear-gradient(to right, #ffffff, #add8e6, #0000ff, #00008b)',
    'Soil Organic Carbon'      : 'linear-gradient(to right, #ffffff, #ffffe0, #ffff00, #a0522d, #4a2c00)',
    'Drought Index'            : 'linear-gradient(to right, #8b0000, #ff0000, #ff8c00, #ffffff, #add8e6, #0000ff, #00008b)',
    'District Boundaries'      : 'linear-gradient(to right, #000000, #000000)',
}

# Legend range labels for each layer
LAYER_RANGES = {
    'Land Surface Temperature' : ('20°C', '35°C'),
    'NDVI (Vegetation)'        : ('0 (bare)', '0.8 (dense)'),
    'EVI (Enhanced Vegetation)': ('0 (bare)', '0.6 (dense)'),
    'Built-up Index (NDBI)'    : ('-0.5 (veg)', '0.5 (built)'),
    'Water Bodies (MNDWI)'     : ('-0.5 (dry)', '0.5 (water)'),
    'Urban Heat Island'        : ('0°C', '8°C above rural'),
    'Rainfall (Annual)'        : ('1000 mm', '4000 mm'),
    'Surface Water Occurrence' : ('0%', '100%'),
    'Forest Fires (FIRMS)'     : ('300K', '400K'),
    'Population Density'       : ('0', '1000+/cell'),
    'Air Temperature'          : ('15°C', '35°C'),
    'Humidity (Dewpoint)'      : ('10°C', '30°C'),
    'Soil Organic Carbon'      : ('0 g/kg', '120 g/kg'),
    'Drought Index'            : ('-0.5 (dry)', '0.5 (wet)'),
    'District Boundaries'      : ('', 'outline'),
}


def legend_block(name, gradient, range_tuple):
    """Single horizontal colour-block legend item."""
    low, high = range_tuple
    return html.Div([
        html.Div(name, style={
            'fontSize': '10px', 'fontWeight': '600',
            'color': '#1a3557', 'marginBottom': '3px',
            'whiteSpace': 'nowrap', 'overflow': 'hidden',
            'textOverflow': 'ellipsis', 'maxWidth': '150px'
        }),
        html.Div(style={
            'background': gradient,
            'height': '12px', 'borderRadius': '4px',
            'border': '1px solid #ddd', 'marginBottom': '2px'
        }),
        html.Div([
            html.Span(low,  style={'fontSize': '9px', 'color': '#666'}),
            html.Span(high, style={'fontSize': '9px', 'color': '#666',
                                    'float': 'right'})
        ], style={'overflow': 'hidden'})
    ], style={
        'width': '155px', 'marginRight': '14px',
        'marginBottom': '12px', 'display': 'inline-block',
        'verticalAlign': 'top'
    })


# ════════════════════════════════════════════════════════════
# GEOJSON LOADING
# ════════════════════════════════════════════════════════════
GEOJSON_PATH = os.path.join(BOUND_DIR, 'bangladesh_districts.geojson')
GEOJSON_URL  = ("https://raw.githubusercontent.com/strikingloo/"
                "bangladesh-geojson/master/bangladesh-districts.geojson")

geojson_data = None
geo_name_key = None

def load_geojson():
    global geojson_data, geo_name_key
    if os.path.exists(GEOJSON_PATH):
        with open(GEOJSON_PATH, 'r', encoding='utf-8') as f:
            geojson_data = json.load(f)
    else:
        try:
            r = requests.get(GEOJSON_URL, timeout=20)
            geojson_data = r.json()
            os.makedirs(BOUND_DIR, exist_ok=True)
            with open(GEOJSON_PATH, 'w', encoding='utf-8') as f:
                json.dump(geojson_data, f)
        except Exception as e:
            print(f"  WARNING: Could not load GeoJSON ({e})")
            geojson_data = None
            return
    if geojson_data and geojson_data.get('features'):
        props = geojson_data['features'][0]['properties']
        for candidate in ['NAME_2','ADM2_NAME','NAME','District',
                          'district','shapeName']:
            if candidate in props:
                geo_name_key = candidate
                break
        print(f"  GeoJSON loaded. {len(geojson_data['features'])} features. "
              f"Name key: {geo_name_key}")

load_geojson()

def map_district_to_geo(name):
    return NAME_MAP.get(name, name)


# ════════════════════════════════════════════════════════════
# GEE TILE LAYER CACHE
# ════════════════════════════════════════════════════════════
print("\nGenerating GEE tile layers for 2023 (default year)...")
GEE_LAYER_CACHE = {}
try:
    GEE_LAYER_CACHE[2023] = get_layer_tiles(2023)
    print(f"  Loaded {len(GEE_LAYER_CACHE[2023])} GEE tile layers for 2023.")
except Exception as e:
    print(f"  WARNING: Could not load GEE tile layers ({e})")
    GEE_LAYER_CACHE[2023] = {}

GEE_TILE_LAYERS = GEE_LAYER_CACHE[2023]


def build_leaflet_map(tiles):
    """Build a dash-leaflet Map component from a tile dict."""
    if not tiles:
        return html.Div(
            "GEE tile layers could not be loaded. Check earthengine authentication.",
            style={'color': '#c00', 'padding': '30px', 'textAlign': 'center',
                   'background': '#fff3f3', 'borderRadius': '8px'}
        )
    return dl.Map(
        center=[23.8, 90.3], zoom=7,
        style={'height': '560px', 'width': '100%', 'borderRadius': '6px'},
        children=[
            dl.TileLayer(
                url="https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png",
                attribution='&copy; CARTO'
            ),
            dl.LayersControl(
                [
                    dl.Overlay(
                        dl.TileLayer(url=info['url'], opacity=0.72),
                        name=name,
                        checked=(name == 'District Boundaries')
                    )
                    for name, info in tiles.items()
                ],
                position='topright'
            ),
        ]
    )


def build_legend_row(tiles):
    """Build a row of colour-block legend items from a tile dict."""
    items = [
        legend_block(
            name,
            LAYER_GRADIENTS.get(name, 'linear-gradient(to right,#eee,#333)'),
            LAYER_RANGES.get(name, ('low', 'high'))
        )
        for name in tiles if name != 'District Boundaries'
    ]
    return html.Div([
        html.H6("Layer Colour Legends", style={
            'color': '#1a3557', 'fontWeight': '600',
            'marginTop': '14px', 'marginBottom': '10px',
            'fontSize': '13px'
        }),
        html.Div(items, style={
            'display': 'flex',
            'flexWrap': 'wrap',
            'gap': '4px',
            'padding': '12px',
            'background': '#f7f9fc',
            'borderRadius': '8px',
            'border': '1px solid #dde3ea'
        })
    ])


# ════════════════════════════════════════════════════════════
# APP SETUP
# ════════════════════════════════════════════════════════════
app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.FLATLY],
    title="ES-DSS Bangladesh | Environmental Sustainability Dashboard",
    suppress_callback_exceptions=True
)

PRIMARY     = "#1F4E79"
ACCENT      = "#2E75B6"
BG          = "#F4F7FB"
CARD_SHADOW = "0 1px 4px rgba(0,0,0,0.08)"

# ════════════════════════════════════════════════════════════
# LAYOUT
# ════════════════════════════════════════════════════════════
app.layout = dbc.Container(fluid=True, style={
    'backgroundColor': BG, 'minHeight': '100vh', 'paddingBottom': '40px'
}, children=[

    # ── HEADER ───────────────────────────────────────────────
    dbc.Row(dbc.Col(html.Div([
        html.H2("Environmental Sustainability Decision Support System (ES-DSS)",
                style={'color': PRIMARY, 'fontWeight': '600', 'marginBottom': '2px'}),
        html.P("Integrated GIS, API & Multi-Criteria Analysis Dashboard — Bangladesh (2015–2025)",
               style={'color': '#666', 'fontSize': '15px', 'marginBottom': '0'})
    ], style={'padding': '20px 10px 14px 10px',
              'borderBottom': f'3px solid {ACCENT}'}))),

    # ── CONTROL PANEL (year slider here controls EVERYTHING) ─
    dbc.Row([
        dbc.Col(dbc.Card(dbc.CardBody([
            dbc.Row([
                dbc.Col([
                    html.Label("Select Environmental Indicator",
                               style={'fontWeight': '600', 'color': PRIMARY}),
                    dcc.Dropdown(
                        id='indicator-dropdown',
                        options=INDICATOR_OPTIONS,
                        value='ESI', clearable=False,
                        style={'fontSize': '14px'}
                    ),
                ], md=5),
                dbc.Col([
                    html.Label("Select Year — controls ALL maps & charts",
                               style={'fontWeight': '600', 'color': PRIMARY}),
                    dcc.Slider(
                        id='year-slider',
                        min=min(YEARS), max=max(YEARS), step=1,
                        value=max(YEARS),
                        marks={int(y): str(y) for y in YEARS},
                        tooltip={"placement": "bottom", "always_visible": False}
                    ),
                ], md=5, style={'paddingTop': '4px'}),
                dbc.Col([
                    html.Label("Export", style={
                        'fontWeight': '600', 'color': PRIMARY, 'display': 'block'
                    }),
                    dbc.Button(
                        "⬇ Download CSV", id='download-btn',
                        color="primary", size="sm",
                        style={'backgroundColor': PRIMARY, 'border': 'none', 'width': '100%'}
                    ),
                    dcc.Download(id='download-csv'),
                ], md=2, style={'display': 'flex', 'flexDirection': 'column',
                                'justifyContent': 'center'}),
            ])
        ]), style={'boxShadow': CARD_SHADOW, 'border': 'none', 'marginTop': '14px'}), width=12)
    ]),

    # ── GEE MULTI-LAYER INTERACTIVE MAP ──────────────────────
    dbc.Row([
        dbc.Col(dbc.Card(dbc.CardBody([
            dbc.Row([
                dbc.Col(html.Div([
                    html.H5(id='gee-map-title',
                            style={'color': PRIMARY, 'fontWeight': '600',
                                   'marginBottom': '2px'}),
                    html.P("Use the layer control (⊞ top-right of map) to toggle "
                           "individual GEE layers. Year syncs with the slider above.",
                           style={'color': '#666', 'fontSize': '12px', 'margin': '0'})
                ]), md=9),
                dbc.Col(html.Div(
                    id='gee-map-status',
                    style={'paddingTop': '8px', 'color': '#888',
                           'fontSize': '11px', 'textAlign': 'right'}
                ), md=3),
            ], style={'marginBottom': '10px'}),

            dcc.Loading(id='gee-map-loading', type='circle', children=[
                html.Div(id='gee-map-container',
                         children=build_leaflet_map(GEE_TILE_LAYERS))
            ]),

            # Colour-block legend row
            html.Div(id='gee-legend-row',
                     children=build_legend_row(GEE_TILE_LAYERS))

        ]), style={'boxShadow': CARD_SHADOW, 'border': 'none', 'marginTop': '14px'}), width=12)
    ]),

    # ── MAIN CHOROPLETH MAP + SIDE STATS ─────────────────────
    dbc.Row([
        dbc.Col(dbc.Card(dbc.CardBody([
            html.H5(id='map-title',
                    style={'color': PRIMARY, 'fontWeight': '600'}),
            dcc.Graph(id='choropleth-map', style={'height': '520px'},
                      config={'displayModeBar': True,
                              'toImageButtonOptions': {'format': 'png', 'scale': 2}})
        ]), style={'boxShadow': CARD_SHADOW, 'border': 'none', 'marginTop': '14px'}), md=8),

        dbc.Col([
            dbc.Card(dbc.CardBody([
                html.H6("National Summary",
                        style={'color': PRIMARY, 'fontWeight': '600'}),
                html.Div(id='summary-stats')
            ]), style={'boxShadow': CARD_SHADOW, 'border': 'none', 'marginTop': '14px'}),

            dbc.Card(dbc.CardBody([
                html.H6("Top 5 Districts",
                        style={'color': PRIMARY, 'fontWeight': '600'}),
                html.Div(id='top5-table')
            ]), style={'boxShadow': CARD_SHADOW, 'border': 'none', 'marginTop': '14px'}),

            dbc.Card(dbc.CardBody([
                html.H6("Bottom 5 Districts",
                        style={'color': PRIMARY, 'fontWeight': '600'}),
                html.Div(id='bottom5-table')
            ]), style={'boxShadow': CARD_SHADOW, 'border': 'none', 'marginTop': '14px'}),
        ], md=4)
    ]),

    # ── TREND ANALYSIS ────────────────────────────────────────
    dbc.Row([
        dbc.Col(dbc.Card(dbc.CardBody([
            html.H5("Temporal Trend Analysis (2015–2025, Mann-Kendall Test)",
                    style={'color': PRIMARY, 'fontWeight': '600'}),
            dbc.Row([
                dbc.Col([
                    html.Label("Indicator", style={'fontWeight': '600', 'fontSize': '13px'}),
                    dcc.Dropdown(id='trend-indicator-dropdown',
                                 options=INDICATOR_OPTIONS[:-1],
                                 value='LST_degC', clearable=False,
                                 style={'fontSize': '13px'}),
                ], md=4),
                dbc.Col([
                    html.Label("District", style={'fontWeight': '600', 'fontSize': '13px'}),
                    dcc.Dropdown(
                        id='trend-district-dropdown',
                        options=[{'label': 'All Districts', 'value': 'ALL'}] +
                                [{'label': d, 'value': d} for d in DISTRICTS],
                        value='ALL', clearable=False,
                        style={'fontSize': '13px'}),
                ], md=4),
                dbc.Col([
                    html.Label("Significance", style={'fontWeight': '600', 'fontSize': '13px'}),
                    dcc.Dropdown(
                        id='trend-sig-dropdown',
                        options=[{'label': 'All', 'value': 'ALL'},
                                 {'label': 'Significant only (p < 0.05)', 'value': 'Yes'}],
                        value='ALL', clearable=False,
                        style={'fontSize': '13px'}),
                ], md=4),
            ], style={'marginBottom': '10px', 'marginTop': '6px'}),

            dbc.Row([
                dbc.Col(dcc.Graph(id='trend-line-chart',
                                  style={'height': '340px'}), md=6),
                dbc.Col([
                    html.Div(id='trend-table-container'),
                    dbc.Button("Download Trend Table (CSV)",
                               id='download-trend-btn',
                               color="secondary", size="sm", outline=True,
                               style={'marginTop': '10px'}),
                    dcc.Download(id='download-trend-csv'),
                ], md=6),
            ])
        ]), style={'boxShadow': CARD_SHADOW, 'border': 'none', 'marginTop': '14px'}), width=12)
    ]),

    # ── ESI SUSTAINABILITY ALERT MAP ─────────────────────────
    dbc.Row([
        dbc.Col(dbc.Card(dbc.CardBody([
            html.H5("Environmental Sustainability Alert Map",
                    style={'color': PRIMARY, 'fontWeight': '600'}),
            html.P("Districts classified by ESI tier. Red/orange = priority intervention.",
                   style={'color': '#666', 'fontSize': '13px'}),
            dbc.Row([
                dbc.Col(dcc.Graph(id='esi-alert-map',
                                  style={'height': '480px'}), md=7),
                dbc.Col([
                    html.Div(id='esi-alert-summary'),
                    html.Hr(),
                    html.H6("District Sustainability Status",
                            style={'color': PRIMARY, 'fontWeight': '600'}),
                    html.Div(id='esi-alert-table',
                             style={'maxHeight': '360px', 'overflowY': 'auto'})
                ], md=5),
            ])
        ]), style={'boxShadow': CARD_SHADOW, 'border': 'none',
                   'marginTop': '14px', 'marginBottom': '20px'}), width=12)
    ]),

    # ── FOOTER ───────────────────────────────────────────────
    dbc.Row(dbc.Col(html.P(
        "ES-DSS Bangladesh (2015–2025) — Environmental Sustainability Decision Support System | "
        "Data: Google Earth Engine (MODIS, Landsat, CHIRPS, ERA5, JRC, FIRMS), "
        "WHO/IQAir Air Quality, WorldPop, ISRIC SoilGrids",
        style={'fontSize': '11px', 'color': '#999',
               'textAlign': 'center', 'marginTop': '10px'}
    ))),
])


# ════════════════════════════════════════════════════════════
# CALLBACK 1 — GEE MULTI-LAYER MAP (syncs with year-slider)
# ════════════════════════════════════════════════════════════
@app.callback(
    Output('gee-map-container', 'children'),
    Output('gee-legend-row', 'children'),
    Output('gee-map-title', 'children'),
    Output('gee-map-status', 'children'),
    Input('year-slider', 'value'),
)
def update_gee_map(year):
    year = int(year)

    # Load/cache tiles for this year
    if year not in GEE_LAYER_CACHE:
        try:
            GEE_LAYER_CACHE[year] = get_layer_tiles(year)
        except Exception as e:
            err = html.Div(
                f"Could not load GEE layers for {year}: {e}",
                style={'color': '#c00', 'padding': '20px', 'textAlign': 'center'}
            )
            return err, html.Div(), f"Error — {year}", ""

    tiles  = GEE_LAYER_CACHE[year]
    n      = len(tiles)
    title  = f"Interactive Multi-Layer Map — {year}  (Live GEE Data)"
    status = f"{n} layers loaded · cached years: {sorted(GEE_LAYER_CACHE.keys())}"

    return (
        build_leaflet_map(tiles),
        build_legend_row(tiles),
        title,
        status
    )


# ════════════════════════════════════════════════════════════
# CALLBACK 2 — MAIN CHOROPLETH MAP
# ════════════════════════════════════════════════════════════
@app.callback(
    Output('choropleth-map', 'figure'),
    Output('map-title', 'children'),
    Output('summary-stats', 'children'),
    Output('top5-table', 'children'),
    Output('bottom5-table', 'children'),
    Input('indicator-dropdown', 'value'),
    Input('year-slider', 'value'),
)
def update_map(indicator, year):
    dyear = df[df['year'] == year].copy()
    label = INDICATOR_LABELS.get(indicator, indicator)
    colorscale = INDICATOR_COLORSCALES.get(indicator, 'Viridis')
    reverse = indicator in ['AQI_PM25_proxy', 'PM25_ug_m3', 'NO2_ug_m3',
                             'LST_degC', 'UHI_degC', 'NDBI',
                             'PopDensity_per_km2', 'Fire_T21_K']
    dyear['geo_name'] = dyear['district'].apply(map_district_to_geo)

    if geojson_data is not None and geo_name_key is not None:
        fig = px.choropleth_mapbox(
            dyear,
            geojson=geojson_data,
            locations='geo_name',
            featureidkey=f"properties.{geo_name_key}",
            color=indicator,
            color_continuous_scale=colorscale + ('_r' if reverse else ''),
            mapbox_style="carto-positron",
            zoom=5.6,
            center={"lat": 23.8, "lon": 90.3},
            opacity=0.78,
            hover_name='district',
            hover_data={indicator: ':.3f', 'geo_name': False},
            labels={indicator: label}
        )
        fig.update_layout(margin=dict(l=0, r=0, t=0, b=0))
    else:
        fig = px.bar(
            dyear.sort_values(indicator, ascending=False),
            x='district', y=indicator,
            color=indicator, color_continuous_scale=colorscale,
            labels={indicator: label}
        )
        fig.update_layout(xaxis_tickangle=-45,
                          margin=dict(l=10, r=10, t=10, b=80))

    title = f"{label} — {year} (District-level)"

    mean_v = dyear[indicator].mean()
    max_v  = dyear[indicator].max()
    min_v  = dyear[indicator].min()

    summary = dbc.Row([
        dbc.Col(_stat_box("National Avg", f"{mean_v:.2f}"), width=4),
        dbc.Col(_stat_box("Maximum",      f"{max_v:.2f}"),  width=4),
        dbc.Col(_stat_box("Minimum",      f"{min_v:.2f}"),  width=4),
    ])

    top5    = dyear.sort_values(indicator, ascending=False).head(5)[['district', indicator]]
    bottom5 = dyear.sort_values(indicator, ascending=False).tail(5)[['district', indicator]]

    return fig, title, summary, _mini_table(top5, indicator), _mini_table(bottom5, indicator)


def _stat_box(label, value):
    return html.Div([
        html.Div(value, style={'fontSize': '20px', 'fontWeight': '700',
                                'color': PRIMARY}),
        html.Div(label, style={'fontSize': '11px', 'color': '#888'})
    ], style={'textAlign': 'center', 'padding': '6px 0'})


def _mini_table(data, indicator):
    rows = [html.Tr([
        html.Td(r['district'], style={'fontSize': '13px', 'padding': '4px 6px'}),
        html.Td(f"{r[indicator]:.2f}",
                style={'fontSize': '13px', 'padding': '4px 6px',
                       'textAlign': 'right', 'fontWeight': '600'})
    ]) for _, r in data.iterrows()]
    return html.Table(rows, style={'width': '100%'})


# ════════════════════════════════════════════════════════════
# CALLBACK 3 — DOWNLOAD MAIN DATA
# ════════════════════════════════════════════════════════════
@app.callback(
    Output('download-csv', 'data'),
    Input('download-btn', 'n_clicks'),
    State('indicator-dropdown', 'value'),
    State('year-slider', 'value'),
    prevent_initial_call=True,
)
def download_data(n_clicks, indicator, year):
    dyear = df[df['year'] == year][['district', 'year', indicator]]
    return dcc.send_data_frame(dyear.to_csv,
                               f"ES-DSS_{indicator}_{year}.csv", index=False)


# ════════════════════════════════════════════════════════════
# CALLBACK 4 — TREND ANALYSIS
# ════════════════════════════════════════════════════════════
@app.callback(
    Output('trend-line-chart', 'figure'),
    Output('trend-table-container', 'children'),
    Input('trend-indicator-dropdown', 'value'),
    Input('trend-district-dropdown', 'value'),
    Input('trend-sig-dropdown', 'value'),
)
def update_trend(indicator, district, sig_filter):
    if district == 'ALL':
        ts  = df.groupby('year')[indicator].mean().reset_index()
        fig = px.line(ts, x='year', y=indicator, markers=True,
                       title=f"National Average: {INDICATOR_LABELS.get(indicator, indicator)}")
    else:
        ts  = df[df['district'] == district][['year', indicator]].sort_values('year')
        fig = px.line(ts, x='year', y=indicator, markers=True,
                       title=f"{district}: {INDICATOR_LABELS.get(indicator, indicator)}")

    fig.update_traces(line_color=ACCENT, line_width=3)
    fig.update_layout(
        margin=dict(l=10, r=10, t=40, b=10),
        plot_bgcolor='white',
        yaxis_title=INDICATOR_LABELS.get(indicator, indicator)
    )

    tdf = trends[trends['indicator'] == indicator].copy()
    if district != 'ALL':
        tdf = tdf[tdf['district'] == district]
    if sig_filter != 'ALL':
        tdf = tdf[tdf['significant'] == sig_filter]
    tdf = tdf.sort_values('sens_slope', ascending=False)

    table = dash_table.DataTable(
        data=tdf.to_dict('records'),
        columns=[{'name': c, 'id': c} for c in
                 ['district', 'trend', 'p_value', 'sens_slope', 'significant']],
        style_table={'height': '300px', 'overflowY': 'auto'},
        style_cell={'fontSize': '12px', 'padding': '4px', 'textAlign': 'center'},
        style_header={'backgroundColor': PRIMARY, 'color': 'white', 'fontWeight': '600'},
        style_data_conditional=[
            {'if': {'filter_query': '{trend} = "increasing"'},
             'backgroundColor': '#E8F5E9'},
            {'if': {'filter_query': '{trend} = "decreasing"'},
             'backgroundColor': '#FDECEA'},
        ],
        page_size=15, sort_action='native',
    )
    return fig, table


# ════════════════════════════════════════════════════════════
# CALLBACK 5 — DOWNLOAD TREND TABLE
# ════════════════════════════════════════════════════════════
@app.callback(
    Output('download-trend-csv', 'data'),
    Input('download-trend-btn', 'n_clicks'),
    State('trend-indicator-dropdown', 'value'),
    State('trend-district-dropdown', 'value'),
    State('trend-sig-dropdown', 'value'),
    prevent_initial_call=True,
)
def download_trend(n_clicks, indicator, district, sig_filter):
    tdf = trends[trends['indicator'] == indicator].copy()
    if district != 'ALL':
        tdf = tdf[tdf['district'] == district]
    if sig_filter != 'ALL':
        tdf = tdf[tdf['significant'] == sig_filter]
    return dcc.send_data_frame(tdf.to_csv,
                               f"ES-DSS_trend_{indicator}.csv", index=False)


# ════════════════════════════════════════════════════════════
# CALLBACK 6 — ESI SUSTAINABILITY ALERT MAP
# ════════════════════════════════════════════════════════════
TIER_COLORS = {
    'Very High': '#1A7837',
    'High'     : '#73C375',
    'Moderate' : '#FEE08B',
    'Low'      : '#FC8D59',
    'Very Low' : '#D73027',
}
TIER_ORDER = ['Very Low', 'Low', 'Moderate', 'High', 'Very High']


@app.callback(
    Output('esi-alert-map', 'figure'),
    Output('esi-alert-summary', 'children'),
    Output('esi-alert-table', 'children'),
    Input('year-slider', 'value'),
)
def update_esi_alert(year):
    dyear = esi[esi['year'] == year].copy()
    dyear['geo_name'] = dyear['district'].apply(map_district_to_geo)

    if geojson_data is not None and geo_name_key is not None:
        fig = px.choropleth_mapbox(
            dyear,
            geojson=geojson_data,
            locations='geo_name',
            featureidkey=f"properties.{geo_name_key}",
            color='ESI_tier',
            category_orders={'ESI_tier': TIER_ORDER},
            color_discrete_map=TIER_COLORS,
            mapbox_style="carto-positron",
            zoom=5.6,
            center={"lat": 23.8, "lon": 90.3},
            opacity=0.82,
            hover_name='district',
            hover_data={'ESI': ':.3f', 'geo_name': False, 'ESI_tier': True}
        )
        fig.update_layout(margin=dict(l=0, r=0, t=0, b=0),
                          legend_title_text='Sustainability Tier')
    else:
        fig = px.bar(
            dyear.sort_values('ESI'), x='district', y='ESI',
            color='ESI_tier', color_discrete_map=TIER_COLORS,
            category_orders={'ESI_tier': TIER_ORDER}
        )
        fig.update_layout(xaxis_tickangle=-45,
                          margin=dict(l=10, r=10, t=10, b=80))

    counts = dyear['ESI_tier'].value_counts().reindex(TIER_ORDER, fill_value=0)
    summary = html.Div([
        dbc.Badge(
            f"{tier}: {counts[tier]}", pill=True,
            style={'backgroundColor': TIER_COLORS[tier],
                   'color': '#222' if tier in ['Very High','High','Moderate'] else 'white',
                   'marginRight': '6px', 'marginBottom': '6px',
                   'fontSize': '12px', 'padding': '6px 10px'}
        ) for tier in TIER_ORDER
    ])

    not_sust = dyear[dyear['ESI_tier'].isin(['Very Low','Low'])].sort_values('ESI')
    sust     = dyear[dyear['ESI_tier'].isin(['High','Very High'])].sort_values('ESI', ascending=False)
    moderate = dyear[dyear['ESI_tier'] == 'Moderate'].sort_values('ESI', ascending=False)

    def alert_rows(data, badge_color, badge_text):
        return [html.Tr([
            html.Td(r['district'],
                    style={'fontSize': '12px', 'padding': '4px 6px'}),
            html.Td(f"{r['ESI']:.3f}",
                    style={'fontSize': '12px', 'padding': '4px 6px',
                           'textAlign': 'center'}),
            html.Td(dbc.Badge(badge_text, color=badge_color,
                              style={'fontSize': '10px'}),
                    style={'padding': '4px 6px', 'textAlign': 'center'}),
        ]) for _, r in data.iterrows()]

    table = dbc.Table(
        [html.Thead(html.Tr([
            html.Th("District", style={'fontSize': '12px'}),
            html.Th("ESI",      style={'fontSize': '12px', 'textAlign': 'center'}),
            html.Th("Status",   style={'fontSize': '12px', 'textAlign': 'center'}),
        ]))] + [html.Tbody(
            alert_rows(not_sust, 'danger',  'PRIORITY') +
            alert_rows(moderate, 'warning', 'WATCH')    +
            alert_rows(sust,     'success', 'GOOD')
        )],
        bordered=False, hover=True, size='sm', striped=True
    )
    return fig, summary, table


# ════════════════════════════════════════════════════════════
# RUN
# ════════════════════════════════════════════════════════════
if __name__ == '__main__':
    print("=" * 60)
    print("ES-DSS Bangladesh Dashboard")
    print("Open your browser at: http://127.0.0.1:8050")
    print("=" * 60)
    app.run(debug=True, port=8050)