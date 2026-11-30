"""GitHub SSI session worker: bounded windows, truthful outcomes, encrypted Parquet."""
import argparse
import asyncio
import base64
from collections import Counter
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import signal
import socket
import ssl
import threading
import time
from zoneinfo import ZoneInfo

from config.settings import ROOT
from src.data_pipeline.ssi_market_archive import SSIMarketArchive
from src.data_pipeline.ssi_live_store import atomic
from src.data_providers.base import ProviderError
from src.data_providers.ssi_readonly import SSIReadOnly
from src.data_providers.ssi_stream import collect, requests
from src.monitoring.ssi_live import SSILive
from scripts.ssi_checkpoint import SSICheckpoints
from src.monitoring.web_relay import RelayPublisher
from src.data_pipeline.ssi_contract_bundle import install_contract_bundle

REPOSITORY='TranThanhPhu39/neo-liquiditylab'
LOCAL=ZoneInfo('Asia/Ho_Chi_Minh')


def policy(root=ROOT):
    p=json.loads((Path(root)/'config/ssi_github_schedule.json').read_bytes())
    if p['repository']!=REPOSITORY or p['symbols']!=['ACB','FPT','HPG'] or p['checkpoint_seconds']!=900:
        raise ValueError('SSI_INVALID_CLOUD_POLICY')
    return p


def plan(now,session,p):
    if now.tzinfo is None:raise ValueError('SSI_AWARE_CLOCK_REQUIRED')
    now=now.astimezone(LOCAL);day=now.date().isoformat()
    if session not in p['sessions']:raise ValueError('SSI_UNKNOWN_SESSION')
    windows=p['sessions'][session]
    at=lambda key:datetime.fromisoformat(day+'T'+windows[key]+':00').replace(tzinfo=LOCAL)
    return dict(day=day,session=session,capture_from=at('capture_from').isoformat(),coverage_from=at('coverage_from').isoformat(),
        close=at('close').isoformat(),closed=now>=at('close'),late=now>at('coverage_from'),
        non_trading_date=now.weekday()>=5 or day in p.get('excluded_dates',[]))


def network_probe():
    rows=[]
    for host in ('api.ssi.com.vn','stream.ssi.com.vn'):
        try:
            socket.getaddrinfo(host,443,type=socket.SOCK_STREAM)
            with socket.create_connection((host,443),timeout=10) as tcp:
                with ssl.create_default_context().wrap_socket(tcp,server_hostname=host) as tls:
                    rows.append(dict(host=host,dns=True,tcp=True,tls=True,tls_version=tls.version()))
        except Exception as error:rows.append(dict(host=host,state='FAILED',error_code=type(error).__name__))
    return dict(state='NETWORK_PREFLIGHT_PASSED' if all(r.get('tls') for r in rows) else 'FAILED_NETWORK_PREFLIGHT',hosts=rows,
                credentials_used=False,market_data_access_proven=False)


def market_probe(seconds, symbols):
    client = SSIReadOnly()
    catalog = client.stock_catalog()
    state, quotes, trades, acknowledgements = {}, Counter(), Counter(), Counter()
    quote_symbols, trade_symbols = set(), set()

    def receive(row):
        if row['kind'] == 'QUOTE':
            quotes[row['exchange']] += 1
            quote_symbols.add(row['symbol'])
        elif row['kind'] == 'TRADE':
            trades[row['exchange']] += 1
            trade_symbols.add(row['symbol'])

    def telemetry(name, info):
        if name == 'CONNECTED_WAITING_DATA':
            state['connected'] = True
        if name == 'SUBSCRIPTION_ACK':
            acknowledgements[info['status']] += 1
        if name in ('DISCONNECTED','FAILED'):
            state['stream_error'] = info.get('reason')

    asyncio.run(collect(client,symbols,seconds,threading.Event(),receive,telemetry,catalog=catalog))
    required = len(requests(symbols,market=True))
    catalog_counts = Counter(catalog.values())
    subscribed = state.get('connected') and acknowledgements['ok'] >= required and not state.get('stream_error')
    observed = all(quotes[board] and trades[board] for board in catalog_counts)
    probe_state = 'MARKET_PROBE_FAILED'
    if subscribed:
        probe_state = 'MARKET_PROBE_ALL_BOARDS_OBSERVED' if observed else 'MARKET_PROBE_PARTIAL_OBSERVATIONS'
    return dict(state=probe_state, catalog=dict(catalog_counts), quotes=dict(quotes), trades=dict(trades),
                symbols_with_quotes=dict(Counter(catalog[symbol] for symbol in quote_symbols)),
                symbols_with_trades=dict(Counter(catalog[symbol] for symbol in trade_symbols)),
                subscription_acks=dict(acknowledgements), subscriptions_requested=required,
                recorded_or_published=False,
                market_coverage_verified=False, **state)


def outcome(status,window,interrupted=False):
    if interrupted:return 'FAILED_INTERRUPTED'
    if status['state']=='FAILED':return 'FAILED_SSI_COLLECTION'
    if not status['quotes'] or not status['trades']:return 'FAILED_NO_COMPLETE_MARKET_DATA_PROOF'
    if any(status['quote_counts'].get(s,0)==0 for s in ('ACB','FPT','HPG')):return 'FAILED_INCOMPLETE_SYMBOLS'
    if status['rejected']:return 'FAILED_DATA_QUARANTINE'
    late=window and (window['late'] or not status.get('first_connected_at') or
        datetime.fromisoformat(status['first_connected_at'])>datetime.fromisoformat(window['coverage_from']))
    if late:return 'PARTIAL_LATE_START'
    if status['gaps']:return 'PARTIAL_CONNECTION_GAPS'
    return 'COLLECTED_ENCRYPTED_AND_RESTORE_VERIFIED' if window else 'SMOKE_ENCRYPTED_AND_RESTORE_VERIFIED'


def run(mode='smoke',session='morning',seconds=60,*,root=ROOT):
    root=Path(root).resolve();report=root/'report/github/ssi_realtime_result.json';report.parent.mkdir(parents=True,exist_ok=True)
    if os.getenv('GITHUB_REPOSITORY')!=REPOSITORY or os.getenv('GITHUB_REF')!='refs/heads/main':
        raise ValueError('SSI_UNEXPECTED_REPOSITORY_OR_REF')
    if mode=='network':
        result=network_probe();atomic(report,result);print(json.dumps(result),flush=True);return result
    if mode=='market-probe':
        if type(seconds) is not int or not 10<=seconds<=120:raise ValueError('SSI_INVALID_SMOKE_DURATION')
        result=market_probe(seconds,policy(root)['symbols']);atomic(report,result);return result
    if mode not in ('smoke','collect'):raise ValueError('SSI_UNKNOWN_MODE')
    if os.getenv('SSI_REALTIME_STORAGE_APPROVED')!='true':raise ValueError('SSI_ENCRYPTED_STORAGE_APPROVAL_REQUIRED')
    if mode=='collect' and os.getenv('SSI_REALTIME_ENABLED')!='true':raise ValueError('SSI_SCHEDULE_NOT_ENABLED')
    if not all(os.getenv(k) for k in ('SSI_API_KEY','SSI_API_SECRET','LIQUIDITYLAB_STATE_KEY')):
        raise ValueError('SSI_REQUIRED_SECRETS_MISSING')
    key=base64.b64decode(os.environ['LIQUIDITYLAB_STATE_KEY'],validate=True)
    if len(key)!=32:raise ValueError('SSI_STATE_KEY_REQUIRES_32_BYTES')
    p=policy(root);window=None
    install_contract_bundle(root,os.getenv('SSI_UNIT_CONTRACT_BUNDLE'))
    if mode=='collect':
        if os.getenv('GITHUB_EVENT_NAME')=='schedule':
            session=p['schedule_utc'].get(os.getenv('SSI_SCHEDULE_CRON'))
        window=plan(datetime.now(LOCAL),session,p)
        expected=os.getenv('SSI_COLLECTION_DATE')
        if expected and expected!=window['day']:
            result=dict(state='FAILED_EXPECTED_COLLECTION_DATE_MISMATCH',intended_date=expected,plan=window,realtime_recovered=False)
            atomic(report,result);return result
        if window['non_trading_date']:
            result=dict(state='NOT_SCHEDULED_NON_TRADING_DATE',plan=window);atomic(report,result);return result
        if window['closed']:
            result=dict(state='FAILED_SESSION_WINDOW_ALREADY_CLOSED',plan=window,realtime_recovered=False);atomic(report,result);return result
        start=datetime.fromisoformat(window['capture_from'])
        if (start-datetime.now(LOCAL)).total_seconds()>p.get('guard_lead_minutes',35)*60:
            result=dict(state='FAILED_BEFORE_SESSION_START_WINDOW',plan=window,realtime_recovered=False)
            atomic(report,result);return result
        last_wait_log=0
        while datetime.now(LOCAL)<start:
            if time.monotonic()-last_wait_log>=60:
                waiting=dict(state='WAITING_CAPTURE_START',plan=window,heartbeat_at_utc=datetime.now(timezone.utc).isoformat(),
                             worker_start_verified=False,market_coverage_verified=False)
                atomic(report,waiting);print(json.dumps(waiting),flush=True);last_wait_log=time.monotonic()
            time.sleep(min(5,max(0,(start-datetime.now(LOCAL)).total_seconds())))
        window=plan(datetime.now(LOCAL),session,p)
        seconds=max(0,int((datetime.fromisoformat(window['close'])-datetime.now(LOCAL)).total_seconds()))
        if seconds<10:
            result=dict(state='FAILED_SESSION_WINDOW_ALREADY_CLOSED',plan=window);atomic(report,result);return result
    elif type(seconds) is not int or not 10<=seconds<=120:raise ValueError('SSI_INVALID_SMOKE_DURATION')
    market = None
    market_result = dict(state='NOT_REQUESTED', archives=[], errors=[])
    if mode == 'collect' and p.get('capture_market'):
        try:
            catalog = SSIReadOnly().stock_catalog()
            if any(catalog.get(symbol) != 'HOSE' for symbol in p['symbols']):
                raise ProviderError('SSI_WATCH_SYMBOLS_MISSING_FROM_MARKET_CATALOG')
            market = SSIMarketArchive(root,catalog,segment_seconds=p['checkpoint_seconds'])
            market_result['state'] = 'CAPTURING'
        except ProviderError as error:
            market_result.update(state='CATALOG_UNAVAILABLE', errors=[str(error)])

    async def collect_both(client,symbols,duration,stop,receive,on_state):
        def archive_and_relay(row):
            if row['kind'] in ('QUOTE','TRADE'):
                try:
                    market.receive(row)
                except (OSError,ValueError) as error:
                    market_result['errors'].append(type(error).__name__)
                    raise
                if row['symbol'] not in symbols:
                    return
            receive(row)
        def update_state(name, info):
            if name == 'TICK':
                market.tick()
            on_state(name, info)
        await collect(client,symbols,duration,stop,archive_and_relay,update_state,catalog=market.catalog)

    service=SSILive(root,collector=collect_both if market else collect);store=SSICheckpoints(REPOSITORY,key)
    run_id=os.environ['GITHUB_RUN_ID'];attempt=os.getenv('GITHUB_RUN_ATTEMPT','1');stopped=False;checkpoints=[];storage_errors=[]
    def terminate(*args):
        nonlocal stopped
        stopped=True;service.stop()
    if __import__('threading').current_thread() is __import__('threading').main_thread():
        signal.signal(signal.SIGTERM,terminate);signal.signal(signal.SIGINT,terminate)
    relay=None
    relay_url=os.getenv('SSI_MONITOR_URL');relay_token=os.getenv('SSI_MONITOR_INGEST_TOKEN')
    if relay_url or relay_token:
        if not relay_url or not relay_token:raise ValueError('SSI_MONITOR_RELAY_CONFIGURATION_INCOMPLETE')
        relay=RelayPublisher(service,relay_url,relay_token)
    if window:
        seconds=int((datetime.fromisoformat(window['close'])-datetime.now(LOCAL)).total_seconds())
        if seconds<10:
            result=dict(state='FAILED_SESSION_WINDOW_ALREADY_CLOSED',plan=window,realtime_recovered=False)
            atomic(report,result);return result
    service.start(p['symbols'],seconds)
    if relay:relay.start()
    result=dict(state='COLLECTING',mode=mode,session=session,plan=window,realtime_backfill_available=False,
        capture_run_id=service.journal.run_id,checkpoint_seconds=p['checkpoint_seconds'],market_capture=market_result)

    failed_segments = []

    def publish_market(*, final=False):
        if not market:
            return
        pending = failed_segments.copy()
        failed_segments.clear()
        while (segment := market.take_sealed(final=final)) is not None:
            pending.append(segment)
        for segment in pending:
            try:
                saved = store.publish(segment,session,run_id,attempt,final=True)
                proof = saved['verification']
                market_result['archives'].append(dict(tag=saved['tag'], records=proof['records'],
                    segment=segment.journal.manifest['segment'], verification=proof['state']))
            except Exception as error:
                failed_segments.append(segment)
                market_result['errors'].append(type(error).__name__)
        market_result.update(market.status(), unpublished_segments=len(failed_segments))
    next_checkpoint=time.monotonic()+p['checkpoint_seconds'];last_log=0
    next_market_publish=time.monotonic()+60
    atomic(report,result)
    while service.thread.is_alive():
        service.thread.join(timeout=1)
        if stopped:service.stop()
        if time.monotonic()-last_log>=60:
            s=service.status()
            if market:
                market_result.update(market.status(), unpublished_segments=len(failed_segments))
            result.update(capture=s,heartbeat_at_utc=datetime.now(timezone.utc).isoformat(),
                          worker_start_verified=bool(s.get('first_connected_at')),market_coverage_verified=False)
            atomic(report,result)
            heartbeat = {k:s[k] for k in ('state','quotes','trades','gaps','rejected','persisted_records','first_connected_at','connection_health')}
            print(json.dumps(dict(heartbeat, market_capture=market_result)),flush=True)
            last_log=time.monotonic()
        if time.monotonic()>=next_checkpoint:
            try:checkpoints.append(store.publish(service,session,run_id,attempt))
            except Exception as error:storage_errors.append(type(error).__name__)
            next_checkpoint=time.monotonic()+p['checkpoint_seconds']
        if market and time.monotonic()>=next_market_publish:
            publish_market()
            next_market_publish=time.monotonic()+60
    status=service.status();result.update(state=outcome(status,window,stopped),capture=status,checkpoint_errors=storage_errors)
    if relay:
        relay_result=relay.close();result['web_relay']=relay_result
        if relay_result['pending']:
            result['collection_state']=result['state'];result['state']='PARTIAL_WEB_RELAY_FAILED'
    try:
        final=store.publish(service,session,run_id,attempt,final=True)
        result.update(final_checkpoint=final,temporary_checkpoints_superseded=len(checkpoints))
    except Exception as error:result.update(state='FAILED_ENCRYPTED_STORAGE',error_code=type(error).__name__)
    if market:
        publish_market(final=True)
        boards = market_result['boards']
        market_result.update(stream_gaps=status['gaps'], market_coverage_verified=False)
        if failed_segments or not all(row['quotes'] and row['trades'] for row in boards.values()):
            market_result['state'] = 'PARTIAL_MARKET_CAPTURE'
        else:
            market_result['state'] = 'SEGMENTS_STORED_ALL_BOARDS_OBSERVED'
    if market_result['state'] in ('CATALOG_UNAVAILABLE','PARTIAL_MARKET_CAPTURE'):
        result['watch_capture_state']=result['state'];result['state']='PARTIAL_MARKET_CAPTURE'
    atomic(report,result)
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode',choices=['network','smoke','collect','market-probe'],default='smoke')
    parser.add_argument('--session',choices=['morning','afternoon'],default='morning')
    parser.add_argument('--seconds',type=int,default=60);a=parser.parse_args()
    try:r=run(a.mode,a.session,a.seconds)
    except Exception as error:
        message=str(error)
        import re
        r=dict(state='FAILED_SSI_CLOUD_WORKER',error_code=message if re.fullmatch('[A-Z0-9_]{1,90}',message) else type(error).__name__)
        path=ROOT/'report/github/ssi_realtime_result.json';path.parent.mkdir(parents=True,exist_ok=True);atomic(path,r)
    print(json.dumps(r),flush=True)
    return 0 if r['state'] in ('NETWORK_PREFLIGHT_PASSED','MARKET_PROBE_ALL_BOARDS_OBSERVED','NOT_SCHEDULED_NON_TRADING_DATE','COLLECTED_ENCRYPTED_AND_RESTORE_VERIFIED','SMOKE_ENCRYPTED_AND_RESTORE_VERIFIED') else 1


if __name__=='__main__':raise SystemExit(main())
