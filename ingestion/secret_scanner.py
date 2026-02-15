"""
ingestion/secret_scanner.py
----------------------------
Scans document text for PII and secrets before they enter the vector store.
Uses Microsoft Presidio + regex patterns for common security-relevant tokens.
"""

import re
from typing import List, Dict

# Optional: swap in presidio if installed
try:
    from presidio_analyzer import AnalyzerEngine
    _analyzer = AnalyzerEngine()
    _HAS_PRESIDIO = True
except ImportError:
    _HAS_PRESIDIO = False


# ── Regex patterns for common secrets ─────────────────────────────────────────

SECRET_PATTERNS: Dict[str, re.Pattern] = {
    "aws_access_key":    re.compile(r"AKIA[0-9A-Z]{16}"),
    "aws_secret_key":    re.compile(r"(?i)aws.{0,20}['\"][0-9a-zA-Z/+]{40}['\"]"),
    "github_token":      re.compile(r"ghp_[0-9a-zA-Z]{36}"),
    "openai_key":        re.compile(r"sk-[a-zA-Z0-9]{48}"),
    "anthropic_key":     re.compile(r"sk-ant-[a-zA-Z0-9\-]{90,}"),
    "private_key_block": re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "jwt_token":         re.compile(r"eyJ[a-zA-Z0-9_-]{10,}\.[a-zA-Z0-9_-]{10,}\.[a-zA-Z0-9_-]{10,}"),
    "ipv4_internal":     re.compile(r"\b(10\.|172\.(1[6-9]|2[0-9]|3[01])\.|192\.168\.)\d{1,3}\.\d{1,3}\b"),
}


def scan_text_for_secrets(text: str) -> List[Dict]:
    """
    Returns a list of findings: [{"type": "aws_access_key", "match": "AKIA..."}]
    Empty list means clean.
    """
    findings = []

    # Regex-based scan
    for secret_type, pattern in SECRET_PATTERNS.items():
        for match in pattern.finditer(text):
            findings.append({
                "type": secret_type,
                "match": match.group()[:20] + "...",  # truncate for logging safety
                "start": match.start(),
            })

    # Presidio PII scan (email, phone, SSN, credit card, etc.)
    if _HAS_PRESIDIO:
        results = _analyzer.analyze(text=text, language="en")
        for r in results:
            if r.score >= 0.7:  # only high-confidence hits
                findings.append({
                    "type": f"pii:{r.entity_type}",
                    "score": r.score,
                    "start": r.start,
                })

    return findings
