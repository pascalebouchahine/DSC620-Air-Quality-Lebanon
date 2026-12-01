
import sqlite3
import hashlib
from contextlib import closing

import pandas as pd


def load(path, fact, cities, frames, rejects):
    tmp = path.with_suffix('.tmp')
    tmp.unlink(missing_ok=True)

    with closing(sqlite3.connect(tmp)) as db:
        with db:
            db.execute('PRAGMA foreign_keys=ON')

            db.executescript('''
                CREATE TABLE dim_city (
                    geonameid INTEGER PRIMARY KEY,
                    city TEXT UNIQUE NOT NULL,
                    name TEXT,
                    latitude REAL,
                    longitude REAL,
                    population INTEGER,
                    request_lat REAL,
                    request_lon REAL
                );

                CREATE TABLE dim_datetime (
                    time_utc TEXT PRIMARY KEY,
                    time_local TEXT NOT NULL,
                    month TEXT NOT NULL
                );

                CREATE TABLE fact_city_hour (
                    geonameid INTEGER NOT NULL
                        REFERENCES dim_city,
                    time_utc TEXT NOT NULL
                        REFERENCES dim_datetime,
                    pm2_5 REAL NOT NULL CHECK(pm2_5 >= 0),
                    pm10 REAL NOT NULL CHECK(pm10 >= 0),
                    temperature_2m REAL NOT NULL,
                    precipitation REAL NOT NULL
                        CHECK(precipitation >= 0),
                    wind_speed_10m REAL NOT NULL
                        CHECK(wind_speed_10m >= 0),
                    wet_hour INTEGER NOT NULL
                        CHECK(wet_hour IN (0, 1)),
                    PRIMARY KEY(geonameid, time_utc)
                );
            ''')

            f = fact.copy()

            for c in ['time_utc', 'time_local']:
                f[c] = f[c].map(lambda x: x.isoformat())

            cities[[
                'geonameid', 'city', 'name',
                'latitude', 'longitude', 'population',
                'request_lat', 'request_lon'
            ]].to_sql(
                'dim_city', db,
                if_exists='append', index=False
            )

            f[[
                'time_utc', 'time_local', 'month'
            ]].drop_duplicates().to_sql(
                'dim_datetime', db,
                if_exists='append', index=False
            )

            f[[
                'geonameid', 'time_utc',
                'pm2_5', 'pm10', 'temperature_2m',
                'precipitation', 'wind_speed_10m',
                'wet_hour'
            ]].to_sql(
                'fact_city_hour', db,
                if_exists='append', index=False
            )

            for name, frame in frames.items():
                frame.to_sql(
                    'stg_' + name, db, index=False
                )

            pd.concat(
                rejects, ignore_index=True
            ).to_sql(
                'quarantine', db, index=False
            )

            if db.execute(
                'PRAGMA foreign_key_check'
            ).fetchall():
                raise ValueError('Foreign key violation')

    # The database connection is now fully closed.
    tmp.replace(path)


def fingerprint(path):
    with closing(sqlite3.connect(path)) as db:
        tables = [
            r[0] for r in db.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type='table' ORDER BY name"
            )
        ]

        return {
            t: hashlib.sha256(
                repr(
                    sorted(
                        db.execute(
                            f'SELECT * FROM "{t}"'
                        ).fetchall(),
                        key=repr
                    )
                ).encode()
            ).hexdigest()
            for t in tables
        }