#!/usr/bin/env python3
"""Runtime checks for Help Center entry points and complete ZIP export."""
import os, sys
from pathlib import Path
ROOT=Path(sys.argv[1]).resolve()
APP=(ROOT/'app.js').read_text(encoding='utf-8')
CSS=(ROOT/'style.css').read_text(encoding='utf-8')

def check(ok, label):
    if not ok: raise SystemExit('FAIL: '+label)
    print('PASS: '+label)

check('#wallet-view > #admin-page:not(.hidden):not(.admin-detail-open)' in CSS and 'overflow:hidden!important' in CSS, 'Admin dashboard is fixed and non-scrolling')
check('#wallet-view > #admin-page.admin-detail-open' in CSS and 'overflow-y:auto!important' in CSS, 'Opened Admin detail is scrollable')
check("page.querySelector(page.id==='admin-page'?'#admin-category-list':'.settings-category-list')" in APP, 'Support buttons are inside Admin and Settings category lists')
check("sender_role:admin()?'admin':'user'" in APP and "admin()?'Send reply':'Send message'" in APP, 'User and Admin message sending paths are present')
check("update({status:sel.value})" in APP, 'Admin support status update path is present')
check("const threadId=crypto.randomUUID()" in APP and "from('wallet_support_messages').insert" in APP[APP.index('async function reportFile(path,category)'):], 'File reports create reply-capable support threads')
backup=APP[APP.index('async function createWalletBackup()'):APP.index('async function restoreWalletBackup(file)')]
check(all(x in backup for x in ["['photos','Photos']","['videos','Videos']","['documents','Documents']","['audio','Audio']","['profile','Profile']","['trash/photos'","['trash/videos'","['trash/documents'","['trash/audio'"]), 'Complete backup covers all folders and Recycle Bin')
check('for(let attempt=0;attempt<3;attempt++)' in backup and 'No complete ZIP was created; do not delete this account.' in backup, 'Missing Storage objects fail safely after retries')
check('walletBackupDownloadCompleted' in APP and 'delete-account-backup-confirm' in APP, 'Deletion is gated by saved backup and user confirmation')
check("window.walletBackupDownloadInitiated=true" in APP, 'Browser backup download is recorded as initiated, not automatically saved')
check("backupConfirm?.addEventListener('change'" in APP and "!!backupConfirm.checked&&!!window.walletBackupDownloadInitiated" in APP, 'Browser backup requires an explicit post-download confirmation')
check("if(filename==='rao-personal-wallet-complete-data.zip')window.walletBackupDownloadCompleted=true" in APP, 'Native backup is marked complete only after native save succeeds')

sys.path.insert(0,str(ROOT/'qa-tests'))
from harness import serve,new_page
from playwright.sync_api import sync_playwright
PORT=9843
server=serve(str(ROOT),PORT)
with sync_playwright() as p:
    browser=p.chromium.launch()
    user=new_page(browser,PORT,(360,740),'userA')
    user.locator('#profile-open').click()
    user.wait_for_selector('#settings-page:not(.hidden)',timeout=5000)
    user.wait_for_selector('#wallet-support-user',timeout=7000)
    user.locator('#wallet-support-user').click()
    user.wait_for_selector('.wallet-support-panel',timeout=5000)
    check(user.locator('.wallet-support-compose textarea').get_attribute('placeholder')=='اپنی شکایت یا سوال لکھیں…','User Help Center opens a complaint composer')
    user.locator('.wallet-support-panel > header button').click()
    user.locator('.settings-category').nth(1).click()
    user.locator('#wallet-backup-btn').click()
    user.wait_for_timeout(2500)
    check('Complete export ready' in user.locator('#backup-message').inner_text(),'Complete ZIP export completes with the mock profile, contacts and Storage files')
    check(user.evaluate("window.walletBackupDownloadInitiated===true && window.walletBackupDownloadCompleted===false"),'Browser download initiation alone does not satisfy the deletion guard')
    user.evaluate("const c=document.querySelector('#delete-account-backup-confirm');c.checked=true;c.dispatchEvent(new Event('change',{bubbles:true}))")
    check(user.evaluate("window.walletBackupDownloadCompleted===true"),'Explicit confirmation after browser download satisfies the backup guard')
    user.evaluate("const c=document.querySelector('#delete-account-backup-confirm');c.checked=false;c.dispatchEvent(new Event('change',{bubbles:true}))")
    check(user.evaluate("window.walletBackupDownloadCompleted===false"),'Unchecking backup confirmation re-blocks account deletion')
    user.context.close()

    admin=new_page(browser,PORT,(360,740),'admin')
    if admin.locator('#admin-shortcut:visible').count(): admin.locator('#admin-shortcut').click()
    else: admin.locator('#admin-nav-item').click()
    admin.wait_for_selector('#admin-page:not(.hidden)',timeout=5000)
    admin.wait_for_selector('#wallet-support-admin',timeout=7000)
    admin.locator('#wallet-support-admin').click()
    admin.wait_for_selector('.wallet-support-panel',timeout=5000)
    check(admin.locator('.wallet-support-compose textarea').get_attribute('placeholder')=='Write a reply…','Admin Support Inbox opens a reply composer')
    admin.context.close()
    browser.close()
server.shutdown()
print('SUPPORT AND BACKUP UI CHECKS: PASSED')
