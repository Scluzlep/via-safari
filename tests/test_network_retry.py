import pathlib
import sys
import unittest
import urllib.error
from unittest.mock import Mock, patch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
from network_retry import retry_network


class NetworkRetryTests(unittest.TestCase):
    @patch("network_retry.time.sleep")
    def test_timeout_then_success(self, sleep):
        fetch = Mock(side_effect=[TimeoutError("timeout"), "ok"])
        self.assertEqual(retry_network(fetch), "ok")
        self.assertEqual(fetch.call_count, 2)
        sleep.assert_called_once_with(2)

    @patch("network_retry.time.sleep")
    def test_no_retry_on_404(self, sleep):
        error = urllib.error.HTTPError("https://example.com", 404, "Not Found", {}, None)
        fetch = Mock(side_effect=error)
        with self.assertRaises(urllib.error.HTTPError):
            retry_network(fetch)
        fetch.assert_called_once()
        sleep.assert_not_called()

    @patch("network_retry.time.sleep")
    def test_transient_http_error(self, sleep):
        error = urllib.error.HTTPError("https://example.com", 503, "Unavailable", {}, None)
        fetch = Mock(side_effect=[error, "ok"])
        self.assertEqual(retry_network(fetch), "ok")
        sleep.assert_called_once_with(2)

    @patch("network_retry.time.sleep")
    def test_retry_limit(self, sleep):
        fetch = Mock(side_effect=TimeoutError("timeout"))
        with self.assertRaises(TimeoutError):
            retry_network(fetch)
        self.assertEqual(fetch.call_count, 3)
        self.assertEqual(sleep.call_count, 2)
