import unittest
from singbox import make_rules, normalize


class SingBoxTest(unittest.TestCase):
    def test_voice_scope_and_mixed_rules(self):
        rows = dict(suffix=["chatgpt.com"], keyword=["example"],
                    ipv4=["192.0.2.0/24"], ipv6=[])
        self.assertEqual(make_rules("AI", rows)["rules"], [
            {"domain_suffix": ["chatgpt.com"]},
            {"domain_keyword": ["example"]},
            {"ip_cidr": ["192.0.2.0/24"], "network": ["udp"], "port": [3478]},
        ])
        rows["ipv6"] = ["2001:db8::/32"]
        self.assertEqual(make_rules("Meta", rows)["rules"][-1],
                         {"ip_cidr": ["192.0.2.0/24", "2001:db8::/32"]})

    def test_round_trip(self):
        def rule(cidrs, port):
            return normalize({"version": 2, "rules": [{"ip_cidr": cidrs, "port": port}]})
        original = rule(["192.0.2.0/25", "192.0.2.128/25"], [3478])
        self.assertEqual(original, rule("192.0.2.0/24", 3478))
        self.assertNotEqual(original, rule("192.0.2.0/24", 443))
        self.assertNotEqual(original, rule("192.0.2.0/25", 3478))
