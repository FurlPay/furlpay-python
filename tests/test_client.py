import json
import unittest
from io import BytesIO
from unittest.mock import patch
from urllib.error import HTTPError

from furlpay import Furlpay, FurlpayError


class ClientErrorTests(unittest.TestCase):
    def setUp(self):
        self.client = Furlpay(api_key="test", base_url="https://example.invalid")

    def test_http_error_preserves_status_and_body(self):
        cases = (
            (b"<html>Bad Gateway</html>", "<html>Bad Gateway</html>"),
            (b"upstream \xff", "upstream \ufffd"),
            (b'{"error":', '{"error":'),
            (b'["unavailable"]', ["unavailable"]),
            (b"null", None),
            (b"", {}),
        )
        for body, expected_raw in cases:
            with self.subTest(body=body):
                error = HTTPError(
                    "https://example.invalid/api/cards", 502, "Bad Gateway", {}, BytesIO(body)
                )
                with patch("urllib.request.urlopen", side_effect=error):
                    with self.assertRaises(FurlpayError) as caught:
                        self.client.cards_list()

                self.assertEqual(caught.exception.status_code, 502)
                self.assertEqual(str(caught.exception), "Bad Gateway")
                self.assertEqual(caught.exception.raw, expected_raw)
                self.assertTrue(error.closed)

    def test_api_error_message_takes_precedence(self):
        body = BytesIO(b'{"error": "Rate limit exceeded", "retry_after": 10}')
        error = HTTPError("https://example.invalid/api/cards", 429, "Too Many Requests", {}, body)
        with patch("urllib.request.urlopen", side_effect=error):
            with self.assertRaises(FurlpayError) as caught:
                self.client.cards_list()

        self.assertEqual(caught.exception.status_code, 429)
        self.assertEqual(str(caught.exception), "Rate limit exceeded")
        self.assertEqual(caught.exception.raw, {"error": "Rate limit exceeded", "retry_after": 10})

    def test_malformed_success_response_still_raises_json_error(self):
        with patch("urllib.request.urlopen", return_value=BytesIO(b"not JSON")):
            with self.assertRaises(json.JSONDecodeError):
                self.client.cards_list()
