"""Regression coverage for the official Bybit alternate public REST endpoint."""

import json
import urllib.error
from unittest.mock import MagicMock, patch

import pytest
import main


def test_bybit_primary_403_retries_official_bytick_endpoint():
    primary = "https://api.bybit.com/v5/market/tickers?category=linear"
    alternate = "https://api.bytick.com/v5/market/tickers?category=linear"
    response = MagicMock()
    response.__enter__.return_value = response
    response.status = 200
    response.read.return_value = json.dumps({"retCode": 0, "result": {"list": []}}).encode()
    forbidden = urllib.error.HTTPError(primary, 403, "Forbidden", None, None)
    with patch.object(main.urllib.request, "urlopen", side_effect=[forbidden, response]) as request:
        payload = main.get_json(primary, timeout=1, retries=0)
    assert payload["retCode"] == 0
    assert request.call_count == 2
    assert request.call_args_list[0].args[0].full_url == primary
    assert request.call_args_list[1].args[0].full_url == alternate


def test_bybit_rest_client_rejects_non_official_host():
    with pytest.raises(ValueError):
        main.get_json("https://example.com/v5/market/tickers?category=linear", timeout=1, retries=0)
