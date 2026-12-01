import json, hashlib
import pandas as pd
from src.config import CITIES, IDS, SOURCES
from src.extract.geonames import parse
from src.quality.checks import quarantine

def profile(df):
    return {'rows':len(df),'nulls':{k:int(v) for k,v in df.isna().sum().items()},'duplicates':int(df.duplicated().sum()),'numeric':{c:{'min':float(df[c].min()),'max':float(df[c].max())} for c in df.select_dtypes('number') if df[c].notna().any()}}

def stage(raw, manifest):
    frames={}; rejects=[]; profiles={}; counts={}
    for entry in manifest:
        if hashlib.sha256((raw/entry['raw_file']).read_bytes()).hexdigest()!=entry['sha256']: raise ValueError('Raw checksum mismatch')
    for source,(_,variables) in SOURCES.items():
        parts=[]
        for e in manifest:
            if e['source']!=source: continue
            obj=json.loads((raw/e['raw_file']).read_text(encoding='utf-8'))
            expected={'pm2_5':'μg/m³','pm10':'μg/m³','temperature_2m':'°C','precipitation':'mm','wind_speed_10m':'km/h'}
            for v in variables:
                if obj['hourly_units'][v].replace('µ','μ')!=expected[v]: raise ValueError(f'Unexpected units: {v}')
            d=pd.DataFrame(obj['hourly']); d['city']=e['city']; d['month_requested']=e['month']; parts.append(d)
        df=pd.concat(parts,ignore_index=True); profiles[source]=profile(df)
        df['time_utc']=pd.to_datetime(df.pop('time'),unit='s',utc=True,errors='coerce')
        for v in variables: df[v]=pd.to_numeric(df[v],errors='coerce')
        rules={'missing_required':df[['city','time_utc']+variables].isna().any(axis=1),'invalid_city':~df.city.isin(CITIES),'duplicate_city_hour':df.duplicated(['city','time_utc'],keep=False),'outside_requested_month':df.time_utc.dt.strftime('%Y-%m').ne(df.month_requested),'not_hourly':df.time_utc.dt.minute.ne(0)|df.time_utc.dt.second.ne(0)}
        for v in variables:
            lo,hi=(-80,65) if v=='temperature_2m' else (0,2000 if v.startswith('pm') else 500)
            rules['range_'+v]=~df[v].between(lo,hi)
        good,bad=quarantine(df,rules,source); frames[source]=good.drop(columns='month_requested'); rejects.append(bad); counts[source]={'input':len(df),'staged':len(good),'quarantined':len(bad)}
    rows=parse((raw/'LB.zip').read_bytes())
    geo=pd.DataFrame([dict(geonameid=r[0],name=r[1],ascii_name=r[2],latitude=r[4],longitude=r[5],feature_class=r[6],country=r[8],population=r[14]) for r in rows if len(r)==19])
    if len(geo)!=len(rows): raise ValueError('Malformed GeoNames TSV')
    profiles['geonames']=profile(geo)
    for c in ['geonameid','latitude','longitude','population']: geo[c]=pd.to_numeric(geo[c],errors='coerce')
    geo['population']=geo.population.replace(0,float('nan'))
    good,bad=quarantine(geo,{'missing_key':geo[['geonameid','name','latitude','longitude']].isna().any(axis=1),'duplicate_id':geo.duplicated('geonameid',keep=False),'invalid_country':geo.country.ne('LB'),'coordinate_range':~geo.latitude.between(-90,90)|~geo.longitude.between(-180,180),'negative_population':geo.population.lt(0)},'geonames')
    frames['geonames']=good; rejects.append(bad); counts['geonames']={'input':len(geo),'staged':len(good),'quarantined':len(bad)}
    return frames,rejects,profiles,counts

def join(frames,rejects):
    a,w,g=(frames[k] for k in ['air_quality','weather','geonames'])
    cities=pd.DataFrame([dict(city=c,geonameid=i,request_lat=CITIES[c][0],request_lon=CITIES[c][1]) for c,i in IDS.items()])
    cities=cities.merge(g[g.feature_class.eq('P')],on='geonameid',how='left',validate='one_to_one',indicator=True)
    if not cities._merge.eq('both').all() or ((cities.latitude-cities.request_lat).abs()>.15).any() or ((cities.longitude-cities.request_lon).abs()>.15).any(): raise ValueError('GeoNames city mapping failed')
    cities=cities.drop(columns='_merge')
    merged=a.merge(w,on=['city','time_utc'],how='outer',validate='one_to_one',indicator=True)
    good,bad=quarantine(merged,{'unmatched_city_hour':merged._merge.ne('both')},'join'); rejects.append(bad)
    fact=good.drop(columns='_merge').merge(cities[['city','geonameid']],on='city',validate='many_to_one',how='left')
    if len(fact)!=len(good) or fact.geonameid.isna().any(): raise ValueError('City relationship failed')
    fact['wet_hour']=(fact.precipitation>0).astype(int)
    fact['time_local']=fact.time_utc.dt.tz_convert('Asia/Beirut')
    fact['month']=fact.time_local.dt.strftime('%Y-%m')
    return fact,cities,{'air_before':len(a),'weather_before':len(w),'outer_join':len(merged),'matched':len(good),'unmatched':len(bad),'after_city_join':len(fact)}
