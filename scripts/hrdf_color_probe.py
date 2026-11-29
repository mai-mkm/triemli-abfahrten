"""Parse documented Swiss HRDF LINIE properties conservatively."""
import re
from collections import defaultdict

def parse_linie(lines):
    groups=defaultdict(lambda: defaultdict(set))
    for raw in lines:
        parts=raw.split("%",1)[0].strip().split(maxsplit=2)
        if len(parts)!=3 or not re.fullmatch(r"\d{7}",parts[0]):
            continue
        key,field,value=parts
        if field in ("F","B"):
            vals=value.split()
            if len(vals)!=3 or not all(re.fullmatch(r"\d{1,3}",v) and int(v)<=255 for v in vals):
                continue
            groups[key][field].add("#"+"".join(f"{int(v):02X}" for v in vals))
        elif field=="K":
            groups[key][field].add(value)
        elif field=="N" and value.startswith("T "):
            groups[key][field].add(value[2:].strip())
    rows=[]
    for key,fields in sorted(groups.items()):
        if not (fields["F"] or fields["B"]): continue
        rows.append({"hrdf_line_id":key,"keys":sorted(fields["K"]),"labels":sorted(fields["N"]),"foreground_candidates":sorted(fields["F"]),"background_candidates":sorted(fields["B"]),"status":"conflicting_properties" if any(len(v)>1 for v in fields.values()) else "identity_and_validity_pending"})
    return rows

def inspect_hrdf(archive):
    result=[]
    for name in archive.namelist():
        if name.rsplit("/",1)[-1].upper()!="LINIE": continue
        with archive.open(name) as stream:
            rows=parse_linie(raw.decode("utf-8",errors="replace") for raw in stream)
        result.extend(dict(row,file=name) for row in rows)
    wanted={r['hrdf_line_id'] for r in result}
    files=[n for n in archive.namelist() if n.rsplit('/',1)[-1].upper()=='FPLAN']
    if wanted and len(files)==1:
        with archive.open(files[0]) as stream:
            matches=fplan_candidates((raw.decode('utf-8',errors='replace') for raw in stream),wanted)
        for row in result:
            row['fplan_candidates']=matches.get(row['hrdf_line_id'],[])
    return result

def fplan_candidates(lines, wanted):
    """Only explicit LINIE references; retain mode ambiguity and section bounds."""
    result=defaultdict(set)
    operator=None
    modes=set()
    refs=[]
    def flush():
        if operator:
            for key,bounds in refs:
                result[key].add((operator,tuple(sorted(modes)),bounds))
    for raw in lines:
        line=raw.split("%",1)[0].rstrip()
        if line.startswith("*Z "):
            flush()
            operator=line[9:15].strip()
            modes=set()
            refs=[]
        elif line.startswith("*G ") and operator:
            mode=line[3:6].strip()
            if mode: modes.add(mode)
        elif line.startswith("*L ") and operator:
            ref=line[3:11].strip()
            if ref.startswith("#") and ref[1:] in wanted:
                refs.append((ref[1:],line[11:].strip()))
    flush()
    return {k:[{"tu_code":op,"mode_candidates":list(m),"section":b} for op,m,b in sorted(v)] for k,v in result.items()}
