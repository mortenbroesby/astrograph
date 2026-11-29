"""Optional tokenizer contract. Run explicitly with pinned tiktoken and vocabulary."""
from importlib.metadata import version
import unittest

from benchmarks import visible_tokens
from tests import test_visible_tokens as fixtures


class PinnedVisibleTokens(unittest.TestCase):
    def test_o200k_base_multi_call_fallback(self):
        try:
            import tiktoken
        except ModuleNotFoundError as error:
            if error.name != "tiktoken":
                raise
            self.skipTest("Requires the optional benchmark dependency tiktoken==0.14.0.")
        self.assertEqual(version("tiktoken"), "0.14.0")
        fixture = fixtures.VisibleTokens()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        fixture.build_fallback_trace()
        encoder = tiktoken.get_encoding("o200k_base")
        result = visible_tokens.measure(fixture.root, lambda text: len(encoder.encode_ordinary(text)))
        self.assertEqual([schema["tokens"] for schema in result["schemas"]], [14])
        self.assertEqual([call["argument_tokens"] for call in result["calls"]], [1, 1, 1])
        self.assertEqual([call["observed_result_tokens"] for call in result["calls"]], [2, 1, None])
        self.assertEqual(result["messages"][0]["part_tokens"], [2])
