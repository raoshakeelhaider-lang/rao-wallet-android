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

backup_start = s.find('async function createWalletBackup(){')
backup_end = s.find('async function restoreWalletBackup(file){', backup_start)
helper_start = s.find('function downloadBlob(blob,filename){')
helper_end = s.find('function csvCell(', helper_start)
if backup_start < 0 or backup_end < 0 or helper_start < 0 or helper_end < 0:
    raise SystemExit('Backup or download helper boundaries not found')

helper = s[helper_start:helper_end]
anchors = [
    ("a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),30000)",
     "a.click();if(filename==='rao-personal-wallet-complete-data.zip')window.walletBackupDownloadCompleted=true;a.remove();setTimeout(()=>URL.revokeObjectURL(url),30000)"),
    ("if(!window.WalletNative.finishBlobSave())throw new Error('Android could not finish saving the export.');",
     "if(!window.WalletNative.finishBlobSave())throw new Error('Android could not finish saving the export.');if(filename==='rao-personal-wallet-complete-data.zip')window.walletBackupDownloadCompleted=true;"),
    ("if(!saved)fallback()",
     "if(!saved)fallback();else if(filename==='rao-personal-wallet-complete-data.zip')window.walletBackupDownloadCompleted=true;"),
]
for old, new in anchors:
    if old not in helper:
        raise SystemExit('Download completion hook anchor not found: ' + old)
    helper = helper.replace(old, new, 1)
s = s[:helper_start] + helper + s[helper_end:]

# Reset at the start of every complete backup attempt; success is set only by the save helper.
backup_start = s.find('async function createWalletBackup(){')
decl = 'async function createWalletBackup(){'
if backup_start < 0:
    raise SystemExit('Complete backup function not found')
pos = backup_start + len(decl)
if 'window.walletBackupDownloadCompleted=false;' not in s[pos:pos+100]:
    s = s[:pos] + 'window.walletBackupDownloadCompleted=false;' + s[pos:]

if 'delete-account-backup-confirm' not in h:
    anchor = '<label class="confirm-delete-label"><input id="delete-account-confirm"'
    if anchor not in h:
        raise SystemExit('Delete-account confirmation checkbox in HTML not found')
    insert = '<label class="confirm-delete-label"><input id="delete-account-backup-confirm" type="checkbox" required> I have saved the downloaded ZIP and checked that it contains my data.</label>' + anchor
    h = h.replace(anchor, insert, 1)

app.write_text(s, encoding='utf-8')
html.write_text(h, encoding='utf-8')
print('Backup-before-delete guard applied.')
