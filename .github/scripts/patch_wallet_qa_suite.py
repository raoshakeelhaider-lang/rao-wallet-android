#!/usr/bin/env python3
"""Keep the UI regression suite focused on actual Settings category panels."""
from pathlib import Path
import sys
root=Path(sys.argv[1]).resolve()
path=root/'qa-tests'/'suite3.py'
if not path.is_file():
    raise SystemExit('Responsive QA suite is missing')
s=path.read_text(encoding='utf-8')
old="cats=pg.locator('.settings-category'); n=cats.count()"
new="cats=pg.locator('.settings-category:not(.wallet-support-entry)'); n=cats.count()"
if old in s:
    s=s.replace(old,new,1)
elif new not in s:
    raise SystemExit('Settings category loop anchor missing')
path.write_text(s,encoding='utf-8')
print('Excluded Help Center action from Settings detail-panel iteration.')
