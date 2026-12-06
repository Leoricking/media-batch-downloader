"""Portable smoke tests for the integrated source package."""
from pathlib import Path
import ast, py_compile
ROOT = Path(__file__).resolve().parents[1]
IG = ROOT / 'downloader_GUI' / 'downloader' / 'instagram.py'
FB = ROOT / 'downloader_GUI' / 'downloader' / 'facebook.py'
GUI = ROOT / 'downloader_GUI' / 'main.py'
for path in (IG, FB, GUI):
    assert path.is_file(), f'Missing: {path}'
    py_compile.compile(str(path), doraise=True)
    ast.parse(path.read_text(encoding='utf-8'))
ig = IG.read_text(encoding='utf-8')
fb = FB.read_text(encoding='utf-8')
assert 'IG v12.54 pipeline active:' in ig
assert '_ig_v1252_isolate_verified_slots' in ig
assert '_is_missing_ig_page(page)' in ig
assert 'FB v15.11 integrated pipeline active:' in fb
assert '_fb_v1511_exact_story_response_recovery' in fb
print('PASS: compiled all files and verified integrated core paths')
