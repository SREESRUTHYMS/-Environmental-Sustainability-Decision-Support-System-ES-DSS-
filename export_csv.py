import ee
import os
import csv
import time

ee.Initialize(project='stable-matter-478806-s2')
print("GEE initialized...")
print("=" * 60)
print("ES-DSS Bangladesh: Export District CSV Statistics")
print("2015 – 2025  |  15 Indicators  |  64 Districts")
print("=" * 60)

# ── Boundaries ───────────────────────────────────────────────
bangladesh = ee.FeatureCollection("FAO/GAUL/2015/level1") \
               .filter(ee.Filter.eq('ADM0_NAME', 'Bangladesh'))

districts = ee.FeatureCollection("FAO/GAUL/2015/level2") \
              .filter(ee.Filter.eq('ADM0_NAME', 'Bangladesh'))

# ── Output folder ─────────────────────────────────────────────
output_dir = os.path.join('..', 'data', 'statistics')
os.makedirs(output_dir, exist_ok=True)

SCALE = 1000   # 1 km resolution for zonal stats (faster + stable)

# ── Helper: extract mean per district ─────────────────────────
def zonal_mean(image, band_name, year, label):
    """
    Reduces image to mean value per district.
    Returns a list of dicts: {district, year, indicator, value}
    """
    try:
        stats = image.rename(band_name).reduceRegions(
            collection = districts,
            reducer    = ee.Reducer.mean(),
            scale      = SCALE
        )
        rows = stats.getInfo()['features']
        results = []
        for row in rows:
            props = row['properties']
            results.append({
                'year'      : year,
                'district'  : props.get('ADM2_NAME', 'Unknown'),
                'indicator' : label,
                'value'     : round(props.get('mean', None) or -9999, 4)
            })
        return results
    except Exception as e:
        print(f"    ⚠️  zonal_mean failed for {label} {year}: {e}")
        return []

# ── Helper: Landsat collection ────────────────────────────────
def get_landsat(start, end):
    l8 = ee.ImageCollection('LANDSAT/LC08/C02/T1_L2') \
           .filterDate(start, end) \
           .filterBounds(bangladesh) \
           .filter(ee.Filter.lt('CLOUD_COVER', 20))
    l9 = ee.ImageCollection('LANDSAT/LC09/C02/T1_L2') \
           .filterDate(start, end) \
           .filterBounds(bangladesh) \
           .filter(ee.Filter.lt('CLOUD_COVER', 20))
    return l8.merge(l9).median()

# ── Master data collector ──────────────────────────────────────
all_rows = []

years = list(range(2015, 2026))

for year in years:
    start = f'{year}-01-01'
    end   = f'{year}-12-31'

    print(f"\n{'─' * 60}")
    print(f"  Year: {year}")
    print(f"{'─' * 60}")

    # ── 1. LST ────────────────────────────────────────────────
    try:
        lst = ee.ImageCollection('MODIS/061/MOD11A2') \
                .filterDate(start, end) \
                .select('LST_Day_1km') \
                .mean() \
                .multiply(0.02) \
                .subtract(273.15) \
                .clip(bangladesh)
        all_rows += zonal_mean(lst, 'LST', year, 'LST_degC')
        print(f"  ✅ 1. LST")
    except Exception as e:
        print(f"  ❌ 1. LST: {e}")

    # ── 2. NDVI ───────────────────────────────────────────────
    try:
        ndvi = ee.ImageCollection('MODIS/061/MOD13A2') \
                 .filterDate(start, end) \
                 .select('NDVI') \
                 .mean() \
                 .multiply(0.0001) \
                 .clip(bangladesh)
        all_rows += zonal_mean(ndvi, 'NDVI', year, 'NDVI')
        print(f"  ✅ 2. NDVI")
    except Exception as e:
        print(f"  ❌ 2. NDVI: {e}")

    # ── 3. NDBI ───────────────────────────────────────────────
    try:
        landsat = get_landsat(start, end)
        swir    = landsat.select('SR_B6')
        nir     = landsat.select('SR_B5')
        ndbi    = swir.subtract(nir).divide(swir.add(nir)) \
                      .rename('NDBI').clip(bangladesh)
        all_rows += zonal_mean(ndbi, 'NDBI', year, 'NDBI')
        print(f"  ✅ 3. NDBI")
    except Exception as e:
        print(f"  ❌ 3. NDBI: {e}")
        ndbi = None
        landsat = None
        swir = None

    # ── 4. MNDWI ──────────────────────────────────────────────
    try:
        green_b = landsat.select('SR_B3')
        mndwi   = green_b.subtract(swir).divide(green_b.add(swir)) \
                         .rename('MNDWI').clip(bangladesh)
        all_rows += zonal_mean(mndwi, 'MNDWI', year, 'MNDWI')
        print(f"  ✅ 4. MNDWI")
    except Exception as e:
        print(f"  ❌ 4. MNDWI: {e}")

    # ── 5. JRC Water ──────────────────────────────────────────
    try:
        jrc = ee.Image('JRC/GSW1_4/GlobalSurfaceWater') \
                .select('occurrence') \
                .clip(bangladesh)
        all_rows += zonal_mean(jrc, 'water', year, 'JRC_Water_pct')
        print(f"  ✅ 5. JRC Water")
    except Exception as e:
        print(f"  ❌ 5. JRC Water: {e}")

    # ── 6. Fire (FIRMS) ───────────────────────────────────────
    try:
        fires = ee.ImageCollection('FIRMS') \
                  .filterDate(start, end) \
                  .filterBounds(bangladesh) \
                  .select('T21') \
                  .mean() \
                  .clip(bangladesh)
        all_rows += zonal_mean(fires, 'T21', year, 'Fire_T21_K')
        print(f"  ✅ 6. Fire")
    except Exception as e:
        print(f"  ❌ 6. Fire: {e}")

    # ── 7. Rainfall (CHIRPS) ──────────────────────────────────
    try:
        rainfall = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY') \
                     .filterDate(start, end) \
                     .filterBounds(bangladesh) \
                     .sum() \
                     .clip(bangladesh)
        all_rows += zonal_mean(rainfall, 'precipitation', year, 'Rainfall_mm')
        print(f"  ✅ 7. Rainfall")
    except Exception as e:
        print(f"  ❌ 7. Rainfall: {e}")

    # ── 8. LULC (tree cover % from ESA WorldCover) ────────────
    try:
        lulc_col = 'ESA/WorldCover/v100' if year <= 2020 else 'ESA/WorldCover/v200'
        lulc     = ee.ImageCollection(lulc_col).first().clip(bangladesh)
        # Tree cover = class 10 in ESA WorldCover
        tree_mask = lulc.select('Map').eq(10).rename('tree')
        all_rows += zonal_mean(tree_mask, 'tree', year, 'TreeCover_frac')
        print(f"  ✅ 8. LULC / Tree Cover")
    except Exception as e:
        print(f"  ❌ 8. LULC: {e}")

    # ── 9. Population Density ─────────────────────────────────
    try:
        pop_year   = min(year, 2020)
        population = ee.ImageCollection('WorldPop/GP/100m/pop') \
                       .filter(ee.Filter.eq('country', 'BGD')) \
                       .filter(ee.Filter.eq('year', pop_year)) \
                       .first() \
                       .clip(bangladesh)
        all_rows += zonal_mean(population, 'population', year, 'PopDensity_per_km2')
        print(f"  ✅ 9. Population")
    except Exception as e:
        print(f"  ❌ 9. Population: {e}")

    # ── 10. Soil Organic Carbon ───────────────────────────────
    try:
        soil = ee.Image('OpenLandMap/SOL/SOL_ORGANIC-CARBON_USDA-6A1C_M/v02') \
                 .select('b0') \
                 .clip(bangladesh)
        all_rows += zonal_mean(soil, 'b0', year, 'SoilOC_g_per_kg')
        print(f"  ✅ 10. Soil Organic Carbon")
    except Exception as e:
        print(f"  ❌ 10. Soil: {e}")

    # ── 11. UHI ───────────────────────────────────────────────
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

            # National rural mean as fallback when a district has no rural pixels
            national_rural_mean = lst_raw.updateMask(rural_mask) \
                                .reduceRegion(ee.Reducer.mean(), bangladesh, 1000) \
                                .getNumber('LST_Day_1km')

            uhi = urban_lst.subtract(national_rural_mean).rename('UHI')

            # zonal_mean per district; fill missing with national mean fallback at row level
            uhi_rows = zonal_mean(uhi, 'UHI', year, 'UHI_degC')
            for r in uhi_rows:
                if r['value'] == -9999:
                    # district had no urban pixels at all -> use national LST anomaly of 0
                    r['value'] = 0.0
            all_rows += uhi_rows
            print(f"  ✅ 11. UHI")
        else:
            print(f"  ⚠️  11. UHI skipped (NDBI unavailable)")
    except Exception as e:
        print(f"  ❌ 11. UHI: {e}")

    # ── 12. EVI ───────────────────────────────────────────────
    try:
        evi = ee.ImageCollection('MODIS/061/MOD13A2') \
                .filterDate(start, end) \
                .select('EVI') \
                .mean() \
                .multiply(0.0001) \
                .clip(bangladesh)
        all_rows += zonal_mean(evi, 'EVI', year, 'EVI')
        print(f"  ✅ 12. EVI")
    except Exception as e:
        print(f"  ❌ 12. EVI: {e}")

    # ── 13. Air Temperature (ERA5) ────────────────────────────
    try:
        era5_temp = ee.ImageCollection('ECMWF/ERA5_LAND/MONTHLY_AGGR') \
                      .filterDate(start, end) \
                      .select('temperature_2m') \
                      .mean() \
                      .subtract(273.15) \
                      .clip(bangladesh)
        all_rows += zonal_mean(era5_temp, 'temperature_2m', year, 'AirTemp_degC')
        print(f"  ✅ 13. Air Temperature")
    except Exception as e:
        print(f"  ❌ 13. Air Temperature: {e}")

    # ── 14. Humidity (ERA5 Dewpoint) ──────────────────────────
    try:
        humidity = ee.ImageCollection('ECMWF/ERA5_LAND/MONTHLY_AGGR') \
                     .filterDate(start, end) \
                     .select('dewpoint_temperature_2m') \
                     .mean() \
                     .subtract(273.15) \
                     .clip(bangladesh)
        all_rows += zonal_mean(humidity, 'dewpoint_temperature_2m', year, 'Dewpoint_degC')
        print(f"  ✅ 14. Humidity / Dewpoint")
    except Exception as e:
        print(f"  ❌ 14. Humidity: {e}")

    # ── 15. Drought Index ─────────────────────────────────────
   # ── 15. Drought Index ─────────────────────────────────────
    try:
        rain_yr   = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY') \
                      .filterDate(start, end).sum()
        rain_base = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY') \
                      .filterDate('2015-01-01', '2025-12-31').sum() \
                      .divide(11)
        drought   = rain_yr.subtract(rain_base) \
                           .divide(rain_base) \
                           .clip(bangladesh)
        all_rows += zonal_mean(drought, 'precipitation', year, 'Drought_Index')
        print(f"  ✅ 15. Drought Index")
    except Exception as e:
        print(f"  ❌ 15. Drought: {e}")

    # Small pause to avoid GEE rate limits
    time.sleep(2)
# ════════════════════════════════════════════════════════════
# SAVE — LONG FORMAT CSV (one row per district per indicator per year)
# ════════════════════════════════════════════════════════════
long_csv = os.path.join(output_dir, 'indicators_long.csv')
with open(long_csv, 'w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=['year','district','indicator','value'])
    writer.writeheader()
    writer.writerows(all_rows)
print(f"\n✅ Long format CSV saved → data/statistics/indicators_long.csv")
print(f"   Total rows: {len(all_rows)}")

# ════════════════════════════════════════════════════════════
# SAVE — WIDE FORMAT CSV (one row per district per year, indicators as columns)
# ════════════════════════════════════════════════════════════
# Build a dict keyed by (year, district)
wide_dict = {}
indicators_seen = set()
for row in all_rows:
    key = (row['year'], row['district'])
    if key not in wide_dict:
        wide_dict[key] = {'year': row['year'], 'district': row['district']}
    wide_dict[key][row['indicator']] = row['value']
    indicators_seen.add(row['indicator'])

indicator_cols = sorted(indicators_seen)
fieldnames     = ['year', 'district'] + indicator_cols

wide_csv = os.path.join(output_dir, 'indicators_wide.csv')
with open(wide_csv, 'w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction='ignore')
    writer.writeheader()
    for key in sorted(wide_dict.keys()):
        writer.writerow(wide_dict[key])
print(f"✅ Wide format CSV saved  → data/statistics/indicators_wide.csv")
print(f"   Rows: {len(wide_dict)}  |  Columns: {len(fieldnames)}")

# ════════════════════════════════════════════════════════════
# DONE
# ════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("✅ ALL DISTRICT CSV EXPORTS COMPLETE!")
print("=" * 60)
print("📂 Files saved in:  data/statistics/")
print("   indicators_long.csv  ← for trend analysis (Mann-Kendall)")
print("   indicators_wide.csv  ← for AHP / ESI / dashboard")
print("\n⏭️  Next step: Run openaq_fetch.py for AQI data")
print("   Then: trend_analysis.py for Mann-Kendall")