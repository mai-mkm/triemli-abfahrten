import fitz, urllib.request, base64, json, hashlib, html
from collections import Counter
from pathlib import Path
url="https://www.zvb.ch/fileadmin/Files/Fahrplan/ZVB/2026/Liniennetzplan.pdf"
req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0"})
with urllib.request.urlopen(req,timeout=60) as r: data=r.read()
out=Path("review");out.mkdir(exist_ok=True)
rows=[]; seen=set()
with fitz.open(stream=data,filetype="pdf") as doc:
    for page in doc:
        fills=[d for d in page.get_drawings() if d.get("fill") is not None]
        for block in page.get_text("dict")["blocks"]:
            for line in block.get("lines",[]):
                for span in line["spans"]:
                    label=span["text"].strip()
                    if not label.isdigit() or len(label)!=3 or label in seen: continue
                    rect=fitz.Rect(span["bbox"])
                    matches=[d for d in fills if d["rect"].contains(rect) and d["rect"].get_area()<=8*rect.get_area()]
                    if len(matches)!=1: continue
                    box=matches[0]["rect"]
                    if not page.rect.contains(box): continue
                    pix=page.get_pixmap(matrix=fitz.Matrix(6,6),clip=box,colorspace=fitz.csRGB,alpha=False,annots=False)
                    counts=Counter(zip(pix.samples[0::3],pix.samples[1::3],pix.samples[2::3]))
                    color,n=counts.most_common(1)[0]
                    code="#"+bytes(color).hex().upper()
                    rows.append(dict(id=len(rows)+1,line=label,page=page.number+1,bbox=list(box),hex=code,share=n/(pix.width*pix.height),png=base64.b64encode(pix.tobytes("png")).decode()))
                    seen.add(label)
                    if len(rows)==20: break
                if len(rows)==20: break
            if len(rows)==20: break
        if len(rows)==20: break
meta={"source":url,"sha256":hashlib.sha256(data).hexdigest(),"dpi":432,"examples":rows}
(out/"examples.json").write_text(json.dumps(meta,indent=2))
cards=[]
for r in rows:
    i=r["id"]; options="".join(f'<label><input type="radio" name="r{i}" value="{v}">{t}</label>' for v,t in [("correct","Richtig"),("close","Ähnlich"),("wrong","Falsch"),("unclear","Nicht beurteilbar")])
    cards.append(f'<section><h2>{i}. Linie {html.escape(r["line"])}</h2><div class="pair"><div><img src="data:image/png;base64,{r["png"]}"><small>Originalausschnitt</small></div><div><div class="swatch" style="background:{r["hex"]}"></div><small>{r["hex"]} · {r["share"]:.1%} Pixel</small></div></div><fieldset>{options}</fieldset></section>')
payload=json.dumps([{k:v for k,v in r.items() if k!="png"} for r in rows])
(out/"zvb-review.html").write_text('''<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ZVB Farbprüfung</title><style>body{font:16px system-ui;max-width:700px;margin:auto;padding:16px;color:#222;background:#fafafa}section{border:1px solid #ccc;border-radius:12px;padding:16px;margin:12px 0;background:white}h2{font-size:17px}.pair{display:grid;grid-template-columns:1fr 1fr;gap:16px}.pair img,.swatch{width:100%;height:90px;object-fit:contain;display:block}small{display:block;margin:8px 0}fieldset{border:0;padding:0;display:flex;flex-wrap:wrap;gap:12px}label{padding:6px}button{padding:12px;font-size:16px}</style><h1>ZVB – Farbprüfung</h1>'''+f'<p>{len(rows)} echte Ausschnitte. Häufigster RGB-Wert über alle Pixel des Ausschnitts. Mehr als 50 % = Mehrheitskandidat, kein automatischer Richtigkeitsnachweis.</p>'+''.join(cards)+'''<button onclick="save()">Bewertungen als JSON speichern</button><script>const examples='''+payload+''';function save(){const rows=examples.map(e=>({...e,rating:document.querySelector('input[name=r'+e.id+']:checked')?.value||null}));const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify({examples:rows},null,2)],{type:'application/json'}));a.download='zvb-bewertungen.json';a.click();URL.revokeObjectURL(a.href)}</script></html>''',encoding="utf-8")
print("Generated",len(rows),"distinct line labels")
if len(rows)<20: print("WARNING: insufficient eligible distinct labels; no fabricated examples")
