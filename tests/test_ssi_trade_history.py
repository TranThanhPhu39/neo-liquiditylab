import json
from io import BytesIO
from types import SimpleNamespace
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

import pyarrow as pa
import pyarrow.parquet as pq

from src.data_pipeline.ssi_trade_history import SSITradeHistory, build_day
from src.monitoring.public_releases import PublicReleases


def test_public_trade_discovery_searches_release_title_and_filters_exact_tags(monkeypatch):
    releases=PublicReleases('owner/repo')
    tag='monitor-web-seed-ssi-trades-2026-11-30-0004-f768e01d81a1'

    def download(url,limit):
        assert parse_qs(urlsplit(url).query)['q']==['Encrypted SSI matched trades 2026-11-30']
        return (f'<a href="/owner/repo/releases/tag/{tag}"></a>'
                '<a href="/owner/repo/releases/tag/ssi-market-2026-11-30-other-release"></a>').encode()

    monkeypatch.setattr(releases,'download',download)
    assert releases.trade_history_tags('2026-11-30')==[tag]


def test_public_archive_refreshes_expired_signed_download(monkeypatch):
    releases=PublicReleases('owner/repo')
    url=releases.public+'/releases/download/monitor-web-seed-example/manifest.json'
    requests=[]

    def open_asset(request,timeout):
        requests.append(request.full_url)
        if len(requests)==1:
            raise HTTPError(request.full_url,618,'expired asset redirect',{},None)
        return BytesIO(b'archive')

    monkeypatch.setattr(releases._opener,'open',open_asset)
    assert releases.download(url,7)==b'archive'
    assert requests[0]==url and requests[1].startswith(url+'?fresh=')


def test_daily_ssi_archive_includes_all_boards_and_reads_one_symbol(tmp_path):
    day='2026-11-30'
    tag='ssi-market-2026-11-30-afternoon-20261130070849034700-46551836023-1'
    received='2026-11-30T07:08:49.900000+00:00'
    catalog={'VHM':'HOSE','SHS':'HNX','A32':'UPCOM','EMG':'UPCOM'}
    manifest=dict(day=day,run_id='b'*32,capture_scope='SSI_EQUITY_MARKET',exchanges=catalog,
                  symbols=list(catalog),created_at=received,closed_at='2026-11-30T07:24:00+00:00',
                  files=[{'path':'part-00000000.parquet'}])
    messages=[]
    for i,(symbol,board) in enumerate(catalog.items()):
        raw=dict(kind='TRADE',symbol=symbol,exchange=board,ordinal=i,received_at=received,
                 payload=dict(s=symbol,t='2026/11/30 14:08:49.500',p='58400',q=str(200+i),si='B'))
        if symbol=='EMG':raw['payload']['t']='2026/11/29 14:08:49.500'
        messages.append(dict(kind='TRADE',record_json=json.dumps(raw).encode()))
    sink=pa.BufferOutputStream()
    pq.write_table(pa.Table.from_pylist(messages),sink)
    files={'run/manifest.json':json.dumps(manifest).encode(),'run/part-00000000.parquet':sink.getvalue().to_pybytes()}
    fake=SimpleNamespace(restore=lambda tag,**kwargs:(files,dict(trade_counts={s:1 for s in catalog})))

    path,metadata=build_day(tmp_path,day,[tag],fake)
    assert metadata['records']==3 and metadata['segments'][0]['rejected']==1
    assert build_day(tmp_path,day,[tag],None)[0]==path
    reader=SSITradeHistory(tmp_path)
    for symbol,board in list(catalog.items())[:3]:
        packet=reader.read(symbol,day)
        assert packet['state']=='AVAILABLE' and packet['exchange']==board and len(packet['trades'])==1
        assert packet['trades'][0]['time']=='2026-11-30T07:08:49.500000+00:00'
        assert packet['trades'][0]['received_at']==received
    assert reader.read('EMG',day)['state']=='NO_MATCH_RECORDS'
    assert reader.read('XYZ',day) is None
