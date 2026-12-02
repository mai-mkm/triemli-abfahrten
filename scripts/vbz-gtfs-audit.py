"""Read-only GTFS evidence extraction; never promotes colors to validated."""
import csv, hashlib, io, json, re, sys, urllib.request, zipfile
from collections import defaultdict

def extract(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        def rows(name):
            return list(csv.DictReader(io.TextIOWrapper(z.open(name), encoding="utf-8-sig")))
        agencies = rows("agency.txt")
        routes = rows("routes.txt")
        trips = rows("trips.txt")
        active = {t["route_id"] for t in trips}
        groups = defaultdict(list)
        for r in routes:
            if r["route_id"] not in active:
                continue
            groups[r.get("agency_id","")].append({
                "route_id": r["route_id"], "line": r.get("route_short_name"),
                "route_type": r.get("route_type"),
                "background": r.get("route_color"), "foreground": r.get("route_text_color"),
                "complete": all(re.fullmatch(r"[0-9a-fA-F]{6}", r.get(k) or "") for k in ("route_color","route_text_color")),
                "status": "official_candidate_not_validated"})
        return {"sha256": hashlib.sha256(raw).hexdigest(), "agencies": agencies,
                "routes_with_trips_by_agency": dict(groups),
                "feed_info": rows("feed_info.txt") if "feed_info.txt" in z.namelist() else [],
                "limitations": ["Trip presence is not proof of active service on a specific date.",
                "Agency identity, calendar validity and independent samples require review."]}

if __name__ == "__main__":
    for year in (2026, 2027):
        url = f"https://data.stadt-zuerich.ch/dataset/vbz_fahrplandaten_gtfs/download/{year}_google_transit.zip"
        with urllib.request.urlopen(url, timeout=120) as response:
            result = extract(response.read())
            result["source_url"] = url
            result["http_last_modified"] = response.headers.get("Last-Modified")
        with open(f"vbz-gtfs-{year}.json", "w") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
