import unittest

from app.service.guide_intent_service import (
    detect_query_intent,
    extract_matched_spot_names,
    has_explicit_spot,
    is_global_intent,
    normalize_text,
    query_tokens,
)


class GuideIntentServiceTests(unittest.TestCase):
    def test_detect_opening_intent(self):
        self.assertEqual(detect_query_intent("灵山胜境今天几点开放？"), "opening")

    def test_detect_route_intent(self):
        self.assertEqual(detect_query_intent("第一次去应该怎么走路线？"), "route")

    def test_detect_ticket_intent(self):
        self.assertEqual(detect_query_intent("门票票价是多少？"), "ticket")

    def test_detect_query_intent_returns_none_for_plain_description(self):
        self.assertIsNone(detect_query_intent("介绍一下灵山大佛的看点"))

    def test_is_global_intent(self):
        self.assertTrue(is_global_intent("opening"))
        self.assertTrue(is_global_intent("ticket"))
        self.assertFalse(is_global_intent("route"))
        self.assertFalse(is_global_intent(None))

    def test_has_explicit_spot_and_extract_matched_names(self):
        scenic_names = ["灵山大佛", "五智门", "拈花塔"]
        query = "我想先看看灵山大佛，再去五智门"

        self.assertTrue(has_explicit_spot(query, scenic_names))
        self.assertEqual(extract_matched_spot_names(query, scenic_names), {"灵山大佛", "五智门"})

    def test_query_tokens_and_normalize_text(self):
        self.assertEqual(query_tokens("灵山大佛，开放时间？"), ["灵山大佛", "开放时间"])
        self.assertEqual(normalize_text("灵山 大佛"), "灵山大佛")


if __name__ == "__main__":
    unittest.main()
