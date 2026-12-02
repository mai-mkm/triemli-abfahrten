"""Deterministic nested samples; no acceptance without independent evidence."""
import hashlib
from collections import defaultdict

def sample_size(n, stage):
    if stage not in (10,30,100): raise ValueError("invalid stage")
    return (n*stage+99)//100

def select(records, stage, seed):
    groups=defaultdict(list)
    for r in records:
        groups[(r['operator'],r['mode'],r['validity'])].append(r)
    out={}
    for key, rows in groups.items():
        ids=[r['line_id'] for r in rows]
        if len(ids)!=len(set(ids)): raise ValueError("duplicate line identity")
        ranked=sorted(rows,key=lambda r: (hashlib.sha256((seed+'|'+str(key)+'|'+r['line_id']).encode()).hexdigest(),r['line_id']))
        # Prefer distinct color pairs while retaining nested deterministic samples.
        first=[]; rest=[]; seen=set()
        for r in ranked:
            pair=(r['background'],r['foreground'])
            (rest if pair in seen else first).append(r)
            seen.add(pair)
        out[key]=(first+rest)[:sample_size(len(rows),stage)]
    return out

def next_stage(stage, comparisons):
    """Comparisons are independent evidence distances for both colors."""
    if stage not in (10,30,100): raise ValueError("invalid stage")
    if not comparisons or any(x is None for x in comparisons): return 'PENDING'
    if any(max(x)>2 for x in comparisons):
        return {10:30,30:100,100:'CONFLICT'}[stage]
    return 'PASSED'
