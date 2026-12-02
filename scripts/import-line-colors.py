import csv, io, json, re, sys, zipfile
from pathlib import Path
from datetime import date

def colors(archive, source):
    result = {}
    with zipfile.ZipFile(archive) as z:
        with z.open("routes.txt") as f:
            for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig")):
                bg = row.get("route_color", "").strip().upper()
                fg = row.get("route_text_color", "").strip().upper()
                agency = row.get("agency_id", "").strip()
                route = row.get("route_id", "").strip()
                mode = row.get("route_type", "").strip()
                name = row.get("route_short_name", "").strip()
                if not re.fullmatch("[0-9A-F]{6}", bg) or not agency or not route or not mode:
                    continue
                key = json.dumps([source, agency, mode, route], separators=(",", ":"))
                value = dict(source=source, agency_id=agency, route_type=mode, route_id=route, line=name, background="#"+bg, foreground="#"+fg if re.fullmatch("[0-9A-F]{6}", fg) else None)
                if key in result and result[key] != value:
                    raise ValueError("Conflicting route: "+key)
                result[key] = value
    if not result:
        raise ValueError("No valid colors; existing catalog retained")
    return result

if __name__ == "__main__":
    archive, source, output = sys.argv[1:]
    path = Path(output)
    existing = json.loads(path.read_text()) if path.exists() else {}
    incoming = colors(archive, source)
    existing.update(incoming)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(existing, ensure_ascii=False, indent=2, sort_keys=True)+"\n")
    tmp.replace(path)
