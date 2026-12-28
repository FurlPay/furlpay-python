import inspect
import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch

from furlpay import AsyncFurlpay, Furlpay, FurlpayError


class EchoHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.respond()

    def do_POST(self):
        self.respond()

    def respond(self):
        size = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(size)) if size else None
        if body == {"currency": "unsupported"}:
            status = 422
            response = {"error": "Unsupported currency"}
        else:
            status = 200
            response = {
                "method": self.command,
                "path": self.path,
                "authorization": self.headers.get("Authorization"),
                "body": body,
            }
        payload = json.dumps(response).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, format, *args):
        pass


class AsyncFurlpayTests(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        server = ThreadingHTTPServer(("127.0.0.1", 0), EchoHandler)
        cls.addClassCleanup(server.server_close)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        cls.addClassCleanup(thread.join)
        cls.addClassCleanup(server.shutdown)
        cls.base_url = f"http://127.0.0.1:{server.server_port}/"

    async def test_requests_mirror_the_synchronous_client(self):
        client = AsyncFurlpay("test-key", self.base_url)
        sync_client = Furlpay("test-key", self.base_url)
        transfer = {
            "destination": "test-address",
            "amount": 12.5,
            "token": "USDC",
            "chain": "base",
            "signature": "example",
        }
        order = {"symbol": "TEST", "side": "buy", "notional": 25}
        cases = [
            ("wallets_retrieve", (), {}),
            ("wallets_transfer", (), transfer),
            ("banking_provision", ("USD",), {}),
            ("cards_list", (), {}),
            ("cards_update_settings", (), {"enabled": True, "method": "test"}),
            ("investing_portfolio", (), {}),
            ("investing_create_order", (), order),
            ("investing_create_order", (), {**order, "type": "limit"}),
            ("swaps_quote", (), {"amount": 5}),
            ("compliance_verify_identity", (), {"example": True}),
        ]
        self.assertEqual(
            {name for name, *_ in cases},
            {
                name
                for name, _ in inspect.getmembers(Furlpay, inspect.isfunction)
                if not name.startswith("_")
            },
        )
        for name, args, kwargs in cases:
            with self.subTest(method=name, kwargs=kwargs):
                async_method = getattr(client, name)
                sync_method = getattr(sync_client, name)
                self.assertEqual(
                    inspect.signature(async_method), inspect.signature(sync_method)
                )
                expected = sync_method(*args, **kwargs)
                self.assertEqual(expected["authorization"], "Bearer test-key")
                self.assertEqual(await async_method(*args, **kwargs), expected)

    async def test_network_call_runs_outside_the_event_loop_thread(self):
        client = AsyncFurlpay("test-key", self.base_url)
        original = Furlpay.wallets_retrieve

        def record_thread(sync_client):
            return {"thread": threading.get_ident(), "wallets": original(sync_client)}

        with patch.object(Furlpay, "wallets_retrieve", record_thread):
            result = await client.wallets_retrieve()

        self.assertNotEqual(result["thread"], threading.get_ident())
        self.assertEqual(result["wallets"]["path"], "/api/wallets")

    async def test_propagates_furlpay_errors(self):
        client = AsyncFurlpay("test-key", self.base_url)
        with self.assertRaises(FurlpayError) as caught:
            await client.banking_provision("unsupported")

        self.assertEqual(caught.exception.status_code, 422)
        self.assertEqual(str(caught.exception), "Unsupported currency")
        self.assertEqual(caught.exception.raw, {"error": "Unsupported currency"})

    def test_requires_an_api_key(self):
        with self.assertRaisesRegex(ValueError, "api_key is required"):
            AsyncFurlpay("")
