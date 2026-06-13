import ee
import geemap
import os

ee.Initialize(project='stable-matter-478806-s2')
print("GEE initialized...")

# ── Bangladesh boundary ──────────────────────────────
bangladesh = ee.FeatureCollection("FAO/GAUL/2015/level1") \
               .filter(ee.Filter.eq('ADM0_NAME', 'Bangladesh'))

# ── District level (64 districts) ───────────────────
districts = ee.FeatureCollection("FAO/GAUL/2015/level2") \
              .filter(ee.Filter.eq('ADM0_NAME', 'Bangladesh'))

# Create map
Map = geemap.Map(center=[23.6850, 90.3563], zoom=7)

# ════════════════════════════════════════════════════
# 1. LAND SURFACE TEMPERATURE (LST)
# ════════════════════════════════════════════════════
lst = ee.ImageCollection('MODIS/061/MOD11A2') \
        .filterDate('2020-01-01', '2020-12-31') \
        .select('LST_Day_1km') \
        .mean() \
        .multiply(0.02) \
        .subtract(273.15) \
        .clip(bangladesh)

Map.addLayer(lst,
    {'min': 15, 'max': 45,
     'palette': ['blue','cyan','green','yellow','orange','red']},
    '1. LST 2020')
print("✅ 1. LST done")

# ════════════════════════════════════════════════════
# 2. NDVI (Vegetation / Biodiversity proxy)
# ════════════════════════════════════════════════════
ndvi = ee.ImageCollection('MODIS/061/MOD13A2') \
         .filterDate('2020-01-01', '2020-12-31') \
         .select('NDVI') \
         .mean() \
         .multiply(0.0001) \
         .clip(bangladesh)

Map.addLayer(ndvi,
    {'min': 0, 'max': 0.8,
     'palette': ['white','yellow','#90ee90','green','#006400']},
    '2. NDVI 2020')
print("✅ 2. NDVI done")

# ════════════════════════════════════════════════════
# 3. BUILT-UP EXPANSION (NDBI)
# ════════════════════════════════════════════════════
landsat = ee.ImageCollection('LANDSAT/LC08/C02/T1_L2') \
            .filterDate('2020-01-01', '2020-12-31') \
            .filterBounds(bangladesh) \
            .filter(ee.Filter.lt('CLOUD_COVER', 20)) \
            .median()

swir = landsat.select('SR_B6')
nir  = landsat.select('SR_B5')
ndbi = swir.subtract(nir).divide(swir.add(nir)) \
           .rename('NDBI').clip(bangladesh)

Map.addLayer(ndbi,
    {'min': -0.5, 'max': 0.5,
     'palette': ['green','yellow','orange','red','#8b0000']},
    '3. NDBI Built-up 2020')
print("✅ 3. NDBI/Built-up done")

# ════════════════════════════════════════════════════
# 4. WATER BODY EXTENT (MNDWI)
# ════════════════════════════════════════════════════
green = landsat.select('SR_B3')
mndwi = green.subtract(swir).divide(green.add(swir)) \
             .rename('MNDWI').clip(bangladesh)

Map.addLayer(mndwi,
    {'min': -0.5, 'max': 0.5,
     'palette': ['red','white','cyan','blue','#00008b']},
    '4. Water Bodies 2020')
print("✅ 4. Water bodies done")

# ════════════════════════════════════════════════════
# 5. JRC PERMANENT WATER
# ════════════════════════════════════════════════════
jrc_water = ee.Image('JRC/GSW1_4/GlobalSurfaceWater') \
              .select('occurrence') \
              .clip(bangladesh)

Map.addLayer(jrc_water,
    {'min': 0, 'max': 100,
     'palette': ['white','#add8e6','blue','#00008b']},
    '5. JRC Water Occurrence')
print("✅ 5. JRC Water done")

# ════════════════════════════════════════════════════
# 6. FOREST FIRES (NASA FIRMS)
# ════════════════════════════════════════════════════
fires = ee.ImageCollection('FIRMS') \
          .filterDate('2020-01-01', '2020-12-31') \
          .filterBounds(bangladesh) \
          .select('T21') \
          .mean() \
          .clip(bangladesh)

Map.addLayer(fires,
    {'min': 300, 'max': 400,
     'palette': ['yellow','orange','red','#8b0000']},
    '6. Forest Fires 2020')
print("✅ 6. Forest fires done")

# ════════════════════════════════════════════════════
# 7. RAINFALL (CHIRPS)
# ════════════════════════════════════════════════════
rainfall = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY') \
             .filterDate('2020-01-01', '2020-12-31') \
             .filterBounds(bangladesh) \
             .sum() \
             .clip(bangladesh)

Map.addLayer(rainfall,
    {'min': 500, 'max': 4000,
     'palette': ['white','#add8e6','blue','#00008b','purple']},
    '7. Annual Rainfall 2020')
print("✅ 7. Rainfall done")

# ════════════════════════════════════════════════════
# 8. LAND USE LAND COVER (ESA WorldCover)
# ════════════════════════════════════════════════════
lulc = ee.ImageCollection('ESA/WorldCover/v200') \
         .first() \
         .clip(bangladesh)

Map.addLayer(lulc,
    {'bands': ['Map']},
    '8. Land Use Land Cover')
print("✅ 8. LULC done")

# ════════════════════════════════════════════════════
# 9. POPULATION DENSITY
# ════════════════════════════════════════════════════
population = ee.ImageCollection('WorldPop/GP/100m/pop') \
               .filter(ee.Filter.eq('country', 'BGD')) \
               .filter(ee.Filter.eq('year', 2020)) \
               .first() \
               .clip(bangladesh)

Map.addLayer(population,
    {'min': 0, 'max': 1000,
     'palette': ['white','yellow','orange','red','#8b0000','purple']},
    '9. Population Density 2020')
print("✅ 9. Population density done")

# ════════════════════════════════════════════════════
# 10. SOIL ORGANIC CARBON (SoilGrids proxy)
# ════════════════════════════════════════════════════
soil = ee.Image('OpenLandMap/SOL/SOL_ORGANIC-CARBON_USDA-6A1C_M/v02') \
         .select('b0') \
         .clip(bangladesh)

Map.addLayer(soil,
    {'min': 0, 'max': 120,
     'palette': ['white','#ffffe0','yellow','brown','#4a2c00']},
    '10. Soil Organic Carbon')
print("✅ 10. Soil done")

# ════════════════════════════════════════════════════
# 11. URBAN HEAT ISLAND (UHI)
# ════════════════════════════════════════════════════
lst_raw = ee.ImageCollection('MODIS/061/MOD11A2') \
            .filterDate('2020-01-01', '2020-12-31') \
            .select('LST_Day_1km') \
            .mean() \
            .multiply(0.02) \
            .subtract(273.15)

urban_mask  = ndbi.gt(0)
rural_mask  = ndbi.lt(0)
urban_lst   = lst_raw.updateMask(urban_mask).clip(bangladesh)
rural_mean  = lst_raw.updateMask(rural_mask) \
                     .reduceRegion(ee.Reducer.mean(), bangladesh, 1000) \
                     .getNumber('LST_Day_1km')
uhi = urban_lst.subtract(rural_mean).rename('UHI')

Map.addLayer(uhi,
    {'min': 0, 'max': 10,
     'palette': ['white','yellow','orange','red','#8b0000']},
    '11. Urban Heat Island')
print("✅ 11. UHI done")

# ════════════════════════════════════════════════════
# 12. EVI (Enhanced Vegetation Index)
# ════════════════════════════════════════════════════
evi = ee.ImageCollection('MODIS/061/MOD13A2') \
        .filterDate('2020-01-01', '2020-12-31') \
        .select('EVI') \
        .mean() \
        .multiply(0.0001) \
        .clip(bangladesh)

Map.addLayer(evi,
    {'min': 0, 'max': 0.6,
     'palette': ['white','yellow','#90ee90','green','#006400']},
    '12. EVI 2020')
print("✅ 12. EVI done")

# ════════════════════════════════════════════════════
# 13. TEMPERATURE (ERA5 - mean air temp)
# ════════════════════════════════════════════════════
era5_temp = ee.ImageCollection('ECMWF/ERA5_LAND/MONTHLY_AGGR') \
              .filterDate('2020-01-01', '2020-12-31') \
              .select('temperature_2m') \
              .mean() \
              .subtract(273.15) \
              .clip(bangladesh)

Map.addLayer(era5_temp,
    {'min': 15, 'max': 35,
     'palette': ['blue','cyan','green','yellow','orange','red']},
    '13. Air Temperature 2020')
print("✅ 13. Air temperature done")

# ════════════════════════════════════════════════════
# 14. HUMIDITY (ERA5)
# ════════════════════════════════════════════════════
humidity = ee.ImageCollection('ECMWF/ERA5_LAND/MONTHLY_AGGR') \
             .filterDate('2020-01-01', '2020-12-31') \
             .select('dewpoint_temperature_2m') \
             .mean() \
             .subtract(273.15) \
             .clip(bangladesh)

Map.addLayer(humidity,
    {'min': 10, 'max': 30,
     'palette': ['white','#add8e6','blue','#00008b']},
    '14. Dewpoint / Humidity 2020')
print("✅ 14. Humidity done")

# ════════════════════════════════════════════════════
# 15. DROUGHT INDEX (SPI proxy — rainfall anomaly)
# ════════════════════════════════════════════════════
rain_2020 = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY') \
              .filterDate('2020-01-01', '2020-12-31') \
              .sum()
rain_mean = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY') \
              .filterDate('2015-01-01', '2025-12-31') \
              .sum()
drought = rain_2020.subtract(rain_mean) \
                   .divide(rain_mean) \
                   .clip(bangladesh)

Map.addLayer(drought,
    {'min': -1, 'max': 1,
     'palette': ['#8b0000','red','orange','white','#add8e6','blue','#00008b']},
    '15. Drought Index 2020')
print("✅ 15. Drought index done")

# ════════════════════════════════════════════════════
# ADD DISTRICT BOUNDARIES ON TOP
# ════════════════════════════════════════════════════
Map.addLayer(districts,
    {'color': 'black'},
    'District Boundaries')

# ════════════════════════════════════════════════════
# SAVE MAP
# ════════════════════════════════════════════════════
output_path = os.path.join('..', 'outputs', 'all_indicators_2020.html')
Map.save(output_path)
print("\n✅ ALL 15 INDICATORS COMPLETE!")
print("Open outputs/all_indicators_2020.html in your browser.")
print("Use the layer panel (top right) to toggle each indicator on/off.")