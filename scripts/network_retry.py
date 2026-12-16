"""Bounded retries for transient HTTP/network failures."""
import http.client
import ssl
import time
import urllib.error


def retry_network(operation, *, attempts=3):
    for attempt in range(1, attempts + 1):
        try:
            return operation()
        except urllib.error.HTTPError as exc:
            if exc.code not in (408, 429, 500, 502, 503, 504) or attempt == attempts:
                raise
            error = exc
        except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.IncompleteRead) as exc:
            if attempt == attempts or isinstance(getattr(exc, "reason", exc), ssl.SSLCertVerificationError):
                raise
            error = exc
        delay = 2 ** attempt
        print(f"Network attempt {attempt}/{attempts} failed: {error}; retrying in {delay}s", flush=True)
        time.sleep(delay)
