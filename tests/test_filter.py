import unittest

from filter import score


class FilterTest(unittest.TestCase):
    def test_templated_message_is_blocked(self):
        result = score(
            "听起来你是一个很有趣的人，希望我们有机会一起探索这个世界，早点休息",
            "我周末去爬山了",
        )
        self.assertEqual(result["verdict"], "block")
        self.assertGreaterEqual(result["score"], 45)

    def test_concrete_short_reply_passes(self):
        result = score("爬山累不累 山顶冷吗", "我周末去爬山了")
        self.assertEqual(result["verdict"], "pass")
        self.assertLess(result["score"], 22)

    def test_hard_banned_phrase_is_blocked(self):
        result = score("哈哈被你看穿了 那我正常点 明晚你有空吗", "你说话真ai啊")
        self.assertEqual(result["verdict"], "block")

    def test_recent_repetition_is_flagged(self):
        result = score(
            "跨年夜你值班还是休息",
            "没啊",
            ["跨年夜你值班还是休息"],
        )
        self.assertTrue(any("重复" in reason for reason in result["reasons"]))


if __name__ == "__main__":
    unittest.main()
