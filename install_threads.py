"""Install Threads support without overwriting existing Instagram/Facebook behavior.
Run as: python install_threads.py, from repository root or downloader_GUI.
The installer may live in either directory; ZIP layout remains repository-relative.
"""
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent


def find_app():
    for base in (HERE, HERE.parent, Path.cwd(), Path.cwd().parent):
        for p in (base, base / 'downloader_GUI'):
            if (p / 'worker.py').is_file() and (p / 'downloader').is_dir():
                return p.resolve()
    raise RuntimeError('Cannot locate downloader_GUI/worker.py; extract ZIP into repository root')


def find_source(app):
    possibilities = (
        HERE / 'downloader_GUI' / 'downloader' / 'threads.py',
        HERE / 'downloader' / 'threads.py',
        HERE.parent / 'downloader_GUI' / 'downloader' / 'threads.py',
        app / 'downloader' / 'threads.py',
    )
    for p in possibilities:
        if p.is_file():
            return p
    raise RuntimeError('Missing threads.py: extract the entire ZIP, preserving downloader_GUI/downloader/threads.py')


def main():
    app = find_app()
    worker = app / 'worker.py'
    target = app / 'downloader' / 'threads.py'
    source = find_source(app)
    data = source.read_bytes()
    compile(data, str(source), 'exec')

    original = worker.read_text(encoding='utf-8-sig')
    import_old = 'from downloader import instagram, facebook\n'
    import_new = 'from downloader import instagram, facebook, threads\n'
    route_old = '                elif "facebook.com" in url or "fb.watch" in url:\n                    status, error = facebook.download(url)\n'
    route_new = route_old + '                elif threads.is_threads_url(url):\n                    status, error = threads.download(url)\n'
    original_lf = original.replace('\r\n', '\n')
    already = (import_new in original_lf and
               'status, error = threads.download(url)' in original_lf)
    if already:
        updated = original_lf
    else:
        if original_lf.count(import_old) != 1 or original_lf.count(route_old) != 1:
            raise RuntimeError('Worker structure differs; refusing automatic patch to protect IG/FB')
        updated = original_lf.replace(import_old, import_new, 1).replace(route_old, route_new, 1)
    compile(updated, str(worker), 'exec')

    # Prepare a complete, importable module before updating the existing worker.
    if not target.exists() or target.read_bytes() != data:
        tmp = target.with_suffix('.py.threads_install_tmp')
        tmp.write_bytes(data)
        try:
            tmp.replace(target)
        finally:
            tmp.unlink(missing_ok=True)
        print('Threads module installed:', target)
    else:
        print('Threads module already installed:', target)

    if not already:
        backup = worker.with_suffix('.py.threads_before.bak')
        if not backup.exists():
            shutil.copy2(worker, backup)
        tmp_worker = worker.with_suffix('.py.threads_install_tmp')
        tmp_worker.write_text(updated, encoding='utf-8', newline='\n')
        try:
            tmp_worker.replace(worker)
        finally:
            tmp_worker.unlink(missing_ok=True)
        print('Worker route installed; original backup:', backup)
    else:
        print('Worker already routes Threads; no changes')

    print('PASS: installed under', app)
    print('Next: python -m pip install -U yt-dlp yt-dlp-threads')
    print('Run from downloader_GUI: python .\\main.py')


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print('INSTALL FAILED:', exc, file=sys.stderr)
        sys.exit(1)
