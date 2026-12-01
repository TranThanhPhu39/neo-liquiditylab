"""Serve recent SSI market checkpoints without mixing them with the live relay."""
from collections import OrderedDict
from datetime import date
import hashlib
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import time

from scripts.github_api import repository_path
from scripts.restore_ssi_checkpoint import install
from src.data_pipeline.ssi_live_normalization import normalize_quote, normalize_trade, serial
from src.data_pipeline.ssi_live_store import iter_records


TAG = re.compile(r'ssi-market-(\d{4}-\d{2}-\d{2})-(?:morning|afternoon)-(\d{20})-\d{1,24}-\d{1,8}')
SYMBOL = re.compile(r'[A-Z][A-Z0-9]{1,11}')
SOURCE_UNITS = dict(status='UNVERIFIED', symbols=[], hash='SSI_SOURCE_UNITS', quote_semantics='UNKNOWN')
RECENT_SEGMENTS = 3
WINDOW = 2000


class SSIMarketReplay:
    def __init__(self, root, checkpoints):
        self.root = Path(root).resolve()
        self.checkpoints = checkpoints
        self.cache = OrderedDict()
        self.tags_by_day = OrderedDict()

    def close(self):
        while self.cache:
            _, (temporary, _, _) = self.cache.popitem()
            temporary.cleanup()

    def recent(self, day, *, refresh=False):
        now = time.monotonic()
        tags, checked_at = self.tags_by_day.get(day, ([], float('-inf')))
        if now - checked_at >= (10 if refresh else 45):
            api = self.checkpoints.api
            try:
                found = api.market_tags(day)
            except (OSError, RuntimeError, ValueError):
                route = repository_path(self.checkpoints.repository) + '/releases?per_page=100'
                found = [r['tag_name'] for r in api.request('GET', route)]
            tags = set(tags).union(found)
            prefix = 'ssi-market-' + day + '-'
            # Session names do not sort by clock; the timestamp does.
            tags = sorted((tag for tag in tags if tag.startswith(prefix) and TAG.fullmatch(tag)),
                          key=lambda tag: TAG.fullmatch(tag)[2], reverse=True)[:RECENT_SEGMENTS]
            self.tags_by_day[day] = (tags, now)
            self.tags_by_day.move_to_end(day)
            if len(self.tags_by_day) > 6:
                self.tags_by_day.popitem(last=False)
        return tags

    def open(self, tag):
        if tag in self.cache:
            self.cache.move_to_end(tag)
            return self.cache[tag][1:]
        while len(self.cache) >= RECENT_SEGMENTS:
            _, (temporary, _, _) = self.cache.popitem(last=False)
            temporary.cleanup()
        files, _ = self.checkpoints.restore(tag, max_bytes=136 * 1024 * 1024)
        manifest = json.loads(files['run/manifest.json'])
        if (manifest.get('capture_scope') != 'SSI_EQUITY_MARKET' or manifest['day'] != TAG.fullmatch(tag)[1]
                or not isinstance(manifest.get('exchanges'), dict) or set(manifest['exchanges']) != set(manifest['symbols'])
                or len(manifest['symbols']) > 3000
                or any(not SYMBOL.fullmatch(s) or b not in ('HOSE', 'HNX', 'UPCOM') for s, b in manifest['exchanges'].items())):
            raise ValueError('SSI_MARKET_CHECKPOINT_SCOPE')
        temporary = TemporaryDirectory(prefix='ssi-market-replay-', dir=self.root)
        try:
            folder = Path(install(files, root=Path(temporary.name)))
        except Exception:
            temporary.cleanup()
            raise
        self.cache[tag] = (temporary, folder, manifest)
        return folder, manifest

    def view(self, day, symbol='', *, segment='', start=None, refresh=False):
        if date.fromisoformat(day).isoformat() != day or symbol and not SYMBOL.fullmatch(symbol):
            raise ValueError('SSI_MARKET_QUERY_INVALID')
        if start is not None and (not segment or not symbol or not 0 <= start <= 2_000_000):
            raise ValueError('SSI_MARKET_START_INVALID')
        tags = self.recent(day, refresh=refresh)
        if segment:
            if segment not in tags and (segment not in self.cache or self.cache[segment][2]['day'] != day):
                raise ValueError('SSI_MARKET_SEGMENT_UNAVAILABLE')
            tags = [segment]
        if not tags:
            return dict(day=day, symbol=symbol, frames=[], catalog=[], market_state='NO_CHECKPOINT')
        folder, manifest = self.open(tags[0])
        selected = tags[0]
        if symbol in manifest['exchanges']:
            for tag in tags[1:]:
                if manifest['quote_counts'].get(symbol, 0):
                    break
                candidate, other = self.open(tag)
                if other['quote_counts'].get(symbol, 0):
                    selected, folder, manifest = tag, candidate, other
        market_catalog = [dict(symbol=code, exchange=exchange, quotes=manifest['quote_counts'].get(code, 0))
                          for code, exchange in sorted(manifest['exchanges'].items())]
        result = dict(day=day, symbol=symbol, segment=selected, closed_at=manifest['closed_at'],
                      market_symbols=len(market_catalog), catalog=market_catalog, frames=[])
        if not symbol:
            return result
        if symbol not in manifest['exchanges']:
            return dict(result, market_state='SYMBOL_NOT_LISTED')
        total = manifest['quote_counts'].get(symbol, 0)
        if not total:
            return dict(result, market_state='NO_QUOTES')
        first = start if start is not None else max(0, total - WINDOW)
        run_id = manifest['run_id']

        def identity(row):
            return hashlib.sha256((run_id + ':' + str(row['ordinal'])).encode()).hexdigest()

        frames = []
        for row in iter_records(folder, symbol, 'QUOTE', start=first, limit=WINDOW):
            record_id = identity(row)
            normalized, levels = normalize_quote(row, SOURCE_UNITS, record_id)
            received = row['received_at']
            frames.append(dict(id=record_id, index=row['quote_index'], time=received, received_at=received,
                source_time=normalized['source_timestamp'], session=normalized['market_session'], connection=row.get('connection'),
                quality=normalized['data_quality_status'], units=normalized['unit_verification_status'],
                issues=normalized['issues'], bids=levels['bids'], asks=levels['asks'],
                features=dict(eligible=False, detector_state='INHIBITED', reason='UNVERIFIED_UNITS')))
        trades = []
        if frames:
            for row in iter_records(folder, symbol, 'TRADE', limit=10000, begin=frames[0]['time'], end=frames[-1]['time']):
                try:
                    trade = normalize_trade(row, SOURCE_UNITS, identity(row))
                except (ValueError, KeyError, TypeError):
                    continue
                trades.append(dict(trade, capture_ordinal=row['ordinal']))
        return serial(dict(result, market_state='CHECKPOINT', run_id=run_id, frames=frames, trades=trades,
            exchange=manifest['exchanges'][symbol], total=total, reset=True, unit_status='UNVERIFIED',
            dataset_id=hashlib.sha256(('ssi-market|' + run_id + '|' + symbol).encode()).hexdigest(),
            clock_policy=manifest['clock_policy'], price_unit='SSI_SOURCE_PRICE', volume_unit='SSI_SOURCE_QUANTITY'))
