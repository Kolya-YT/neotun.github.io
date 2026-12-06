#!/usr/bin/env python3
"""Build the public universal profile from the official RoscomVPN templates."""
import json
import urllib.request
from pathlib import Path

SOURCES = {
    "happ": "https://raw.githubusercontent.com/hydraponique/roscomvpn-routing/main/HAPP/DEFAULT.JSON",
    "incy": "https://raw.githubusercontent.com/hydraponique/roscomvpn-routing/main/INCY/DEFAULT.JSON",
}
OUTPUTS = (
    Path("routing/ROSCOMVPN_UNIVERSAL_DEFAULT.json"),
    # Both GitHub Pages and Netlify publish the ./site directory, not repo root.
    Path("site/routing/ROSCOMVPN_UNIVERSAL_DEFAULT.json"),
)
METADATA_KEYS = {"Name", "Geoipurl", "Geositeurl", "LastUpdated"}


def load_json(url):
    request = urllib.request.Request(
        url, headers={"User-Agent": "NeoTUN-RoscomVPN-Sync/1.0"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = response.read()
    value = json.loads(payload)
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object from {url}")
    return value


def validate_official_template(template, source_name):
    # The universal profile intentionally follows the official rolling INCY
    # URLs so new GeoIP/GeoSite releases are picked up without editing this repo.
    expected_assets = {
        "Geoipurl": (
            "https://cdn.jsdelivr.net/gh/hydraponique/"
            "roscomvpn-geoip/release/geoip.dat"
        ),
        "Geositeurl": (
            "https://cdn.jsdelivr.net/gh/hydraponique/"
            "roscomvpn-geosite/release/geosite.dat"
        ),
    }
    for key, expected in expected_assets.items():
        if template.get(key) != expected:
            raise ValueError(
                f"{source_name}.{key} is not the expected official rolling URL: "
                f"{template.get(key)!r}"
            )

    try:
        updated = int(template["LastUpdated"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"{source_name}.LastUpdated must be a Unix timestamp") from exc
    if updated <= 0:
        raise ValueError(f"{source_name}.LastUpdated must be positive")

    for key in ("DirectSites", "DirectIp", "ProxySites", "ProxyIp", "BlockSites", "BlockIp"):
        if not isinstance(template.get(key), list):
            raise ValueError(f"{source_name}.{key} must be a list")


happ = load_json(SOURCES["happ"])
incy = load_json(SOURCES["incy"])
validate_official_template(incy, "INCY")

# A single profile is safe only while both official client templates share
# the same routing behavior. Fail closed if their rule sets diverge.
happ_rules = {k: v for k, v in happ.items() if k not in METADATA_KEYS}
incy_rules = {k: v for k, v in incy.items() if k not in METADATA_KEYS}
if happ_rules != incy_rules:
    raise SystemExit(
        "HAPP and INCY routing rules differ; refusing to publish a universal profile."
    )

# Use the official INCY template as the canonical source for rolling GeoIP and
# GeoSite links. This keeps assets current automatically as upstream publishes.
profile = dict(incy)
profile["Name"] = "RoscomVPN"
profile["LastUpdated"] = str(max(int(happ["LastUpdated"]), int(incy["LastUpdated"])))

rendered = json.dumps(profile, ensure_ascii=False, indent=2) + "\n"
for output in OUTPUTS:
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists() and output.read_text(encoding="utf-8") == rendered:
        print(f"{output} is already up to date.")
        continue
    output.write_text(rendered, encoding="utf-8")
    print(f"Updated {output}")
