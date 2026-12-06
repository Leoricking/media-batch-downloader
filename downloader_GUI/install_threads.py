"""Safely extend the EXISTING project worker without replacing IG/FB code.
Usage: python install_threads.py  (run from repo root or downloader_GUI)
"""
from pathlib import Path
import shutil
import sys

here = Path(__file__).resolve().parent
candidates = [Path.cwd(), Path.cwd() / 'downloader_GUI', Path.cwd().parent / 'downloader_GUI']
app = next((p.resolve() for p in candidates if (p / 'worker.py').is_file() and (p / 'downloader').is_dir()), None)
if not app:
    raise SystemExit('ERROR: run this script from your repo root or downloader_GUI folder')
worker = app / 'worker.py'
target = app / 'downloader' / 'threads.py'
source = (here / 'downloader_GUI' / 'downloader' / 'threads.py').read_bytes()
original = worker.read_text(encoding='utf-8-sig')
if 'from downloader import instagram, facebook, threads' in original and 'status, error = threads.download(url)' in original:
    print('Threads worker route already installed; leaving worker unchanged')
else:
    import_anchor = 'from downloader import instagram, facebook\n'
    route_anchor = '                elif "facebook.com" in url or "fb.watch" in url:\n                    status, error = facebook.download(url)\n'
    if original.count(import_anchor) != 1 or original.count(route_anchor) != 1:
        raise SystemExit('ERROR: worker.py differs from known contract; not rewriting automatically')
    updated = original.replace(import_anchor, 'from downloader import instagram, facebook, threads\n', 1)
    updated = updated.replace(route_anchor,
        route_anchor + '                elif threads.is_threads_url(url):\n                    status, error = threads.download(url)\n', 1)
    # Compile BEFORE touching any existing file.
    compile(updated, str(worker), 'exec')
    compile(source, str(target), 'exec')
    backup = worker.with_suffix('.py.threads_before.bak')
    if not backup.exists():
        shutil.copy2(worker, backup)
    worker.write_text(updated, encoding='utf-8', newline='\n')
    print(f'Worker route installed; backup={backup}')
if target.exists() and target.read_bytes() == source:
    print('Threads module already current')
else:
    target.write_bytes(source)
    print(f'Threads module installed: {target}')
print('Install plugin: python -m pip install -U yt-dlp yt-dlp-threads')
print('Then run: python main.py')
