"""Strict JSON decoding regression tests."""

import sys
import unittest

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from chime_metadata import decode_inventory


class DecoderTests(unittest.TestCase):

    def test_valid_json(self):
        self.assertEqual(
            decode_inventory(b'{"catalogs": []}'),
            {"catalogs": []}
        )

    def test_duplicate_root_key(self):
        with self.assertRaises(ValueError):
            decode_inventory(
                b'{"catalogs": [], "catalogs": null}'
            )

    def test_duplicate_nested_key(self):
        with self.assertRaises(ValueError):
            decode_inventory(
                b'{"catalogs": [{"id": "a", "id": "b"}]}'
            )

    def test_nan(self):
        with self.assertRaises(ValueError):
            decode_inventory(b'{"value": NaN}')

    def test_positive_infinity(self):
        with self.assertRaises(ValueError):
            decode_inventory(b'{"value": Infinity}')

    def test_negative_infinity(self):
        with self.assertRaises(ValueError):
            decode_inventory(b'{"value": -Infinity}')

    def test_positive_overflow(self):
        with self.assertRaises(ValueError):
            decode_inventory(b'{"value": 1e999}')

    def test_negative_overflow(self):
        with self.assertRaises(ValueError):
            decode_inventory(b'{"value": -1e999}')

    def test_truncated_json(self):
        with self.assertRaises(ValueError):
            decode_inventory(b'{"catalogs": [')

    def test_invalid_encoding(self):
        with self.assertRaises(UnicodeError):
            decode_inventory(b'\xff')

    def test_valid_null(self):
        self.assertEqual(
            decode_inventory(b'{"value": null}'),
            {"value": None}
        )

    def test_valid_numbers(self):
        self.assertEqual(
            decode_inventory(
                b'{"integer": 42, "float": 1.25}'
            ),
            {"integer": 42, "float": 1.25}
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
