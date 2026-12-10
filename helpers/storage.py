"""Scoped durable documents. Guest workers never receive this directory."""
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import time
import uuid

from helpers import files, projects, plugins

ID = re.compile(r'^[a-f0-9]{32}$')
MAX_SOURCE = 65536


def root():
    return Path(files.get_abs_path('usr/workdir/sculta_studio/documents'))


def scope(agent=None):
    if 'sculta_studio' not in plugins.get_enabled_plugins(agent):
        raise PermissionError('Sculta Studio is disabled in this context')
    if agent:
        project = projects.get_context_project_name(agent.context)
        key = 'project:' + project if project else 'chat:' + agent.context.id
    else:
        key = 'studio:workspace'
    return hashlib.sha256(key.encode()).hexdigest()[:32]


def identifier(value):
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise ValueError('Invalid document or artifact ID')
    return value


def safe(path):
    base = root().resolve()
    if path.is_symlink() or not path.resolve().is_relative_to(base):
        raise PermissionError('Document path is outside its workspace')
    for parent in path.parents:
        if parent == root():
            break
        if parent.is_symlink():
            raise PermissionError('Linked document directories are not supported')
    return path


def folder(owner, doc):
    return safe(root() / identifier(owner) / identifier(doc))


def read(path, limit=MAX_SOURCE):
    safe(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, 'rb') as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError('File exceeds the size limit')
    return data


def atomic(path, data):
    safe(path)
    fd, name = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def save(path, data):
    atomic(path, json.dumps(data, ensure_ascii=False, allow_nan=False).encode())


def load(path):
    return json.loads(read(path, 4*1024*1024))


@contextmanager
def locked(owner, doc):
    directory = folder(owner, doc)
    if not directory.is_dir():
        raise FileNotFoundError('Document not found in this context')
    fd = os.open(safe(directory / '.lock'), os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield directory


def digest(source):
    return hashlib.sha256(source.encode()).hexdigest()


def check_source(source):
    if not isinstance(source, str) or len(source.encode()) > MAX_SOURCE or '\x00' in source:
        raise ValueError('Source must be UTF-8 text, at most 64 KiB')
    return source


def create(owner, title, source, unit='mm'):
    source = check_source(source)
    doc = uuid.uuid4().hex
    directory = folder(owner, doc)
    directory.mkdir(parents=True)
    for child in ('revisions','assets','artifacts'):
        (directory / child).mkdir()
    atomic(directory / 'source.sculta', source.encode())
    meta = {'id':doc, 'title':str(title or 'Untitled model')[:100], 'revision':0,
            'unit':unit, 'created_at':time.time(), 'updated_at':time.time(), 'history':[], 'assets':[]}
    save(directory / 'document.json', meta)
    return get(owner, doc)


def get(owner, doc):
    with locked(owner, doc) as directory:
        meta = load(directory / 'document.json')
        source = read(directory / 'source.sculta').decode('utf8')
        result = {**meta, 'source':source, 'source_path':str(directory / 'source.sculta'),
                  'source_hash':digest(source), 'dirty':digest(source) != meta.get('evaluated_hash')}
        if meta['revision']:
            result['result'] = load(directory / 'revisions' / f"{meta['revision']}.json")
        return result


def listing(owner):
    parent = safe(root() / identifier(owner))
    if not parent.exists():
        return []
    rows = []
    for child in parent.iterdir():
        if ID.fullmatch(child.name) and not child.is_symlink():
            try:
                meta = load(child / 'document.json')
                rows.append({k:meta[k] for k in ('id','title','revision','updated_at')})
            except FileNotFoundError:
                continue
    return sorted(rows, key=lambda item:item['updated_at'], reverse=True)


def revision(owner, doc, number):
    if type(number) is not int or number < 1:
        raise ValueError('Invalid revision')
    return load(folder(owner, doc) / 'revisions' / f'{number}.json')


def artifact(owner, doc, number, artifact_id):
    identifier(artifact_id)
    rev = revision(owner, doc, number)
    item = next((a for a in rev['artifacts'] if a['id'] == artifact_id), None)
    if not item:
        raise FileNotFoundError('Artifact does not belong to this revision')
    path = folder(owner, doc) / 'artifacts' / (artifact_id + '.' + item['format'])
    return item, read(path, 16*1024*1024)
