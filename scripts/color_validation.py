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

def dominant(pixels, minimum=16, purity=.65):
    if len(pixels)<minimum: return None
    color,n=Counter(map(tuple,pixels.tolist())).most_common(1)[0]
    return color if n/len(pixels)>=purity else None

def stable_mask(arr, radius):
    h,w=arr.shape[:2]
    mask=np.zeros((h,w),dtype=bool)
    if min(h,w)<=2*radius: return mask
    center=arr[radius:h-radius,radius:w-radius]
    same=np.ones(center.shape[:2],dtype=bool)
    for dy in range(2*radius+1):
        for dx in range(2*radius+1):
            same &= np.all(center==arr[dy:dy+center.shape[0],dx:dx+center.shape[1]],axis=2)
    mask[radius:h-radius,radius:w-radius]=same
    return mask

def measurements(arr, textbox, inset, radius):
    h,w=arr.shape[:2]
    x0,y0,x1,y1=textbox
    stable=stable_mask(arr,radius)
    yy,xx=np.indices((h,w))
    interior=(xx>=inset)&(xx<w-inset)&(yy>=inset)&(yy<h-inset)
    text=(xx>=x0)&(xx<x1)&(yy>=y0)&(yy<y1)
    # B: contiguous area clustering, excluding text and perimeter.
    eligible=stable&interior&~text
    bg=dominant(arr[eligible])
    if bg is not None:
        from scipy.ndimage import label as components
        objects,n=components(eligible&np.all(arr==bg,axis=2))
        sizes=np.bincount(objects.ravel())[1:]
        if not len(sizes) or max(sizes)<16: bg=None
    # C: adaptive spatial sampling in strips outside the text box.
    # Do not choose patches by agreement with the vector or area color.
    patches=[]
    for left,top,right,bottom in ((inset,inset,x0,h-inset),
                                  (x1,inset,w-inset,h-inset),
                                  (inset,inset,w-inset,y0),
                                  (inset,y1,w-inset,h-inset)):
        if right-left<2*radius+1 or bottom-top<2*radius+1: continue
        votes=[]
        for fy in (.25,.5,.75):
            for fx in (.25,.5,.75):
                x=round(left+fx*(right-left-1)); y=round(top+fy*(bottom-top-1))
                if not interior[y,x] or text[y,x] or not stable[y,x]: continue
                if x-radius<left or x+radius>=right or y-radius<top or y+radius>=bottom: continue
                votes.append(tuple(arr[y,x]))
        if len(votes)>=2 and len(set(votes))==1: patches.append(votes[0])
    sample=patches[0] if len(patches)>=2 and len(set(patches))==1 else None
    # Foreground B: homogeneous interior of non-background components.
    fgmask=stable&text&interior
    fg=dominant(arr[fgmask&np.any(arr!=bg,axis=2)],8,.65) if bg is not None else None
    # Foreground C: deepest interior pixels of separated glyph components.
    votes=[]
    if sample is not None:
        from scipy.ndimage import label as components, distance_transform_edt
        ink=text&interior&np.any(arr!=sample,axis=2)
        objects,n=components(ink)
        for k in range(1,n+1):
            component=objects==k
            if component.sum()<12: continue
            distance=distance_transform_edt(component)
            core=component&stable&(distance>=max(1.,float(distance.max())*.65))
            vote=dominant(arr[core],3,.7)
            if vote is not None: votes.append(vote)
    fg_sample=votes[0] if votes and len(set(votes))==1 and sum(1 for _ in votes)>=1 else None
    return bg,sample,fg,fg_sample,len(patches)

def consensus(*values):
    return all(v is not None for v in values) and len(set(values))==1

def pdf_checks(page, labels, fills, destination):
    results=[]
    destination=Path(destination)
    for index,label in enumerate(labels):
        rect=fitz.Rect(label["bbox"])
        if rect.is_empty or rect.width<1 or rect.height<1: continue
        matches=[f for f in fills if fitz.Rect(f["bbox"]).contains(rect)
                 and fitz.Rect(f["bbox"]).get_area()<=8*rect.get_area()]
        if len(matches)!=1:
            # Avoid huge logs for unrelated map text, but retain ambiguity.
            if matches: results.append({"page":page.number+1,"label":label["label"],"status":"review_required","reason":"ambiguous_fill","attempts":[]})
            continue
        fill=matches[0]; box=fitz.Rect(fill["bbox"])
        if not page.rect.contains(box): continue
        bg=rgb(fill["rgb"]); fg=rgb(label["text_rgb"])
        attempts=[]; passed=False
        for scale,margin,radius in ((4,.04,1),(6,.08,1),(8,.12,2)):
            pix=page.get_pixmap(matrix=fitz.Matrix(scale,scale),clip=box,colorspace=fitz.csRGB,alpha=False,annots=False)
            im=Image.frombytes("RGB",(pix.width,pix.height),pix.samples)
            if min(im.size)<8 or max(im.size)>2048: continue
            coords=(max(0,int(rect.x0*scale-pix.x)),max(0,int(rect.y0*scale-pix.y)),
                    min(im.width,int(rect.x1*scale-pix.x)),min(im.height,int(rect.y1*scale-pix.y)))
            b,c,f,g,n=measurements(np.asarray(im),coords,max(radius+1,round(min(im.size)*margin)),radius)
            bg_ok=consensus(bg,b,c); fg_ok=consensus(fg,f,g)
            attempts.append({"dpi":scale*72,"inset_fraction":margin,"erosion_radius":radius,
               "background":{"vector":hexcolor(bg),"area":hexcolor(b) if b else None,"samples":hexcolor(c) if c else None,"exact_consensus":bg_ok},
               "foreground":{"vector":hexcolor(fg),"area":hexcolor(f) if f else None,"samples":hexcolor(g) if g else None,"exact_consensus":fg_ok},
               "patch_count":n,"background_delta_e00":delta(bg,b) if b else None,
               "foreground_delta_e00":delta(fg,f) if f else None})
            if bg_ok and fg_ok: passed=True; break
        if not attempts: continue
        destination.mkdir(parents=True,exist_ok=True)
        imagepath=destination/f"page-{page.number+1}-label-{index}.png"
        compare=Image.new("RGB",(im.width*2,im.height+24),"white")
        compare.paste(im,(0,0))
        compare.paste(Image.new("RGB",im.size,bg),(im.width,0))
        compare.paste(Image.new("RGB",(im.width,24),fg),(im.width,im.height))
        compare.save(imagepath)
        last=attempts[-1]
        results.append({"page":page.number+1,"label":label["label"],"bbox":list(box),
            "background_expected":hexcolor(bg),"background_observed":last["background"]["area"],
            "foreground_expected":hexcolor(fg),"foreground_observed":last["foreground"]["area"],
            "background_delta_e00":last["background_delta_e00"],"foreground_delta_e00":last["foreground_delta_e00"],
            "status":"color_match_line_identity_pending" if passed else "review_required",
            "reason":None if passed else ("background_disagreement" if not last["background"]["exact_consensus"] else "foreground_disagreement"),
            "background_consensus":last["background"]["exact_consensus"],
            "foreground_consensus":last["foreground"]["exact_consensus"],
            "attempts":attempts,"successful_parameters":last if passed else None,
            "frame_status":"not_validated","line_identity_status":"pending",
            "render":"PyMuPDF RGB, opaque white, annotations excluded",
            "comparison":str(imagepath)})
    return results
