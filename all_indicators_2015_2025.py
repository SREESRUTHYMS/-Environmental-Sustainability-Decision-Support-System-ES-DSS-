import ee
import geemap
import os

ee.Initialize(project='stable-matter-478806-s2')
print("GEE initialized...")
print("=" * 60)
print("ES-DSS Bangladesh: Multi-Year Indicators (2015–2025)")
print("=" * 60)

# ── Bangladesh boundary ──────────────────────────────────────
bangladesh = ee.FeatureCollection("FAO/GAUL/2015/level1") \
               .filter(ee.Filter.eq('ADM0_NAME', 'Bangladesh'))

# ── District level (64 districts) ────────────────────────────
districts = ee.FeatureCollection("FAO/GAUL/2015/level2") \
              .filter(ee.Filter.eq('ADM0_NAME', 'Bangladesh'))

# ── Output folder ─────────────────────────────────────────────
output_dir = os.path.join('..', 'outputs')
os.makedirs(output_dir, exist_ok=True)

# ── Landsat collection selector by year ───────────────────────
def get_landsat(start, end):
    """
    Use Landsat 8 for 2015-2021, Landsat 9 for 2022-2025.
    Both use the same band names in Collection 2.
    """
    l8 = ee.ImageCollection('LANDSAT/LC08/C02/T1_L2') \
           .filterDate(start, end) \
           .filterBounds(bangladesh) \
           .filter(ee.Filter.lt('CLOUD_COVER', 20))

    l9 = ee.ImageCollection('LANDSAT/LC09/C02/T1_L2') \
           .filterDate(start, end) \
           .filterBounds(bangladesh) \
           .filter(ee.Filter.lt('CLOUD_COVER', 20))

    # Merge both and take median
    merged = l8.merge(l9).median()
    return merged


# ════════════════════════════════════════════════════════════
# MAIN LOOP: 2015 to 2025
# ════════════════════════════════════════════════════════════
years = list(range(2015, 2026))

for year in years:
    start = f'{year}-01-01'
    end   = f'{year}-12-31'

    print(f"\n{'=' * 60}")
    print(f"  Processing Year: {year}")
    print(f"{'=' * 60}")

    # Create a map for this year
    Map = geemap.Map(center=[23.6850, 90.3563], zoom=7)

    # ── 1. LAND SURFACE TEMPERATURE (LST) ────────────────────
    try:
        lst = ee.ImageCollection('MODIS/061/MOD11A2') \
                .filterDate(start, end) \
                .select('LST_Day_1km') \
                .mean() \
                .multiply(0.02) \
                .subtract(273.15) \
                .clip(bangladesh)
        Map.addLayer(lst,
            {'min': 15, 'max': 45,
             'palette': ['blue','cyan','green','yellow','orange','red']},
            f'1. LST {year}')
        print(f"  ✅ 1. LST {year} done")
    except Exception as e:
        print(f"  ❌ 1. LST {year} failed: {e}")

    # ── 2. NDVI ───────────────────────────────────────────────
    try:
        ndvi = ee.ImageCollection('MODIS/061/MOD13A2') \
                 .filterDate(start, end) \
                 .select('NDVI') \
                 .mean() \
                 .multiply(0.0001) \
                 .clip(bangladesh)
        Map.addLayer(ndvi,
            {'min': 0, 'max': 0.8,
             'palette': ['white','yellow','#90ee90','green','#006400']},
            f'2. NDVI {year}')
        print(f"  ✅ 2. NDVI {year} done")
    except Exception as e:
        print(f"  ❌ 2. NDVI {year} failed: {e}")

    # ── 3. NDBI (Built-up) ────────────────────────────────────
    try:
        landsat = get_landsat(start, end)
        swir    = landsat.select('SR_B6')
        nir     = landsat.select('SR_B5')
        ndbi    = swir.subtract(nir).divide(swir.add(nir)) \
                      .rename('NDBI').clip(bangladesh)
        Map.addLayer(ndbi,
            {'min': -0.5, 'max': 0.5,
             'palette': ['green','yellow','orange','red','#8b0000']},
            f'3. NDBI Built-up {year}')
        print(f"  ✅ 3. NDBI {year} done")
    except Exception as e:
        print(f"  ❌ 3. NDBI {year} failed: {e}")
        ndbi = None

    # ── 4. MNDWI (Water Bodies) ───────────────────────────────
    try:
        green_b = landsat.select('SR_B3')
        mndwi   = green_b.subtract(swir).divide(green_b.add(swir)) \
                         .rename('MNDWI').clip(bangladesh)
        Map.addLayer(mndwi,
            {'min': -0.5, 'max': 0.5,
             'palette': ['red','white','cyan','blue','#00008b']},
            f'4. Water Bodies {year}')
        print(f"  ✅ 4. Water Bodies {year} done")
    except Exception as e:
        print(f"  ❌ 4. Water Bodies {year} failed: {e}")

    # ── 5. JRC PERMANENT WATER ────────────────────────────────
    try:
        jrc_water = ee.Image('JRC/GSW1_4/GlobalSurfaceWater') \
                      .select('occurrence') \
                      .clip(bangladesh)
        Map.addLayer(jrc_water,
            {'min': 0, 'max': 100,
             'palette': ['white','#add8e6','blue','#00008b']},
            f'5. JRC Water Occurrence {year}')
        print(f"  ✅ 5. JRC Water {year} done")
    except Exception as e:
        print(f"  ❌ 5. JRC Water {year} failed: {e}")

    # ── 6. FOREST FIRES (NASA FIRMS) ─────────────────────────
    try:
        fires = ee.ImageCollection('FIRMS') \
                  .filterDate(start, end) \
                  .filterBounds(bangladesh) \
                  .select('T21') \
                  .mean() \
                  .clip(bangladesh)
        Map.addLayer(fires,
            {'min': 300, 'max': 400,
             'palette': ['yellow','orange','red','#8b0000']},
            f'6. Forest Fires {year}')
        print(f"  ✅ 6. Forest Fires {year} done")
    except Exception as e:
        print(f"  ❌ 6. Forest Fires {year} failed: {e}")

    # ── 7. RAINFALL (CHIRPS) ──────────────────────────────────
    try:
        rainfall = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY') \
                     .filterDate(start, end) \
                     .filterBounds(bangladesh) \
                     .sum() \
                     .clip(bangladesh)
        Map.addLayer(rainfall,
            {'min': 500, 'max': 4000,
             'palette': ['white','#add8e6','blue','#00008b','purple']},
            f'7. Annual Rainfall {year}')
        print(f"  ✅ 7. Rainfall {year} done")
    except Exception as e:
        print(f"  ❌ 7. Rainfall {year} failed: {e}")

    # ── 8. LAND USE LAND COVER (ESA WorldCover) ──────────────
    # ESA WorldCover: v100=2020, v200=2021. Use nearest available.
    try:
        if year <= 2020:
            lulc_col = 'ESA/WorldCover/v100'
        else:
            lulc_col = 'ESA/WorldCover/v200'
        lulc = ee.ImageCollection(lulc_col).first().clip(bangladesh)
        Map.addLayer(lulc,
            {'bands': ['Map']},
            f'8. LULC {year}')
        print(f"  ✅ 8. LULC {year} done")
    except Exception as e:
        print(f"  ❌ 8. LULC {year} failed: {e}")

    # ── 9. POPULATION DENSITY ─────────────────────────────────
    # WorldPop available up to 2020; use 2020 for later years
    try:
        pop_year = min(year, 2020)
        population = ee.ImageCollection('WorldPop/GP/100m/pop') \
                       .filter(ee.Filter.eq('country', 'BGD')) \
                       .filter(ee.Filter.eq('year', pop_year)) \
                       .first() \
                       .clip(bangladesh)
        label = f'9. Population Density {year}' if year <= 2020 \
                else f'9. Population Density {year} (2020 proxy)'
        Map.addLayer(population,
            {'min': 0, 'max': 1000,
             'palette': ['white','yellow','orange','red','#8b0000','purple']},
            label)
        print(f"  ✅ 9. Population {year} done")
    except Exception as e:
        print(f"  ❌ 9. Population {year} failed: {e}")

    # ── 10. SOIL ORGANIC CARBON ───────────────────────────────
    # Static dataset — same for all years
    try:
        soil = ee.Image('OpenLandMap/SOL/SOL_ORGANIC-CARBON_USDA-6A1C_M/v02') \
                 .select('b0') \
                 .clip(bangladesh)
        Map.addLayer(soil,
            {'min': 0, 'max': 120,
             'palette': ['white','#ffffe0','yellow','brown','#4a2c00']},
            f'10. Soil Organic Carbon {year}')
        print(f"  ✅ 10. Soil {year} done")
    except Exception as e:
        print(f"  ❌ 10. Soil {year} failed: {e}")

    # ── 11. URBAN HEAT ISLAND (UHI) ───────────────────────────
    try:
        lst_raw = ee.ImageCollection('MODIS/061/MOD11A2') \
                    .filterDate(start, end) \
                    .select('LST_Day_1km') \
                    .mean() \
                    .multiply(0.02) \
                    .subtract(273.15)
        if ndbi is not None:
            urban_mask = ndbi.gt(0)
            rural_mask = ndbi.lt(0)
            urban_lst  = lst_raw.updateMask(urban_mask).clip(bangladesh)
            rural_mean = lst_raw.updateMask(rural_mask) \
                                .reduceRegion(ee.Reducer.mean(), bangladesh, 1000) \
                                .getNumber('LST_Day_1km')
            uhi = urban_lst.subtract(rural_mean).rename('UHI')
            Map.addLayer(uhi,
                {'min': 0, 'max': 10,
                 'palette': ['white','yellow','orange','red','#8b0000']},
                f'11. Urban Heat Island {year}')
            print(f"  ✅ 11. UHI {year} done")
        else:
            print(f"  ⚠️  11. UHI {year} skipped (NDBI unavailable)")
    except Exception as e:
        print(f"  ❌ 11. UHI {year} failed: {e}")

    # ── 12. EVI ───────────────────────────────────────────────
    try:
        evi = ee.ImageCollection('MODIS/061/MOD13A2') \
                .filterDate(start, end) \
                .select('EVI') \
                .mean() \
                .multiply(0.0001) \
                .clip(bangladesh)
        Map.addLayer(evi,
            {'min': 0, 'max': 0.6,
             'palette': ['white','yellow','#90ee90','green','#006400']},
            f'12. EVI {year}')
        print(f"  ✅ 12. EVI {year} done")
    except Exception as e:
        print(f"  ❌ 12. EVI {year} failed: {e}")

    # ── 13. AIR TEMPERATURE (ERA5) ────────────────────────────
    try:
        era5_temp = ee.ImageCollection('ECMWF/ERA5_LAND/MONTHLY_AGGR') \
                      .filterDate(start, end) \
                      .select('temperature_2m') \
                      .mean() \
                      .subtract(273.15) \
                      .clip(bangladesh)
        Map.addLayer(era5_temp,
            {'min': 15, 'max': 35,
             'palette': ['blue','cyan','green','yellow','orange','red']},
            f'13. Air Temperature {year}')
        print(f"  ✅ 13. Air Temperature {year} done")
    except Exception as e:
        print(f"  ❌ 13. Air Temperature {year} failed: {e}")

    # ── 14. HUMIDITY (ERA5 Dewpoint) ──────────────────────────
    try:
        humidity = ee.ImageCollection('ECMWF/ERA5_LAND/MONTHLY_AGGR') \
                     .filterDate(start, end) \
                     .select('dewpoint_temperature_2m') \
                     .mean() \
                     .subtract(273.15) \
                     .clip(bangladesh)
        Map.addLayer(humidity,
            {'min': 10, 'max': 30,
             'palette': ['white','#add8e6','blue','#00008b']},
            f'14. Dewpoint / Humidity {year}')
        print(f"  ✅ 14. Humidity {year} done")
    except Exception as e:
        print(f"  ❌ 14. Humidity {year} failed: {e}")

    # ── 15. DROUGHT INDEX (Rainfall Anomaly) ──────────────────
    try:
        rain_yr   = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY') \
                      .filterDate(start, end).sum()
        rain_base = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY') \
                      .filterDate('2015-01-01', '2025-12-31').sum()
        drought   = rain_yr.subtract(rain_base) \
                           .divide(rain_base) \
                           .clip(bangladesh)
        Map.addLayer(drought,
            {'min': -1, 'max': 1,
             'palette': ['#8b0000','red','orange','white','#add8e6','blue','#00008b']},
            f'15. Drought Index {year}')
        print(f"  ✅ 15. Drought Index {year} done")
    except Exception as e:
        print(f"  ❌ 15. Drought Index {year} failed: {e}")

    # ── District boundaries ───────────────────────────────────
    Map.addLayer(districts, {'color': 'black'}, 'District Boundaries')

    # ── Save map for this year ────────────────────────────────
    try:
        map_path = os.path.join(output_dir, f'indicators_{year}.html')
        Map.save(map_path)
        print(f"  💾 Map saved → outputs/indicators_{year}.html")
    except Exception as e:
        print(f"  ❌ Map save {year} failed: {e}")

# ════════════════════════════════════════════════════════════
# DONE
# ════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("✅ ALL YEARS (2015–2025) COMPLETE!")
print("=" * 60)
print("📂 Open any file in outputs/ folder:")
print("   indicators_2015.html  →  indicators_2025.html")
print("   Use the layer panel (top right) to toggle indicators.")
print("\n⏭️  Next step: Run export_csv.py to extract district")
print("   statistics for your MCA dashboard.")