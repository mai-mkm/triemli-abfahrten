import csv, io, json, pathlib, urllib.request, zipfile
from collections import defaultdict
out=pathlib.Path("extraction"); out.mkdir(exist_ok=True)
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0 (line inventory research)"}), timeout=120) as r:
        return r.read()
for year in (2026,2027):
    dataset=f"timetable-{year}-gtfs2020"
    # Same official permalink already successfully downloaded by extraction jobs.
    resource={"url":f"https://data.opentransportdata.swiss/en/dataset/{dataset}/permalink"}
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
    print(json.dumps({"year":year,"route_count":len(routes),"agency_count":len(agencies),"source":resource["url"]}))
