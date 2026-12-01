"""Daily SSI matched-trade archives and bounded per-symbol reads."""
from collections import Counter, OrderedDict
from datetime import date, datetime
import hashlib
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import time

import pyarrow as pa
import pyarrow.dataset as ds
import pyarrow.parquet as pq

from src.data_pipeline.parquet_history import confined
from src.data_pipeline.ssi_live_normalization import LOCAL, normalize_trade
from src.data_pipeline.ssi_live_store import atomic


BASE = Path('data/compact/ssi-trades/daily')
FORMAT = 'liquiditylab-ssi-daily-trades-v1'
SOURCE_SCOPE = 'SSI_EQUITY_MARKET'
RELEASE_PREFIX = 'monitor-web-seed-ssi-trades-'
REVISION = re.compile(r'\d{4}-[a-f0-9]{12}')
MARKET_TAG = re.compile(r'ssi-market-(\d{4}-\d{2}-\d{2})-(?:morning|afternoon)-(\d{20})-\d{1,24}-\d{1,8}')
SYMBOL = re.compile(r'[A-Z][A-Z0-9]{1,11}')
BOARDS = ('HOSE', 'HNX', 'UPCOM')
SOURCE_UNITS = {'trade_status': 'UNVERIFIED'}
SCHEMA = pa.schema([('id',pa.string()),('symbol',pa.string()),('exchange',pa.string()),
    ('time',pa.string()),('received_at',pa.string()),('price',pa.string()),('qty',pa.int64()),
    ('side',pa.string()),('cumulative',pa.int64())])


def sha_file(path):
    with path.open('rb') as handle:
        return hashlib.file_digest(handle,'sha256').hexdigest()


def revision_for(tags):
    return f'{len(tags):04d}-'+hashlib.sha256('\n'.join(tags).encode()).hexdigest()[:12]


def build_day(root, day, tags, checkpoints):
    root=Path(root).resolve()
    tags=sorted(set(tags))
    if date.fromisoformat(day).isoformat()!=day or not tags or any(
        not (match:=MARKET_TAG.fullmatch(tag)) or match[1]!=day for tag in tags
    ):
        raise ValueError('SSI_DAILY_TRADE_SOURCE_SCOPE')
    revision=revision_for(tags)
    folder=confined(root,(BASE/day/revision).as_posix())
    if folder.exists():
        metadata=read_manifest(folder,day,revision)
        if [s['tag'] for s in metadata['segments']]!=tags:raise ValueError('SSI_DAILY_TRADE_REVISION_CONFLICT')
        return folder,metadata
    folder.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(prefix='trade-day-',dir=folder.parent) as temporary:
        staged=Path(temporary)/revision
        staged.mkdir()
        parquet=staged/'trades.parquet'
        catalog={}
        counts=Counter()
        segments=[]
        run_ids=set()
        with pq.ParquetWriter(parquet,SCHEMA,compression='zstd',compression_level=6) as writer:
            for tag in tags:
                files,proof=checkpoints.restore(tag,max_bytes=136*1024*1024)
                manifest=json.loads(files['run/manifest.json'])
                run=manifest['run_id']
                if (manifest.get('capture_scope')!=SOURCE_SCOPE or manifest['day']!=day or run in run_ids
                    or not re.fullmatch(r'[a-f0-9]{32}',run) or set(manifest['exchanges'])!=set(manifest['symbols'])
                    or any(not SYMBOL.fullmatch(s) or board not in BOARDS for s,board in manifest['exchanges'].items())):
                    raise ValueError('SSI_DAILY_TRADE_CAPTURE_SCOPE')
                run_ids.add(run)
                catalog.update(manifest['exchanges'])
                records,rejected=write_segment(writer,files,manifest,day,counts)
                if records+rejected!=sum(proof['trade_counts'].values()):
                    raise ValueError('SSI_DAILY_TRADE_COUNT_MISMATCH')
                segments.append(dict(tag=tag,run_id=run,from_receive=manifest['created_at'],
                    through_receive=manifest['closed_at'],records=records,rejected=rejected))
                del files
        records=sum(counts.values())
        if pq.ParquetFile(parquet).metadata.num_rows!=records:raise ValueError('SSI_DAILY_TRADE_PARQUET_COUNT')
        metadata=dict(format=FORMAT,day=day,revision=revision,records=records,segments=segments,
            catalog=dict(sorted(catalog.items())),counts=dict(sorted(counts.items())),
            parquet_bytes=parquet.stat().st_size,parquet_sha256=sha_file(parquet),
            coverage='CAPTURED_SSI_RECORDS_ONLY')
        atomic(staged/'trade-manifest.json',metadata)
        staged.rename(folder)
    return folder,metadata


def write_segment(writer,files,manifest,day,counts):
    records=rejected=0
    for part in manifest['files']:
        source=pq.ParquetFile(pa.BufferReader(files['run/'+part['path']]))
        for batch in source.iter_batches(batch_size=1024,columns=['record_json','kind'],use_threads=False):
            rows=[]
            for entry in batch.to_pylist():
                if entry['kind']!='TRADE':continue
                raw=json.loads(entry['record_json'])
                symbol=raw['symbol']
                if raw.get('exchange')!=manifest['exchanges'].get(symbol) or raw['payload']['s']!=symbol:
                    raise ValueError('SSI_DAILY_TRADE_RECORD_SCOPE')
                identity=hashlib.sha256((manifest['run_id']+':'+str(raw['ordinal'])).encode()).hexdigest()
                try:
                    trade=normalize_trade(raw,SOURCE_UNITS,identity)
                    source_time=datetime.fromisoformat(trade['source_time'])
                    if source_time.astimezone(LOCAL).date().isoformat()!=day:
                        raise ValueError('SSI_DAILY_TRADE_SOURCE_TIME')
                except (ValueError,KeyError,TypeError):
                    rejected+=1
                    continue
                rows.append(dict(id=identity,symbol=symbol,exchange=raw['exchange'],
                    time=source_time.isoformat(timespec='microseconds'),received_at=trade['received_at'],
                    price=trade['price'],qty=trade['qty'],side=trade['side'],cumulative=trade['cumulative']))
                records+=1
                counts[symbol]+=1
            if rows:writer.write_table(pa.Table.from_pylist(rows,schema=SCHEMA))
    return records,rejected


def read_manifest(folder,day,revision):
    path=folder/'trade-manifest.json'
    parquet=folder/'trades.parquet'
    manifest=json.loads(path.read_bytes())
    if (path.is_symlink() or parquet.is_symlink() or manifest.get('format')!=FORMAT
        or manifest.get('day')!=day or manifest.get('revision')!=revision
        or parquet.stat().st_size!=manifest['parquet_bytes'] or sha_file(parquet)!=manifest['parquet_sha256']):
        raise ValueError('SSI_DAILY_TRADE_ARCHIVE_CHANGED')
    return manifest


class SSITradeHistory:
    def __init__(self,root,*,discover=None,restore=None):
        self.root=Path(root).resolve()
        self.discover,self.restore=discover,restore
        self.cached=OrderedDict()
        self.tags=OrderedDict()

    def close(self):
        for temporary,_,_ in self.cached.values():temporary.cleanup()
        self.cached.clear()

    def folder(self,day):
        if self.discover and self.restore:
            now=time.monotonic()
            revision,checked=self.tags.get(day,(None,float('-inf')))
            if now-checked>=120:
                prefix=RELEASE_PREFIX+day+'-'
                revisions=[tag[len(prefix):] for tag in self.discover(day)
                           if tag.startswith(prefix) and REVISION.fullmatch(tag[len(prefix):])]
                revision=max(revisions,default=revision)
                self.tags[day]=(revision,now)
                self.tags.move_to_end(day)
                if len(self.tags)>16:self.tags.popitem(last=False)
            if revision is not None:
                key=(day,revision)
                if key not in self.cached:
                    if len(self.cached)>=2:self.cached.popitem(last=False)[1][0].cleanup()
                    temporary=TemporaryDirectory(prefix='ssi-trade-day-',dir=self.root)
                    try:
                        self.restore(Path(temporary.name),RELEASE_PREFIX+day+'-'+revision)
                        folder=Path(temporary.name)/BASE/day/revision
                        manifest=read_manifest(folder,day,revision)
                    except Exception:
                        temporary.cleanup()
                        raise
                    self.cached[key]=(temporary,folder,manifest)
                self.cached.move_to_end(key)
                return self.cached[key][1:]
        base=confined(self.root,(BASE/day).as_posix())
        folders=sorted((p for p in base.iterdir() if p.is_dir() and not p.is_symlink() and REVISION.fullmatch(p.name)),
                       reverse=True) if base.is_dir() else []
        if folders:return folders[0],read_manifest(folders[0],day,folders[0].name)
        return None

    def read(self,symbol,day):
        if not SYMBOL.fullmatch(symbol) or date.fromisoformat(day).isoformat()!=day:
            raise ValueError('SSI_DAILY_TRADE_QUERY')
        archived=self.folder(day)
        if not archived:return None
        folder,manifest=archived
        if symbol not in manifest['catalog']:return None
        rows=[]
        count=manifest['counts'].get(symbol,0)
        if count>200000:raise ValueError('SSI_DAILY_TRADE_WEB_ROW_LIMIT')
        if count:
            scanner=ds.dataset(folder/'trades.parquet',format='parquet').scanner(
                filter=ds.field('symbol')==symbol,columns=['id','time','received_at','price','qty','side','cumulative'],
                batch_size=1024,batch_readahead=0,fragment_readahead=0,use_threads=False)
            for batch in scanner.to_batches():rows.extend(batch.to_pylist())
        if len(rows)!=count:raise ValueError('SSI_DAILY_TRADE_SYMBOL_COUNT_MISMATCH')
        rows.sort(key=lambda row:(row['time'],row['received_at'],row['id']))
        segments=manifest['segments']
        return dict(format=FORMAT,provider='ssi',state='AVAILABLE' if rows else 'NO_MATCH_RECORDS',
            symbol=symbol,day=day,exchange=manifest['catalog'][symbol],price_unit='SSI_SOURCE_PRICE',
            volume_unit='SSI_SOURCE_QUANTITY',unit_status='UNVERIFIED_SSI_TRADE',trades=rows,
            quality=dict(coverage=manifest['coverage'],segments=len(segments),
                from_receive=min(s['from_receive'] for s in segments),through_receive=max(s['through_receive'] for s in segments)))
