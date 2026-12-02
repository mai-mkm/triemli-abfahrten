import json, urllib.request, hashlib, pathlib, re, csv, io, zipfile
import tempfile, shutil
import fitz
from netex_color_probe import inspect_archive
from hrdf_color_probe import inspect_hrdf
from color_validation import pdf_checks, roundtrip
import argparse
from urllib.parse import urljoin
parser=argparse.ArgumentParser()
parser.add_argument('--source', required=True)
args=parser.parse_args()
out=pathlib.Path('extraction'); out.mkdir(exist_ok=True)
sources=[s for s in json.loads(pathlib.Path('data/line-color-sources.json').read_text())['sources'] if s['id']==args.source]
report=[]
inventory_files=sorted(pathlib.Path('inventory').rglob('inventory-*.json'))
if not inventory_files:
    raise SystemExit('National inventory missing; refusing ungrounded extraction')
inventory=[json.loads(p.read_text()) for p in inventory_files]
scope={'bvb-2026':('823',2026),'bernmobil-lines':('827',2026)}
from html.parser import HTMLParser
class PDFLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links=[]
    def handle_starttag(self,tag,attrs):
        if tag!='a': return
        href=dict(attrs).get('href') or ''
        if re.search(r'\.pdf(?:[?#]|$)',href,re.I):
            self.links.append(href)
timetable_indexes={'bernmobil-lines','vbsg-lines','zvb-lines','tpl-lines','tpl-line8'}
seen_urls={s['url'] for s in sources}

def inventory_matches(source,label):
    if source not in scope: return []
    agency,year=scope[source]
    return [{'year':d['year'],'agency_id':agency,**r}
            for d in inventory if d['year']==year
            for op in d['operators'] if op['agency']['agency_id']==agency
            for r in op['routes'] if str(r.get('line','')).strip()==label.strip()]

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
    entry={'id':s['id'],'url':s['url'],'stage':s.get('stage','timetable' if s['id'] in timetable_indexes else 'unclassified')}
    tmp=None
    try:
        req=urllib.request.Request(s['url'],headers={'User-Agent':'Mozilla/5.0 (line color research)'})
        tmp=tempfile.TemporaryDirectory()
        archive_path=pathlib.Path(tmp.name)/'download'
        digest=hashlib.sha256()
        size=0
        with urllib.request.urlopen(req,timeout=60) as r, archive_path.open('wb') as f:
            entry['final_url']=r.url.split('?')[0]
            while chunk:=r.read(1024*1024):
                size+=len(chunk)
                if size>8_000_000_000 or shutil.disk_usage(tmp.name).free<512_000_000:
                    raise ValueError('download exceeds disk safety limit')
                digest.update(chunk)
                f.write(chunk)
        entry['sha256']=digest.hexdigest()
        entry['bytes']=size
        with archive_path.open('rb') as f:
            signature=f.read(4)
        if signature.startswith(b'%PDF'):
            candidates=[]
            validation=[]
            with fitz.open(str(archive_path),filetype='pdf') as doc:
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
                    checks=pdf_checks(page,labels,fills,out/(s['id']+'-comparisons'))
                    for check in checks:
                        matches=inventory_matches(s.get('parent_id',s['id']),check['label'])
                        check['inventory_candidates']=matches
                        check['line_identity_status']='unique_inventory_candidate' if len(matches)==1 else ('ambiguous' if matches else 'unresolved')
                    validation.extend(checks)
            (out/(s['id']+'-validation.json')).write_text(json.dumps(validation,indent=2))
            entry['color_checks']=len(validation)
            entry['color_matches']=sum(v['status']=='color_match_line_identity_pending' for v in validation)
            (out/(s['id']+'.json')).write_text(json.dumps(candidates))
            entry['status']='pdf_candidates_require_line_assignment'
            entry['candidates']=len(candidates)
        elif signature.startswith(b'PK'):
            with zipfile.ZipFile(archive_path) as z:
                if 'routes.txt' not in z.namelist():
                    if any(n.rsplit('/',1)[-1].upper()=='LINIE' for n in z.namelist()):
                        candidates=inspect_hrdf(z)
                        (out/(s['id']+'-hrdf.json')).write_text(json.dumps(candidates,indent=2))
                        entry.update(status='hrdf_candidates_identity_pending',colors=len(candidates))
                    elif any(n.lower().endswith('.xml') for n in z.namelist()):
                        candidates=inspect_archive(z)
                        (out/(s['id']+'-netex.json')).write_text(json.dumps(candidates,indent=2))
                        entry.update(status='netex_candidates_identity_pending',colors=len(candidates))
                    else:
                        entry.update(status='unsupported_archive',members=z.namelist()[:30])
                    report.append(entry)
                    (out/(args.source+'-report.json')).write_text(json.dumps(report,indent=2))
                    continue
                rows=list(csv.DictReader(io.TextIOWrapper(z.open('routes.txt'),encoding='utf-8-sig')))
            colors=[r for r in rows if re.fullmatch(r'[0-9A-Fa-f]{6}',r.get('route_color') or '')]
            # Preserve the full inventory, including missing or malformed colors.
            (out/(s['id']+'-inventory.json')).write_text(json.dumps(rows,indent=2))
            entry['missing_background']=sum(not re.fullmatch(r'[0-9A-Fa-f]{6}',r.get('route_color') or '') for r in rows)
            entry['missing_foreground']=sum(not re.fullmatch(r'[0-9A-Fa-f]{6}',r.get('route_text_color') or '') for r in rows)
            for row in colors:
                row['background_validation']=roundtrip(row.get('route_color'))
                row['foreground_validation']=roundtrip(row.get('route_text_color'))
            entry['background_roundtrip_pass']=sum(r['background_validation']['status']=='hex_roundtrip_pass' for r in colors)
            entry['foreground_roundtrip_pass']=sum(r['foreground_validation']['status']=='hex_roundtrip_pass' for r in colors)
            (out/(s['id']+'.json')).write_text(json.dumps(colors))
            entry.update(status='gtfs_extracted',routes=len(rows),colors=len(colors))
        else:
            if size>30_000_000: raise ValueError('non-archive document exceeds inspection limit')
            data=archive_path.read_bytes()
            entry['status']='webpage_review_required'
            if s['id'] in timetable_indexes:
                parser_links=PDFLinks()
                parser_links.feed(data.decode('utf-8','replace'))
                from urllib.parse import urlsplit
                base=entry['final_url']
                for href in parser_links.links[:30]:
                    url=urljoin(base,href)
                    if urlsplit(url).scheme!='https' or urlsplit(url).netloc!=urlsplit(base).netloc or url in seen_urls:
                        continue
                    seen_urls.add(url)
                    sources.append({'id':s['id']+'-pdf-'+hashlib.sha256(url.encode()).hexdigest()[:12],
                                    'url':url,'parent_id':s['id'],'stage':'timetable'})
                entry['discovered_pdf_count']=sum(x.get('parent_id')==s['id'] for x in sources)

            entry['links']=re.findall(r'href=["\']([^"\']+\.(?:zip|pdf)(?:\?[^"\']*)?)["\']',data.decode('utf-8','replace'),re.I)[:200]
    except Exception as e:
        entry.update(status='error',error=str(e))
    finally:
        if tmp is not None: tmp.cleanup()
    report.append(entry)
    (out/(args.source+'-report.json')).write_text(json.dumps(report,indent=2))
