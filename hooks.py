"""Lifecycle owns automatic runtime setup; documents survive removal."""
def install():
    from usr.plugins.sculta_studio.helpers.storage import root
    from helpers import files
    from pathlib import Path
    import shutil
    legacy = Path(files.get_abs_path('usr/sculta_studio/documents'))
    if legacy.is_dir() and not root().exists():
        root().parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(legacy), str(root()))
    root().mkdir(parents=True, exist_ok=True)


def disable():
    from usr.plugins.sculta_studio.helpers.service import stop
    stop()


def pre_update():
    disable()


def uninstall():
    disable()
    from usr.plugins.sculta_studio.helpers.runtime import remove_runtime
    remove_runtime()
