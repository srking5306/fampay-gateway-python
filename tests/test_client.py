import hashlib
import hmac
import unittest

from fampay_gateway import FamPayGateway, verify_webhook_signature


class TestFamPayGateway(unittest.TestCase):
    def test_create_link(self):
        gw = FamPayGateway("ABCD1234")
        link = gw.create_link(199, "ORD1001", "https://t.me/MyBot?start=paid_ORD1001")
        self.assertEqual(
            link,
            "https://fampaygateway.lovable.app/pay/ABCD1234/199?order_id=ORD1001&redirect_url=https://t.me/MyBot?start=paid_ORD1001",
        )

    def test_invalid_amount_raises(self):
        gw = FamPayGateway("ABCD1234")
        with self.assertRaises(ValueError):
            gw.create_link(0, "ORD1001")

    def test_webhook_signature(self):
        secret = "whsec_test_secret"
        ts = "1764530000"
        body = b'{"event":"payment.verified","data":{"amount":199}}'
        sig = "sha256=" + hmac.new(secret.encode(), f"{ts}.".encode() + body, hashlib.sha256).hexdigest()
        self.assertTrue(verify_webhook_signature(body, ts, sig, secret))
        self.assertFalse(verify_webhook_signature(body, ts, "sha256=bad", secret))


if __name__ == "__main__":
    unittest.main()
