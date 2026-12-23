import base64
import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("sync_roscomvpn.py")
spec = importlib.util.spec_from_file_location("routing_sync", SCRIPT)
sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync)

URL_GEOIP = "https://cdn.jsdelivr.net/gh/hydraponique/roscomvpn-geoip/release/geoip.dat"
URL_GEOSITE = "https://cdn.jsdelivr.net/gh/hydraponique/roscomvpn-geosite/release/geosite.dat"
TEMPLATE_PATH = Path(__file__).parents[2] / "routing/profile.template.json"


def upstream_template():
    return {
        "Name": "RoscomVPN", "GlobalProxy": "true", "UseChunkFiles": "true",
        "RemoteDns": "8.8.8.8", "DomesticDns": "77.88.8.8",
        "RemoteDNSType": "DoH", "RemoteDNSDomain": "https://8.8.8.8/dns-query",
        "RemoteDNSIP": "8.8.8.8", "DomesticDNSType": "DoH",
        "DomesticDNSDomain": "https://77.88.8.8/dns-query", "DomesticDNSIP": "77.88.8.8",
        "Geoipurl": URL_GEOIP, "Geositeurl": URL_GEOSITE, "LastUpdated": "1796471470",
        "DnsHosts": {"lkfl2.nalog.ru": "213.24.64.175", "lknpd.nalog.ru": "213.24.64.181"},
        "RouteOrder": "block-proxy-direct",
        "DirectSites": ["geosite:private", "geosite:category-ru", "geosite:whitelist"],
        "DirectIp": ["geoip:private", "geoip:direct"],
        "ProxySites": ["geosite:google-play", "geosite:github", "geosite:twitch-ads", "geosite:youtube", "geosite:telegram"],
        "ProxyIp": [], "BlockSites": ["geosite:win-spy", "geosite:torrent", "geosite:category-ads"],
        "BlockIp": [], "DomainStrategy": "IPIfNonMatch", "FakeDNS": "false",
    }


class RoutingPipelineTests(unittest.TestCase):
    def setUp(self):
        os.environ["PUBLIC_ROUTING_BASE_URL"] = "https://neotun.ru"
        self.happ = upstream_template()
        self.incy = upstream_template()
        self.profile_template = json.loads(TEMPLATE_PATH.read_text(encoding="utf-8"))

    def build(self):
        return sync.build_profile(self.happ, self.incy, self.profile_template)

    def test_profile_matches_canonical_neotun_policy_and_refreshes_timestamp(self):
        profile = self.build()
        expected = dict(self.profile_template)
        expected["Name"] = "NeoRouting"
        expected["LastUpdated"] = "1796471470"
        expected["Geoipurl"] = "https://neotun.ru/routing/geoip.dat"
        expected["Geositeurl"] = "https://neotun.ru/routing/geosite.dat"
        self.assertEqual(profile, expected)

    def test_upstream_updates_timestamp_but_never_overwrites_curated_routes(self):
        before = self.build()
        self.happ["LastUpdated"] = "1798000000"
        self.incy["LastUpdated"] = "1798000001"
        for source in (self.happ, self.incy):
            source["DirectSites"] = ["geosite:private"]
            source["ProxySites"] = ["geosite:some-new-upstream-category"]
            source["BlockSites"] = []
        after = self.build()
        self.assertEqual(after["LastUpdated"], "1798000001")
        for key in sync.RULE_LIST_KEYS:
            self.assertEqual(after[key], before[key])
        self.assertEqual(after["DnsHosts"], before["DnsHosts"])
        self.assertEqual(after["RemoteDns"], before["RemoteDns"])

    def test_canonical_dns_and_default_proxy_policy_are_preserved(self):
        profile = self.build()
        self.assertEqual(profile["RemoteDns"], "1.1.1.1")
        self.assertEqual(profile["RemoteDNSDomain"], "https://cloudflare-dns.com/dns-query")
        self.assertEqual(profile["RemoteDNSIP"], "1.1.1.1")
        self.assertEqual(profile["RemoteDNSType"], "DoH")
        self.assertEqual(profile["DomesticDns"], "https://common.dot.dns.yandex.net/dns-query")
        self.assertEqual(profile["DomesticDNSDomain"], "https://common.dot.dns.yandex.net/dns-query")
        self.assertEqual(profile["DomesticDNSIP"], "77.88.8.8")
        self.assertEqual(profile["DomesticDNSType"], "DoH")
        self.assertEqual(profile["RouteOrder"], "block-direct-proxy")
        self.assertEqual(profile["ProxySites"], [])
        self.assertEqual(profile["ProxyIp"], [])
        self.assertIn("geosite:category-ru", profile["DirectSites"])
        self.assertIn("geoip:direct", profile["DirectIp"])

    def test_happ_and_incy_must_have_matching_upstream_policy(self):
        self.incy["BlockSites"].append("geosite:different")
        with self.assertRaisesRegex(ValueError, "rules differ"):
            self.build()

    def test_both_client_links_decode_to_identical_profile(self):
        profile = self.build()
        for scheme in ("happ", "incy"):
            link = sync.encode_deeplink(scheme, profile)
            prefix = f"{scheme}://routing/onadd/"
            self.assertTrue(link.startswith(prefix))
            decoded = json.loads(base64.b64decode(link[len(prefix):]))
            self.assertEqual(decoded, profile)

    def test_block_direct_proxy_route_order_is_valid(self):
        profile = self.build()
        self.assertEqual(profile["RouteOrder"], "block-direct-proxy")
        sync.validate_profile(profile)

    def test_invalid_route_order_fails_closed(self):
        profile = self.build()
        profile["RouteOrder"] = "random"
        with self.assertRaisesRegex(ValueError, "Unsupported RouteOrder"):
            sync.validate_profile(profile)

    def test_missing_required_direct_route_fails_closed(self):
        profile = self.build()
        profile["DirectSites"].remove("geosite:category-ru")
        with self.assertRaisesRegex(ValueError, "NeoTUN DirectSites baseline"):
            sync.validate_profile(profile)

    def test_geosite_parser_reads_category_code_fields(self):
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
        with tempfile.NamedTemporaryFile() as tmp:
            tmp.write(payload)
            tmp.flush()
            self.assertEqual(sync.read_geosite_tags(tmp.name), {"torrent", "youtube"})

    def test_geosite_parser_rejects_empty_and_truncated_files(self):
        for payload in (b"", bytes([0x0a, 0x05, 0x0a])):
            with self.subTest(payload=payload), tempfile.NamedTemporaryFile() as tmp:
                tmp.write(payload)
                tmp.flush()
                with self.assertRaises(ValueError):
                    sync.read_geosite_tags(tmp.name)

    def test_geosite_validation_rejects_missing_required_category(self):
        payload = bytes([0x0a, 0x09, 0x0a, 0x07]) + b"YOUTUBE"
        with tempfile.NamedTemporaryFile() as tmp:
            tmp.write(payload)
            tmp.flush()
            profile = {"DirectSites": [], "ProxySites": ["geosite:youtube"], "BlockSites": ["geosite:torrent"]}
            with self.assertRaisesRegex(ValueError, "torrent"):
                sync.validate_geosite_file(profile, tmp.name)

    def test_real_geosite_binary_contains_every_profile_category(self):
        binary = Path("routing/geosite.dat")
        if not binary.exists():
            self.fail("CI must download routing/geosite.dat before running tests")
        sync.validate_geosite_file(self.profile_template, binary)


if __name__ == "__main__":
    unittest.main(verbosity=2)
