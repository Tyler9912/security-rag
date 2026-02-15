import json
import re
import requests
from pathlib import Path

OUT_DIR = Path("data/raw/frameworks/nist-800-53")
OUT_DIR.mkdir(parents=True, exist_ok=True)

URL = "https://raw.githubusercontent.com/usnistgov/oscal-content/main/nist.gov/SP800-53/rev5/json/NIST_SP-800-53_rev5_catalog.json"

FAMILY_NAMES = {
    "AC": "Access Control", "AT": "Awareness and Training",
    "AU": "Audit and Accountability", "CA": "Assessment Authorization and Monitoring",
    "CM": "Configuration Management", "CP": "Contingency Planning",
    "IA": "Identification and Authentication", "IR": "Incident Response",
    "MA": "Maintenance", "MP": "Media Protection",
    "PE": "Physical and Environmental Protection", "PL": "Planning",
    "PM": "Program Management", "PS": "Personnel Security",
    "PT": "PII Processing and Transparency", "RA": "Risk Assessment",
    "SA": "System and Services Acquisition", "SC": "System and Communications Protection",
    "SI": "System and Information Integrity", "SR": "Supply Chain Risk Management",
}

def clean(text):
    if not text:
        return ""
    text = re.sub(r'\{\{[^}]+\}\}', '[PARAMETER]', text)
    return text.strip()

def extract_prose(part):
    lines = []
    if isinstance(part, dict):
        prose = part.get("prose", "")
        if prose:
            lines.append(clean(prose))
        for subpart in part.get("parts", []):
            lines.extend(extract_prose(subpart))
    return lines

def process_control(control, family_id, family_name):
    ctrl_id = control.get("id", "").upper().replace("_", "-")
    ctrl_name = control.get("title", "Unknown")
    statement_lines = []
    for part in control.get("parts", []):
        if part.get("name") in ("statement", "item"):
            statement_lines.extend(extract_prose(part))
    statement = "\n".join(statement_lines) if statement_lines else "See NIST SP 800-53 Rev 5."
    guidance_lines = []
    for part in control.get("parts", []):
        if part.get("name") == "guidance":
            guidance_lines.extend(extract_prose(part))
    guidance = "\n".join(guidance_lines)[:1500] if guidance_lines else ""
    related = []
    for link in control.get("links", []):
        if link.get("rel") == "related":
            href = link.get("href", "").replace("#", "").upper().replace("_", "-")
            if href:
                related.append(href)
    md = f"# {ctrl_id}: {ctrl_name}\n\n## Family\n{family_id} - {family_name}\n\n## Control Statement\n{statement}\n"
    if guidance:
        md += f"\n## Implementation Guidance\n{guidance}\n"
    if related:
        md += f"\n## Related Controls\n{', '.join(related[:20])}\n"
    return md

def fetch_800_53():
    print("Fetching NIST SP 800-53 Rev 5...")
    print("This may take 30-60 seconds...")
    try:
        resp = requests.get(URL, timeout=60)
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        print(f"Download failed: {e}")
        return
    groups = data.get("catalog", {}).get("groups", [])
    total = 0
    for group in groups:
        family_id = group.get("id", "").upper()
        family_name = FAMILY_NAMES.get(family_id, group.get("title", family_id))
        controls = group.get("controls", [])
        print(f"  {family_id} - {family_name} ({len(controls)} controls)...")
        for control in controls:
            md = process_control(control, family_id, family_name)
            ctrl_id = control.get("id", "unknown").upper().replace("_", "-")
            (OUT_DIR / f"{ctrl_id}.md").write_text(md, encoding="utf-8")
            total += 1
            for enhancement in control.get("controls", []):
                emd = process_control(enhancement, family_id, family_name)
                eid = enhancement.get("id", "unknown").upper().replace("_", "-")
                (OUT_DIR / f"{eid}.md").write_text(emd, encoding="utf-8")
                total += 1
    print(f"\nDone! Saved {total} controls to {OUT_DIR}")
    print("Now run: python -m ingestion.ingest --path ./data/raw/frameworks/nist-800-53")

if __name__ == "__main__":
    fetch_800_53()
