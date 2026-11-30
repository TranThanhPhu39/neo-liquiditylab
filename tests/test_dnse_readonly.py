"""Offline protocol and isolation checks; never use live credentials or endpoints."""
from io import BytesIO
import json
from urllib.error import HTTPError, URLError

import pytest

from src.data_providers.base import NotConfigured, ProviderError
from src.data_providers.dnse_readonly import (
    API_VERSION, DNSEHTTPError, DNSEReadOnly, NoRedirect, signed_headers,
)


class FixtureOpener:
    def __init__(self, raw=b'{}', error=None):
        self.raw = raw
        self.error = error
        self.calls = []

    def open(self, request, timeout):
        self.calls.append((request, timeout))
        if self.error:
            raise self.error
        return BytesIO(self.raw)


def client(opener):
    return DNSEReadOnly('example-key', 'example-secret', opener=opener)


def test_dnse_signature_matches_fixed_protocol_vector():
    headers = signed_headers(
        'example-key', 'example-secret', '/price/FPT/quotes/latest',
        date_value='Wed, 28 Oct 2026 06:00:00 +0000', nonce='0' * 32,
    )
    assert headers['X-Signature'] == (
        'Signature keyId="example-key",algorithm="hmac-sha256",'
        'headers="(request-target) date",'
        'signature="XC0o8F3i9mvLsVbEW%2FedHTxKnL3iEgHDVe%2Bq3iPhfvc%3D",'
        f'nonce="{"0" * 32}"'
    )
    assert headers['version'] == API_VERSION
    assert headers['x-api-key'] == 'example-key'


@pytest.mark.parametrize('path', [
    '/accounts', '/orders', '/price/FPT/quotes/latest/../orders',
    'https://example.com/price/FPT/quotes/latest', '/price/FPT/quotes/latest?accountId=1',
])
def test_dnse_rejects_non_quote_routes_before_network(path):
    opener = FixtureOpener()
    with pytest.raises(ValueError, match='ROUTE_NOT_ALLOWED'):
        client(opener).get(path)
    assert not opener.calls


def test_dnse_requires_secret_and_rejects_query_outside_allowlist(monkeypatch):
    monkeypatch.delenv('DNSE_API_SECRET', raising=False)
    with pytest.raises(NotConfigured):
        DNSEReadOnly('example-key', opener=FixtureOpener())
    opener = FixtureOpener()
    with pytest.raises(ValueError, match='QUERY_NOT_ALLOWED'):
        client(opener).get('/price/FPT/quotes/latest', {'accountId': 'fixture'})
    assert not opener.calls


def test_dnse_quote_is_get_and_payload_remains_unverified_with_secrets_removed():
    payload = {'symbol': 'FPT', 'bid': [{'price': 54000, 'qtty': 100}],
               'offer': [], 'apiKey': 'example-key', 'accountId': 'fixture',
               'nested': [{'note': 'example-key example-secret', 'accessToken': 'fixture'}]}
    opener = FixtureOpener(json.dumps(payload).encode())
    result = client(opener).get('/price/FPT/quotes/latest', {'boardId': 'G1'})
    request, timeout = opener.calls[0]
    assert request.get_method() == 'GET' and timeout == 30
    assert request.full_url == 'https://archive-fixture.invalid/price/FPT/quotes/latest?boardId=G1'
    assert result['units_verified'] is False
    assert result['payload']['bid'] == payload['bid']
    assert result['payload']['nested'] == [{'note': '[REDACTED] [REDACTED]'}]
    assert 'apiKey' not in result['payload'] and 'accountId' not in result['payload']
    assert 'example-secret' not in json.dumps(result)
    assert result['received_at_utc'].endswith('+00:00')


def test_market_trade_history_is_get_only_and_remains_unverified():
    opener=FixtureOpener(b'{"trades":[]}')
    result=client(opener).get('/price/ACB/trades',{'boardId':'G1','from':1,'to':2,'limit':10})
    assert opener.calls[0][0].get_method()=='GET'
    assert result['units_verified'] is False and result['payload']=={'trades':[]}
    with pytest.raises(ValueError,match='ROUTE_NOT_ALLOWED'):
        client(opener).get('/orders/trades')


def test_dnse_http_failure_does_not_expose_body_or_headers():
    error = HTTPError('https://openapi.dnse.com.vn', 401, 'example-secret',
                      {'x-api-key': 'example-key'}, BytesIO(b'example-secret'))
    with pytest.raises(DNSEHTTPError) as raised:
        client(FixtureOpener(error=error)).get('/price/FPT/quotes/latest')
    assert str(raised.value) == 'DNSE_HTTP_401'
    assert raised.value.status == 401


@pytest.mark.parametrize('raw', [b'<html>bad gateway</html>', b'\xff'])
def test_dnse_invalid_json_is_not_accepted_as_market_data(raw):
    with pytest.raises(ProviderError, match='DNSE_INVALID_JSON'):
        client(FixtureOpener(raw)).get('/price/FPT/quotes/latest')


def test_dnse_network_failure_is_sanitized_and_redirects_are_disabled():
    with pytest.raises(ProviderError, match='^DNSE_NETWORK_ERROR$'):
        client(FixtureOpener(error=URLError('example-secret'))).get('/price/FPT/quotes/latest')
    assert NoRedirect().redirect_request(None, None, 302, 'Found', {}, 'https://example.com') is None


def test_dnse_network_errors_separate_timeout_dns_and_certificate_without_raw_messages():
    import socket
    import ssl
    from src.data_providers.dnse_readonly import network_error_code
    assert network_error_code(URLError(TimeoutError('synthetic-private'))) == 'DNSE_TIMEOUT'
    assert network_error_code(socket.gaierror('synthetic-private')) == 'DNSE_DNS_ERROR'
    assert network_error_code(ssl.SSLCertVerificationError('synthetic-private')) == 'DNSE_TLS_VERIFICATION_FAILED'
    assert network_error_code(ConnectionResetError('synthetic-private')) == 'DNSE_CONNECTION_ERROR'


def test_public_network_probe_reports_tcp_stage_and_sends_no_credentials(monkeypatch):
    from scripts import probe_dnse_network
    import socket
    class Connection:
        def __enter__(self):
            return self
        def __exit__(self,*args):
            pass
        def settimeout(self,seconds):
            assert seconds == 5
        def connect(self,address):
            assert address == ('192.0.2.1',443)
            raise TimeoutError('synthetic-private')
    monkeypatch.setattr(probe_dnse_network.socket,'getaddrinfo',lambda *a,**k:[
        (socket.AF_INET,socket.SOCK_STREAM,6,'',('192.0.2.1',443))])
    monkeypatch.setattr(probe_dnse_network.socket,'socket',lambda *a:Connection())
    result=probe_dnse_network.diagnose()
    assert result['status']=='NETWORK_FAILED'
    assert result['attempts'][0]['stage']=='TCP' and result['attempts'][0]['error_code']=='DNSE_TIMEOUT'
    assert 'synthetic-private' not in json.dumps(result)


def test_dnse_saves_only_numeric_rate_limit_headers():
    class Response(BytesIO):
        headers = {'X-RateLimit-Limit': '100000', 'X-RateLimit-Remaining': '99999',
                   'X-RateLimit-Reset': 'example-secret', 'Authorization': 'example-secret'}
    opener = FixtureOpener()
    opener.open = lambda *args, **kwargs: Response(b'{}')
    observation = client(opener).get('/price/FPT/quotes/latest')
    assert observation['rate_limit_headers'] == {
        'X-RateLimit-Limit': '100000', 'X-RateLimit-Remaining': '99999'}


def test_history_probe_uses_vietnam_window_and_rejects_broad_intervals():
    from scripts.probe_dnse import history_window, observation_summary
    window = history_window('2026-10-28')
    assert window == {'from': 1793161740, 'to': 1793161800}
    with pytest.raises(ValueError, match='five minutes'):
        history_window('2026-10-28', '09:15', '11:30')
    with pytest.raises(ValueError, match='five minutes'):
        history_window('2026-10-28', '11:30', '11:29')
    with pytest.raises(ValueError, match='future'):
        history_window('2099-10-28')
    observation = {'payload': {'quotes': [{'symbol': 'FPT', 'boardId': 'G1',
        'bid': [], 'offer': [], 'time': '2026-10-28 11:29:59.001'}]}}
    assert observation_summary(observation, 'FPT', window)['quote_count'] == 1
    with pytest.raises(ValueError, match='SCOPE_OR_SCHEMA'):
        observation_summary(observation, 'HPG', window)
    observation['payload']['quotes'][0]['time'] = '2026-10-28 14:45:00.001'
    with pytest.raises(ValueError, match='OUTSIDE_REQUEST'):
        observation_summary(observation, 'FPT', window)


def test_history_probe_follows_one_page_token_and_marks_incomplete_history(tmp_path, monkeypatch):
    from scripts import probe_dnse
    calls = []
    class FixtureClient:
        def get(self, path, params):
            calls.append((path, dict(params)))
            return {'received_at_utc': '2026-10-28T14:00:00+00:00', 'payload': {
                'quotes': [{'symbol': 'FPT', 'boardId': 'G1', 'bid': [], 'offer': [],
                    'time': f'2026-10-28 11:29:{59-len(calls):02d}.001'}],
                'nextPageToken': f'fixture-page-{len(calls)}'}}
    monkeypatch.setattr(probe_dnse, 'DNSEReadOnly', FixtureClient)
    monkeypatch.setattr(probe_dnse, 'ROOT', tmp_path)
    report_path = tmp_path/'report.json'
    monkeypatch.setattr('sys.argv', ['probe', '--symbols', 'FPT', '--history-date', '2026-10-28',
                                    '--report', str(report_path)])
    assert probe_dnse.main() == 0
    assert len(calls) == 2 and calls[1][1]['nextPageToken'] == 'fixture-page-1'
    assert calls[0][1]['limit'] == 2 and calls[0][0] == '/price/FPT/quotes'
    report = json.loads(report_path.read_text())
    assert report['units_verified'] is False and report['finance_enabled'] is False
    assert report['samples'][-1]['has_next_page'] is True
    assert 'fixture-page' not in json.dumps(report)


def test_retired_provider_never_opens_live_connection_or_schedules_collection(monkeypatch):
    from pathlib import Path

    monkeypatch.setenv('DNSE_API_KEY', 'fixture-key')
    monkeypatch.setenv('DNSE_API_SECRET', 'fixture-secret')
    with pytest.raises(NotConfigured, match='HISTORICAL_SOURCE_RETIRED_USE_SSI'):
        DNSEReadOnly()
    workflows = Path(__file__).resolve().parents[1]/'.github/workflows'
    assert not list(workflows.glob('dnse-*.yml'))
