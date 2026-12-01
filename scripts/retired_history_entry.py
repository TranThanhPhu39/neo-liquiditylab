"""Keep old CLI invocations from starting a retired source collector."""
import json


def main():
    print(json.dumps({
        'state': 'HISTORICAL_SOURCE_RETIRED_USE_SSI',
        'collector': 'scripts.collect_ssi_live',
        'workflow': '.github/workflows/ssi-realtime.yml',
    }), flush=True)
    return 1
