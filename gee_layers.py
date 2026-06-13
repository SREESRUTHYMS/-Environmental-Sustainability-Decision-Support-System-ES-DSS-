"""
gee_layers.py
Generates live Google Earth Engine tile-layer URLs for each
environmental indicator, for use as toggleable overlays in the
ES-DSS Dash dashboard (via dash-leaflet).

NOTE: Tile URL tokens are generated fresh each time the dashboard
starts. They are valid for the duration of the GEE session
(typically several hours) - if maps stop loading after a long
time, simply restart the dashboard.
"""

import ee

GEE_PROJECT = 'stable-matter-478806-s2'   # <-- your GEE project ID

ee.Initialize(project=GEE_PROJECT)

bangladesh = ee.FeatureCollection("FAO/GAUL/2015/level1") \
               .filter(ee.Filter.eq('ADM0_NAME', 'Bangladesh'))

districts = ee.FeatureCollection("FAO/GAUL/2015/level2") \
              .filter(ee.Filter.eq('ADM0_NAME', 'Bangladesh'))


def _tile_url(image, vis_params):
    """Return an XYZ tile URL template for a GEE image."""
    map_id = image.getMapId(vis_params)
    return map_id['tile_fetcher'].url_format


def get_layer_tiles(year):
    """
    Build a dict of {layer_name: {url, attribution, legend}} for the
    given year, ready to feed into dash-leaflet TileLayer components.
    """
    start = f'{year}-01-01'
    end   = f'{year}-12-31'
    layers = {}

    # ── 1. LST ──────────────────────────────────────────────
    lst = ee.ImageCollection('MODIS/061/MOD11A2') \
            .filterDate(start, end).select('LST_Day_1km') \
            .mean().multiply(0.02).subtract(273.15).clip(bangladesh)
    layers['Land Surface Temperature'] = {
        'url': _tile_url(lst, {'min': 20, 'max': 35,
                                'palette': ['blue', 'cyan', 'green', 'yellow', 'orange', 'red']}),
        'legend': 'LST (°C): 20 (blue) to 35 (red)'
    }

    # ── 2. NDVI ─────────────────────────────────────────────
    ndvi = ee.ImageCollection('MODIS/061/MOD13A2') \
             .filterDate(start, end).select('NDVI') \
             .mean().multiply(0.0001).clip(bangladesh)
    layers['NDVI (Vegetation)'] = {
        'url': _tile_url(ndvi, {'min': 0, 'max': 0.8,
                                 'palette': ['white', 'yellow', 'lightgreen', 'green', 'darkgreen']}),
        'legend': 'NDVI: 0 (white) to 0.8 (dark green)'
    }

    # ── 3. EVI ──────────────────────────────────────────────
    evi = ee.ImageCollection('MODIS/061/MOD13A2') \
            .filterDate(start, end).select('EVI') \
            .mean().multiply(0.0001).clip(bangladesh)
    layers['EVI (Enhanced Vegetation)'] = {
        'url': _tile_url(evi, {'min': 0, 'max': 0.6,
                                'palette': ['white', 'yellow', 'lightgreen', 'green', 'darkgreen']}),
        'legend': 'EVI: 0 (white) to 0.6 (dark green)'
    }

    # ── Landsat-derived layers (NDBI, MNDWI, UHI) ───────────
    landsat = ee.ImageCollection('LANDSAT/LC08/C02/T1_L2') \
                .filterDate(start, end).filterBounds(bangladesh) \
                .filter(ee.Filter.lt('CLOUD_COVER', 20)).median()
    swir  = landsat.select('SR_B6')
    nir   = landsat.select('SR_B5')
    green = landsat.select('SR_B3')

    # ── 4. NDBI (Built-up) ──────────────────────────────────
    ndbi = swir.subtract(nir).divide(swir.add(nir)).rename('NDBI').clip(bangladesh)
    layers['Built-up Index (NDBI)'] = {
        'url': _tile_url(ndbi, {'min': -0.5, 'max': 0.5,
                                 'palette': ['green', 'yellow', 'orange', 'red', 'darkred']}),
        'legend': 'NDBI: -0.5 (green/vegetated) to 0.5 (red/built-up)'
    }

    # ── 5. MNDWI (Water) ────────────────────────────────────
    mndwi = green.subtract(swir).divide(green.add(swir)).rename('MNDWI').clip(bangladesh)
    layers['Water Bodies (MNDWI)'] = {
        'url': _tile_url(mndwi, {'min': -0.5, 'max': 0.5,
                                  'palette': ['red', 'white', 'cyan', 'blue', 'darkblue']}),
        'legend': 'MNDWI: -0.5 (red/dry) to 0.5 (blue/water)'
    }

    # ── 6. UHI ──────────────────────────────────────────────
    urban_mask = ndbi.gt(0)
    rural_mask = ndbi.lt(0)
    rural_mean = lst.updateMask(rural_mask) \
                    .reduceRegion(ee.Reducer.mean(), bangladesh, 1000) \
                    .getNumber('LST_Day_1km')
    uhi = lst.updateMask(urban_mask).subtract(rural_mean).rename('UHI')
    layers['Urban Heat Island'] = {
        'url': _tile_url(uhi, {'min': 0, 'max': 8,
                                'palette': ['white', 'yellow', 'orange', 'red', 'darkred']}),
        'legend': 'UHI (°C above rural mean): 0 (white) to 8 (dark red)'
    }

    # ── 7. Rainfall ─────────────────────────────────────────
    rainfall = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY') \
                 .filterDate(start, end).filterBounds(bangladesh) \
                 .sum().clip(bangladesh)
    layers['Rainfall (Annual)'] = {
        'url': _tile_url(rainfall, {'min': 1000, 'max': 4000,
                                     'palette': ['white', 'lightblue', 'blue', 'darkblue', 'purple']}),
        'legend': 'Rainfall (mm/yr): 1000 (white) to 4000 (purple)'
    }

    # ── 8. JRC Permanent Water ──────────────────────────────
    jrc_water = ee.Image('JRC/GSW1_4/GlobalSurfaceWater') \
                  .select('occurrence').clip(bangladesh)
    layers['Surface Water Occurrence'] = {
        'url': _tile_url(jrc_water, {'min': 0, 'max': 100,
                                      'palette': ['white', 'lightblue', 'blue', 'darkblue']}),
        'legend': 'Water occurrence (%): 0 (white) to 100 (dark blue)'
    }

    # ── 9. Forest Fires (FIRMS) ─────────────────────────────
    fires = ee.ImageCollection('FIRMS') \
              .filterDate(start, end).filterBounds(bangladesh) \
              .select('T21').max().clip(bangladesh)
    layers['Forest Fires (FIRMS)'] = {
        'url': _tile_url(fires, {'min': 300, 'max': 400,
                                  'palette': ['yellow', 'orange', 'red', 'darkred']}),
        'legend': 'Fire brightness temp (K): 300 (yellow) to 400 (dark red)'
    }

    # ── 10. Population Density ──────────────────────────────
    pop_year = min(year, 2020)
    population = ee.ImageCollection('WorldPop/GP/100m/pop') \
                   .filter(ee.Filter.eq('country', 'BGD')) \
                   .filter(ee.Filter.eq('year', pop_year)) \
                   .first().clip(bangladesh)
    layers['Population Density'] = {
        'url': _tile_url(population, {'min': 0, 'max': 1000,
                                       'palette': ['white', 'yellow', 'orange', 'red', 'darkred', 'purple']}),
        'legend': 'Population (per 100m cell): 0 (white) to 1000+ (purple)'
    }

    # ── 11. Air Temperature (ERA5) ──────────────────────────
    era5_temp = ee.ImageCollection('ECMWF/ERA5_LAND/MONTHLY_AGGR') \
                  .filterDate(start, end).select('temperature_2m') \
                  .mean().subtract(273.15).clip(bangladesh)
    layers['Air Temperature'] = {
        'url': _tile_url(era5_temp, {'min': 15, 'max': 35,
                                      'palette': ['blue', 'cyan', 'green', 'yellow', 'orange', 'red']}),
        'legend': 'Air Temp (°C): 15 (blue) to 35 (red)'
    }

    # ── 12. Humidity / Dewpoint (ERA5) ──────────────────────
    humidity = ee.ImageCollection('ECMWF/ERA5_LAND/MONTHLY_AGGR') \
                 .filterDate(start, end).select('dewpoint_temperature_2m') \
                 .mean().subtract(273.15).clip(bangladesh)
    layers['Humidity (Dewpoint)'] = {
        'url': _tile_url(humidity, {'min': 10, 'max': 30,
                                     'palette': ['white', 'lightblue', 'blue', 'darkblue']}),
        'legend': 'Dewpoint (°C): 10 (white) to 30 (dark blue)'
    }

    # ── 13. Soil Organic Carbon ──────────────────────────────
    soil = ee.Image('OpenLandMap/SOL/SOL_ORGANIC-CARBON_USDA-6A1C_M/v02') \
             .select('b0').clip(bangladesh)
    layers['Soil Organic Carbon'] = {
        'url': _tile_url(soil, {'min': 0, 'max': 120,
                                 'palette': ['white', 'lightyellow', 'yellow', 'brown', '5C3317']}),
        'legend': 'Soil Organic Carbon (g/kg): 0 (white) to 120 (dark brown)'
    }

    # ── 14. Drought Index ────────────────────────────────────
    rain_mean = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY') \
                  .filterDate('2015-01-01', '2025-12-31').sum().divide(11)
    drought = rainfall.subtract(rain_mean).divide(rain_mean).clip(bangladesh)
    layers['Drought Index'] = {
        'url': _tile_url(drought, {'min': -0.5, 'max': 0.5,
                                    'palette': ['darkred', 'red', 'orange', 'white',
                                                'lightblue', 'blue', 'darkblue']}),
        'legend': 'Drought Index: -0.5 (dark red/dry) to 0.5 (dark blue/wet)'
    }

    # ── District boundary outline ───────────────────────────
    boundary_img = ee.Image().byte().paint(
        featureCollection=districts, color=1, width=2
    )
    layers['District Boundaries'] = {
        'url': _tile_url(boundary_img, {'palette': ['black']}),
        'legend': 'District boundary outlines'
    }

    return layers


if __name__ == '__main__':
    # Quick test
    tiles = get_layer_tiles(2023)
    for name, info in tiles.items():
        print(f"{name}: {info['url'][:80]}...")