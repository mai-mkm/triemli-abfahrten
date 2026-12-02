import datetime as dt, json, time, urllib.request
from pathlib import Path
from scripts.line_color_batch import audit
from scripts.line_color_sampling import select

def main():
    root=Path('batch-output'); root.mkdir(exist_ok=True)
    cache=Path('.gtfs-cache'); cache.mkdir(exist_ok=True)
    config=Path('data/vbz-batch-inputs.json')
    cfg=json.loads(config.read_text()) if config.exists() else {}
    report={}
    for year,start,end in [(2026,'2025-12-14','2026-12-12'),(2027,'2026-12-13','2027-12-11')]:
        t=time.perf_counter()
        url=f'https://data.stadt-zuerich.ch/dataset/vbz_fahrplandaten_gtfs/download/{year}_google_transit.zip'
        p=cache/f'{year}.zip'
        # Always revalidate remote content; cache is not evidence of freshness.
        with urllib.request.urlopen(url,timeout=120) as response:
            raw=response.read()
        p.write_bytes(raw)
        download=time.perf_counter()-t
        c=cfg.get(str(year),{})
        published=dt.date.fromisoformat(c['published']) if c.get('published') else None
        args=(dt.date.fromisoformat(start),dt.date.fromisoformat(end),dt.date.today(),published,c.get('mapping',{}))
        t=time.perf_counter(); result=audit(raw,*args); cold=time.perf_counter()-t
        t=time.perf_counter(); repeat=audit(p.read_bytes(),*args); warm=time.perf_counter()-t
        assert result==repeat
        # Only explicitly documented complete strata qualify for sampling.
        eligible=[]
        for r in result['records']:
            if r['status']=='STALE_REVIEW_REQUIRED' and r['route_id'] in c.get('complete_stale_line_ids',[]):
                eligible.append(dict(r,line_id=r['route_id'],mode=r['route_type'],validity=str(year)))
        samples=select(eligible,10,result['sha256'])
        result['sample_queue']=[dict(stratum=list(k),records=v) for k,v in samples.items()]
        result['source_url']=url
        (root/f'{year}.json').write_text(json.dumps(result,indent=2))
        counts={}
        for r in result['records']: counts[r['status']]=counts.get(r['status'],0)+1
        report[str(year)]=dict(download_seconds=download,processing_seconds=cold,cached_input_processing_seconds=warm,counts=counts)
    (root/'report.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
if __name__=='__main__': main()
