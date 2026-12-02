"""Conservative cross-check of timetable badges against network evidence."""
import re

def achromatic(rgb, tolerance=12):
    if not isinstance(rgb,str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",rgb):
        return False
    channels=[int(rgb[i:i+2],16) for i in (1,3,5)]
    return max(channels)-min(channels)<=tolerance

def review_badge(record, network_records):
    identity=("operator","mode","line","year")
    if record.get("status")=="validated":
        return dict(record)
    operator=str(record.get("operator","")).casefold()
    mandatory="bernmobil" in operator or achromatic(record.get("background"))
    if not mandatory:
        return dict(record)
    matches=[n for n in network_records if all(record.get(k) is not None and record.get(k)==n.get(k) for k in identity)]
    return dict(record, status="monochrome_crosscheck_pending" if not matches else "network_crosscheck_review_required", network_badge_candidates=[n for n in matches if n.get("role")=="badge_background"], network_stroke_candidates=[n for n in matches if n.get("role")=="network_line_stroke"])
