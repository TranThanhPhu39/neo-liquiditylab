from datetime import datetime
import json
from pathlib import Path

import pytest

from scripts import scheduled_cloud_guard as module


class API:
    def __init__(self, enabled=True):
        self.enabled = enabled
        self.calls = []
        self.posts = []

    def request(self, method, path, payload=None):
        self.calls.append((method, path))
        if method == 'POST':
            self.posts.append((path, payload))
            return None
        if '/variables/' in path:
            return {'value': 'true' if self.enabled else 'false'}
        return {'workflow_runs': []}


@pytest.fixture
def root(tmp_path):
    (tmp_path / 'config').mkdir()
    source = Path(__file__).resolve().parents[1] / 'config/ssi_github_schedule.json'
    (tmp_path / 'config/ssi_github_schedule.json').write_bytes(source.read_bytes())
    return tmp_path


@pytest.mark.parametrize(('time', 'session'), [('08:22', 'morning'), ('12:25', 'afternoon')])
def test_guard_dispatches_only_ssi_for_each_session(root, time, session):
    api = API()
    now = datetime.fromisoformat(f'2026-11-30T{time}:00+07:00')
    result = module.run(root, now, api)
    assert set(result['providers']) == {'ssi'}
    [(path, payload)] = api.posts
    assert path.endswith('/ssi-realtime.yml/dispatches')
    assert payload['inputs']['session'] == session
    assert payload['inputs']['collection_date'] == '2026-11-30'
    assert json.loads((root/'report/automation/cloud_dispatch_status.json').read_bytes()) == result


def test_holiday_skips_before_network(root):
    api = API()
    now = datetime.fromisoformat('2026-11-24T08:52:00+07:00')
    assert module.run(root, now, api)['state'] == 'NON_TRADING_DATE'
    assert api.calls == []


def test_disabled_collector_does_not_dispatch(root):
    api = API(enabled=False)
    now = datetime.fromisoformat('2026-11-30T08:22:00+07:00')
    assert module.run(root, now, api)['providers']['ssi']['state'] == 'COLLECTION_DISABLED'
    assert not api.posts


def test_failure_is_saved_for_operator(root):
    class FailingAPI(API):
        def request(self, *args, **kwargs):
            raise RuntimeError('TEST_SSI_UNAVAILABLE')

    now = datetime.fromisoformat('2026-11-30T08:22:00+07:00')
    result = module.run(root, now, FailingAPI())
    assert result['state'] == 'FAILED_RESUMABLE'
    assert result['providers']['ssi']['error_code'] == 'TEST_SSI_UNAVAILABLE'
