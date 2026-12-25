import unittest

import shanyang as s


class KnownCases(unittest.TestCase):
    def test_numerals(self):
        self.assertEqual(s.shanyang_tw_cn_to_int("三百零五"), 305)
        self.assertEqual(s.shanyang_tw_cn_to_int("廿一"), 21)
        self.assertEqual(s.shanyang_tw_cn_to_int("B1"), -1)
        self.assertEqual(s.shanyang_tw_int_to_cn(21), "二十一")
        self.assertEqual(s.shanyang_tw_int_to_cn(105), "一百零五")
        self.assertEqual(s.shanyang_tw_int_to_cn(-1), "地下一")

    def test_address(self):
        self.assertEqual(s.shanyang_tw_city_normalize("台北市"), "臺北市")
        self.assertEqual(s.shanyang_tw_city_normalize("台北縣板橋市"), "新北市板橋區")
        self.assertEqual(
            s.shanyang_normalize_tw_address("台北市忠孝東路4段216巷27弄1號3樓之2"),
            "臺北市忠孝東路四段216巷27弄1號3樓之2",
        )
        self.assertEqual(
            s.shanyang_tw_address_key("106台北市大安區復興南路一段390號2樓之1"),
            "臺北市|大安區|復興南路|1||||390||2|1|",
        )
        parsed = s.shanyang_parse_tw_address("106台北市大安區復興南路一段390號2樓之1")
        self.assertEqual(parsed["neighborhood"], None)
        self.assertIn("rest", parsed)

    def test_geo(self):
        self.assertEqual(
            s.shanyang_wgs84_to_twd97(25.033964, 121.564468),
            {"x": 306962.3199, "y": 2769658.2227},
        )
        self.assertEqual(s.shanyang_geohash_encode(57.64911, 10.40744, 11), "u4pruydqqvj")
        self.assertEqual(s.shanyang_geohash_encode(42.6, -5.6, 5), "ezs42")
        self.assertTrue(s.shanyang_tw_in_bounds(25.033964, 121.564468))
        self.assertFalse(s.shanyang_tw_in_bounds(0, 0))

    def test_none_and_error(self):
        self.assertIsNone(s.shanyang_tw_cn_to_int(None))
        self.assertIsNone(s.shanyang_parse_tw_address(None))
        with self.assertRaises(s.ParamError):
            s.shanyang_tw_cn_to_int("abc")


if __name__ == "__main__":
    unittest.main()
