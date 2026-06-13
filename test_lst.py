import ee
import geemap

ee.Initialize(project='stable-matter-478806-s2')

bangladesh = ee.FeatureCollection("FAO/GAUL/2015/level1") \
               .filter(ee.Filter.eq('ADM0_NAME', 'Bangladesh'))

lst = ee.ImageCollection('MODIS/061/MOD11A2') \
        .filterDate('2020-01-01', '2020-12-31') \
        .select('LST_Day_1km') \
        .mean() \
        .multiply(0.02) \
        .subtract(273.15)

lst_bangladesh = lst.clip(bangladesh)

Map = geemap.Map(center=[23.6850, 90.3563], zoom=7)
Map.addLayer(
    lst_bangladesh,
    {'min': 15, 'max': 45,
     'palette': ['blue','cyan','green','yellow','orange','red']},
    'LST Bangladesh 2020'
)
Map.addLayer(bangladesh, {}, 'Bangladesh Boundary')
Map.save('../outputs/lst_bangladesh_2020.html')
print("Done! Open outputs/lst_bangladesh_2020.html in your browser.")