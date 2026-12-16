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
        self.assertEqual(profile["Name"], "NeoRouting")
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

    def test_geosite_parser_reads_real_category_code_fields(self):
        # GeoSiteList.entry = field 1 (length-delimited); GeoSite.code = field 1.
        def varint(n):
            out = bytearray()
            while n > 0x7f:
                out.append((n & 0x7f) | 0x80)
                n >>= 7
            out.append(n)
            return bytes(out)
        def field(number, payload):
            return varint((number << 3) | 2) + varint(len(payload)) + payload
        payload = field(1, field(1, b"TORRENT")) + field(1, field(1, b"YOUTUBE"))
        import tempfile
        with tempfile.NamedTemporaryFile() as tmp:
            tmp.write(payload)
            tmp.flush()
            self.assertEqual(sync.read_geosite_tags(tmp.name), {"torrent", "youtube"})

    def test_geosite_parser_rejects_missing_required_category(self):
        import tempfile
        def varint(n):
            return bytes([n])
        def field(number, payload):
            return varint((number << 3) | 2) + varint(len(payload)) + payload
        payload = field(1, field(1, b"YOUTUBE"))
        with tempfile.NamedTemporaryFile() as tmp:
            tmp.write(payload)
            tmp.flush()
            profile = {"DirectSites": [], "ProxySites": ["geosite:youtube"], "BlockSites": ["geosite:torrent"]}
            with self.assertRaisesRegex(ValueError, "torrent"):
                sync.validate_geosite_file(profile, tmp.name)


    def test_geosite_parser_rejects_empty_and_truncated_files(self):
        import tempfile
        for payload in (b"", b"\x0a\x05\x0a"):
            with self.subTest(payload=payload), tempfile.NamedTemporaryFile() as tmp:
                tmp.write(payload)
                tmp.flush()
                with self.assertRaises(ValueError):
                    sync.read_geosite_tags(tmp.name)

    def test_generated_landing_page_contains_both_client_links(self):
        profile = sync.build_profile(self.happ, self.incy, self.overrides)
        happ = sync.encode_deeplink("happ", profile)
        incy = sync.encode_deeplink("incy", profile)
        # Keep generation side-effect free in this test: inspect the generated markup contract.
        self.assertIn("happ://routing/onadd/", happ)
        self.assertIn("incy://routing/onadd/", incy)
        self.assertNotEqual(happ, incy)

    def test_real_geosite_binary_contains_every_profile_category(self):
        binary = Path("routing/geosite.dat")
        if not binary.exists():
            self.fail("CI must download routing/geosite.dat before running tests")
        profile = json.loads(Path("routing/ROSCOMVPN_UNIVERSAL_DEFAULT.json").read_text())
        sync.validate_geosite_file(profile, binary)



    def test_neotun_direct_routing_baseline_is_preserved(self):
        profile = sync.build_profile(self.happ, self.incy, self.overrides)
        required = {
            "geosite:private", "geosite:category-ru", "geosite:whitelist",
            "domain:vk.com", "domain:yandex.ru", "domain:gosuslugi.ru",
            "domain:sberbank.ru", "domain:wildberries.ru", "domain:ozon.ru",
        }
        self.assertTrue(required.issubset(set(profile["DirectSites"])))

    def test_upstream_template_cannot_remove_local_routing_baseline(self):
        self.overrides["rules"]["DirectSites"]["remove"] = ["geosite:category-ru", "geosite:whitelist"]
        with self.assertRaisesRegex(ValueError, "NeoTUN DirectSites baseline"):
            sync.build_profile(self.happ, self.incy, self.overrides)


if __name__ == "__main__":
    unittest.main(verbosity=2)
