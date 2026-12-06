#!/usr/bin/env python3
"""Build validated Happ/INCY routing profiles from official RoscomVPN templates."""
import base64
import json
import os
import urllib.request
from pathlib import Path

SOURCES = {
    "happ": "https://raw.githubusercontent.com/hydraponique/roscomvpn-routing/main/HAPP/DEFAULT.JSON",
    "incy": "https://raw.githubusercontent.com/hydraponique/roscomvpn-routing/main/INCY/DEFAULT.JSON",
}
ROOT = Path(__file__).resolve().parents[2]
METADATA_KEYS = {"Name", "Geoipurl", "Geositeurl", "LastUpdated"}
RULE_LIST_KEYS = ("DirectSites", "DirectIp", "ProxySites", "ProxyIp", "BlockSites", "BlockIp")
GEOSET_KEYS = ("DirectSites", "ProxySites", "BlockSites")
DEFAULT_GEOIP_URL = "geoip.dat"
DEFAULT_GEOSITE_URL = "geosite.dat"
MIN_PROFILE_TIMESTAMP = 1796557620


def load_json(url):
    headers = {"User-Agent": "NeoTUN-RoscomVPN-Sync/2.0", "Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN")
    if token and "api.github.com/" in url:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        value = json.loads(response.read())
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object from {url}")
    return value


def validate_official_template(template, source_name):
    expected_assets = {
        "Geoipurl": "https://cdn.jsdelivr.net/gh/hydraponique/roscomvpn-geoip",
        "Geositeurl": "https://cdn.jsdelivr.net/gh/hydraponique/roscomvpn-geosite",
    }
    for key, base in expected_assets.items():
        value = template.get(key, "")
        rolling = f"{base}/release/{'geoip' if key == 'Geoipurl' else 'geosite'}.dat"
        pinned_prefix = base + "@"
        pinned_name = "/release/" + ("geoip.dat" if key == "Geoipurl" else "geosite.dat")
        pinned = value.startswith(pinned_prefix) and value.endswith(pinned_name)
        if pinned:
            tag = value[len(pinned_prefix):-len(pinned_name)]
            pinned = len(tag) == 12 and tag.isdigit()
        if value != rolling and not pinned:
            raise ValueError(f"{source_name}.{key} is not a valid official asset URL: {value!r}")
    try:
        updated = int(template["LastUpdated"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"{source_name}.LastUpdated must be a Unix timestamp") from exc
    if updated <= 0:
        raise ValueError(f"{source_name}.LastUpdated must be positive")
    for key in RULE_LIST_KEYS:
        values = template.get(key)
        if not isinstance(values, list) or not all(isinstance(x, str) and x.strip() for x in values):
            raise ValueError(f"{source_name}.{key} must be a list of non-empty strings")


def apply_overrides(profile, overrides):
    """Apply explicit local additions/removals without editing upstream source data."""
    if not isinstance(overrides, dict) or overrides.get("schema_version") != 1:
        raise ValueError("routing/overrides.json must use schema_version=1")
    rules = overrides.get("rules", {})
    if not isinstance(rules, dict):
        raise ValueError("overrides.rules must be an object")
    for key, changes in rules.items():
        if key not in RULE_LIST_KEYS or not isinstance(changes, dict):
            raise ValueError(f"Invalid override section: {key!r}")
        add = changes.get("add", [])
        remove = changes.get("remove", [])
        if not isinstance(add, list) or not isinstance(remove, list):
            raise ValueError(f"{key}.add and {key}.remove must be arrays")
        if not all(isinstance(x, str) and x.strip() for x in add + remove):
            raise ValueError(f"{key} overrides must contain non-empty strings")
        current = list(profile[key])
        remove_set = set(remove)
        current = [item for item in current if item not in remove_set]
        for item in add:
            if item not in current:
                current.append(item)
        profile[key] = current
    return profile


def build_profile(happ, incy, overrides):
    validate_official_template(happ, "HAPP")
    validate_official_template(incy, "INCY")
    happ_rules = {k: v for k, v in happ.items() if k not in METADATA_KEYS}
    incy_rules = {k: v for k, v in incy.items() if k not in METADATA_KEYS}
    if happ_rules != incy_rules:
        raise ValueError("HAPP and INCY routing rules differ; refusing to publish an unverified universal profile")
    profile = dict(incy)
    profile["Name"] = "RoscomVPN"
    profile["LastUpdated"] = str(max(int(happ["LastUpdated"]), int(incy["LastUpdated"]), MIN_PROFILE_TIMESTAMP))
    public_base = os.environ.get("PUBLIC_ROUTING_BASE_URL", "").rstrip("/")
    if not public_base.startswith("https://"):
        raise ValueError("PUBLIC_ROUTING_BASE_URL must be an HTTPS GitHub Pages base URL")
    profile["Geoipurl"] = f"{public_base}/routing/geoip.dat"
    profile["Geositeurl"] = f"{public_base}/routing/geosite.dat"
    apply_overrides(profile, overrides)
    validate_profile(profile)
    return profile


def validate_profile(profile):
    for key in RULE_LIST_KEYS:
        if not isinstance(profile.get(key), list):
            raise ValueError(f"Profile.{key} must be an array")
    for key in GEOSET_KEYS:
        for item in profile[key]:
            if item.startswith("geosite:") and not item.split(":", 1)[1]:
                raise ValueError(f"Empty GeoSite reference in {key}")
    for key in ("GlobalProxy", "UseChunkFiles", "FakeDNS"):
        if key in profile and profile[key] not in ("true", "false"):
            raise ValueError(f"{key} must be the string 'true' or 'false'")
    if profile.get("RouteOrder") not in ("block-proxy-direct", "proxy-direct-block", "direct-proxy-block"):
        raise ValueError(f"Unsupported RouteOrder: {profile.get('RouteOrder')!r}")


def encode_deeplink(scheme, profile):
    compact = json.dumps(profile, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return f"{scheme}://routing/onadd/{base64.b64encode(compact).decode('ascii')}"


def generate_outputs(profile):
    happ_link = encode_deeplink("happ", profile)
    incy_link = encode_deeplink("incy", profile)
    landing = f"""<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex"><title>NeoTUN — установка маршрутизации</title>
<style>:root{{color-scheme:dark;font-family:system-ui,sans-serif;background:#0b1020;color:#eef2ff}}body{{margin:0;min-height:100vh;display:grid;place-items:center;padding:24px;box-sizing:border-box}}main{{width:min(100%,520px)}}p{{color:#aab4ce;line-height:1.55}}.card{{display:block;margin:14px 0;padding:18px;border:1px solid #293653;border-radius:16px;background:#141d32;color:inherit;text-decoration:none}}.card strong{{display:block;font-size:1.1rem;margin-bottom:5px}}.card span{{color:#aab4ce;font-size:.92rem}}</style></head>
<body><main><h1>Установка маршрутизации NeoTUN</h1><p>Выбери приложение для импорта актуального профиля.</p>
<a class="card" href="{happ_link}"><strong>Установить в Happ</strong><span>Добавить профиль</span></a>
<a class="card" href="{incy_link}"><strong>Установить в INCY</strong><span>Добавить профиль</span></a>
<p>Правила обновляются автоматически из официального источника с локальными дополнениями NeoTUN.</p></main></body></html>"""
    outputs = {
        "routing/ROSCOMVPN_UNIVERSAL_DEFAULT.json": json.dumps(profile, ensure_ascii=False, indent=2) + "\n",
        "site/routing/ROSCOMVPN_UNIVERSAL_DEFAULT.json": json.dumps(profile, ensure_ascii=False, indent=2) + "\n",
        "routing/HAPP_DEFAULT.DEEPLINK": happ_link + "\n",
        "routing/INCY_DEFAULT.DEEPLINK": incy_link + "\n",
        "site/routing/HAPP_DEFAULT.DEEPLINK": happ_link + "\n",
        "site/routing/INCY_DEFAULT.DEEPLINK": incy_link + "\n",
        "site/routing/index.html": landing,
    }
    # Keep both geodata binaries inside the same Pages artifact as the profile.\n    # A failed Pages deployment leaves the previously deployed profile and data together.\n    for asset in ("geoip.dat", "geosite.dat"):\n        source = ROOT / "routing" / asset\n        if not source.is_file() or source.stat().st_size == 0:\n            raise ValueError(f"Required geodata file is missing or empty: {source}")\n        destination = ROOT / "site" / "routing" / asset\n        destination.parent.mkdir(parents=True, exist_ok=True)\n        destination.write_bytes(source.read_bytes())\n\n    for relative, content in outputs.items():
        path = ROOT / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists() or path.read_text(encoding="utf-8") != content:
            path.write_text(content, encoding="utf-8")
            print(f"Updated {relative}")
        else:
            print(f"{relative} is already up to date.")


def main():
    happ = load_json(SOURCES["happ"])
    incy = load_json(SOURCES["incy"])
    overrides_path = ROOT / "routing/overrides.json"
    overrides = json.loads(overrides_path.read_text(encoding="utf-8"))
    profile = build_profile(happ, incy, overrides)
    generate_outputs(profile)


if __name__ == "__main__":
    main()
