import json, pathlib, re, collections
root=pathlib.Path("inventory")
out=pathlib.Path("audit"); out.mkdir(exist_ok=True)
registry=json.loads(pathlib.Path("data/line-color-sources.json").read_text())
sources=registry["sources"]
by_id={s["id"]:s for s in sources}
aliases=registry.get("agency_ids",{})
def candidate_sources(agency):
    names=[agency.get("agency_name",""), *[k for k,v in aliases.items() if str(v)==str(agency.get("agency_id"))]]
    tokens={re.sub(r"[^a-z0-9]","",n.lower()) for n in names if n}
    return [s["id"] for s in sources if any(len(t)>=3 and (t==re.sub(r"[^a-z0-9]","",str(s.get("operator","")).lower()) or t==s["id"].split("-")[0]) for t in tokens)]
files=sorted(root.rglob("inventory-*.json"))
if not files: raise SystemExit("missing national inventory")
for p in files:
    inv=json.loads(p.read_text()); rows=[]
    for op in inv["operators"]:
        a=op["agency"]; candidates=candidate_sources(a)
        for r in op["routes"]:
            rows.append(dict(year=inv["year"],agency_id=a["agency_id"],agency_name=a.get("agency_name"),route_id=r["route_id"],line=r.get("line"),mode=r.get("mode"),operator_source_candidates=candidates,status="operator_source_candidate" if candidates else "source_unmapped",color_status="not_assessed"))
    counts=collections.Counter(r["status"] for r in rows)
    assert len(rows)==inv["route_count"]
    report=dict(year=inv["year"],route_rows=len(rows),source_registry_count=len(sources),counts=dict(counts),note="Operator candidates are not line-level evidence; existing validated colors not evaluated or changed.",rows=rows)
    (out/f"coverage-{inv['year']}.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print(inv["year"],len(rows),dict(counts))
