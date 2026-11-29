import csv, io, json, pathlib, urllib.request, zipfile
from collections import defaultdict
out=pathlib.Path("extraction"); out.mkdir(exist_ok=True)
def get(url):
    with urllib.request.urlopen(url, timeout=120) as r:
        return r.read()
for year in (2026,2027):
    dataset=f"timetable-{year}-gtfs2020"
    meta=json.loads(get("https://data.opentransportdata.swiss/api/3/action/package_show?id="+dataset))["result"]
    resources=[r for r in meta["resources"] if r.get("url","").lower().endswith(".zip")]
    resource=max(resources,key=lambda r:r.get("name","").lower())
    with zipfile.ZipFile(io.BytesIO(get(resource["url"]))) as z:
        def read(name):
            return list(csv.DictReader(io.TextIOWrapper(z.open(name),encoding="utf-8-sig")))
        agencies={a["agency_id"]:a for a in read("agency.txt")}
        routes=read("routes.txt")
    groups=defaultdict(list)
    for r in routes:
        groups[r["agency_id"]].append({"route_id":r["route_id"],"line":r.get("route_short_name"),"mode":r.get("route_type"),"status":"unmatched"})
    result={"year":year,"source":resource["url"],"route_count":len(routes),"agency_count":len(agencies),"operators":[{"agency":agencies.get(k,{"agency_id":k}),"routes":v} for k,v in sorted(groups.items())]}
    (out/f"inventory-{year}.json").write_text(json.dumps(result,ensure_ascii=False,indent=2))
