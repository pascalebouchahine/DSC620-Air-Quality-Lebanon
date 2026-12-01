
import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd

DB = Path("data/warehouse.sqlite")
OUT = Path("docs/results")
OUT.mkdir(parents=True, exist_ok=True)

# Read the final warehouse without modifying it.
with closing(sqlite3.connect(DB)) as conn:
    df = pd.read_sql_query("""
        SELECT
            c.city,
            d.time_local,
            d.month,
            f.pm2_5,
            f.pm10,
            f.temperature_2m,
            f.precipitation,
            f.wind_speed_10m,
            f.wet_hour
        FROM fact_city_hour f
        JOIN dim_city c
            ON f.geonameid = c.geonameid
        JOIN dim_datetime d
            ON f.time_utc = d.time_utc
    """, conn)

# 1. Annual descriptive statistics
annual = df.groupby("city").agg(
    hours=("pm2_5", "count"),
    mean_pm25=("pm2_5", "mean"),
    median_pm25=("pm2_5", "median"),
    std_pm25=("pm2_5", "std"),
    min_pm25=("pm2_5", "min"),
    max_pm25=("pm2_5", "max")
).reset_index()

annual = annual.sort_values(
    "mean_pm25", ascending=False
)

# 2. Monthly averages and rankings
monthly = df.groupby(
    ["month", "city"]
).agg(
    hours=("pm2_5", "count"),
    mean_pm25=("pm2_5", "mean")
).reset_index()

monthly["rank"] = monthly.groupby(
    "month"
)["mean_pm25"].rank(
    ascending=False, method="min"
).astype(int)

monthly = monthly.sort_values(
    ["month", "rank"]
)

# 3. Wind-speed categories
df["wind_band"] = pd.cut(
    df["wind_speed_10m"],
    bins=[0, 5, 10, 20, float("inf")],
    labels=["0-5", ">5-10", ">10-20", ">20"],
    include_lowest=True
)

wind = df.groupby(
    ["city", "wind_band"],
    observed=True
).agg(
    hours=("pm2_5", "count"),
    mean_pm25=("pm2_5", "mean")
).reset_index()

# 4. Wet versus dry conditions
df["precipitation_status"] = df["wet_hour"].map(
    {0: "Dry", 1: "Wet"}
)

rain = df.groupby(
    ["city", "precipitation_status"]
).agg(
    hours=("pm2_5", "count"),
    mean_pm25=("pm2_5", "mean")
).reset_index()

# 5. Pearson and Spearman correlations
correlations = []

for city, group in df.groupby("city"):
    for variable in [
        "wind_speed_10m",
        "precipitation"
    ]:
        correlations.append({
            "city": city,
            "variable": variable,
            "hours": len(group),
            "pearson": group["pm2_5"].corr(
                group[variable],
                method="pearson"
            ),
            "spearman": group["pm2_5"].corr(
                group[variable],
                method="spearman"
            )
        })

correlations = pd.DataFrame(correlations)

# 6. Export reproducible analytical results
results = {
    "annual_summary": annual,
    "monthly_rankings": monthly,
    "wind_speed_summary": wind,
    "precipitation_summary": rain,
    "correlations": correlations
}

for name, table in results.items():
    table.to_csv(
        OUT / f"{name}.csv",
        index=False
    )

    print("\n" + "=" * 75)
    print(name.upper())
    print("=" * 75)
    print(table.round(4).to_string(index=False))

print("\nAnalysis completed successfully.")
print(f"Results saved to: {OUT}")