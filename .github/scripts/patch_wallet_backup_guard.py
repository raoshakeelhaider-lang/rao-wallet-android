#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()
app = root / 'app.js'
html = root / 'index.html'
if not app.is_file() or not html.is_file():
    raise SystemExit('Wallet app.js or index.html missing')
s = app.read_text(encoding='utf-8')
h = html.read_text(encoding='utf-8')
marker = 'WALLET_DELETE_BACKUP_GUARD_V1'
if marker in s:
    raise SystemExit('Backup guard patch already applied')

start = "$('delete-account-form')?.addEventListener('submit',async e=>{"
if start not in s:
    raise SystemExit('Delete-account submit handler anchor not found')
s = s.replace(start, start + "\n // " + marker, 1)
old = "if(!$('delete-account-confirm').checked)return say('delete-account-message','Please confirm permanent deletion.');"
new = old + "\n if(!window.walletBackupDownloadCompleted)return say('delete-account-backup-message','Download the complete ZIP backup before deleting your account.');\n if(!$('delete-account-backup-confirm')?.checked)return say('delete-account-backup-message','Confirm that you saved and checked the downloaded ZIP before continuing.');"
if old not in s:
    raise SystemExit('Deletion confirmation guard anchor not found')
s = s.replace(old, new, 1)

old_download = "downloadBlob(blob,'rao-personal-wallet-complete-data.zip');"
new_download = "downloadBlob(blob,'rao-personal-wallet-complete-data.zip');window.walletBackupDownloadCompleted=true;"
if old_download not in s:
    raise SystemExit('Complete backup download anchor not found')
s = s.replace(old_download, new_download, 1)

old_reset = "btn.disabled=true;\n const old=btn.textContent;"
new_reset = "btn.disabled=true;window.walletBackupDownloadCompleted=false;\n const old=btn.textContent;"
if old_reset not in s:
    raise SystemExit('Backup start anchor not found')
s = s.replace(old_reset, new_reset, 1)

if 'delete-account-backup-confirm' not in h:
    anchor = '<label class="confirm-delete-label"><input id="delete-account-confirm"'
    if anchor not in h:
        raise SystemExit('Delete-account confirmation checkbox in HTML not found')
    insert = '<label class="confirm-delete-label"><input id="delete-account-backup-confirm" type="checkbox" required> I have saved the downloaded ZIP and checked that it contains my data.</label>' + anchor
    h = h.replace(anchor, insert, 1)

app.write_text(s, encoding='utf-8')
html.write_text(h, encoding='utf-8')
print('Backup-before-delete guard applied.')
