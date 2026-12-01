import calendar, time
from src.config import CITIES,SOURCES
from src.extract.common import fetch,save

def extract_api(raw, source, months):
    url, variables = SOURCES[source]
    manifest=[]
    for month in months:
        year,m=map(int,month.split('-'))
        start=f'{month}-01'; end=f'{month}-{calendar.monthrange(year,m)[1]:02d}'
        for city,(lat,lon) in CITIES.items():
            # UTC avoids repeated or skipped local hours at DST transitions.
            params=dict(latitude=lat,longitude=lon,start_date=start,end_date=end,hourly=','.join(variables),timezone='UTC',timeformat='unixtime')
            response=fetch(url,params)
            data=response.json(); hourly=data['hourly']; n=len(hourly['time'])
            if n != calendar.monthrange(year,m)[1]*24 or any(len(hourly[v])!=n for v in variables):
                raise ValueError(f'Incomplete response: {source} {city} {month}')
            manifest.append(save(raw,f'{source}_{city}_{month}.json',response,source,n,city=city,month=month))
            time.sleep(.4)
    return manifest
