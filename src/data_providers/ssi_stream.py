"""Read-only SSI DATA stream. Credentials and control/private payloads never persist."""
import asyncio
from datetime import datetime, timezone
import json
import re
import ssl
import time

from src.data_providers.base import ProviderError
from src.data_providers.ssi_readonly import reject_constant
from src.data_providers.ssi_ws_probe import URL, connector

SYMBOLS=('ACB','FPT','HPG')
FIELDS={'quote':('s','t','bids','asks'), 'trade':('s','t','p','q','si','v'),
        'market':('s','b','t','f','ce','fl','ref')}


def requests(symbols, *, market=False):
    if not symbols or len(set(symbols))!=len(symbols) or any(s not in SYMBOLS for s in symbols):
        raise ValueError('SSI_LIVE_INVALID_SYMBOLS')
    # The SSI SDK uses @* to expand each exchange to its constituent stocks.
    topics = ([f'{kind}.{board}@*' for board in ('hose','hnx','upcom') for kind in ('quote','trade')]
              if market else [kind+'.'+symbol+'@tick' for symbol in symbols for kind in ('quote','trade')])
    topics.extend('market.'+symbol for symbol in symbols)
    return [dict(method='SUBSCRIBE',channel='DATA',topics=[topic]) for topic in topics]+[dict(method='SUBSCRIBE',channel='DATA',topics=['indexsummary.VNINDEX']),
                                                        dict(method='SUBSCRIBE',channel='DATA',topics=['market.hose']),
                                                        dict(method='SUBSCRIBE',channel='DATA',topics=['market.flag'])]


def public_record(frame,symbols,credentials=(),received_at=None):
    if frame.get('channel')=='TRADING':raise ProviderError('SSI_UNREQUESTED_PRIVATE_CHANNEL')
    if frame.get('channel')!='DATA' or not frame.get('topic'):return None
    topic=frame['topic']
    if not isinstance(topic,str):raise ProviderError('SSI_INVALID_TOPIC')
    kind=topic.split('.')[0]
    if kind not in FIELDS and kind!='indexsummary':raise ProviderError('SSI_UNREQUESTED_TOPIC')
    data=frame.get('data')
    if not isinstance(data,dict):raise ProviderError('SSI_INVALID_DATA_SCHEMA')
    # Board broadcasts may use a board-specific topic, including an uppercase
    # board suffix, rather than the literal subscription topic market.flag.
    # Route only known public board names; security topics remain fail-closed.
    board_topics={'market.hose':'HOSE','market.hnx':'HNX','market.upcom':'UPCOM',
                  'market.der':'DER','market.derivatives':'DERIVATIVES'}
    if kind=='market' and topic.lower() in board_topics:
        if data.get('s') not in (None,''):raise ProviderError('SSI_SYMBOL_SCOPE_MISMATCH')
        expected_board=board_topics[topic.lower()]
        if expected_board!='HOSE' and data.get('b')==expected_board:return None
        clean={k:data[k] for k in ('b','t','f') if k in data and type(data[k]) in (str,int,float,type(None))}
        if any(isinstance(v,str) and len(v)>128 for v in clean.values()):raise ProviderError('SSI_INVALID_SESSION_SCHEMA')
        if any(secret and secret in json.dumps(clean) for secret in credentials):raise ProviderError('SSI_AUTH_MATERIAL_IN_DATA')
        valid=(expected_board=='HOSE' and data.get('b')=='HOSE' and
               all(isinstance(clean.get(k),str) and 0<len(clean[k])<=64 for k in ('b','t','f')))
        return dict(kind='MARKET' if valid else 'SESSION_UNRESOLVED',symbol='',
                    topic='market.hose' if valid else topic,source_topic=topic,payload=clean,
                    **({} if valid else dict(reason='SSI_SESSION_METADATA_UNRESOLVED')),
                    received_at=received_at or datetime.now(timezone.utc).isoformat())
    if topic.lower()=='market.flag':
        # This topic broadcasts multiple boards. Keep only the requested HOSE scope.
        if data.get('b') in ('HNX','UPCOM','DER','DERIVATIVES'):return None
        if data.get('b')!='HOSE' or data.get('s') not in (None,''):
            raise ProviderError('SSI_TOPIC_SCOPE_MISMATCH')
        clean={k:data.get(k) for k in ('b','t','f')}
        if any(not isinstance(v,str) or not v or len(v)>64 for v in clean.values()):
            raise ProviderError('SSI_INVALID_SESSION_SCHEMA')
        encoded=json.dumps(clean)
        if any(secret and secret in encoded for secret in credentials):raise ProviderError('SSI_AUTH_MATERIAL_IN_DATA')
        return dict(kind='MARKET',symbol='',topic='market.flag',source_topic=topic,payload=clean,
                    received_at=received_at or datetime.now(timezone.utc).isoformat())
    if kind=='indexsummary':
        if topic!='indexsummary.VNINDEX' or data.get('s') not in ('VNINDEX','VNIND') or data.get('b')!='HOSE':
            raise ProviderError('SSI_TOPIC_SCOPE_MISMATCH')
        clean={k:data[k] for k in ('s','b','t','ss') if k in data}
        if any(not isinstance(v,str) or len(v)>64 for v in clean.values()):raise ProviderError('SSI_INVALID_SESSION_SCHEMA')
        encoded=json.dumps(clean)
        if any(secret and secret in encoded for secret in credentials):raise ProviderError('SSI_AUTH_MATERIAL_IN_DATA')
        return dict(kind='MARKET',symbol='',topic=topic,payload=dict(b=clean.get('b'),t=clean.get('t'),f=clean.get('ss'),index_symbol=clean.get('s')),
            received_at=received_at or datetime.now(timezone.utc).isoformat())
    symbol=data.get('s')
    if kind=='market' and topic.lower()=='market.hose' and symbol not in (None,'') and symbol not in symbols:
        return None  # subscribe to the board flag, not other securities' reference data
    # An explicitly subscribed market topic can carry board/session metadata
    # without a security symbol. Unknown status shapes are quarantined, not
    # mistaken for a quote/trade scope escape. Other securities still fail closed.
    if kind=='market' and topic in ['market.'+s for s in symbols]+['market.hose'] and symbol in (None,''):
        if data.get('b')!='HOSE' or not isinstance(data.get('f'),str) or not data.get('f'):
            clean={k:data[k] for k in ('b','t','f') if k in data and type(data[k]) in (str,int,float,type(None))}
            if any(isinstance(v,str) and len(v)>128 for v in clean.values()):raise ProviderError('SSI_INVALID_SESSION_SCHEMA')
            encoded=json.dumps(clean)
            if any(secret and secret in encoded for secret in credentials):raise ProviderError('SSI_AUTH_MATERIAL_IN_DATA')
            return dict(kind='SESSION_UNRESOLVED',symbol='',topic=topic,payload=clean,
                        reason='SSI_SESSION_METADATA_UNRESOLVED',received_at=received_at or datetime.now(timezone.utc).isoformat())
        # Empty symbol is equivalent to omitted symbol only for this board flag.
        symbol=None
    # Session flags are board-wide. Never keep other securities or private fields.
    flag=kind=='market' and symbol is None and data.get('b')=='HOSE' and isinstance(data.get('f'),str)
    if not flag and symbol not in symbols:raise ProviderError('SSI_SYMBOL_SCOPE_MISMATCH')
    topic_symbol=topic.split('.',1)[-1].split('@')[0]
    if topic_symbol not in symbols and not (flag and topic_symbol.upper()=='HOSE'):
        raise ProviderError('SSI_TOPIC_SCOPE_MISMATCH')
    clean={k:data[k] for k in FIELDS[kind] if k in data}
    if kind=='quote':
        for side in ('bids','asks'):
            levels=clean.get(side)
            if levels is not None and (not isinstance(levels,list) or len(levels)>10 or any(
                not isinstance(p,list) or len(p)!=2 or any(type(x) not in (str,int,float,type(None)) for x in p) for p in levels)):
                raise ProviderError('SSI_QUOTE_SCHEMA_INVALID')
    elif any(type(v) not in (str,int,float,type(None)) for v in clean.values()):
        raise ProviderError('SSI_DATA_SCHEMA_INVALID')
    encoded=json.dumps(clean,ensure_ascii=True)
    if any(secret and secret in encoded for secret in credentials):raise ProviderError('SSI_AUTH_MATERIAL_IN_DATA')
    return dict(kind=kind.upper(),symbol=symbol or '',topic=topic,payload=clean,
                received_at=received_at or datetime.now(timezone.utc).isoformat())


def market_record(frame, symbols, catalog, credentials=()):
    topic = frame.get('topic')
    if frame.get('channel') != 'DATA' or not isinstance(topic,str) or not topic.startswith(('quote.','trade.')):
        return public_record(frame, symbols, credentials)
    data = frame.get('data')
    if not isinstance(data,dict) or not isinstance(data.get('s'),str):
        raise ProviderError('SSI_INVALID_DATA_SCHEMA')
    symbol = data['s']
    board = catalog.get(symbol)
    # These board topics can also deliver securities outside the stock catalog.
    if not board:
        return None
    kind, target = topic.split('.',1)
    target, _, interval = target.partition('@')
    if target.upper() not in (symbol, board) or interval not in ('','tick','*'):
        raise ProviderError('SSI_TOPIC_SCOPE_MISMATCH')
    record = public_record(dict(frame, topic=f'{kind}.{symbol}@tick'), {symbol}, credentials)
    return dict(record, exchange=board, source_topic=topic)


async def collect(client,symbols,seconds,stop,on_record,on_state,*,connect=None,backoff=1,catalog=None):
    subscriptions = requests(symbols, market=catalog is not None)
    allowed = {request['topics'][0] for request in subscriptions}
    deadline=time.monotonic()+seconds;attempt=0
    context=ssl.create_default_context()
    if __import__('os').name=='nt':
        try:
            import truststore
            context=truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        except ImportError:pass
    while not stop.is_set() and time.monotonic()<deadline:
        attempt+=1
        on_state('CONNECTING',dict(connection=attempt))
        try:
            await asyncio.to_thread(client.authenticate)
            async with (connect or connector)(URL,ssl=context,proxy=None,open_timeout=10,close_timeout=3,
                    ping_interval=20,ping_timeout=15,max_size=262144,max_queue=32,
                    additional_headers={'Authorization':'Bearer '+client._token,'Content-Type':'application/json','Accept':'application/json'}) as ws:
                for request in subscriptions:await ws.send(json.dumps(request))
                on_state('CONNECTED_WAITING_DATA',dict(connection=attempt))
                while not stop.is_set() and time.monotonic()<deadline:
                    if client._expires_at<=time.time()+45:
                        on_state('RECONNECTING',dict(reason='TOKEN_REFRESH',connection=attempt));break
                    try:raw=await asyncio.wait_for(ws.recv(),min(1,max(.001,deadline-time.monotonic())))
                    except TimeoutError:
                        on_state('TICK',{});continue
                    if len(raw)>262144:raise ProviderError('SSI_FRAME_TOO_LARGE')
                    frame=json.loads(raw,parse_float=str,parse_constant=reject_constant)
                    if not isinstance(frame,dict):raise ProviderError('SSI_FRAME_INVALID')
                    if frame.get('channel')=='TRADING':raise ProviderError('SSI_UNREQUESTED_PRIVATE_CHANNEL')
                    code=frame.get('code')
                    if str(code).isdigit() and int(code)>=400:raise ProviderError('SSI_SERVER_'+str(int(code)))
                    if frame.get('channel')=='HEARTBEAT' and frame.get('method')=='PING':
                        pong=dict(method='PONG',channel='HEARTBEAT')
                        if isinstance(frame.get('time'),str) and len(frame['time'])<=64:pong['time']=frame['time']
                        await ws.send(json.dumps(pong));continue
                    if frame.get('method')=='SUBSCRIBE':
                        if str(frame.get('status','')).lower() in ('error','denied','401','403','429'):
                            raise ProviderError('SSI_SUBSCRIPTION_REJECTED')
                        on_state('SUBSCRIPTION_ACK',dict(status=str(frame.get('status','UNKNOWN'))[:16]));continue
                    credentials = (client._key,client._secret,client._token)
                    try:record=(market_record(frame,symbols,catalog,credentials) if catalog is not None
                                else public_record(frame,symbols,credentials))
                    except ProviderError as error:
                        if str(error) in ('SSI_SYMBOL_SCOPE_MISMATCH','SSI_TOPIC_SCOPE_MISMATCH'):
                            p=frame.get('data') if isinstance(frame.get('data'),dict) else {}
                            s=p.get('s')
                            diagnostic=dict(topic=frame.get('topic') if frame.get('topic') in allowed else 'OUT_OF_SCOPE_TOPIC',
                                public_board_topic=frame.get('topic') if isinstance(frame.get('topic'),str) and frame['topic'].lower() in
                                    ('market.hose','market.hnx','market.upcom','market.der','market.derivatives','market.flag') else None,
                                fields_present=[k for k in ('s','b','t','f','bids','asks','p','q') if k in p],
                                symbol_status='ABSENT' if 's' not in p else 'NULL' if s is None else 'EMPTY' if s=='' else 'IN_SCOPE' if s in symbols else 'OUT_OF_SCOPE',
                                board_status='HOSE' if p.get('b')=='HOSE' else 'OTHER_OR_ABSENT',
                                flag_is_string=isinstance(p.get('f'),str))
                            on_state('SCOPE_DIAGNOSTIC',dict(reason=str(error),diagnostic=diagnostic))
                        raise
                    if record:
                        record['connection']=attempt
                        on_record(record)
        except Exception as error:
            code=str(error) if isinstance(error,ProviderError) and re.fullmatch('[A-Z0-9_]{1,80}',str(error)) else 'SSI_'+type(error).__name__.upper()
            on_state('DISCONNECTED',dict(reason=code,connection=attempt))
            if code in ('SSI_UNREQUESTED_PRIVATE_CHANNEL','SSI_AUTH_MATERIAL_IN_DATA','SSI_SYMBOL_SCOPE_MISMATCH','SSI_TOPIC_SCOPE_MISMATCH'):
                on_state('FAILED',dict(reason=code));return
            for _ in range(min(30,backoff*attempt)):
                if stop.is_set() or time.monotonic()>=deadline:break
                await asyncio.sleep(1)
    on_state('STOPPED',dict(reason='USER_STOP' if stop.is_set() else 'DURATION_LIMIT'))
