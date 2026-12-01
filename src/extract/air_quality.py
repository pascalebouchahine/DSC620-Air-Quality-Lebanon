from src.extract.hourly import extract_api
def extract(raw, months): return extract_api(raw,'air_quality',months)
