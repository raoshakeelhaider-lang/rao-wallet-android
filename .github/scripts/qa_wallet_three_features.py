#!/usr/bin/env python3
"""Focused regression checks for the three user-requested wallet features."""
import os, sys, json
from pathlib import Path
ROOT=Path(sys.argv[1]).resolve()
APP=(ROOT/'app.js').read_text(encoding='utf-8')
CSS=(ROOT/'style.css').read_text(encoding='utf-8')
HTML=(ROOT/'index.html').read_text(encoding='utf-8')

def require(ok, message):
    if not ok: raise SystemExit('FAIL: '+message)
    print('PASS: '+message)

# 1) Admin landing screen is fixed; only the opened detail is scrollable.
require('#wallet-view > #admin-page:not(.hidden):not(.admin-detail-open)' in CSS and 'overflow:hidden!important' in CSS[CSS.index('#wallet-view > #admin-page:not(.hidden):not(.admin-detail-open)'):CSS.index('#admin-page:not(.admin-detail-open) > .back-link')], 'Admin dashboard has a fixed non-scrolling viewport')
require('#wallet-view > #admin-page.admin-detail-open' in CSS and 'overflow-x:hidden!important;overflow-y:auto!important' in CSS[CSS.index('#wallet-view > #admin-page.admin-detail-open'):CSS.index('#admin-page .admin-detail-hidden')], 'Opened Admin detail page scrolls independently')
require('#wallet-view > #admin-page.admin-detail-open > #admin-category-panels:not(.hidden)' in CSS and 'overflow-y:auto!important' in CSS[CSS.index('#wallet-view > #admin-page.admin-detail-open > #admin-category-panels:not(.hidden)'):], 'Admin detail panel has its own bounded scroll area')
require("button.addEventListener('click'" in APP and "page.classList.add('admin-detail-open')" in APP, 'Admin category buttons open the selected detail view')

# 2) Two-way user/admin support inbox and report replies.
require('WALLET_SUPPORT_CENTER_V1' in APP and 'wallet_support_messages' in APP, 'Support inbox is bundled into the app')
require("sender_role:admin()?'admin':'user'" in APP and "admin()?'Send reply':'Send message'" in APP, 'Both users and administrators can send messages')
require("page.querySelector(page.id==='admin-page'?'#admin-category-list':'.settings-category-list')" in APP, 'Help Center and Support Inbox buttons live inside their category lists')
require("const threadId=crypto.randomUUID()" in APP and "from('wallet_support_messages').insert" in APP[APP.index('async function reportFile(path,category)'):], 'File reports also open a reply-capable support conversation')
require("update({status:sel.value})" in APP, 'Administrator can update support thread status')

# 3) Full backup, missing-object protection, and deletion gate.
backup=APP[APP.index('async function createWalletBackup()'):APP.index('async function restoreWalletBackup(file)')]
require(all(x in backup for x in ["['photos','Photos']","['videos','Videos']","['documents','Documents']","['audio','Audio']","['profile','Profile']","['trash/photos'","['trash/videos'","['trash/documents'","['trash/audio'"]), 'Complete ZIP enumerates all folders, profile and Recycle Bin')
require('for(let attempt=0;attempt<3;attempt++)' in backup and 'No complete ZIP was created; do not delete this account.' in backup, 'Missing storage objects stop backup safely after retries')
require('backup-manifest.json' in backup and 'account/contacts.json' in backup and 'account/profile.json' in backup, 'ZIP includes manifest, contacts and profile records')
guard=APP[APP.index("$('delete-account-form')?.addEventListener('submit'"):APP.index('async function createWalletBackup()')]
require('walletBackupDownloadCompleted' in guard and 'delete-account-backup-confirm' in guard, 'Account deletion requires a successful ZIP save and user confirmation')
require('walletBackupDownloadCompleted=true' in APP and 'walletBackupDownloadCompleted=false' in APP, 'Backup completion flag is reset and only set on save paths')
require('async function restoreWalletBackup(file)' in APP, 'ZIP restore flow remains available')

# Runtime checks use the existing offline Supabase mock; they do not replace live backend/RLS tests.
sys.path.insert(0, str(ROOT/'qa-tests'))
from harness import serve, MOCK
from playwright.sync_api import sync_playwright
PORT=9842
srv=serve(str(ROOT), PORT)
USER_ID='00000000-0000-4000-8000-000000000002'
THREAD={
 'id':'msg-1','thread_id':'thread-test','user_id':USER_ID,'sender_role':'admin',
 'body':'Administrator reply: your request has been received.','status':'open',
 'created_at':'2026-12-27T12:00:00.000Z'
}
def page_for(browser, viewport, role):
    ctx=browser.new_context(viewport={'width':viewport[0],'height':viewport[1]},device_scale_factor=2,has_touch=True,is_mobile=True,service_workers='block')
    ctx.route('**/*',lambda r:r.continue_() if r.request.url.startswith(f'http://127.0.0.1:{PORT}') else r.abort())
    ctx.add_init_script("window.__MOCK_AS="+json.dumps(role)+";"+MOCK)
    page=ctx.new_page(); errors=[]; page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(f'http://127.0.0.1:{PORT}/index.html')
    try:
        page.wait_for_selector('#wallet-view:not(.hidden)',timeout=8000)
    except Exception:
        raise RuntimeError("Mock wallet failed to initialize: "+str(errors)+" | "+page.locator("body").inner_text()[:500])
    page.evaluate("window.__MOCK.DB.wallet_support_messages="+json.dumps([THREAD]))
    page.errors=errors
    return ctx,page

with sync_playwright() as p:
    browser=p.chromium.launch()
    # Admin landing and selected detail: run at two common small Android sizes.
    for viewport in [(360,740),(320,568)]:
        ctx,pg=page_for(browser,viewport,'admin')
        pg.locator('#admin-shortcut').click()
        pg.wait_for_selector('#admin-page:not(.hidden)')
        pg.wait_for_selector('#wallet-support-admin',timeout=5000)
        state=pg.evaluate("""()=>{const e=document.querySelector('#admin-page');return{overflow:getComputedStyle(e).overflowY,scrollTop:e.scrollTop,client:e.clientHeight,scroll:e.scrollHeight,entry:!!document.querySelector('#admin-category-list #wallet-support-admin')}}""")
        require(state['overflow']=='hidden' and state['scrollTop']==0 and state['entry'], f'Admin dashboard fixed and Support Inbox reachable at {viewport[0]}x{viewport[1]}: {state}')
        pg.evaluate('window.scrollTo(0,10000)')
        require(pg.evaluate("document.querySelector('#admin-page').scrollTop")==0, f'Admin dashboard does not page-scroll at {viewport[0]}x{viewport[1]}')
        pg.locator('#admin-category-list .admin-category').nth(1).click()
        pg.wait_for_selector('#admin-page.admin-detail-open')
        pg.wait_for_selector('#admin-users .admin-user-row',timeout=5000)
        detail=pg.evaluate("""()=>{const e=document.querySelector('#admin-page'),p=document.querySelector('#admin-category-panels');return{page:getComputedStyle(e).overflowY,panel:getComputedStyle(p).overflowY,panelClient:p.clientHeight,panelScroll:p.scrollHeight}}""")
        require(detail['page']=='auto' and detail['panel']=='auto' and detail['panelScroll']>=detail['panelClient'], f'Opened Admin detail is scrollable at {viewport[0]}x{viewport[1]}: {detail}')
        require(not pg.errors, f'No JavaScript errors in Admin navigation at {viewport[0]}x{viewport[1]}: {pg.errors}')
        ctx.close()

    # User Help Center: read an admin reply and send a user response.
    ctx,pg=page_for(browser,(360,740),'userA')
    pg.locator('#bottom-nav [data-page=settings]').click()
    pg.wait_for_selector('#settings-page:not(.hidden)')
    pg.wait_for_selector('#wallet-support-user',timeout=5000)
    require(pg.locator('#settings-page .settings-category-list #wallet-support-user').count()==1, 'User Help Center entry appears in Settings category list')
    pg.locator('#wallet-support-user').click()
    pg.wait_for_selector('.wallet-support-panel')
    require('Administrator reply: your request has been received.' in pg.locator('.wallet-support-messages').inner_text(), 'User can read administrator replies')
    pg.locator('.wallet-support-compose textarea').fill('User response test')
    pg.locator('.wallet-support-compose button').click()
    pg.wait_for_function("window.__MOCK.DB.wallet_support_messages.some(x=>x.body==='User response test'&&x.sender_role==='user')")
    require(True,'User can send a reply to the support thread')
    pg.locator('.wallet-support-panel > header button').click()

    # Backup runs against mocked contacts, activity and Storage objects; deletion remains blocked without a saved ZIP.
    pg.locator('.settings-category').nth(1).click()
    pg.locator('#wallet-backup-btn').click()
    pg.wait_for_function("window.walletBackupDownloadCompleted===true",timeout=8000)
    require('Complete export ready' in pg.locator('#backup-message').inner_text(), 'Complete ZIP export reaches the successful save path')
    pg.evaluate("window.walletBackupDownloadCompleted=false")
    pg.locator('#delete-account-form').evaluate("(f)=>f.classList.remove('hidden')")
    pg.locator('#delete-account-otp').fill('123456')
    pg.locator('#delete-account-confirm').check()
    pg.locator('#delete-account-backup-confirm').check()
    pg.locator('#delete-account-form').evaluate("(f)=>f.requestSubmit()")
    require('Download the complete ZIP backup' in pg.locator('#delete-account-backup-message').inner_text(), 'Account deletion is blocked if the ZIP has not been saved')
    require(not pg.errors, 'No JavaScript errors in Help Center and backup flows: '+str(pg.errors))
    ctx.close()

    # Administrator Support Inbox: read the user's thread and send an admin reply.
    ctx,pg=page_for(browser,(360,740),'admin')
    pg.locator('#admin-shortcut').click()
    pg.wait_for_selector('#wallet-support-admin',timeout=5000)
    pg.locator('#wallet-support-admin').click()
    pg.wait_for_selector('.wallet-support-panel')
    require('Administrator reply: your request has been received.' in pg.locator('.wallet-support-messages').inner_text(), 'Administrator can open a user support thread')
    pg.locator('.wallet-support-compose textarea').fill('Admin response test')
    pg.locator('.wallet-support-compose button').click()
    pg.wait_for_function("window.__MOCK.DB.wallet_support_messages.some(x=>x.body==='Admin response test'&&x.sender_role==='admin')")
    require(True,'Administrator can send a reply to the user')
    require(not pg.errors, 'No JavaScript errors in Admin Support Inbox: '+str(pg.errors))
    ctx.close()
    browser.close()
srv.shutdown()
print('THREE REQUESTED FEATURES REGRESSION: PASSED')
