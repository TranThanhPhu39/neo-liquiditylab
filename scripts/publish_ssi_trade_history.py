"""Build all-symbol SSI trade Parquet from verified checkpoints and publish ciphertext."""
import argparse
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from urllib.parse import quote

from config.settings import ROOT
from scripts.github_api import GitHubAPI, GitHubError, repository_path
from scripts.restore_ssi_checkpoint import recovery_key
from scripts.ssi_checkpoint import SSICheckpoints
from src.data_pipeline.ssi_live_store import atomic
from src.data_pipeline.ssi_trade_history import BASE, RELEASE_PREFIX, build_day, read_manifest, sha_file
from src.monitoring.public_releases import PublicReleases, SSI_TRADE_RELEASE_TITLE
from src.monitoring.web_archive import REPOSITORY, encrypt_seed, restore_seed


def publish(folder,metadata,key,api):
    day,revision=metadata['day'],metadata['revision']
    tag=RELEASE_PREFIX+day+'-'+revision
    base=repository_path(REPOSITORY)
    try:
        release=api.request('GET',base+'/releases/tags/'+tag)
    except GitHubError as error:
        if error.status!=404:raise
        release=None
    if not release or release.get('draft'):
        with TemporaryDirectory(prefix='ssi-trade-pack-',dir=folder.parent) as temporary:
            stage=Path(temporary)/'stage'
            relative=BASE/day/revision
            path=stage/relative
            path.mkdir(parents=True)
            files=[]
            for name in ('trade-manifest.json','trades.parquet'):
                source=folder/name
                shutil.copyfile(source,path/name)
                files.append(dict(path=(relative/name).as_posix(),bytes=source.stat().st_size,sha256=sha_file(source)))
            atomic(stage/'seed-manifest.json',dict(format='liquiditylab-private-web-seed-v1',
                files=files,datasets=len(metadata['counts']),days=[day]))
            sealed=Path(temporary)/'sealed'
            names=encrypt_seed(stage,key,tag,sealed)
            if not release:
                release=api.request('POST',base+'/releases',dict(tag_name=tag,target_commitish='main',
                    name=SSI_TRADE_RELEASE_TITLE+day,draft=True,prerelease=True,
                    body='AES-GCM encrypted Parquet derived from stored stock-market checkpoints. No plaintext payload or credentials.'))
            elif release.get('assets'):
                # Existing matching ciphertext is verified remotely before making
                # an earlier completed upload visible.
                expected=set(names)
                if {a['name'] for a in release['assets']}!=expected:
                    raise ValueError('SSI_TRADE_RELEASE_INCOMPLETE_DRAFT')
                verify_release(folder,metadata,key,api,tag)
                api.request('PATCH',base+'/releases/'+str(release['id']),dict(draft=False))
                return tag
            upload=release['upload_url'].split('{')[0]
            for name in names:
                artifact=sealed/name
                asset=api.request('POST',upload+'?name='+quote(name,safe=''),data=artifact.read_bytes(),
                                  content_type='application/octet-stream')
                if asset['size']!=artifact.stat().st_size or asset.get('digest')!='sha256:'+sha_file(artifact):
                    raise ValueError('SSI_TRADE_RELEASE_ASSET_MISMATCH')
            api.request('PATCH',base+'/releases/'+str(release['id']),dict(draft=False))
    verify_release(folder,metadata,key,api,tag)
    return tag


def verify_release(folder,metadata,key,api,tag):
    with TemporaryDirectory(prefix='ssi-trade-verify-',dir=folder.parent) as temporary:
        restore_seed(temporary,key,tag,api=api)
        day,revision=metadata['day'],metadata['revision']
        recovered=read_manifest(Path(temporary)/BASE/day/revision,day,revision)
        if recovered!=metadata:raise ValueError('SSI_TRADE_RELEASE_RESTORE_MISMATCH')


def run(day,*,root=ROOT,publish_encrypted=False,source_tags=()):
    public=PublicReleases(REPOSITORY)
    tags=sorted(set(source_tags).union(public.market_tags(day,all_segments=True)))
    if not tags:return dict(state='NO_SSI_MARKET_CHECKPOINTS',day=day)
    key=recovery_key(root)
    api=GitHubAPI()
    folder,metadata=build_day(root,day,tags,SSICheckpoints(REPOSITORY,key,api=api))
    result=dict(state='SSI_TRADE_PARQUET_VERIFIED',day=day,segments=len(metadata['segments']),
        catalog_symbols=len(metadata['catalog']),symbols_with_trades=len(metadata['counts']),records=metadata['records'],
        rejected=sum(s['rejected'] for s in metadata['segments']),archive=str(folder.relative_to(root)),
        from_receive=min(s['from_receive'] for s in metadata['segments']),
        through_receive=max(s['through_receive'] for s in metadata['segments']))
    if publish_encrypted:result.update(state='SSI_TRADE_RELEASE_VERIFIED',tag=publish(folder,metadata,key,api))
    report=root/'report/automation/ssi-trade-history'/f'{day}.json'
    report.parent.mkdir(parents=True,exist_ok=True)
    atomic(report,result)
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    source=parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--day')
    source.add_argument('--collector-report',type=Path)
    parser.add_argument('--publish',action='store_true')
    args=parser.parse_args()
    day=args.day
    source_tags=[]
    if args.collector_report:
        if args.collector_report.is_file():
            report=json.loads(args.collector_report.read_bytes())
            day=(report.get('plan') or {}).get('day')
            source_tags=[entry['tag'] for entry in (report.get('market_capture') or {}).get('archives',[])]
        if not day:
            print(json.dumps(dict(state='NO_DATED_COLLECTOR_CAPTURE')),flush=True)
            return
    print(json.dumps(run(day,publish_encrypted=args.publish,source_tags=source_tags)),flush=True)


if __name__=='__main__':main()
