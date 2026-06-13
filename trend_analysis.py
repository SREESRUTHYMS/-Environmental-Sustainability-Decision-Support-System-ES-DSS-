import pandas as pd
import pymannkendall as mk
import csv
import os

print("=" * 60)
print("ES-DSS Bangladesh: Mann-Kendall Trend Analysis")
print("2015-2025 | 64 Districts | 15 Indicators")
print("=" * 60)

output_dir = os.path.join('..', 'data', 'statistics')
long_csv   = os.path.join(output_dir, 'indicators_long.csv')
out_csv    = os.path.join(output_dir, 'trend_results.csv')

df = pd.read_csv(long_csv)
print(f"\nLoaded {len(df)} rows from indicators_long.csv")
print(f"Indicators: {sorted(df['indicator'].unique())}")
print(f"Districts: {df['district'].nunique()}")

results = []

for district in sorted(df['district'].unique()):
    for indicator in sorted(df['indicator'].unique()):
        subset = df[(df['district'] == district) &
                     (df['indicator'] == indicator)].sort_values('year')

        if len(subset) < 4:
            continue

        values = subset['value'].values

        try:
            mk_result = mk.original_test(values)
            results.append({
                'district'      : district,
                'indicator'     : indicator,
                'trend'         : mk_result.trend,
                'p_value'       : round(mk_result.p, 4),
                'tau'           : round(mk_result.Tau, 4),
                's_statistic'   : mk_result.s,
                'z_statistic'   : round(mk_result.z, 4),
                'sens_slope'    : round(mk_result.slope, 6),
                'significant'   : 'Yes' if mk_result.p < 0.05 else 'No'
            })
        except Exception as e:
            print(f"  Error: {district} - {indicator}: {e}")

print(f"\nTotal trend results: {len(results)}")

with open(out_csv, 'w', newline='', encoding='utf-8') as f:
    fieldnames = ['district','indicator','trend','p_value','tau',
                   's_statistic','z_statistic','sens_slope','significant']
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(results)

print(f"\nSaved -> data/statistics/trend_results.csv")

results_df = pd.read_csv(out_csv)
print("\n" + "=" * 60)
print("SUMMARY: Trend direction by indicator (significant only)")
print("=" * 60)
sig = results_df[results_df['significant'] == 'Yes']
summary = sig.groupby(['indicator', 'trend']).size().unstack(fill_value=0)
print(summary)

print("\n" + "=" * 60)
print("STAGE 2 COMPLETE!")
print("=" * 60)
print("Next: python ahp_esi.py  (Stage 3 - MCDA/AHP)")