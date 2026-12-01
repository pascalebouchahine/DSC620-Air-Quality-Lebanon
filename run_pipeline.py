import argparse,json,logging,uuid
from pathlib import Path
from src.config import ROOT
from src.extract import air_quality,weather,geonames
from src.transform.staging import stage,join
from src.load.warehouse import load,fingerprint

def run(data,months,replay=None):
    data.mkdir(parents=True,exist_ok=True)
    raw=Path(replay) if replay else data/'raw'/uuid.uuid4().hex
    if replay: manifest=json.loads((raw/'manifest.json').read_text())
    else:
        raw.mkdir(parents=True)
        manifest=air_quality.extract(raw,months)+weather.extract(raw,months)+geonames.extract(raw)
        (raw/'manifest.json').write_text(json.dumps(manifest,indent=2))
    frames,rejects,profiles,counts=stage(raw,manifest)
    fact,cities,joins=join(frames,rejects)
    # UTC extraction boundaries are trimmed to complete Beirut calendar months.
    requested=set(months); outside=int((~fact.month.isin(requested)).sum()); fact=fact[fact.month.isin(requested)].copy()
    if fact.empty: raise ValueError('No usable fact rows')
    path=data/'warehouse.sqlite'; load(path,fact,cities,frames,rejects)
    first=fingerprint(path); load(path,fact,cities,frames,rejects); second=fingerprint(path)
    if first!=second: raise RuntimeError('Idempotence failed')
    stats=dict(raw=str(raw.resolve()),months=months,profiles=profiles,counts=counts,joins=joins,outside_local_period=outside,loaded=len(fact),quarantine=sum(map(len,rejects)),idempotent=True,fingerprints=first)
    (data/'run_summary.json').write_text(json.dumps(stats,indent=2,default=str)); logging.info('Loaded %s facts; quarantine %s; replay identical',len(fact),stats['quarantine']); print(json.dumps({k:stats[k] for k in ['raw','counts','joins','loaded','quarantine','idempotent']},indent=2)); return stats

def main():
    p=argparse.ArgumentParser(); p.add_argument('--data',type=Path,default=ROOT/'data'); p.add_argument('--months',nargs='+',default=[f'2025-{m:02d}' for m in range(1,13)]); p.add_argument('--replay',type=Path); args=p.parse_args()
    args.data.mkdir(parents=True,exist_ok=True); logging.basicConfig(level=logging.INFO,format='%(asctime)s %(levelname)s %(message)s',handlers=[logging.FileHandler(args.data/'pipeline.log'),logging.StreamHandler()])
    # Include the previous UTC month to cover the first local hours.
    import pandas as pd
    prior=sorted({str(pd.Period(m,freq='M')-1) for m in args.months}|set(args.months))
    try: run(args.data,args.months,args.replay or None) if args.replay else run_live(args.data,args.months,prior)
    except Exception: logging.exception('Pipeline failed'); raise

def run_live(data,months,fetch_months):
    raw=data/'raw'/uuid.uuid4().hex; raw.mkdir(parents=True)
    manifest=air_quality.extract(raw,fetch_months)+weather.extract(raw,fetch_months)+geonames.extract(raw)
    (raw/'manifest.json').write_text(json.dumps(manifest,indent=2)); return run(data,months,raw)
if __name__=='__main__': main()
