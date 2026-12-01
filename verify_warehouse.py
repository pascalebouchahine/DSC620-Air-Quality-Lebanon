
import sqlite3
from contextlib import closing
from pathlib import Path

DB = Path("data/warehouse.sqlite")

if not DB.exists():
    raise FileNotFoundError(DB)

with closing(sqlite3.connect(DB)) as conn:

    queries = {
        "1. DATABASE TABLES": """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            ORDER BY name
        """,

        "2. FACT TABLE COUNT": """
            SELECT COUNT(*) AS total_facts
            FROM fact_city_hour
        """,

        "3. CITY DIMENSION": """
            SELECT geonameid, city, name,
                   latitude, longitude, population
            FROM dim_city
            ORDER BY city
        """,

        "4. DATETIME DIMENSION COUNT": """
            SELECT COUNT(*)
            FROM dim_datetime
        """,

        "5. RECORDS PER CITY": """
            SELECT c.city, COUNT(*) AS records
            FROM fact_city_hour f
            JOIN dim_city c
                ON f.geonameid = c.geonameid
            GROUP BY c.city
            ORDER BY c.city
        """,

        "6. DATE COVERAGE": """
            SELECT MIN(time_local), MAX(time_local)
            FROM dim_datetime
        """,

        "7. DUPLICATE FACT KEYS": """
            SELECT COUNT(*)
            FROM (
                SELECT geonameid, time_utc
                FROM fact_city_hour
                GROUP BY geonameid, time_utc
                HAVING COUNT(*) > 1
            )
        """,

        "8. QUARANTINE COUNT": """
            SELECT COUNT(*)
            FROM quarantine
        """,

        "9. FOREIGN KEY VIOLATIONS": """
            PRAGMA foreign_key_check
        """,

        "10. DATABASE INTEGRITY": """
            PRAGMA integrity_check
        """,

        "11. AVERAGE PM2.5 BY CITY": """
            SELECT c.city,
                   ROUND(AVG(f.pm2_5), 2) AS avg_pm25
            FROM fact_city_hour f
            JOIN dim_city c
                ON f.geonameid = c.geonameid
            GROUP BY c.city
            ORDER BY avg_pm25 DESC
        """,

        "12. MONTHLY PM2.5 BY CITY": """
            SELECT d.month, c.city,
                   COUNT(*) AS hours,
                   ROUND(AVG(f.pm2_5), 2) AS avg_pm25
            FROM fact_city_hour f
            JOIN dim_city c
                ON f.geonameid = c.geonameid
            JOIN dim_datetime d
                ON f.time_utc = d.time_utc
            GROUP BY d.month, c.city
            ORDER BY d.month, avg_pm25 DESC
        """,

        "13. WET VS DRY HOURS": """
            SELECT c.city, f.wet_hour,
                   COUNT(*) AS hours,
                   ROUND(AVG(f.pm2_5), 2) AS avg_pm25
            FROM fact_city_hour f
            JOIN dim_city c
                ON f.geonameid = c.geonameid
            GROUP BY c.city, f.wet_hour
            ORDER BY c.city, f.wet_hour
        """
    }

    for title, query in queries.items():
        print("\n" + "=" * 65)
        print(title)
        print("=" * 65)

        cursor = conn.execute(query)

        if cursor.description:
            print(" | ".join(
                col[0] for col in cursor.description
            ))

        rows = cursor.fetchall()

        if not rows:
            print("No rows returned.")

        for row in rows:
            print(" | ".join(str(value) for value in row))

print("\nWarehouse verification completed.")