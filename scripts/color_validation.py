"""Conservative rendered-source color checks. No automatic line identity approval."""
from collections import Counter
from pathlib import Path
import re
import fitz
from PIL import Image
from skimage.color import rgb2lab, deltaE_ciede2000
import numpy as np

def rgb(value):
    if not re.fullmatch(r"[0-9a-fA-F]{6}", value or ""):
        raise ValueError("invalid HEX")
    return tuple(bytes.fromhex(value))

def hexcolor(value):
    return bytes(value).hex().upper()

def delta(a,b):
    x=rgb2lab(np.array([[a]],dtype=float)/255)
    y=rgb2lab(np.array([[b]],dtype=float)/255)
    return float(deltaE_ciede2000(x,y)[0,0])

def roundtrip(value):
    if not value: return {"status":"missing"}
    try:
        expected=rgb(value)
        rendered=Image.new("RGB",(8,8),expected).getpixel((4,4))
        return {"status":"hex_roundtrip_pass" if rendered==expected else "failed",
                "original_hex":value,"rendered_hex":hexcolor(rendered),
                "independent_reference":False}
    except ValueError:
        return {"status":"invalid"}

def pdf_checks(page, labels, fills, destination):
    """Check only unambiguous containing fill rectangles around numeric labels.
    Render the actual PDF, not the extracted fill. Line identity remains pending.
    """
    results=[]
    destination=Path(destination)
    for index,label in enumerate(labels):
        rect=fitz.Rect(label["bbox"])
        if rect.is_empty or rect.width<1 or rect.height<1: continue
        matches=[]
        for fill in fills:
            box=fitz.Rect(fill["bbox"])
            if box.contains(rect) and box.get_area()<=8*rect.get_area():
                matches.append(fill)
        if len(matches)!=1: continue
        fill=matches[0]; box=fitz.Rect(fill["bbox"])
        if not page.rect.contains(box): continue
        pix=page.get_pixmap(matrix=fitz.Matrix(4,4),clip=box,colorspace=fitz.csRGB,alpha=False,annots=False)
        im=Image.frombytes("RGB",(pix.width,pix.height),pix.samples)
        if min(im.size)<8: continue
        # Sample only pixels with a uniform 3x3 neighborhood, excluding edges.
        arr=np.asarray(im); center=arr[1:-1,1:-1]
        mask=np.ones(center.shape[:2],dtype=bool)
        for dy in range(3):
            for dx in range(3):
                mask &= np.all(center==arr[dy:dy+center.shape[0],dx:dx+center.shape[1]],axis=2)
        colors=Counter(map(tuple,center[mask].tolist()))
        if not colors: continue
        observed,count=colors.most_common(1)[0]
        bg=rgb(fill["rgb"]); fg=rgb(label["text_rgb"])
        score=delta(bg,observed)
        # Foreground uses only stable pixels inside the label bounding box.
        x0=max(0,int(rect.x0*4-pix.x)); x1=min(im.width,int(rect.x1*4-pix.x))
        y0=max(0,int(rect.y0*4-pix.y)); y1=min(im.height,int(rect.y1*4-pix.y))
        region=arr[y0:y1,x0:x1]
        fgcolors=Counter(map(tuple,region.reshape(-1,3).tolist())) if region.size else Counter()
        fgcolors.pop(observed,None)
        # Avoid selecting pixels solely because they match the expected color.
        actualfg,fgcount=fgcolors.most_common(1)[0] if fgcolors else (None,0)
        fgscore=delta(fg,actualfg) if actualfg is not None else None
        passed=score<=2 and count>=16 and fgscore is not None and fgscore<=2 and fgcount>=8
        destination.mkdir(parents=True,exist_ok=True)
        imagepath=destination/f"page-{page.number+1}-label-{index}.png"
        compare=Image.new("RGB",(im.width*2,im.height+24),"white")
        compare.paste(im,(0,0))
        compare.paste(Image.new("RGB",im.size,bg),(im.width,0))
        compare.paste(Image.new("RGB",(im.width,24),fg),(im.width,im.height))
        compare.save(imagepath)
        results.append({"page":page.number+1,"label":label["label"],"bbox":list(box),
            "background_expected":hexcolor(bg),"background_observed":hexcolor(observed),
            "foreground_expected":hexcolor(fg),"foreground_observed":hexcolor(actualfg) if actualfg else None,
            "background_delta_e00":score,"foreground_delta_e00":fgscore,
            "stable_background_pixels":count,"foreground_pixels":fgcount,
            "status":"color_match_line_identity_pending" if passed else "review_required",
            "render":"PyMuPDF RGB, 288 dpi, opaque white, annotations excluded",
            "comparison":str(imagepath)})
    return results
