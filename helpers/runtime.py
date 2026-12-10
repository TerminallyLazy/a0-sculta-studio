"""Custom-plugin mount adapter for the existing A0 worker lifecycle."""
import json
from pathlib import Path
import time
import uuid

from helpers.sandbox import SandboxError, SandboxMount, get_manager
from helpers.sandbox_worker import SandboxWorker

PLUGIN = 'sculta_studio'
ROOT = Path(__file__).resolve().parents[1]


class ScultaWorker(SandboxWorker):
    def _start(self, cancel):
        manager, requests = self._paths()
        if self.timer:
            self.timer.cancel()
        exists = (manager.config.instances_dir / self.name / 'metadata.json').exists()
        if exists:
            info = manager.inspect(self.name)
            if not info.service or info.ownership.get('plugin_id') != self.plugin:
                raise SandboxError('Sculta sandbox name belongs to another caller')
            if self.ready and info.status == 'running':
                return manager
        self.ready = False
        self._set_progress('starting', 'sandbox', 'Preparing Sculta runtime')
        boot = uuid.uuid4().hex
        self._write_request(requests, {'boot':boot})
        mounts = [SandboxMount(ROOT, '/plugin'), SandboxMount(requests, '/request')]
        command = ['/bin/sh','/plugin/sandbox/boot.sh']
        if exists:
            manager.stop(self.name)
            manager.set_mounts(self.name, mounts)
            manager.set_command(self.name, command)
            manager.start(self.name)
        else:
            manager.create(self.name, sandbox_type='permanent', service=True,
                           standalone=False, share_usr=False, network='host',
                           ownership={'plugin_id':self.plugin}, mounts=mounts, command=command)
        deadline = time.monotonic() + 900
        while time.monotonic() < deadline:
            if cancel and cancel.is_set():
                manager.stop(self.name)
                raise SandboxError('Sculta setup cancelled')
            try:
                ready = json.loads(manager.read_file(self.name, 'var/lib/a0-worker/ready.json'))
                if ready.get('boot') == boot:
                    self.ready = True
                    self.generation += 1
                    self._set_progress('ready', 'ready', 'Sculta ready')
                    return manager
            except (OSError, ValueError):
                pass
            if not manager.is_running(self.name):
                raise SandboxError('Sculta setup exited; inspect the owned sandbox install log')
            time.sleep(.2)
        manager.stop(self.name)
        raise SandboxError('Sculta setup timed out')


worker = ScultaWorker(PLUGIN, idle_seconds=120)


def remove_runtime():
    worker.stop()
    manager = get_manager()
    if (manager.config.instances_dir / worker.name / 'metadata.json').exists():
        info = manager.inspect(worker.name)
        if info.ownership.get('plugin_id') == PLUGIN and info.service:
            manager.delete(worker.name)
