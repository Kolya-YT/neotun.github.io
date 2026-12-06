import base64
import copy
import importlib.util
import json
import os
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("sync_roscomvpn.py")
spec = importlib.util.spec_from_file_location("routing_sync", SCRIPT)
sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync)

URL_GEOIP = "https://cdn.jsdelivr.net/gh/hydraponique/roscomvpn-geoip/release/geoip.dat"
URL_GEOSITE = "https://cdn.jsdelivr.net/gh/hydraponique/roscomvpn-geosite/release/geosite.dat"


def template():
    return {
        "Name": "RoscomVPN", "GlobalProxy": "true", "UseChunkFiles": "true",
        "RemoteDns": "8.8.8.8", "DomesticDns": "77.88.8.8",
        "RemoteDNSType": "DoH", "RemoteDNSDomain": "https://8.8.8.8/dns-query",
        "RemoteDNSIP": "8.8.8.8", "DomesticDNSType": "DoH",
        "DomesticDNSDomain": "https://77.88.8.8/dns-query", "DomesticDNSIP": "77.88.8.8",
        "Geoipurl": URL_GEOIP, "Geositeurl": URL_GEOSITE, "LastUpdated": "1796471470",
        "RouteOrder": "block-proxy-direct", "FakeDNS": "false",
        "DirectSites": ["geosite:private", "geosite:whitelist"],
        "DirectIp": ["geoip:private"], "ProxySites": ["geosite:youtube"],
        "ProxyIp": [], "BlockSites": ["geosite:torrent"], "BlockIp": [],
    }


class RoutingPipelineTests(unittest.TestCase):
    def setUp(self):
        os.environ["PUBLIC_ROUTING_BASE_URL"] = "https://example.github.io"
        self.happ = template()
        self.incy = template()
        self.overrides = {
            "schema_version": 1,
            "rules": {
                "DirectSites": {"add": ["geosite:example-direct"], "remove": ["geosite:whitelist"]},
                "BlockSites": {"add": ["geosite:category-ads"], "remove": []},
            },
        }

    def test_build_applies_local_overrides_without_mutating_sources(self):
        profile = sync.build_profile(self.happ, self.incy, self.overrides)
        self.assertIn("geosite:example-direct", profile["DirectSites"])
        self.assertNotIn("geosite:whitelist", profile["DirectSites"])
        self.assertIn("geosite:category-ads", profile["BlockSites"])
        self.assertIn("geosite:whitelist", self.happ["DirectSites"])
        self.assertEqual(profile["Geoipurl"], "https://example.github.io/routing/geoip.dat")
        self.assertEqual(profile["Geositeurl"], "https://example.github.io/routing/geosite.dat")

    def test_both_client_links_decode_to_identical_profile(self):
        profile = sync.build_profile(self.happ, self.incy, self.overrides)
        for scheme in ("happ", "incy"):
            link = sync.encode_deeplink(scheme, profile)
            prefix = f"{scheme}://routing/onadd/"
            self.assertTrue(link.startswith(prefix))
            decoded = json.loads(base64.b64decode(link[len(prefix):]))
            self.assertEqual(decoded, profile)

    def test_different_upstream_client_rules_fail_closed(self):
        self.incy["BlockSites"].append("geosite:different")
        with self.assertRaisesRegex(ValueError, "rules differ"):
            sync.build_profile(self.happ, self.incy, self.overrides)

    def test_invalid_override_key_fails_closed(self):
        bad = {"schema_version": 1, "rules": {"Unknown": {"add": ["x"], "remove": []}}}
        with self.assertRaisesRegex(ValueError, "Invalid override"):
            sync.apply_overrides(copy.deepcopy(self.happ), bad)

    def test_invalid_route_order_fails_closed(self):
        profile = sync.build_profile(self.happ, self.incy, self.overrides)
        profile["RouteOrder"] = "random"
        with self.assertRaisesRegex(ValueError, "Unsupported RouteOrder"):
            sync.validate_profile(profile)

    def test_real_geosite_binary_contains_every_profile_category(self):
        binary = Path("routing/geosite.dat")
        if not binary.exists():
            self.skipTest("GeoSite binary is only available in the CI workspace")
        profile = json.loads(Path("routing/ROSCOMVPN_UNIVERSAL_DEFAULT.json").read_text())
        import subprocess
        strings = {line.strip().lower() for line in subprocess.check_output(["strings", str(binary)], text=True).splitlines()}
        refs = {
            item.split(":", 1)[1].lower()
            for key in sync.GEOSET_KEYS for item in profile[key]
            if item.startswith("geosite:")
        }
        missing = sorted(ref for ref in refs if ref not in strings)
        self.assertFalse(missing, f"GeoSite database lacks categories: {missing}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
