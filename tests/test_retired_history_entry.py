import json
import subprocess
import sys

import pytest

from config.settings import publication_secret_values


@pytest.mark.parametrize('module', [
    'scripts.collect_dnse_history',
    'scripts.collect_dnse_realtime',
    'scripts.probe_dnse_ws',
    'scripts.github_dnse_realtime',
    'scripts.scheduled_dnse_entry',
])
def test_legacy_collection_command_exits_and_points_to_ssi(module):
    result = subprocess.run([sys.executable, '-m', module], capture_output=True, text=True, timeout=20)
    assert result.returncode == 1
    assert json.loads(result.stdout) == {
        'state': 'HISTORICAL_SOURCE_RETIRED_USE_SSI',
        'collector': 'scripts.collect_ssi_live',
        'workflow': '.github/workflows/ssi-realtime.yml',
    }


def test_publication_protection_covers_old_broker_credentials_without_loading_them():
    assert publication_secret_values({
        'LEGACY_API_KEY': 'old-broker-fixture',
        'SSI_API_SECRET': 'current-broker-fixture',
        'PATH': '/bin',
        'vnstock_api': 'alias-fixture',
    }) == {'old-broker-fixture', 'current-broker-fixture', 'alias-fixture'}
