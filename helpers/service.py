"""Shared tool/API operations, bounded jobs and atomic revision publication."""
import base64
from concurrent.futures import ThreadPoolExecutor
import json
import re
import threading
import time
import uuid

from helpers.plugins import get_plugin_config
from usr.plugins.sculta_studio.helpers import storage as db
from usr.plugins.sculta_studio.helpers.runtime import worker

FORMATS = {'glb','step','3mf','stl','obj','png','svg'}
UNITS = {'mm','cm','m','in','um','ft'}
VIEWS = {'quad','front','back','right','left','top','iso'}
pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix='sculta')
guard = threading.RLock()
jobs = {}


def configuration(agent):
    cfg = get_plugin_config('sculta_studio', agent=agent) or {}
    return {'default_units':cfg.get('default_units','mm'), 'auto_open':cfg.get('auto_open',True),
            'render_size':max(128,min(2048,int(cfg.get('render_size',512)))),
            'eval_timeout_s':max(1,min(120,float(cfg.get('eval_timeout_s',30)))),
            'workspace_quota_mb':max(32,min(4096,int(cfg.get('workspace_quota_mb',512))))}


def status(owner, job_id):
    with guard:
        job = jobs.get(job_id)
        if not job or job['owner'] != owner:
            raise FileNotFoundError('Job not found in this context; a server restart interrupts pending jobs')
        return {k:v for k,v in job.items() if k not in {'cancel','future','owner','fingerprint'}}


def submit(owner, data, cfg):
    doc = data.get('document_id')
    key = str(data.get('request_id',''))[:100]
    fingerprint = db.digest(json.dumps(data,sort_keys=True,separators=(',',':')))
    with guard:
        for old in jobs.values():
            if key and old['owner']==owner and old['document_id']==doc and old.get('request_id')==key:
                if old['fingerprint'] != fingerprint:
                    raise ValueError('Request ID was already used for different input')
                return status(owner,old['id'])
    current = db.get(owner, doc)
    expected = data.get('base_revision')
    if type(expected) is not int or current['revision'] != expected:
        raise ValueError('Revision conflict: refresh the document before evaluating')
    source = db.check_source(data.get('script', current['source']))
    formats = data.get('formats', ['glb','png','svg'] if data['action'] == 'eval' else [])
    if not isinstance(formats,list) or len(formats)>7 or any(f not in FORMATS for f in formats):
        raise ValueError('Unsupported export formats')
    size = data.get('size',cfg['render_size'])
    if type(size) is not int or not 128 <= size <= 2048:
        raise ValueError('Render size must be 128–2048')
    if data.get('view','quad') not in VIEWS:
        raise ValueError('Unknown render view')
    with guard:
        for old in jobs.values():
            if key and old['owner']==owner and old['document_id']==doc and old.get('request_id')==key:
                if old['fingerprint'] != fingerprint:
                    raise ValueError('Request ID was already used for different input')
                return status(owner,old['id'])
        if sum(j['state'] in ('queued','running') for j in jobs.values()) >= 8:
            raise ValueError('Sculta queue is full; wait for a current job')
        job_id = uuid.uuid4().hex
        job = {'id':job_id,'owner':owner,'document_id':doc,'state':'queued','created_at':time.time(),
               'request_id':key,'fingerprint':fingerprint,'cancel':threading.Event()}
        jobs[job_id] = job
        job['future'] = pool.submit(run, job, data, cfg, current, source, formats, size)
        # Bound completed metadata without dropping active jobs.
        for expired in list(jobs)[:-100]:
            if jobs[expired]['state'] not in ('queued','running'):
                del jobs[expired]
        return status(owner, job_id)


def run(job, data, cfg, current, source, formats, size):
    published = []
    try:
        if job['cancel'].is_set():
            raise ValueError('Cancelled')
        job['state'] = 'running'
        directory = db.folder(job['owner'],job['document_id'])
        assets = []
        for item in current['assets']:
            raw = db.read(directory / 'assets' / item['name'],20*1024*1024)
            assets.append({'name':item['name'],'data':base64.b64encode(raw).decode()})
        result = worker.call({'source':source,'unit':current['unit'],'formats':formats,'size':size,
                              'view':data.get('view','quad'),'part':data.get('part'),'assets':assets},
                             timeout=cfg['eval_timeout_s'], cancel=job['cancel'])
        if job['cancel'].is_set():
            raise ValueError('Cancelled')
        owner, doc = job['owner'], job['document_id']
        # Inspection is read-only. Exports publish provenance as a new revision of unchanged source.
        if data['action'] in ('inspect','lint'):
            job.update(state='complete', result={k:v for k,v in result.items() if k!='outputs'})
            return
        with guard, db.locked(owner,doc) as directory:
            if job['cancel'].is_set():
                raise ValueError('Cancelled')
            meta = db.load(directory / 'document.json')
            draft = db.read(directory / 'source.sculta').decode()
            if (meta['revision'] != current['revision'] or db.digest(draft) != current['source_hash']
                    or meta['assets'] != current['assets']):
                raise ValueError('Revision conflict: source changed while the job ran; nothing was published')
            used = sum(p.stat().st_size for p in directory.rglob('*') if p.is_file() and not p.is_symlink())
            if used + sum(o['bytes'] for o in result['outputs']) > cfg['workspace_quota_mb']*1024*1024:
                raise ValueError('Document quota exceeded; download/archive it before adding exports')
            number = meta['revision'] + 1
            artifacts = []
            if meta['revision'] and meta.get('evaluated_hash') == db.digest(source):
                previous = db.load(directory / 'revisions' / f"{meta['revision']}.json")
                artifacts = [a for a in previous['artifacts']
                             if not (a['format'] in formats and a.get('part') == data.get('part'))]
            for output in result.pop('outputs'):
                artifact_id = uuid.uuid4().hex
                raw = base64.b64decode(output.pop('data'),validate=True)
                import hashlib
                if len(raw)!=output['bytes'] or hashlib.sha256(raw).hexdigest()!=output['sha256']:
                    raise ValueError('Engine output integrity mismatch')
                path = directory / 'artifacts' / f"{artifact_id}.{output['format']}"
                db.atomic(path,raw)
                published.append(path)
                artifacts.append({**output,'id':artifact_id,'part':data.get('part'),'view':data.get('view','quad')})
            unit_match = re.search(r'\bunit=(mm|cm|um|in|ft|m)\b', result['observation'].get('text',''))
            unit = unit_match[1] if unit_match else current['unit']
            rev = {**result,'revision':number,'source':source,'source_hash':db.digest(source),
                   'unit':unit,'assets':current['assets'],'artifacts':artifacts,
                   'created_at':time.time(),'operation':data['action']}
            db.save(directory / 'revisions' / f'{number}.json',rev)
            published.append(directory / 'revisions' / f'{number}.json')
            if source != draft:
                db.atomic(directory / 'source.sculta',source.encode())
            meta.update(revision=number,unit=unit,evaluated_hash=db.digest(source),updated_at=time.time())
            meta['history'].append({'revision':number,'created_at':time.time(),'operation':data['action'],
                                    'label':str(data.get('label',''))[:100]})
            db.save(directory / 'document.json',meta)
            published.clear()
            job.update(state='complete',result={'document_id':doc,'revision':number,'parts':result['observation']['parts'],
                                               'artifacts':artifacts,'unit':unit,'engine':result['engine']})
    except Exception as e:
        job.update(state='cancelled' if job['cancel'].is_set() else 'failed',error=str(e)[:8000])
    finally:
        for path in published:
            path.unlink(missing_ok=True)
        job['finished_at'] = time.time()


def dispatch(data, agent=None):
    owner = db.scope(agent)
    cfg = configuration(agent)
    action = data.get('action','list')
    if action == 'list':
        return {'documents':db.listing(owner),'config':cfg,'runtime':worker.status()}
    if action == 'status':
        return status(owner,data['job_id']) if data.get('job_id') else {'runtime':worker.status(),'config':cfg}
    if action == 'cancel':
        status(owner,data['job_id'])
        with guard:
            if jobs[data['job_id']]['state'] not in ('queued','running'):
                return {'ok':True,'state':jobs[data['job_id']]['state'],'cancel_requested':False}
            jobs[data['job_id']]['cancel'].set()
        return {'ok':True}
    if action == 'create':
        unit = data.get('unit',cfg['default_units'])
        if unit not in UNITS:
            raise ValueError('Unsupported units')
        return db.create(owner,data.get('title'),data.get('script',f'units("{unit}")\npart = box(40, 30, 5)\n'),unit)
    if action == 'get':
        return db.get(owner,data['document_id'])
    if action == 'spec':
        return worker.call({'action':'spec','topic':data.get('topic')},timeout=10)
    if action == 'import':
        doc = data['document_id']
        name = str(data.get('name',''))
        if not re.fullmatch(r'[a-zA-Z0-9_-]+\.(glb|obj|stl)',name):
            raise ValueError('Use an asset filename containing letters, digits, underscores or hyphens')
        raw = base64.b64decode(data.get('data',''),validate=True)
        if not raw or len(raw)>20*1024*1024:
            raise ValueError('Import must be 1 byte–20 MiB')
        with db.locked(owner,doc) as directory:
            meta = db.load(directory / 'document.json')
            if any(a['name']==name for a in meta['assets']):
                raise ValueError('Asset key already exists; import with a new name')
            if len(meta['assets']) >= 8:
                raise ValueError('At most eight imported assets per document')
            used = sum(p.stat().st_size for p in directory.rglob('*') if p.is_file() and not p.is_symlink())
            if used + len(raw) > cfg['workspace_quota_mb']*1024*1024:
                raise ValueError('Document quota exceeded')
            db.atomic(directory / 'assets' / name,raw)
            import hashlib
            meta['assets'].append({'name':name,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
            db.save(directory / 'document.json',meta)
        return db.get(owner,doc)
    if action == 'tx':
        doc = data['document_id']
        current = db.get(owner,doc)
        if data.get('base_revision') != current['revision']:
            raise ValueError('Revision conflict')
        operation = data.get('operation','checkpoint')
        if operation == 'checkpoint':
            with db.locked(owner,doc) as directory:
                meta = db.load(directory / 'document.json')
                if meta['revision'] != data.get('base_revision'):
                    raise ValueError('Revision conflict')
                if not meta['history']:
                    raise ValueError('Evaluate the document before creating a checkpoint')
                meta['history'][-1]['label'] = str(data.get('label','Checkpoint'))[:100]
                db.save(directory / 'document.json',meta)
            return db.get(owner,doc)
        if operation not in ('undo','restore','reset'):
            raise ValueError('Unknown history operation')
        source = f'units("{current["unit"]}")\n' if operation=='reset' else db.revision(owner,doc,data.get('revision',current['revision']-1))['source']
        return submit(owner,{**data,'action':'eval','script':source,'label':operation,
                             **({'formats':[]} if operation=='reset' else {})},cfg)
    if action in ('eval','inspect','lint','render','draw','export'):
        if action == 'render':
            data = {**data,'formats':['png']}
        elif action == 'draw':
            data = {**data,'formats':['svg']}
        return submit(owner,data,cfg)
    raise ValueError('Unknown Sculta action')


def stop():
    with guard:
        active = [j for j in jobs.values() if j['state'] in ('queued','running')]
        for job in active:
            job['cancel'].set()
    worker.stop()
