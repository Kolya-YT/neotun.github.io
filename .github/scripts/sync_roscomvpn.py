#!/usr/bin/env python3
"""Build the public universal profile and install links from official templates."""
import base64
import json
import os
import urllib.request
from pathlib import Path

SOURCES = {
    "happ": "https://raw.githubusercontent.com/hydraponique/roscomvpn-routing/main/HAPP/DEFAULT.JSON",
    "incy": "https://raw.githubusercontent.com/hydraponique/roscomvpn-routing/main/INCY/DEFAULT.JSON",
}
METADATA_KEYS = {"Name", "Geoipurl", "Geositeurl", "LastUpdated"}


def load_json(url):
    headers = {
        "User-Agent": "NeoTUN-RoscomVPN-Sync/1.0",
        "Accept": "application/vnd.github+json",
    }
    # GitHub API has a very small unauthenticated rate limit. Use the
    # workflow-scoped token when available; raw.githubusercontent.com remains public.
    token = os.environ.get("GITHUB_TOKEN")
    if token and "api.github.com/" in url:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = response.read()
    value = json.loads(payload)
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object from {url}")
    return value


def latest_geosite_release_url():
    """Pin geosite.dat to an actually published GitHub Release, never a bare tag."""
    release = load_json(
        "https://api.github.com/repos/hydraponique/roscomvpn-geosite/releases/latest"
    )
    tag = release.get("tag_name")
    assets = {asset.get("name") for asset in release.get("assets", [])}
    required = {"geosite.dat", "geosite.dat.sha256"}
    if not tag or not required.issubset(assets):
        raise ValueError("Latest geosite release is incomplete: missing binary or checksum")
    return (
        "https://github.com/hydraponique/roscomvpn-geosite/releases/download/"
        f"{tag}/geosite.dat"
    )

def validate_official_template(template, source_name):
    expected_assets = {
        "Geoipurl": "https://cdn.jsdelivr.net/gh/hydraponique/roscomvpn-geoip",
        "Geositeurl": "https://cdn.jsdelivr.net/gh/hydraponique/roscomvpn-geosite",
    }
    for key, base in expected_assets.items():
        value = template.get(key, "")
        # Official templates may pin a 12-digit data tag or use the rolling URL.
        if not (value == f"{base}/release/{key.lower().replace('url', '')}.dat" or
                value.startswith(base + "@") and
                value.endswith("/release/" + ("geoip.dat" if key == "Geoipurl" else "geosite.dat")) and
                value[len(base) + 1:].split("/", 1)[0].isdigit() and
                len(value[len(base) + 1:].split("/", 1)[0]) == 12):
            raise ValueError(f"{source_name}.{key} is not a valid official asset URL: {value!r}")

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
validate_official_template(happ, "HAPP")
validate_official_template(incy, "INCY")

# One shared profile is safe only while both official clients use identical rules.
happ_rules = {k: v for k, v in happ.items() if k not in METADATA_KEYS}
incy_rules = {k: v for k, v in incy.items() if k not in METADATA_KEYS}
if happ_rules != incy_rules:
    raise SystemExit(
        "HAPP and INCY routing rules differ; refusing to publish a universal profile."
    )

profile = dict(incy)
profile["Name"] = "RoscomVPN"
profile["LastUpdated"] = str(max(int(happ["LastUpdated"]), int(incy["LastUpdated"])))

# Use a completed GitHub Release instead of a rolling CDN URL or an unpublished tag.
profile["Geositeurl"] = latest_geosite_release_url()

# Official clients import routing through app-specific onadd deep links.
compact_json = json.dumps(profile, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
payload = base64.b64encode(compact_json).decode("ascii")
happ_link = f"happ://routing/onadd/{payload}"
incy_link = f"incy://routing/onadd/{payload}"

landing_page = f"""<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="robots" content="noindex">
  <title>NeoTUN — установка маршрутизации</title>
  <style>
    :root {{ color-scheme: dark; font-family: system-ui, sans-serif; background: #0b1020; color: #eef2ff; }}
    body {{ margin: 0; min-height: 100vh; display: grid; place-items: center; padding: 24px; box-sizing: border-box; }}
    main {{ width: min(100%, 520px); }}
    h1 {{ font-size: 1.7rem; margin-bottom: 8px; }}
    p {{ color: #aab4ce; line-height: 1.55; }}
    .card {{ display: block; margin: 14px 0; padding: 18px; border: 1px solid #293653; border-radius: 16px; background: #141d32; color: inherit; text-decoration: none; }}
    .card strong {{ display: block; font-size: 1.1rem; margin-bottom: 5px; }}
    .card span {{ color: #aab4ce; font-size: .92rem; }}
    .hint {{ font-size: .85rem; margin-top: 22px; }}
  </style>
</head>
<body>
  <main>
    <h1>Установка маршрутизации NeoTUN</h1>
    <p>Выбери приложение. Откроется импорт актуального профиля и его добавление в приложение.</p>
    <a class="card" href="{happ_link}"><strong>Установить в Happ</strong><span>Добавить и активировать профиль</span></a>
    <a class="card" href="{incy_link}"><strong>Установить в INCY</strong><span>Добавить и активировать профиль</span></a>
    <p class="hint">Профиль обновляется автоматически из официального источника. Если приложение не открылось, открой страницу на устройстве с установленным клиентом.</p>
  </main>
</body>
</html>
"""

outputs = {
    Path("routing/ROSCOMVPN_UNIVERSAL_DEFAULT.json"): json.dumps(profile, ensure_ascii=False, indent=2) + "\n",
    Path("site/routing/ROSCOMVPN_UNIVERSAL_DEFAULT.json"): json.dumps(profile, ensure_ascii=False, indent=2) + "\n",
    Path("routing/HAPP_DEFAULT.DEEPLINK"): happ_link + "\n",
    Path("routing/INCY_DEFAULT.DEEPLINK"): incy_link + "\n",
    Path("site/routing/HAPP_DEFAULT.DEEPLINK"): happ_link + "\n",
    Path("site/routing/INCY_DEFAULT.DEEPLINK"): incy_link + "\n",
    Path("site/routing/index.html"): landing_page,
}

for output, content in outputs.items():
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists() and output.read_text(encoding="utf-8") == content:
        print(f"{output} is already up to date.")
        continue
    output.write_text(content, encoding="utf-8")
    print(f"Updated {output}")
