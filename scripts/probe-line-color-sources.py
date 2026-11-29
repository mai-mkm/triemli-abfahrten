import json, urllib.request, hashlib, pathlib, re, csv, io, zipfile
import fitz
from color_validation import pdf_checks, roundtrip
import argparse
from urllib.parse import urljoin
parser=argparse.ArgumentParser()
parser.add_argument('--source', required=True)
args=parser.parse_args()
out=pathlib.Path('extraction'); out.mkdir(exist_ok=True)
sources=[s for s in json.loads(pathlib.Path('data/line-color-sources.json').read_text())['sources'] if s['id']==args.source]
report=[]
# Discover official ZVV archive URLs from CKAN metadata, rather than only logging HTML links.
try:
    if args.source!='zvv': raise StopIteration
    with urllib.request.urlopen("https://data.stadt-zuerich.ch/api/3/action/package_show?id=vbz_fahrplandaten_gtfs",timeout=30) as response:
        metadata=json.load(response)["result"]
    for year in (2026,2027):
        matches=[r for r in metadata["resources"] if r.get("name","")==f"{year}_google_transit.zip"]
        for resource in matches[:1]:
            sources.append({"id":f"zvv-gtfs-{year}","url":resource["url"]})
except StopIteration:
    pass
except Exception as exc:
    report.append({"id":"zvv-discovery","status":"error","error":str(exc)})
for s in sources:
    entry={'id':s['id'],'url':s['url']}
    try:
        req=urllib.request.Request(s['url'],headers={'User-Agent':'Mozilla/5.0 (line color research)'})
        with urllib.request.urlopen(req,timeout=25) as r:
            data=r.read(300_000_001); entry['final_url']=r.url.split('?')[0]
        if len(data)>300_000_000: raise ValueError('size limit')
        entry['sha256']=hashlib.sha256(data).hexdigest()
        if data.startswith(b'%PDF'):
            candidates=[]
            validation=[]
            with fitz.open(stream=data,filetype='pdf') as doc:
                for page in doc:
                    for block in page.get_text('dict')['blocks']:
                        for line in block.get('lines',[]):
                            for span in line['spans']:
                                if re.fullmatch(r'[A-Z]?[0-9]{1,3}',span['text'].strip()):
                                    candidates.append({'page':page.number+1,'label':span['text'],'bbox':span['bbox'],'text_rgb':format(span['color'],'06X')})
                    for p in page.get_drawings():
                        for color in ('color','fill'):
                            c=p.get(color)
                            if c and len(c)==3:
                                candidates.append({'page':page.number+1,'kind':color,'bbox':list(p['rect']),'rgb':''.join(f'{round(x*255):02X}' for x in c)})
                    labels=[c for c in candidates if c.get('page')==page.number+1 and 'label' in c]
                    fills=[c for c in candidates if c.get('page')==page.number+1 and c.get('kind')=='fill']
                    validation.extend(pdf_checks(page,labels,fills,out/(s['id']+'-comparisons')))
            (out/(s['id']+'-validation.json')).write_text(json.dumps(validation,indent=2))
            entry['color_checks']=len(validation)
            entry['color_matches']=sum(v['status']=='color_match_line_identity_pending' for v in validation)
            (out/(s['id']+'.json')).write_text(json.dumps(candidates))
            entry['status']='pdf_candidates_require_line_assignment'
            entry['candidates']=len(candidates)
        elif data.startswith(b'PK'):
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                rows=list(csv.DictReader(io.TextIOWrapper(z.open('routes.txt'),encoding='utf-8-sig')))
            colors=[r for r in rows if re.fullmatch(r'[0-9A-Fa-f]{6}',r.get('route_color') or '')]
            for row in colors:
                row['background_validation']=roundtrip(row.get('route_color'))
                row['foreground_validation']=roundtrip(row.get('route_text_color'))
            entry['background_roundtrip_pass']=sum(r['background_validation']['status']=='hex_roundtrip_pass' for r in colors)
            entry['foreground_roundtrip_pass']=sum(r['foreground_validation']['status']=='hex_roundtrip_pass' for r in colors)
            (out/(s['id']+'.json')).write_text(json.dumps(colors))
            entry.update(status='gtfs_extracted',routes=len(rows),colors=len(colors))
        else:
            entry['status']='webpage_review_required'
            entry['links']=re.findall(r'href=["\']([^"\']+\.(?:zip|pdf)(?:\?[^"\']*)?)["\']',data.decode('utf-8','replace'),re.I)[:200]
    except Exception as e:
        entry.update(status='error',error=str(e))
    report.append(entry)
    (out/(args.source+'-report.json')).write_text(json.dumps(report,indent=2))
