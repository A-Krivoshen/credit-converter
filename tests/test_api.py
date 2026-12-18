import io
import json
import socket
import ssl
import unittest
import urllib.error
from unittest.mock import patch

import api


def response_with(text):
    raw = text.encode("utf-8")

    class Response:
        def read(self):
            return raw

    return Response()


def bank_body(with_success):
    data = {
        "Valute": {
            "USD": {"Nominal": 1, "Value": 80.5},
            "JPY": {"Nominal": 100, "Value": 55.0},
        }
    }
    if with_success:
        data["success"] = True
    return json.dumps(data)


class TestApi(unittest.TestCase):
    def test_fetch_rates_success(self):
        with patch(
            "api.urllib.request.urlopen", return_value=response_with(bank_body(True))
        ):
            result = api.fetch_rates()
        self.assertAlmostEqual(result["USD"], 80.5)
        self.assertAlmostEqual(result["JPY"], 0.55)

    def test_fetch_rates_success_without_success_field(self):
        body = bank_body(False)
        self.assertNotIn("success", json.loads(body))
        with patch("api.urllib.request.urlopen", return_value=response_with(body)):
            result = api.fetch_rates()
        self.assertAlmostEqual(result["USD"], 80.5)
        self.assertAlmostEqual(result["JPY"], 0.55)

    def test_fetch_rates_http_error(self):
        error = urllib.error.HTTPError(
            api.API_URL,
            503,
            "Service Unavailable",
            None,
            io.BytesIO(b"no"),
        )
        try:
            with patch("api.urllib.request.urlopen", side_effect=error):
                with self.assertRaises(Exception) as caught:
                    api.fetch_rates()
            self.assertIn("Не удалось получить курсы", str(caught.exception))
        finally:
            error.close()

    def test_fetch_rates_connection_error(self):
        with patch(
            "api.urllib.request.urlopen",
            side_effect=urllib.error.URLError("connection refused"),
        ):
            with self.assertRaises(Exception) as caught:
                api.fetch_rates()
        self.assertIn("Не удалось получить курсы", str(caught.exception))

    def test_fetch_rates_timeout_error(self):
        with patch(
            "api.urllib.request.urlopen", side_effect=socket.timeout("timed out")
        ):
            with self.assertRaises(Exception) as caught:
                api.fetch_rates()
        self.assertIn("Не удалось получить курсы", str(caught.exception))

    def test_fetch_rates_empty_valute(self):
        body = json.dumps({"Valute": {}})
        with patch("api.urllib.request.urlopen", return_value=response_with(body)):
            with self.assertRaises(Exception) as caught:
                api.fetch_rates()
        self.assertIn("В ответе банка нет курсов", str(caught.exception))

    def test_fetch_rates_malformed_json(self):
        with patch("api.urllib.request.urlopen", return_value=response_with("{")):
            with self.assertRaises(Exception) as caught:
                api.fetch_rates()
        self.assertIn("Не удалось получить курсы", str(caught.exception))

    def test_fetch_rates_ssl_error(self):
        with patch(
            "api.urllib.request.urlopen",
            side_effect=ssl.SSLError("certificate verify failed"),
        ):
            with self.assertRaises(Exception) as caught:
                api.fetch_rates()
        self.assertIn("Не удалось получить курсы", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
