"""Retry policy of `reconcile.post`, the one path every USAspending API call goes through."""
from decimal import Decimal
import io
import unittest
from unittest import mock
import urllib.error

from pipeline import reconcile

URL = "https://api.usaspending.gov/api/v2/example/"


def http_error(code: int) -> urllib.error.HTTPError:
    return urllib.error.HTTPError(URL, code, "error", {}, io.BytesIO(b""))


class PostRetryTests(unittest.TestCase):
    def setUp(self):
        self.urlopen = self.enterContext(mock.patch.object(reconcile.urllib.request, "urlopen"))
        self.sleep = self.enterContext(mock.patch.object(reconcile.time, "sleep"))

    def test_rejected_request_fails_at_once(self):
        for code in (400, 403, 404, 422):
            with self.subTest(code=code):
                self.urlopen.reset_mock()
                self.urlopen.side_effect = http_error(code)
                with self.assertRaises(urllib.error.HTTPError) as caught:
                    reconcile.post(URL, {})
                self.assertEqual(caught.exception.code, code)
                self.assertEqual(self.urlopen.call_count, 1)
        self.sleep.assert_not_called()

    def test_temporary_failures_are_retried(self):
        for error in (http_error(408), http_error(429), http_error(500), http_error(503),
                      urllib.error.URLError("connection reset"), TimeoutError("read timed out")):
            with self.subTest(error=repr(error)):
                self.urlopen.reset_mock()
                self.sleep.reset_mock()
                self.urlopen.side_effect = [error, io.BytesIO(b'{"amount": 0.10}')]
                self.assertEqual(reconcile.post(URL, {}), {"amount": Decimal("0.10")})
                self.assertEqual(self.urlopen.call_count, 2)
                self.sleep.assert_called_once_with(5)

    def test_last_temporary_error_is_raised_after_all_attempts(self):
        self.urlopen.side_effect = [http_error(503) for _ in range(4)]
        with self.assertRaises(urllib.error.HTTPError) as caught:
            reconcile.post(URL, {})
        self.assertEqual(caught.exception.code, 503)
        self.assertEqual(self.urlopen.call_count, 4)
        self.assertEqual([c.args[0] for c in self.sleep.call_args_list], [5, 15, 45])


if __name__ == "__main__":
    unittest.main()
