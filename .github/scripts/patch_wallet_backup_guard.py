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
marker = 'WALLET_DELETE_BACKUP_GUARD_V2'
if marker in s:
    raise SystemExit('Backup guard patch already applied')

start = "$('delete-account-form')?.addEventListener('submit',async e=>{"
if start not in s:
    raise SystemExit('Delete-account submit handler anchor not found')
s = s.replace(start, start + "\n // " + marker, 1)
old = "if(!$('delete-account-confirm').checked)return say('delete-account-message','Please confirm permanent deletion.');"
new = old + "\n if(!window.walletBackupDownloadCompleted)return say('delete-account-backup-message','Download the complete ZIP backup, then confirm that it was saved.');\n if(!$('delete-account-backup-confirm')?.checked)return say('delete-account-backup-message','Confirm that you saved and checked the downloaded ZIP before continuing.');"
if old not in s:
    raise SystemExit('Deletion confirmation guard anchor not found')
s = s.replace(old, new, 1)

backup_start = s.find('async function createWalletBackup(){')
backup_end = s.find('async function restoreWalletBackup(file){', backup_start)
helper_start = s.find('function downloadBlob(blob,filename){')
helper_end = s.find('function csvCell(', helper_start)
if min(backup_start, backup_end, helper_start, helper_end) < 0:
    raise SystemExit('Backup or download helper boundaries not found')

helper = s[helper_start:helper_end]
old = "a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),30000)"
new = "a.click();if(filename==='rao-personal-wallet-complete-data.zip')window.walletBackupDownloadInitiated=true;a.remove();setTimeout(()=>URL.revokeObjectURL(url),30000)"
if old not in helper:
    raise SystemExit('Browser download initiation anchor not found')
helper = helper.replace(old, new, 1)

# Native save completion is only added when the large-file API exists in this source variant.
finish_start = helper.find('if(!window.WalletNative.finishBlobSave())')
if finish_start >= 0:
    finish_end = helper.find(';', finish_start)
    if finish_end < 0:
        raise SystemExit('Native finishBlobSave statement is malformed')
    helper = helper[:finish_end+1] + "if(filename==='rao-personal-wallet-complete-data.zip')window.walletBackupDownloadCompleted=true;" + helper[finish_end+1:]

old = "if(!saved)fallback();"
new = "if(!saved)fallback();else if(filename==='rao-personal-wallet-complete-data.zip')window.walletBackupDownloadCompleted=true;"
if old not in helper:
    raise SystemExit('Native save completion anchor not found')
helper = helper.replace(old, new, 1)
s = s[:helper_start] + helper + s[helper_end:]

decl = 'async function createWalletBackup(){'
backup_start = s.find(decl)
pos = backup_start + len(decl)
s = s[:pos] + 'window.walletBackupDownloadCompleted=false;window.walletBackupDownloadInitiated=false;' + s[pos:]

listener = "\nconst backupConfirm=$('delete-account-backup-confirm');backupConfirm?.addEventListener('change',()=>{window.walletBackupDownloadCompleted=!!backupConfirm.checked&&!!window.walletBackupDownloadInitiated;});\n"
submit_pos = s.find(start)
if submit_pos < 0:
    raise SystemExit('Delete-account handler moved unexpectedly')
s = s[:submit_pos] + listener + s[submit_pos:]

if 'delete-account-backup-confirm' not in h:
    anchor = '<label class="confirm-delete-label"><input id="delete-account-confirm"'
    if anchor not in h:
        raise SystemExit('Delete-account confirmation checkbox in HTML not found')
    insert = '<label class="confirm-delete-label"><input id="delete-account-backup-confirm" type="checkbox" required> I have saved the downloaded ZIP and checked that it contains my data.</label>' + anchor
    h = h.replace(anchor, insert, 1)

app.write_text(s, encoding='utf-8')
html.write_text(h, encoding='utf-8')
print('Backup-before-delete guard V2 applied: browser downloads require explicit post-download user confirmation; native saves require a successful native save result.')
