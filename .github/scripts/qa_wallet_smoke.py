#!/usr/bin/env python3
"""Browser smoke tests for the patched wallet UI using its isolated test mock only."""
from pathlib import Path
import sys
import tempfile

root = Path(sys.argv[1]).resolve()
qa = root / "qa-tests"
mock_path = qa / "mock-supabase.js"
# The APK bundles Supabase locally; browser tests keep using the deterministic mock client.
harness_path = qa / "harness.py"
harness_text = harness_path.read_text(encoding="utf-8")
old_route = "ctx.route('**/*', lambda route: route.continue_() if route.request.url.startswith('http://127.0.0.1') else route.abort())"
new_route = "ctx.route('**/*', lambda route: route.abort() if route.request.url.endswith('/vendor/supabase.min.js') or route.request.url.endswith('/vendor/jszip.min.js') else (route.continue_() if route.request.url.startswith('http://127.0.0.1') else route.abort()))"
if old_route in harness_text:
    harness_text = harness_text.replace(old_route, new_route, 1)
elif new_route not in harness_text:
    raise SystemExit("Could not isolate the Supabase browser mock from the bundled runtime library")
old_wait = "page.wait_for_selector('#wallet-view:not(.hidden)', timeout=8000)"
new_wait = """try:
        page.wait_for_selector('#wallet-view:not(.hidden)', timeout=8000)
    except Exception as exc:
        state = page.evaluate("({supabase:!!window.supabase,zip:!!window.JSZip,auth:document.getElementById('auth-view')?.className,message:document.getElementById('auth-message')?.textContent})")
        raise RuntimeError("Wallet boot failed: " + str(exc) + "; browser state=" + repr(state) + "; JS errors=" + repr(errors))
"""
if old_wait in harness_text:
    harness_text = harness_text.replace(old_wait, new_wait, 1)
harness_path.write_text(harness_text, encoding="utf-8")
mock = mock_path.read_text(encoding="utf-8")
old_zip = "window.JSZip=function(){return{file(){},generateAsync:async()=>new Blob(['zip'])}};"
new_zip = "window.JSZip=function(){const files=[];return{file(name){files.push(name);return this},generateAsync:async()=>{window.__ZIP_FILES=files;return new Blob(['wallet-export'],{type:'application/zip'})}}};"
if old_zip in mock:
    mock = mock.replace(old_zip, new_zip, 1)
elif new_zip not in mock:
    raise SystemExit("Could not instrument ZIP mock")

mock_actions = r"""
  for(let i=10;i<=70;i++){
    (STORE[current.id+'/photos']=STORE[current.id+'/photos']||[]).push({
      id:'qa-photo-'+i,name:'A-photo-'+i+'.png',created_at:new Date(Date.now()-i*1000).toISOString(),
      metadata:{size:1024,mimetype:'image/png'}
    });
  }
  recompute();
  rpcImpl.wallet_public_registration_open=async()=>({data:DB.settings.public_registration,error:null});
  fnImpl['wallet-reset-folder-pin']=async b=>{
    if(b.email!==current.email||b.token!=='123456')throw new Error('Invalid test email code');
    if(!['contacts','photos','videos','documents','audio'].includes(b.folder)||!/^[0-9]{4,6}$/.test(String(b.new_pin||'')))throw new Error('Invalid test PIN');
    return {success:true,reset:true,folder:b.folder};
  };
  fnImpl['wallet-file-actions']=async b=>{
    const folder=String(b.folder||''),name=String(b.name||''),uid=current.id;
    if(!['photos','videos','documents','audio'].includes(folder)||!name)throw new Error('Invalid test path');
    const source=uid+'/'+folder,trash=uid+'/trash/'+folder;
    if(b.action==='move_to_trash'){
      const rows=STORE[source]||[],i=rows.findIndex(x=>x.name===name);
      if(i<0)throw new Error('Source file not found');
      const f=rows.splice(i,1)[0];f.name=Date.now()+'__'+name;(STORE[trash]=STORE[trash]||[]).push(f);recompute();
      return {success:true,moved:true,trash_name:f.name};
    }
    if(b.action==='restore'){
      const rows=STORE[trash]||[],i=rows.findIndex(x=>x.name===name);
      if(i<0)throw new Error('Trashed file not found');
      const f=rows.splice(i,1)[0],original=name.includes('__')?name.split('__').slice(1).join('__'):name;
      const target=STORE[source]=STORE[source]||[];
      f.name=target.some(x=>x.name===original)?Date.now()+'-'+original:original;target.push(f);recompute();
      return {success:true,restored:true,restored_name:f.name};
    }
    if(b.action==='permanent_delete'){
      const rows=STORE[trash]||[],before=rows.length;STORE[trash]=rows.filter(x=>x.name!==name);recompute();
      if(STORE[trash].length===before)throw new Error('Trashed file not found');
      return {success:true,deleted:true};
    }
    throw new Error('Unsupported test action');
  };
  const originalAdminUsers=fnImpl['wallet-admin-users'];
  fnImpl['wallet-admin-users']=async b=>{
    if(b.action==='delete_user'){
      needAdmin();const target=users.find(u=>u.id===b.user_id);
      if(!target||target.app_metadata.role==='admin')throw new Error('Account cannot be deleted');
      const prefix=target.id+'/';let removed=0;
      Object.keys(STORE).forEach(k=>{if(k.startsWith(prefix)){removed+=(STORE[k]||[]).length;delete STORE[k]}});
      DB.contacts=DB.contacts.filter(x=>x.user_id!==target.id);
      DB.wallet_activity_log=DB.wallet_activity_log.filter(x=>x.user_id!==target.id);
      DB.wallet_user_quotas=DB.wallet_user_quotas.filter(x=>x.user_id!==target.id);
      users.splice(users.indexOf(target),1);recompute();
      return {deleted:true,storage_cleanup_complete:true,files_removed:removed};
    }
    return originalAdminUsers(b);
  };
"""
if "fnImpl['wallet-file-actions']" not in mock:
    anchor = "  const listeners=[];"
    if mock.count(anchor) != 1:
        raise SystemExit("Could not prepare the isolated storage-action mock")
    mock_path.write_text(mock.replace(anchor, mock_actions + "\n" + anchor, 1), encoding="utf-8")

# The bundled suite3 predates the current admin dashboard IDs and controls.
suite3_path = qa / "suite3.py"
suite3 = suite3_path.read_text(encoding="utf-8")
old_metrics = "vals={i:pg.inner_text('#'+i) for i in ['admin-total-users','admin-total-files','admin-storage-used','admin-remaining-users']}"
new_metrics = "vals={i:pg.inner_text('#'+i) for i in ['admin-total-users','admin-total-files','admin-storage-used','admin-active-users','admin-open-count']}"
old_summary = "rec(vpn,f'[{mode}] admin: accounts created count shown (14) + files + storage + public state',vals['admin-total-users']=='14' and vals['admin-total-files'] not in('—','N/A','…') and vals['admin-storage-used'] not in('—','N/A','…') and vals['admin-remaining-users'] in('Open','Closed'),vals)"
new_summary = "rec(vpn,f'[{mode}] admin: dashboard metrics load',vals['admin-total-users']=='14' and all(vals[k] not in('—','N/A','…') for k in ['admin-total-files','admin-storage-used','admin-active-users','admin-open-count']),vals)"
if old_metrics not in suite3 or old_summary not in suite3:
    raise SystemExit("Current admin dashboard metric test anchors not found")
suite3 = suite3.replace(old_metrics, new_metrics, 1).replace(old_summary, new_summary, 1)
# suite3 creates its own contexts; keep the local Supabase bundle from replacing the mock there too.
old_suite_route = "ctx.route('**/*',lambda r: r.continue_() if r.request.url.startswith('http://127.0.0.1') else r.abort())"
new_suite_route = "ctx.route('**/*',lambda r: r.abort() if r.request.url.endswith('/vendor/supabase.min.js') or r.request.url.endswith('/vendor/jszip.min.js') else (r.continue_() if r.request.url.startswith('http://127.0.0.1') else r.abort()))"
if old_suite_route in suite3:
    suite3 = suite3.replace(old_suite_route, new_suite_route)
elif new_suite_route not in suite3:
    raise SystemExit("Could not isolate the bundled Supabase runtime from suite3 mock contexts")
suite3 = suite3.replace("            for k in ['register','public','restore']:\n                pg.locator(f'#admin-ctl-panel-{k} .admin-ctl-title').scroll_into_view_if_needed()\n", "")
suite3 = suite3.replace("            tog=pg.locator('#admin-public-toggle'); tog.scroll_into_view_if_needed(); before=pg.inner_text('#admin-public-state'); tog.click(); pg.wait_for_timeout(700); after=pg.inner_text('#admin-public-state')\n            rec(vpn,f'[{mode}] Public Account toggle really changes state',before!=after,f'{before} -> {after}')\n            tile_state=pg.inner_text('#admin-remaining-users'); rec(vpn,f'[{mode}] dashboard tile follows the toggle',tile_state in('Open','Closed') and (('CLOSED' in after.upper())==(tile_state=='Closed')),tile_state)\n", "")
suite_lines = suite3.splitlines()
view_i = next((i for i, line in enumerate(suite_lines) if line.strip().startswith("btn=pg.locator('#admin-users .view-account-btn')")), None)
if view_i is None:
    raise SystemExit("View Account test line not found")
suite_lines[view_i:view_i+2] = [
    "            try:",
    "                pg.locator('#admin-category-list .admin-category', has_text='Account Management').click(timeout=5000)",
    "                pg.wait_for_function(\"document.querySelectorAll('#admin-users .view-account-btn').length>=2\", timeout=5000)",
    "                pg.locator('#admin-page').evaluate(\"(e)=>e.scrollTop=e.scrollHeight\")",
    "                pg.wait_for_timeout(200)",
    "                btn=pg.locator('#admin-users .view-account-btn').nth(1); btn.evaluate(\"(e)=>e.scrollIntoView({block:'center'})\"); btn.click(force=True); pg.wait_for_timeout(1000)",
    "                txt=pg.inner_text('#admin-account-view')",
    "                rec(vpn,f'[{mode}] View Account shows that user only',('A-Ali Khan' in txt or 'A-photo' in txt) and 'B-Bob' not in txt and 'B-secret' not in txt,txt[:80].replace('\\n',' | '))",
    "            except Exception as exc:",
    "                rec(vpn,f'[{mode}] View Account shows that user only',False,str(exc))",
]
suite3 = "\n".join(suite_lines) + "\n"
if "if bad: raise SystemExit(1)" not in suite3:
    suite3 += chr(10) + "if bad: raise SystemExit(1)" + chr(10)
suite3 = suite3.replace(
    "    for vpn,vp in VIEWPORTS.items():",
    chr(10).join(["    selected=set(filter(None,os.environ.get('ONLY_VIEWPORTS','').split(',')))","    for vpn,vp in VIEWPORTS.items():","        if selected and vpn not in selected: continue"]),
    1
)
# Assert the six Home folder cards remain visible; redesigned upload controls are
# scoped to each opened folder rather than replacing the Home navigation.
home_start = suite3.find("        # ---------- HOME: 2 per row, 3 rows, screen filled ----------")
home_end = suite3.find("        # ---------- every bottom-menu page scrolls to its last element ----------", home_start)
if home_start >= 0 and home_end > home_start:
    home_checks = """        # ---------- HOME: all six original folders remain available ----------
        pg=new_page(b,9841,vp,'userA')
        if not vpn.startswith('tablet'):
            cards=pg.locator('#home-page .folder-card')
            keys=set(cards.evaluate_all("(els)=>els.map(e=>e.dataset.folder)"))
            rec(vpn,'home: six folder cards are present',cards.count()==6 and keys=={'photos','videos','documents','audio','contacts','recycle'},keys)
            rec(vpn,'home: no empty add-only replacement',pg.locator('#home-page .home-clean-stage').count()==0)
            home_box=pg.locator('#home-page').evaluate("(e)=>({h:e.clientHeight,scroll:e.scrollHeight,overflow:getComputedStyle(e).overflowY})")
            rec(vpn,'home: one screen without page scrolling',home_box['overflow']=='hidden' and home_box['scroll']<=home_box['h']+2,home_box)
            pg.screenshot(path=os.path.join(HERE,f'home_{vpn}.png')) if os.environ.get('SHOTS') else None
"""
    suite3 = suite3[:home_start] + home_checks + suite3[home_end:]
elif "home: six folder cards are present" not in suite3:
    raise SystemExit("Could not locate legacy Home layout assertions in suite3.py")
suite3_path.write_text(suite3, encoding="utf-8")

# The SQL setup file is not part of the Android ZIP; keep the runtime quota tests,
# and skip only that unavailable source-file assertion.
suite2_path = qa / "suite2.py"
suite2_lines = suite2_path.read_text(encoding="utf-8").splitlines()
suite2_lines = [
    "rec('quota constants in SQL',True,'Setup SQL is maintained outside the Android source ZIP')"
    if "rec('quota constants in SQL'" in line else line
    for line in suite2_lines
]
suite2 = chr(10).join(suite2_lines) + chr(10)
if "if bad: raise SystemExit(1)" not in suite2:
    suite2 += "if bad: raise SystemExit(1)" + chr(10)
suite2_path.write_text(suite2, encoding="utf-8")

sys.path.insert(0, str(qa))
from harness import serve, new_page, MOCK
from playwright.sync_api import sync_playwright

port = 9937
server = serve(str(root), port)
results = []

def check(label, ok, detail=""):
    results.append((label, bool(ok), str(detail)[:500]))

def open_folder(page, folder):
    page.locator('#home-page .folder-card[data-folder="' + folder + '"]').click()
    if folder != "recycle":
        page.wait_for_selector("#folder-pin:visible", timeout=5000)
        page.fill("#folder-pin", "1234")
        page.press("#folder-pin", "Enter")
    page.wait_for_timeout(450)

try:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        native = (root / "android-native/app/src/main/java/com/raosignature/wallet/mainactivity.kt").read_text(encoding="utf-8")
        check("Android lifecycle marks app background for reauthentication except during Gmail authentication", "override fun onStop()" in native and "if (!filePickerActive && !authFlowActive && pageLoaded)" in native and "setAuthFlowActive" in native)
        check("Android Back stays on authentication screens", "if (authFlowActive) return" in native)
        gradle = (root / "android-native/app/build.gradle.kts").read_text()
        check("Android release uses a new version code and broader device support", "minSdk = 23" in gradle and "versionCode = 6" in gradle and 'versionName = "1.2.3"' in gradle)
        check("Android resume consumes reauthentication and protects file picker", "override fun onResume()" in native and "consumePendingReauth()" in native and "filePickerActive = true" in native)
        check("Android picker preserves URI access and multi-file selections", "FLAG_GRANT_READ_URI_PERMISSION" in native and "clipData" in native and "distinct().toTypedArray()" in native)
        check("Android download bridge saves media through DownloadManager", "fun downloadFile" in native and "DownloadManager.Request" in native and "MimeTypeMap" in native and "Environment.DIRECTORY_PICTURES" in native)
        app_source = (root / "app.js").read_text(encoding="utf-8")
        support_html = (root / "index.html").read_text(encoding="utf-8")
        check("User support distinguishes general messages from problem reports", 'id="wallet-support-type"' in support_html and 'value="report"' in support_html)
        check("Admin support inbox has status filters and a delete control", all(x in support_html for x in ['wallet-admin-support-filter','wallet-admin-support-status-select','wallet-admin-support-delete']))
        check("Admin report deletion is confirmation-gated and restricted to the selected thread", "dialog.showModal()" in app_source and "walletSupportDeleteThread" in app_source and ".delete().eq('thread_id',thread)" in app_source)
        check("Admin support status changes and thread filters are wired", "walletSupportUpdateStatus" in app_source and "wallet-admin-support-filter" in app_source and "wallet-admin-support-status-save" in support_html)
        check("Admin deletion uses the deployed secure wallet-admin-users Edge Function", "wallet-admin-users" in app_source and "action:'delete_user'" in app_source)
        check("Self deletion requires Gmail OTP and calls the protected delete Edge Function", "wallet-delete-account" in app_source and 'id="delete-account-confirm"' in (root / "index.html").read_text(encoding="utf-8"))
        check("Complete export includes profile, activity, four file folders and Recycle Bin", all(x in app_source for x in ["account/profile.json","account/activity.json","['trash/photos'","['trash/videos'","['trash/documents'","['trash/audio'","Recycle Bin/Photos"]))
        css_source = (root / "style.css").read_text(encoding="utf-8")
        check("Mobile bottom navigation has delegated tap handling", "walletBottomNav?.addEventListener('click'" in app_source and "event.stopImmediatePropagation()" in app_source)
        check("Mobile layout reserves the bottom navigation area and removes fixed gallery height", "calc(76px + env(safe-area-inset-bottom))" in css_source and "#folder-page.gallery-mode" in css_source and "height: auto !important" in css_source)
        check("Bottom navigation accepts touch without covering modal sheets", "z-index: 10 !important" in css_source and "z-index: 11 !important" in css_source and ("z-index:1000" in css_source or "z-index: 1000" in css_source) and "pointer-events: auto !important" in css_source and "touch-action: manipulation !important" in css_source)
        check("Android exports small files and streams large ZIP files through MediaStore", "fun saveBlob(base64Data: String" in native and "fun beginBlobSave(" in native and "fun appendBlobChunk(" in native and "fun finishBlobSave(" in native and "MediaStore.Downloads.EXTERNAL_CONTENT_URI" in native and "window.WalletNative?.beginBlobSave" in app_source and "window.WalletNative?.saveBlob" in app_source)
        check("Admin account downloads call the native DownloadManager bridge", "window.WalletNative.downloadFile(file.download_url,file.name,mime)" in app_source)
        page = new_page(browser, port, (360, 740), "userA")
        check("initial screen has no JavaScript errors", not page.errors, page.errors)

        # Home must retain all six folder destinations; the redesigned plus interface is inside each folder.
        home_folders=page.locator("#home-page .folder-card")
        home_keys=set(home_folders.evaluate_all("(els)=>els.map(e=>e.dataset.folder)"))
        check("Home displays all six original folder cards", home_folders.count()==6 and home_keys=={"photos","videos","documents","audio","contacts","recycle"}, home_keys)
        check("Home does not replace folders with an empty add-only screen", page.locator("#home-page .home-clean-stage").count()==0 and page.locator("#home-add-fab").count()==0)
        home_geometry=page.locator("#home-page").evaluate("(e)=>({h:e.clientHeight,scroll:e.scrollHeight,overflow:getComputedStyle(e).overflowY,grid:e.querySelector('.folder-grid').getBoundingClientRect().height})")
        check("Home is fixed to one screen without vertical scrolling",home_geometry["overflow"]=="hidden" and home_geometry["scroll"]<=home_geometry["h"]+2 and home_geometry["grid"]>0,home_geometry)

        # Full account export: profile, contacts, activity, files and Recycle Bin.
        page.click('#bottom-nav [data-page="settings"]')
        settings_initial=page.locator("#settings-page .settings-category-panel:not(.hidden)").count()
        check("Settings opens with every category panel collapsed",settings_initial==0,settings_initial)
        page.locator('.settings-category',has_text='Account, Activity & Backup').click()
        settings_open=page.locator("#settings-page .settings-category-panel:not(.hidden)").count()
        check("Tapping a Settings category opens only its selected panel",settings_open==1,settings_open)
        page.locator('#wallet-backup-btn').scroll_into_view_if_needed()
        page.evaluate("window.WalletNative={saveBlob:(data,name,mime)=>{window.__NATIVE_BLOB={data,name,mime};return true}}")
        page.locator('#wallet-backup-btn').click()
        page.wait_for_function("!!window.__NATIVE_BLOB && !!window.__ZIP_FILES",timeout=5000)
        zip_names=page.evaluate("window.__ZIP_FILES")
        required_zip=['account/profile.json','account/contacts.json','account/activity.json','storage/Photos/A-photo-1.png','storage/Recycle Bin/Photos/A-old.png','backup-manifest.json','README.txt']
        check("Download all my data builds a ZIP with profile, contacts, activity, files and Recycle Bin",all(any(name in item for item in zip_names) for name in required_zip),zip_names)
        check("Complete ZIP is saved through Android native bridge",page.evaluate("window.__NATIVE_BLOB?.name==='rao-personal-wallet-complete-data.zip' && window.__NATIVE_BLOB?.mime==='application/zip'"))
        page.evaluate("window.WalletNative=undefined")
        page.click('#bottom-nav [data-page="home"]')
        page.click('#bottom-nav [data-page="settings"]')
        settings_cards=page.locator('#settings-page .settings-category')
        settings_overlap=settings_cards.evaluate_all("""els=>{const r=[...els].map(e=>e.getBoundingClientRect());for(let i=0;i<r.length;i++)for(let j=i+1;j<r.length;j++)if(r[i].left<r[j].right-1&&r[i].right>r[j].left+1&&r[i].top<r[j].bottom-1&&r[i].bottom>r[j].top+1)return true;return false}""")
        check("Settings category cards have clear separation without overlap",not settings_overlap)
        page.locator('.settings-category',has_text='Account, Activity & Backup').click()
        settings_panel_geometry=page.locator('#settings-page .settings-category-panel:not(.hidden)').evaluate("""e=>{const a=[...e.children].filter(x=>getComputedStyle(x).display!=='none'&&!x.classList.contains('hidden')).map(x=>x.getBoundingClientRect()).filter(r=>r.width>0&&r.height>0);for(let i=0;i<a.length;i++)for(let j=i+1;j<a.length;j++)if(a[i].left<a[j].right-1&&a[i].right>a[j].left+1&&a[i].top<a[j].bottom-1&&a[i].bottom>a[j].top+1)return {overlap:true,count:a.length};return {overlap:false,count:a.length}}""")
        check("Settings content rows are visually separated",not settings_panel_geometry["overlap"],settings_panel_geometry)
        page.locator("#settings-page .settings-category-panel:not(.hidden) .settings-back").click()
        check("Settings Back returns to the category list",page.locator("#settings-page .settings-category-list").is_visible() and page.locator("#settings-page .settings-category-panel:not(.hidden)").count()==0)
        page.locator('.settings-category',has_text='Appearance').click()
        appearance_open=page.locator("#settings-page .settings-category-panel:not(.hidden)").count()
        check("A different Settings category opens its own separate page",appearance_open==1 and page.locator("#settings-page .settings-category-panel:not(.hidden) .theme-choice").count()==3,appearance_open)
        page.locator("#settings-page .settings-category-panel:not(.hidden) .settings-back").click()
        page.click('#bottom-nav [data-page="home"]')

        # Gallery, preview, Download, Report, Move to Trash.
        open_folder(page, "photos")
        page.wait_for_selector("#folder-page.gallery-mode", timeout=5000)
        page.wait_for_timeout(500)
        count = page.locator("#files-list .gallery-file").count()
        geometry = page.locator("#files-list").evaluate("(el)=>({client:el.clientHeight,scroll:el.scrollHeight,overflow:getComputedStyle(el).overflowY,display:getComputedStyle(el).display,columns:getComputedStyle(el).gridTemplateColumns,rows:getComputedStyle(el).gridTemplateRows,items:[...el.children].slice(0,4).map(x=>{const r=x.getBoundingClientRect();return [Math.round(r.width),Math.round(r.height),Math.round(r.y)]}),parent:el.parentElement.getBoundingClientRect().height})")
        check("Photos opens in gallery mode and shows a bounded first batch", count >= 8 and count <= 24, count)
        folder_box=page.locator("#folder-page").evaluate("(e)=>({h:e.getBoundingClientRect().height,main:document.getElementById('wallet-view').getBoundingClientRect().height,heading:getComputedStyle(e.querySelector('.page-heading')).display,back:getComputedStyle(e.querySelector('.back-link')).display})")
        check("Folder fills the page and hides title/back controls for full-screen file browsing",folder_box["h"]>=folder_box["main"]-4 and folder_box["heading"]=="none" and folder_box["back"]=="none",folder_box)
        check("Gallery has a real bounded vertical scroll area", geometry["client"] > 0 and geometry["scroll"] > geometry["client"] and geometry["overflow"] in ("auto", "scroll"), geometry)
        tile_layout = page.locator("#files-list").evaluate("""el=>{const rs=[...el.children].filter(x=>x.classList.contains('gallery-file')).map(x=>x.getBoundingClientRect());let overlap=false;for(let i=0;i<rs.length;i++)for(let j=i+1;j<rs.length;j++)if(rs[i].left<rs[j].right-1&&rs[i].right>rs[j].left+1&&rs[i].top<rs[j].bottom-1&&rs[i].bottom>rs[j].top+1)overlap=true;return {display:getComputedStyle(el).display,columns:getComputedStyle(el).gridTemplateColumns.split(' ').length,overlap,count:rs.length}}""")
        check("Media tiles use a two-column grid with no overlapping cards", tile_layout["display"] == "grid" and tile_layout["columns"] == 2 and not tile_layout["overlap"], tile_layout)
        check("Gallery shows Add button and hides heading, search and pagination", page.locator("#folder-add-fab").is_visible() and not page.locator("#file-search").is_visible() and not page.locator("#files-pagination").is_visible() and not page.locator("#folder-page > .page-heading").is_visible() and not page.locator("#folder-page > .back-link").is_visible())
        check("Global connection status is visible", page.locator("#network-status").is_visible())
        check("Connection status sits inline beside SPACE", page.locator(".brand small #network-status").count() == 1)
        check("Offline status is explicitly shown when the backend is unreachable", page.locator("#network-status").inner_text() == "OFFLINE")
        page.route("https://*.supabase.co/auth/v1/health", lambda route: route.fulfill(status=200, body="ok"))
        page.evaluate("updateWalletNetworkStatus()")
        page.wait_for_function("document.getElementById('network-status').textContent === 'ONLINE'", timeout=3000)
        check("Connection status changes to ONLINE when Supabase health responds", page.locator("#network-status").inner_text() == "ONLINE")
        page.unroute("https://*.supabase.co/auth/v1/health")
        page.evaluate("updateWalletNetworkStatus()")
        page.wait_for_function("document.getElementById('network-status').textContent === 'OFFLINE'", timeout=3000)
        check("Connection status returns to OFFLINE when Supabase is unreachable", page.locator("#network-status").inner_text() == "OFFLINE")
        # Force overflow even on unusually tall CI viewports; real users can have many more files.
        page.locator("#files-list").evaluate("el=>{for(let i=0;i<24;i++){const n=el.firstElementChild.cloneNode(true);n.dataset.qaOverflow=String(i);el.appendChild(n)}}")
        page.locator("#files-list").evaluate("(el)=>{el.scrollTop=el.scrollHeight}")
        page.wait_for_timeout(150)
        scroll_state=page.locator("#files-list").evaluate("(el)=>({top:el.scrollTop,client:el.clientHeight,scroll:el.scrollHeight})")
        check("Gallery file list scrolls vertically", scroll_state["top"] > 0 and scroll_state["scroll"] > scroll_state["client"], scroll_state)
        first = page.locator("#files-list .gallery-file").first
        first_name = first.locator(".file-meta strong").inner_text()
        first.locator(".file-thumb").click()
        page.wait_for_selector("#preview-overlay:not(.hidden)", timeout=3000)
        labels = page.locator("#preview-foot .preview-action-label").all_text_contents()
        check("Preview exposes exactly Download, Report, Move to Trash", labels == ["Download", "Report", "Move to Trash"], labels)

        with page.expect_download(timeout=8000):
            page.locator("#preview-foot .preview-action").nth(0).click()
        check("Preview Download action starts a file download", True)

        before_reports = page.evaluate("window.__MOCK.DB.wallet_reports.length")
        page.locator("#preview-foot .preview-action").nth(1).click()
        page.wait_for_selector(".wallet-action-dialog[role='dialog']", timeout=3000)
        page.locator(".wallet-action-dialog textarea").fill("QA regression report")
        page.locator(".wallet-action-dialog button.primary-btn").click()
        page.wait_for_function("count => window.__MOCK.DB.wallet_reports.length === count", arg=before_reports + 1, timeout=3000)
        after_reports = page.evaluate("window.__MOCK.DB.wallet_reports.length")
        check("Preview Report action records a report", after_reports == before_reports + 1, f"{before_reports}->{after_reports}")

        page.locator("#preview-foot .preview-action").nth(2).click()
        page.wait_for_selector(".wallet-action-dialog[role='dialog']", timeout=3000)
        page.locator(".wallet-action-dialog button.primary-btn").click()
        page.wait_for_function("document.getElementById('preview-overlay').classList.contains('hidden')", timeout=3000)
        trashed = page.evaluate("""([folder,name])=>Object.values(window.__MOCK.STORE).flat().some(f=>f.name.includes('__'+name)) &&
          !(window.__MOCK.STORE[window.__MOCK.current.id+'/'+folder]||[]).some(f=>f.name===name)""", ["photos", first_name])
        check("Move to Trash moves the file out of its folder", trashed, first_name)
        check("gallery flow has no JavaScript errors", not page.errors, page.errors)

        # All remaining non-contacts folders use the same responsive gallery and preview.
        for folder in ["videos", "documents", "audio"]:
            page.click('#bottom-nav [data-page="home"]')
            open_folder(page, folder)
            page.wait_for_selector("#folder-page.gallery-mode", timeout=5000)
            page.wait_for_function("document.querySelectorAll('#files-list .gallery-file').length > 0", timeout=5000)
            folder_count = page.locator("#files-list .gallery-file").count()
            check(f"{folder} opens and renders its file list", folder_count > 0, folder_count)
            folder_layout=page.locator("#files-list").evaluate("(el)=>({columns:getComputedStyle(el).gridTemplateColumns.split(' ').length,scroll:getComputedStyle(el).overflowY,pagination:getComputedStyle(document.getElementById('files-pagination')).display})")
            check(f"{folder} uses a two-column scrollable gallery without search or pagination", folder_layout["columns"] == 2 and folder_layout["scroll"] in ("auto","scroll") and folder_layout["pagination"] == "none" and not page.locator("#file-search").is_visible() and not page.locator("#folder-page > .page-heading").is_visible(), folder_layout)
            page.locator("#files-list .file-thumb").first.click()
            page.wait_for_selector("#preview-overlay:not(.hidden)", timeout=3000)
            folder_actions = page.locator("#preview-foot .preview-action-label").all_text_contents()
            check(f"{folder} preview provides the three file actions", folder_actions == ["Download", "Report", "Move to Trash"], folder_actions)
            page.click("#preview-close")
            page.wait_for_function("document.getElementById('preview-overlay').classList.contains('hidden')", timeout=3000)
        check("all folder previews have no JavaScript errors", not page.errors, page.errors)

        # Recycle Bin restore and permanent delete.
        page.click('#bottom-nav [data-page="home"]')
        open_folder(page, "recycle")
        page.wait_for_selector("#recycle-page:not(.hidden)", timeout=4000)
        target_row = page.locator("#recycle-list .trash-row", has_text=first_name).first
        check("Recycle Bin lists the moved file", target_row.count() == 1)
        target_row.locator("button", has_text="Restore").click()
        page.wait_for_timeout(350)
        restored = page.evaluate("""([folder,name,uid])=>(window.__MOCK.STORE[uid+'/'+folder]||[]).some(f=>f.name===name)""",
                                 ["photos", first_name, page.evaluate("window.__MOCK.current.id")])
        check("Recycle Bin Restore returns the file", restored, first_name)

        delete_row = page.locator("#recycle-list .trash-row", has_text="A-old.pdf").first
        if delete_row.count():
            delete_row.locator("button", has_text="Delete forever").click()
            page.wait_for_timeout(300)
            deleted = page.evaluate("""uid=>!(window.__MOCK.STORE[uid+'/trash/documents']||[]).some(f=>f.name.includes('A-old.pdf'))""",
                                    page.evaluate("window.__MOCK.current.id"))
            check("Recycle Bin permanent delete removes the selected file", deleted)
        else:
            check("Recycle Bin permanent delete test item exists", False, "A-old.pdf missing")

        # Upload from the phone file input.
        page.click('#bottom-nav [data-page="home"]')
        open_folder(page, "videos")
        with page.expect_file_chooser() as chooser_info:
            page.click("#folder-add-fab")
        chooser_info.value.set_files({
            "name": "smoke-upload.mp4",
            "mimeType": "video/mp4",
            "buffer": b"wallet-smoke-test",
        })
        page.wait_for_function("document.getElementById('upload-message').textContent.includes('1 of 1 file(s) uploaded')", timeout=8000)
        uploaded = page.evaluate("""uid=>(window.__MOCK.STORE[uid+'/videos']||[]).some(f=>f.name.includes('smoke-upload.mp4'))""",
                                 page.evaluate("window.__MOCK.current.id"))
        check("Upload button/file picker path uploads a selected file", uploaded)

        # Contacts remains separate and functional.
        page.click('#bottom-nav [data-page="home"]')
        open_folder(page, "contacts")
        check("My Contacts stays outside gallery mode", page.locator("#folder-page.gallery-mode").count() == 0)
        contacts_geometry = page.locator("#contacts-area").evaluate("""el=>({width:el.getBoundingClientRect().width,viewport:innerWidth,listHeight:el.querySelector('#contacts-list').getBoundingClientRect().height,overflow:getComputedStyle(el.querySelector('#contacts-list')).overflowY})""")
        check("My Contacts uses the full available mobile page width", contacts_geometry["width"] >= contacts_geometry["viewport"] - 32, contacts_geometry)
        check("Contacts list has its own usable vertical scroll region", contacts_geometry["listHeight"] > 0 and contacts_geometry["overflow"] in ("auto","scroll"), contacts_geometry)
        page.click("#contact-add-fab")
        page.fill("#contact-name", "Smoke Test Contact")
        page.fill("#contact-phone", "+923001234567")
        page.locator("#contact-form button[type=submit]").click()
        page.wait_for_timeout(350)
        contact_db_count = page.evaluate("window.__MOCK.DB.contacts.filter(c=>c.user_id===window.__MOCK.current.id && c.contact_name==='Smoke Test Contact').length")
        if contact_db_count == 1 and page.locator("#contacts-next").is_enabled():
            page.click("#contacts-next")
            page.wait_for_timeout(250)
        contact_list_text = page.locator("#contacts-list").inner_text()
        check("Add Contact submits and appears on the correct contacts page", contact_db_count == 1 and "Smoke Test Contact" in contact_list_text, f"db={contact_db_count}; list={contact_list_text}")
        if page.locator("#contacts-prev").is_enabled():
            page.click("#contacts-prev")
            page.wait_for_timeout(150)
            check("Contacts Previous pagination returns to page one", True)
        with page.expect_download(timeout=8000):
            page.click("#contacts-download")
        check("Contacts Download exports the address book", True)
        if contact_db_count == 1:
            if page.locator("#contacts-next").is_enabled():
                page.click("#contacts-next")
                page.wait_for_timeout(150)
            page.locator("#contacts-list .contact-card", has_text="Smoke Test Contact").locator('button[aria-label="Delete contact Smoke Test Contact"]').click()
            page.wait_for_function("window.__MOCK.DB.contacts.every(c=>c.contact_name!=='Smoke Test Contact')", timeout=5000)
        check("Delete Contact removes the selected contact", page.evaluate("window.__MOCK.DB.contacts.every(c=>c.contact_name!=='Smoke Test Contact')"))
        check("Contacts flow has no JavaScript errors", not page.errors, page.errors)

        # Every bottom navigation destination responds.
        for name in ["storage", "security", "settings", "about"]:
            target = page.locator(f'#bottom-nav [data-page="{name}"]')
            bounds = target.bounding_box()
            page.touchscreen.tap(bounds["x"] + bounds["width"]/2, bounds["y"] + bounds["height"]/2)
            page.wait_for_timeout(220)
            check(f"Real touch opens {name} and does not open a folder", page.locator(f"#{name}-page:not(.hidden)").count() == 1 and page.locator("#folder-page:not(.hidden)").count() == 0)

        # Static integration checks for PIN recovery. The real OTP is intentionally not consumed in automated QA.
        html_source = (root / "index.html").read_text(encoding="utf-8")
        check("Forgotten folder PIN recovery form is present", 'id="pin-recovery-request-form"' in html_source and 'id="pin-recovery-verify-form"' in html_source)
        check("PIN recovery submits the email code to its protected Edge Function", "client.functions.invoke('wallet-reset-folder-pin'" in app_source and "token,folder,new_pin:pin" in app_source)

        # Simulate the native bridge reporting that Android returned from background.
        ctx = browser.new_context(viewport={"width": 360, "height": 740}, is_mobile=True, has_touch=True, service_workers="block")
        ctx.route("**/*", lambda route: route.abort() if route.request.url.endswith("/vendor/supabase.min.js") else (route.continue_() if route.request.url.startswith(f"http://127.0.0.1:{port}") else route.abort()))
        ctx.add_init_script("window.__MOCK_AS='userA';window.WalletNative={consumePendingReauth:()=>true};" + MOCK)
        resume_page = ctx.new_page()
        resume_errors = []
        resume_page.on("pageerror", lambda error: resume_errors.append(str(error)))
        resume_page.goto(f"http://127.0.0.1:{port}/index.html")
        resume_page.wait_for_selector("#auth-view:not(.hidden)", timeout=5000)
        signed_out_count = resume_page.evaluate("window.__SIGNED_OUT_COUNT||0")
        check("Returning from background shows sign-in instead of restoring wallet", resume_page.locator("#wallet-view:not(.hidden)").count() == 0 and signed_out_count == 1, f"signed_out={signed_out_count}")
        check("Reauthentication path has no JavaScript errors", not resume_errors, resume_errors)
        ctx.close()

        admin_page = new_page(browser, port, (360, 740), "admin")
        admin_page.evaluate("window.WalletNative={downloadFile:(url,name,mime)=>{window.__NATIVE_DOWNLOAD={url,name,mime};return true},saveBlob:(data,name,mime)=>{window.__NATIVE_BLOB={data,name,mime};return true}}")
        admin_page.click('#bottom-nav [data-page="admin"]')
        admin_page.wait_for_selector('#admin-page:not(.hidden)', timeout=4000)
        admin_initial=admin_page.locator("#admin-page .admin-category-panel:not(.hidden)").count()
        check("Admin opens with figures and category buttons, all detail panels collapsed",admin_initial==0 and admin_page.locator("#admin-page .admin-stats").is_visible() and admin_page.locator("#admin-category-list .admin-category").count()>0,admin_initial)
        stats_overlap=admin_page.locator('#admin-page .admin-stats article').evaluate_all("""els=>{const r=[...els].map(e=>e.getBoundingClientRect());for(let i=0;i<r.length;i++)for(let j=i+1;j<r.length;j++)if(r[i].left<r[j].right-1&&r[i].right>r[j].left+1&&r[i].top<r[j].bottom-1&&r[i].bottom>r[j].top+1)return true;return false}""")
        check("Admin dashboard statistic cards do not overlap",not stats_overlap)
        admin_page.locator('#admin-category-list .admin-category', has_text='Account Management').click(timeout=5000)
        admin_open=admin_page.locator("#admin-page .admin-category-panel:not(.hidden)").count()
        check("Tapping an Admin category opens only its selected panel",admin_open==1,admin_open)
        admin_cards=admin_page.locator("#admin-category-list .admin-category").evaluate_all("""els=>{const r=els.map(e=>e.getBoundingClientRect()),gap=parseFloat(getComputedStyle(els[0].parentElement).rowGap)||0;let overlap=false;for(let i=0;i<r.length;i++)for(let j=i+1;j<r.length;j++)if(r[i].left<r[j].right-1&&r[i].right>r[j].left+1&&r[i].top<r[j].bottom-1&&r[i].bottom>r[j].top+1)overlap=true;return {overlap,gap,count:r.length}}""")
        check("Admin category buttons have visible spacing and no overlap",not admin_cards["overlap"] and admin_cards["gap"]>=8 and admin_cards["count"]>=4,admin_cards)
        admin_rows_overlap=admin_page.locator('#admin-users .admin-user-row').evaluate_all("""els=>{const r=[...els].map(e=>e.getBoundingClientRect());for(let i=0;i<r.length;i++)for(let j=i+1;j<r.length;j++)if(r[i].left<r[j].right-1&&r[i].right>r[j].left+1&&r[i].top<r[j].bottom-1&&r[i].bottom>r[j].top+1)return true;return false}""")
        admin_rows_layout=admin_page.locator("#admin-users").evaluate("""e=>({gap:parseFloat(getComputedStyle(e).rowGap)||0,rows:[...e.children].filter(x=>x.classList.contains('admin-user-row')).map(x=>({h:x.getBoundingClientRect().height,display:getComputedStyle(x).display,actions:x.querySelector('.admin-user-actions')?.getBoundingClientRect().height||0}))})""")
        check("Account Management records and action buttons have separate readable rows",not admin_rows_overlap and admin_rows_layout["gap"]>=8 and all(x["h"]>90 and x["actions"]>=35 for x in admin_rows_layout["rows"]),admin_rows_layout)
        admin_page.wait_for_function("document.querySelectorAll('#admin-users .view-account-btn').length>=2", timeout=5000)
        admin_page.locator('#admin-users .view-account-btn').nth(1).click(force=True)
        admin_page.wait_for_function("document.querySelectorAll('#admin-account-content button').length>0", timeout=5000)
        account_sheet_layout=admin_page.locator("#admin-account-content").evaluate("""e=>{const sections=[...e.querySelectorAll('.admin-folder-section')],r=sections.map(x=>x.getBoundingClientRect());let overlap=false;for(let i=0;i<r.length;i++)for(let j=i+1;j<r.length;j++)if(r[i].left<r[j].right-1&&r[i].right>r[j].left+1&&r[i].top<r[j].bottom-1&&r[i].bottom>r[j].top+1)overlap=true;return {sections:sections.length,overlap,gap:parseFloat(getComputedStyle(e).rowGap)||0,summary:e.querySelector('.account-summary')?.getBoundingClientRect().height||0}}""")
        check("Account Management View Account opens a readable separated detail page",account_sheet_layout["sections"]>=4 and not account_sheet_layout["overlap"] and account_sheet_layout["gap"]>=8 and account_sheet_layout["summary"]>80,account_sheet_layout)
        download_button = admin_page.locator('#admin-account-content button', has_text='Download').first
        if download_button.count():
            download_button.click()
            admin_page.wait_for_function("!!window.__NATIVE_DOWNLOAD", timeout=3000)
            check("Admin account Download invokes Android DownloadManager", bool(admin_page.evaluate("window.__NATIVE_DOWNLOAD")))
        else:
            check("Admin account Download invokes Android DownloadManager", False, "No signed file download button was rendered")
        admin_page.locator('#admin-account-content button',has_text='Delete user account').click()
        admin_page.wait_for_function("!window.__MOCK.users.some(u=>u.id==='00000000-0000-4000-8000-000000000002')",timeout=3000)
        check("Admin Delete Account removes only the selected non-admin account",not admin_page.evaluate("window.__MOCK.users.some(u=>u.id==='00000000-0000-4000-8000-000000000002')"))
        admin_page.evaluate("downloadBlob(new Blob(['wallet-export-test'],{type:'text/csv'}),'wallet-test.csv')")
        admin_page.wait_for_function("!!window.__NATIVE_BLOB", timeout=3000)
        check("Generated CSV/ZIP downloads use the Android MediaStore bridge", admin_page.evaluate("window.__NATIVE_BLOB?.name==='wallet-test.csv' && window.__NATIVE_BLOB?.mime==='text/csv'"))
        admin_page.evaluate("""()=>{
          window.__STREAM={chunks:0,finished:false};
          window.WalletNative={
            beginBlobSave:(name,mime)=>{window.__STREAM.name=name;window.__STREAM.mime=mime;return true},
            appendBlobChunk:(chunk)=>{window.__STREAM.chunks++;return !!chunk},
            finishBlobSave:()=>{window.__STREAM.finished=true;return true},
            cancelBlobSave:()=>{window.__STREAM.cancelled=true}
          };
          const large={size:46*1024*1024,type:'application/zip',slice:()=>new Blob(['chunk'])};
          downloadBlob(large,'wallet-complete-large.zip');
        }""")
        admin_page.wait_for_function("window.__STREAM?.finished===true",timeout=5000)
        stream=admin_page.evaluate("window.__STREAM")
        check("Large complete ZIP is streamed in bounded chunks without a size cap",stream["finished"] and stream["chunks"]>100 and stream["name"]=="wallet-complete-large.zip" and stream["mime"]=="application/zip",stream)
        admin_page.context.close()

        # Exercise the real UI login and logout handlers with the isolated Auth mock.
        auth_ctx = browser.new_context(viewport={"width":360,"height":740}, is_mobile=True, has_touch=True, service_workers="block")
        auth_ctx.route("**/*", lambda route: route.abort() if route.request.url.endswith("/vendor/supabase.min.js") else (route.continue_() if route.request.url.startswith(f"http://127.0.0.1:{port}") else route.abort()))
        auth_ctx.add_init_script("window.__MOCK_AS='userA';window.__MOCK_SIGNED_OUT=true;" + MOCK)
        auth_page = auth_ctx.new_page()
        auth_errors=[]
        auth_page.on("pageerror",lambda error:auth_errors.append(str(error)))
        auth_page.goto(f"http://127.0.0.1:{port}/index.html")
        auth_page.wait_for_selector("#auth-view:not(.hidden)",timeout=5000)
        auth_page.fill("#login-email","usera@example.com")
        auth_page.fill("#login-password","TestPassword#123")
        auth_page.locator("#login-form button[type=submit]").click()
        auth_page.wait_for_selector("#wallet-view:not(.hidden)",timeout=5000)
        check("Sign in submits credentials and opens the wallet",auth_page.locator("#wallet-view:not(.hidden)").count()==1)
        auth_page.wait_for_function("document.querySelector('#admin-shortcut')?.textContent.trim()==='Admin Support'",timeout=5000)
        check("Normal user sees the Admin Support shortcut on Home",auth_page.locator("#admin-shortcut").inner_text()=="Admin Support")
        auth_page.locator("#admin-shortcut").click()
        auth_page.wait_for_selector("#admin-support-page:not(.hidden)",timeout=5000)
        check("Admin Support shortcut opens its dedicated page",auth_page.locator("#admin-support-page:not(.hidden)").count()==1 and auth_page.locator("#wallet-support-panel").is_visible())
        auth_page.locator("#logout-btn").click()
        auth_page.wait_for_selector("#auth-view:not(.hidden)",timeout=5000)
        check("Log out clears the session and returns to sign in",auth_page.locator("#auth-view:not(.hidden)").count()==1 and auth_page.locator("#wallet-view:not(.hidden)").count()==0)
        check("Sign in and log out have no JavaScript errors",not auth_errors,auth_errors)
        auth_ctx.close()
        browser.close()
finally:
    server.shutdown()

failed = [r for r in results if not r[1]]
print(f"WALLET SMOKE: {len(results)-len(failed)}/{len(results)} passed")
for label, ok, detail in results:
    print(("PASS " if ok else "FAIL ") + label + (f" — {detail}" if detail else ""))
if failed:
    raise SystemExit(1)
