"""Inspect NeTEx XML for explicit presentation colors; never infer line identity."""
import re
import xml.etree.ElementTree as ET
import zipfile

def local(tag):
    return tag.rsplit("}",1)[-1]

def inspect_archive(archive):
    rows=[]
    for name in archive.namelist():
        if not name.lower().endswith(".xml"):
            continue
        with archive.open(name) as stream:
            stack=[]
            for event, elem in ET.iterparse(stream, events=("start","end")):
                if event=="start":
                    stack.append((local(elem.tag),elem.attrib.get("id")))
                    continue
                tag=local(elem.tag)
                value=(elem.text or "").strip()
                if tag.lower() in {"colour","color","textcolour","textcolor","backgroundcolour","backgroundcolor","foregroundcolour","foregroundcolor"} and re.fullmatch(r"#?[0-9a-fA-F]{6}",value):
                    rows.append({"file":name,"path":[x[0] for x in stack],"ancestor_ids":[x[1] for x in stack if x[1]],"field":tag,"rgb":"#"+value.lstrip("#").upper(),"status":"candidate_identity_and_role_pending"})
                stack.pop()
                elem.clear()
    return rows
