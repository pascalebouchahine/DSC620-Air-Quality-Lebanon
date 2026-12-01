from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
CITIES = {'Beirut':(33.8938,35.5018),'Tripoli':(34.4367,35.8497),'Sidon':(33.5571,35.3729),'Zahle':(33.8467,35.9020)}
# Stable GeoNames identifiers, checked against names and coordinates during staging.
IDS = {'Beirut':276781,'Tripoli':266826,'Sidon':268064,'Zahle':266045}
SOURCES = {'air_quality':('https://air-quality-api.open-meteo.com/v1/air-quality',['pm2_5','pm10']), 'weather':('https://archive-api.open-meteo.com/v1/archive',['temperature_2m','precipitation','wind_speed_10m'])}
GEO = 'https://download.geonames.org/export/dump/LB.zip'
