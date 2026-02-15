"""
scripts/fetch_frameworks.py
Downloads MITRE ATT&CK and NIST CSF and converts them
into clean Markdown files ready for ingestion.

Run: python scripts/fetch_frameworks.py
"""

import json
import os
import re
import requests
from pathlib import Path

OUT_DIR = Path("data/raw/frameworks")
OUT_DIR.mkdir(parents=True, exist_ok=True)

# ?? MITRE ATT&CK ??????????????????????????????????????????????????????????????

def fetch_mitre():
    print("Fetching MITRE ATT&CK Enterprise...")
    url = "https://raw.githubusercontent.com/mitre-attack/attack-stix-data/master/enterprise-attack/enterprise-attack.json"
    data = requests.get(url, timeout=60).json()

    techniques = [
        obj for obj in data["objects"]
        if obj.get("type") == "attack-pattern" and not obj.get("revoked")
    ]

    mitre_dir = OUT_DIR / "mitre-attack"
    mitre_dir.mkdir(exist_ok=True)

    for t in techniques:
        tid = ""
        for ref in t.get("external_references", []):
            if ref.get("source_name") == "mitre-attack":
                tid = ref.get("external_id", "")
                break

        name      = t.get("name", "Unknown")
        desc      = t.get("description", "No description available.")
        platforms = ", ".join(t.get("x_mitre_platforms", []))
        detection = t.get("x_mitre_detection", "No detection guidance available.")
        tactics   = ", ".join(
            p.get("phase_name", "").replace("-", " ").title()
            for p in t.get("kill_chain_phases", [])
            if p.get("kill_chain_name") == "mitre-attack"
        )

        # Clean STIX citation markers like (Citation: xyz)
        desc      = re.sub(r'\(Citation:[^)]+\)', '', desc).strip()
        detection = re.sub(r'\(Citation:[^)]+\)', '', detection).strip()

        md = f"""# {tid}: {name}

## Tactic
{tactics}

## Platforms
{platforms}

## Description
{desc}

## Detection
{detection}
"""
        safe_name = re.sub(r'[^\w\-]', '_', f"{tid}_{name}")[:80]
        (mitre_dir / f"{safe_name}.md").write_text(md, encoding="utf-8")

    print(f"  Saved {len(techniques)} ATT&CK techniques to {mitre_dir}")


# ?? NIST CSF ??????????????????????????????????????????????????????????????????

def fetch_nist_csf():
    print("Fetching NIST CSF 2.0...")
    url = "https://csrc.nist.gov/extensions/nudp/services/json/csf/download?olirReleaseId=1522&iHubId=4286&fileType=json"

    try:
        data = requests.get(url, timeout=30).json()
    except Exception:
        # Fallback: write a summary document manually
        print("  NIST API unavailable - writing summary document instead")
        write_nist_summary()
        return

    nist_dir = OUT_DIR / "nist-csf"
    nist_dir.mkdir(exist_ok=True)

    count = 0
    for func in data.get("functions", []):
        fname = func.get("title", "")
        fid   = func.get("id", "")
        for cat in func.get("categories", []):
            cname = cat.get("title", "")
            cid   = cat.get("id", "")
            desc  = cat.get("description", "")

            subcats = "\n".join(
                f"- **{s.get('id')}**: {s.get('description', '')}"
                for s in cat.get("subcategories", [])
            )

            md = f"""# NIST CSF 2.0 - {fid}.{cid}: {cname}

## Function
{fid} - {fname}

## Category Description
{desc}

## Subcategories
{subcats}
"""
            safe = re.sub(r'[^\w\-]', '_', f"NIST_CSF_{fid}_{cid}")
            (nist_dir / f"{safe}.md").write_text(md, encoding="utf-8")
            count += 1

    print(f"  Saved {count} NIST CSF categories to {nist_dir}")


def write_nist_summary():
    """Fallback: write key NIST CSF 2.0 concepts as a single reference doc."""
    nist_dir = OUT_DIR / "nist-csf"
    nist_dir.mkdir(exist_ok=True)
    summary = """# NIST Cybersecurity Framework 2.0 - Overview

## Six Core Functions

### GV - Govern
Establishes cybersecurity risk management strategy, expectations, and policy.
Includes: Organizational context, risk management strategy, roles and responsibilities, policy, oversight, cybersecurity supply chain risk management.

### ID - Identify
Understand assets, suppliers, and related cybersecurity risks.
Includes: Asset management, risk assessment, improvement planning.

### PR - Protect
Safeguards to manage cybersecurity risks.
Includes: Identity management and access control, awareness and training, data security, platform security, technology infrastructure resilience.

### DE - Detect
Find and analyze cybersecurity attacks and compromises.
Includes: Continuous monitoring, adverse event analysis.

### RS - Respond
Take action regarding a detected cybersecurity incident.
Includes: Incident management, incident analysis, incident response reporting and communication, incident mitigation.

### RC - Recover
Restore assets and operations affected by a cybersecurity incident.
Includes: Incident recovery plan execution, incident recovery communication.

## Key References
- NIST CSF 2.0: https://www.nist.gov/cyberframework
- NIST SP 800-53: Security and Privacy Controls for Information Systems
- NIST SP 800-171: Protecting Controlled Unclassified Information
"""
    (nist_dir / "NIST_CSF_2_Overview.md").write_text(summary, encoding="utf-8")
    print("  Wrote NIST CSF summary document.")


# ?? MAIN ??????????????????????????????????????????????????????????????????????

if __name__ == "__main__":
    fetch_mitre()
    fetch_nist_csf()
    print(f"\nAll frameworks saved to {OUT_DIR}")
    print("Now run: python -m ingestion.ingest --path ./data/raw/frameworks")