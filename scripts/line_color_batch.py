"""Batch core: explicit source dates and operator evidence; fail closed."""
import argparse, csv, datetime as dt, hashlib, io, json, re, zipfile
from collections import defaultdict
from pathlib import Path

def day(s):
    return dt.date.fromisoformat(s) if '-' in s else dt.datetime.strptime(s,'%Y%m%d').date()

def cutoff(d):
    try: return d.replace(year=d.year-1)
    except ValueError: return d.replace(year=d.year-1,day=28)

def audit(raw, start, end, asof, published, mapping):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        def rows(name):
            if name not in z.namelist(): return []
            with z.open(name) as f:
                return list(csv.DictReader(io.TextIOWrapper(f,encoding='utf-8-sig')))
        calendars=rows('calendar.txt')
        exceptions=defaultdict(dict)
        for r in rows('calendar_dates.txt'):
            exceptions[r['service_id']][day(r['date'])]=r['exception_type']
        active=set()
        for r in calendars:
            sid=r['service_id']
            d=max(start,day(r['start_date']))
            last=min(end,day(r['end_date']))
            while d<=last:
                if r[d.strftime('%A').lower()]=='1' and exceptions[sid].get(d)!='2':
                    active.add(sid); break
                d+=dt.timedelta(days=1)
        active.update(s for s, dates in exceptions.items() if any(start<=d<=end and v=='1' for d,v in dates.items()))
        route_ids={t['route_id'] for t in rows('trips.txt') if t['service_id'] in active}
        agencies=rows('agency.txt')
        result=[]
        for r in rows('routes.txt'):
            if r['route_id'] not in route_ids: continue
            aid=r.get('agency_id') or (agencies[0].get('agency_id','') if len(agencies)==1 else '')
            key=r['route_id']
            operator=mapping.get(key)
            colors=[r.get(k,'') for k in ('route_color','route_text_color')]
            complete=all(re.fullmatch('[0-9a-fA-F]{6}',c or '') for c in colors)
            status=('UNKNOWN_OPERATOR' if not operator else 'MISSING_COLOR' if not complete else 'UNKNOWN_SOURCE_DATE' if not published or published>asof else 'DIRECT_ACCEPTED' if published>=cutoff(asof) else 'STALE_REVIEW_REQUIRED')
            result.append(dict(route_id=key,agency_id=aid,operator=operator,line=r.get('route_short_name'),route_type=r.get('route_type'),background=colors[0],foreground=colors[1],status=status))
        missing=route_ids-{r['route_id'] for r in result}
        if missing: raise ValueError('Trips reference missing routes')
        return dict(sha256=hashlib.sha256(raw).hexdigest(),start=str(start),end=str(end),asof=str(asof),published=str(published) if published else None,records=sorted(result,key=lambda r:r['route_id']))

def main():
    p=argparse.ArgumentParser()
    p.add_argument('zip',type=Path)
    for k in ('start','end','asof','published'): p.add_argument('--'+k,type=day,required=k!='published')
    p.add_argument('--mapping',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if a.start>a.end: p.error('invalid period')
    result=audit(a.zip.read_bytes(),a.start,a.end,a.asof,a.published,json.loads(a.mapping.read_text()))
    a.output.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
if __name__=='__main__': main()
