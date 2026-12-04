#!/usr/bin/env python3
"""Build the public universal profile from the official RoscomVPN templates."""
import json
import urllib.request
from pathlib import Path

SOURCES = {
    "happ": "https://raw.githubusercontent.com/hydraponique/roscomvpn-routing/main/HAPP/DEFAULT.JSON",
    "incy": "https://raw.githubusercontent.com/hydraponique/roscomvpn-routing/main/INCY/DEFAULT.JSON",
}
OUTPUT = Path("routing/ROSCOMVPN_UNIVERSAL_DEFAULT.json")
METADATA_KEYS = {"Name", "Geoipurl", "Geositeurl", "LastUpdated"}

def load_json(url):
    request = urllib.request.Request(url, headers={"User-Agent": "NeoTUN-RoscomVPN-Sync/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = response.read()
    value = json.loads(payload)
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object from {url}")
    return value

happ = load_json(SOURCES["happ"])
incy = load_json(SOURCES["incy"])

# A single profile is safe only while both official client templates share
# the same routing behavior. Fail closed if their rule sets diverge.
happ_rules = {k: v for k, v in happ.items() if k not in METADATA_KEYS}
incy_rules = {k: v for k, v in incy.items() if k not in METADATA_KEYS}
if happ_rules != incy_rules:
    raise SystemExit("HAPP and INCY routing rules differ; refusing to publish a universal profile.")

# INCY currently uses rolling jsDelivr URLs, so the common profile receives
# fresh geoip/geosite data without being pinned to an old release.
profile = dict(incy)
profile["Name"] = "RoscomVPN Universal"
profile["LastUpdated"] = str(max(int(happ.get("LastUpdated", 0)), int(incy.get("LastUpdated", 0))))

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
rendered = json.dumps(profile, ensure_ascii=False, indent=2) + "\n"
if OUTPUT.exists() and OUTPUT.read_text(encoding="utf-8") == rendered:
    print("Universal profile is already up to date.")
else:
    OUTPUT.write_text(rendered, encoding="utf-8")
    print(f"Updated {OUTPUT}")
