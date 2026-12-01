import json,hashlib,io,zipfile
import pandas as pd
from src.config import CITIES,IDS,SOURCES
from src.quality.checks import quarantine
from run_pipeline import run

def test_quarantine():
    d=pd.DataFrame({'x':[1,-1,None]}); good,bad=quarantine(d,{'invalid':~d.x.ge(0)},'test'); assert len(good)==1 and len(bad)==2 and bad.reason.str.contains('invalid').all()
def test_dst():
    # Two distinct UTC hours map to the same local clock
    # hour during Lebanon's autumn DST transition.
    utc = pd.to_datetime(
        [
            "2025-10-25T20:00:00Z",
            "2025-10-25T21:00:00Z",
        ],
        utc=True,
    )

    local = utc.tz_convert("Asia/Beirut")

    # Both UTC timestamps must remain unique.
    assert utc.is_unique

    # The local clock hour is repeated.
    assert local[0].strftime("%Y-%m-%d %H:%M") == \
           local[1].strftime("%Y-%m-%d %H:%M")

    # The repeated hours have different UTC offsets.
    assert local[0].utcoffset() != local[1].utcoffset()

    # Time-zone-aware timestamps remain distinct.
    assert local.is_unique

    # Conversion back to UTC preserves the original keys.
    assert local.tz_convert("UTC").equals(utc)

def fixture(raw):
    raw.mkdir(); manifest=[]
    def save(name,body,**kw):
        (raw/name).write_bytes(body); manifest.append(dict(raw_file=name,sha256=hashlib.sha256(body).hexdigest(),**kw))
    for source,(_,vs) in SOURCES.items():
        for city in CITIES:
            t=[1735689600,1735693200]; units={'pm2_5':'μg/m³','pm10':'μg/m³','temperature_2m':'°C','precipitation':'mm','wind_speed_10m':'km/h'}
            obj={'hourly':{'time':t,**{v:[1,2] for v in vs}},'hourly_units':units}; save(f'{source}_{city}.json',json.dumps(obj).encode(),source=source,city=city,month='2025-01')
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w') as z:
        rows=[]
        for city,(lat,lon) in CITIES.items():
            r=['']*19; r[0]=str(IDS[city]);r[1]=r[2]=city;r[4]=str(lat);r[5]=str(lon);r[6]='P';r[8]='LB';r[14]='0';rows.append('\t'.join(r))
        z.writestr('LB.txt','\n'.join(rows))
    save('LB.zip',b.getvalue(),source='geonames'); (raw/'manifest.json').write_text(json.dumps(manifest))
def test_end_to_end(tmp_path):
    raw=tmp_path/'fixture';fixture(raw); s=run(tmp_path/'data',['2025-01'],raw); assert s['loaded']==8 and s['quarantine']==0 and s['idempotent']; assert run(tmp_path/'data',['2025-01'],raw)['fingerprints']==s['fingerprints']
