import pandas as pd
import numpy as np
import os

print("=" * 60)
print("ES-DSS Bangladesh: AHP / MCDA / ESI Computation")
print("=" * 60)

output_dir  = os.path.join('..', 'data', 'statistics')
master_csv  = os.path.join(output_dir, 'master_dataset.csv')
esi_csv     = os.path.join(output_dir, 'esi_results.csv')

df = pd.read_csv(master_csv)
print(f"\nLoaded {len(df)} rows, {len(df.columns)} columns")

# ════════════════════════════════════════════════════
# 1. DEFINE INDICATOR DIRECTIONS
#    'positive' = higher value = more sustainable (NDVI, water, etc.)
#    'negative' = higher value = less sustainable (LST, AQI, etc.)
# ════════════════════════════════════════════════════
INDICATORS = {
    'LST_degC'          : 'negative',
    'UHI_degC'          : 'negative',
    'NDBI'              : 'negative',
    'PopDensity_per_km2': 'negative',
    'AirTemp_degC'      : 'negative',
    'AQI_PM25_proxy'    : 'negative',
    'Fire_T21_K'        : 'negative',
    'Drought_Index'     : 'negative',  # more negative = drought, so raw negative values = bad
    'NDVI'              : 'positive',
    'EVI'               : 'positive',
    'TreeCover_frac'    : 'positive',
    'MNDWI'             : 'positive',
    'JRC_Water_pct'     : 'positive',
    'Rainfall_mm'       : 'positive',
    'SoilOC_g_per_kg'   : 'positive',
    'Dewpoint_degC'     : 'positive',  # humidity proxy - kept neutral/positive
}

# ════════════════════════════════════════════════════
# 2. AHP PAIRWISE WEIGHTS (derived from literature/expert judgement)
#    Grouped into 3 pillars: Atmospheric, Ecological, Anthropogenic
# ════════════════════════════════════════════════════
WEIGHTS = {
    # Atmospheric Stress pillar (~35%)
    'AirTemp_degC'      : 0.06,
    'Dewpoint_degC'     : 0.04,
    'Drought_Index'     : 0.08,
    'Rainfall_mm'       : 0.07,
    'AQI_PM25_proxy'    : 0.10,

    # Ecological Health pillar (~35%)
    'NDVI'              : 0.08,
    'EVI'               : 0.06,
    'TreeCover_frac'    : 0.07,
    'MNDWI'             : 0.05,
    'JRC_Water_pct'     : 0.05,
    'Fire_T21_K'        : 0.04,
    'SoilOC_g_per_kg'   : 0.03,

    # Anthropogenic Pressure pillar (~30%)
    'LST_degC'          : 0.07,
    'UHI_degC'          : 0.08,
    'NDBI'              : 0.08,
    'PopDensity_per_km2': 0.07,
}

print(f"\nSum of weights: {sum(WEIGHTS.values()):.4f}  (should be ~1.0)")

# ════════════════════════════════════════════════════
# 3. MIN-MAX NORMALISATION (per indicator, across all districts/years)
# ════════════════════════════════════════════════════
print("\nNormalising indicators (0-1 scale)...")

norm_df = df[['year', 'district']].copy()

for col, direction in INDICATORS.items():
    if col not in df.columns:
        print(f"  Skipping {col} (not in dataset)")
        continue

    vmin = df[col].min()
    vmax = df[col].max()

    if vmax == vmin:
        norm_df[col + '_norm'] = 0.5
        continue

    if direction == 'positive':
        norm_df[col + '_norm'] = (df[col] - vmin) / (vmax - vmin)
    else:  # negative -> invert
        norm_df[col + '_norm'] = (vmax - df[col]) / (vmax - vmin)

# ════════════════════════════════════════════════════
# 4. COMPUTE COMPOSITE ESI
# ════════════════════════════════════════════════════
print("Computing composite ESI...")

norm_df['ESI'] = 0.0
total_weight_used = 0.0

for col, weight in WEIGHTS.items():
    norm_col = col + '_norm'
    if norm_col in norm_df.columns:
        norm_df['ESI'] += norm_df[norm_col] * weight
        total_weight_used += weight

# Renormalise in case some indicators were skipped
norm_df['ESI'] = norm_df['ESI'] / total_weight_used

print(f"Total weight used: {total_weight_used:.4f}")

# ════════════════════════════════════════════════════
# 5. CLASSIFY INTO 5 SUSTAINABILITY TIERS
# ════════════════════════════════════════════════════
def classify(esi):
    if esi >= 0.8: return 'Very High'
    elif esi >= 0.6: return 'High'
    elif esi >= 0.4: return 'Moderate'
    elif esi >= 0.2: return 'Low'
    else: return 'Very Low'

norm_df['ESI_tier'] = norm_df['ESI'].apply(classify)

# ════════════════════════════════════════════════════
# 6. SAVE RESULTS
# ════════════════════════════════════════════════════
out_cols = ['year', 'district', 'ESI', 'ESI_tier']
norm_df[out_cols].to_csv(esi_csv, index=False)
print(f"\nSaved -> data/statistics/esi_results.csv")
print(f"Rows: {len(norm_df)}")

# ════════════════════════════════════════════════════
# 7. SUMMARY STATISTICS
# ════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("ESI SUMMARY")
print("=" * 60)
print(norm_df['ESI'].describe())

print("\nESI Tier distribution:")
print(norm_df['ESI_tier'].value_counts())

print("\n" + "=" * 60)
print("TOP 10 DISTRICTS (2025) - HIGHEST ESI")
print("=" * 60)
latest = norm_df[norm_df['year'] == 2025].sort_values('ESI', ascending=False)
print(latest[['district', 'ESI', 'ESI_tier']].head(10).to_string(index=False))

print("\n" + "=" * 60)
print("BOTTOM 10 DISTRICTS (2025) - LOWEST ESI")
print("=" * 60)
print(latest[['district', 'ESI', 'ESI_tier']].tail(10).to_string(index=False))

# ════════════════════════════════════════════════════
# 8. ESI TREND 2015 vs 2025 (national average)
# ════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("NATIONAL AVERAGE ESI: 2015 vs 2025")
print("=" * 60)
avg_2015 = norm_df[norm_df['year'] == 2015]['ESI'].mean()
avg_2025 = norm_df[norm_df['year'] == 2025]['ESI'].mean()
print(f"2015: {avg_2015:.4f}")
print(f"2025: {avg_2025:.4f}")
print(f"Change: {avg_2025 - avg_2015:+.4f}")

print("\n" + "=" * 60)
print("STAGE 3 COMPLETE!")
print("=" * 60)
print("Next: Build the Dash dashboard (Stage 4)")