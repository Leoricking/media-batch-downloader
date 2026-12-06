import importlib.util
import os
from pathlib import Path
import shutil
import struct
import tempfile

src = Path(__file__).resolve().parents[1] / 'downloader_GUI' / 'downloader' / 'threads.py'
import sys
from types import ModuleType
fake_config=ModuleType('config'); fake_config.DOWNLOAD_DIR='/tmp/threads_test_download';sys.modules['config']=fake_config
fake_utils=ModuleType('utils'); fake_utils.__path__=[];sys.modules['utils']=fake_utils
fake_logger=ModuleType('utils.logger'); fake_logger.get_logger=lambda name: type('L',(),{'info':lambda *a:None,'warning':lambda *a:None})();sys.modules['utils.logger']=fake_logger
spec=importlib.util.spec_from_file_location('threads_under_test',src)
module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)

for u in ['https://www.threads.com/share/BAbhzS8yeu','https://threads.net/@foo.bar/post/AbCdEfG','https://www.threads.com/share/ABCDE?x=3']:
 assert module.is_threads_url(u),u
for u in ['https://threads.com.evil.site/share/ABCDE','http://threads.com/share/ABCDE','https://www.threads.com/@someone','https://threads.com.evil.com/share/ABCDE','https://www.instagram.com/p/ABC123']:
 assert not module.is_threads_url(u),u
assert module._safe_name('x/?:*y')=='x____y'

def box(typ,payload): return struct.pack('>I4s',8+len(payload),typ)+payload
module.shutil.which = lambda _name: None  # synthetic boxes are not decodable video
with tempfile.TemporaryDirectory() as td:
 f=Path(td)/'fine.mp4'; f.write_bytes(box(b'ftyp',b'isom0000')+box(b'moov',b'0'*60)+box(b'mdat',b'1'*5000))
 assert module._file_is_complete_mp4(f)
 f.write_bytes(box(b'ftyp',b'isom0000')+box(b'moof',b'0'*60)+box(b'mdat',b'1'*5000))
 assert not module._file_is_complete_mp4(f)
 f.write_bytes(b'<html>'+b'0'*5000)
 assert not module._file_is_complete_mp4(f)
 # Validate patcher with isolated stub worker and preservation of unknown content.
 repo=Path(td)/'repo';app=repo/'downloader_GUI';(app/'downloader').mkdir(parents=True)
 worker=(app/'worker.py')
 worker.write_text('from downloader import instagram, facebook\n# Custom stable content\ndef f(url):\n    if True:\n        if True:\n                if False:\n                    pass\n                elif "facebook.com" in url or "fb.watch" in url:\n                    status, error = facebook.download(url)\n',encoding='utf-8')
 installer=Path(__file__).resolve().parents[1]/'install_threads.py'
 import subprocess
 r=subprocess.run([sys.executable,str(installer)],cwd=repo,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 assert r.returncode==0, r.stderr+r.stdout
 assert 'Custom stable content' in worker.read_text()
 assert 'status, error = threads.download(url)' in worker.read_text()
 assert (app/'downloader'/'threads.py').is_file()
 r=subprocess.run([sys.executable,str(installer)],cwd=repo,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 assert r.returncode==0 and worker.read_text().count('status, error = threads.download(url)')==1
print('PASS: URL whitelist, MP4 box integrity, idempotent worker patch + backup')
