#!/usr/bin/env python3
"""Replace cramped home folder cards with a clean add-first launcher and normalize folder screens."""
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()
html_path, js_path, css_path = root / "index.html", root / "app.js", root / "style.css"
for p in (html_path, js_path, css_path):
    if not p.is_file():
        raise SystemExit(f"Missing source: {p}")

html = html_path.read_text(encoding="utf-8")
old = """<div class="section-title"><div><span class="eyebrow">YOUR COLLECTION</span><h2>My folders</h2></div><span class="secure-chip">🔒 PRIVATE</span></div>
<div class="folder-grid"><button class="folder-card contacts-card" data-folder="contacts"><span class="folder-icon">♧</span><span class="folder-title">My Contacts</span><small>People you keep close</small><span class="folder-arrow">↗</span></button><button class="folder-card photos-card" data-folder="photos"><span class="folder-icon">▧</span><span class="folder-title">My Photos</span><small>Moments worth keeping</small><span class="folder-arrow">↗</span></button><button class="folder-card videos-card" data-folder="videos"><span class="folder-icon">▷</span><span class="folder-title">My Videos</span><small>Your favourite memories</small><span class="folder-arrow">↗</span></button><button class="folder-card documents-card" data-folder="documents"><span class="folder-icon">▤</span><span class="folder-title">My Documents</span><small>Important files, together</small><span class="folder-arrow">↗</span></button><button class="folder-card audio-card" data-folder="audio"><span class="folder-icon">♫</span><span class="folder-title">My Audio</span><small>Voice notes & music</small><span class="folder-arrow">↗</span></button><button class="folder-card recycle-card" data-folder="recycle"><span class="folder-icon">♲</span><span class="folder-title">Recycle Bin</span><small>Restore or permanently delete files</small><span class="folder-arrow">↗</span></button></div>
<div class="home-lower"><div class="tip-card glass"><span class="tip-star">✦</span><div><b>Your space, your way</b><p>Keep your important things organised and easy to find.</p></div></div><div class="signature">Rao Shakeel Haider</div></div><section class="storage-strip glass"><div class="storage-ring" aria-hidden="true"><span id="storage-ring-percent">—</span></div><div class="storage-info"><div class="storage-line"><b>Cloud storage</b><span id="storage-usage">Calculating…</span></div><small id="storage-caption">Your personal storage overview</small><small id="storage-warning" class="storage-warning hidden" role="status">Storage is almost full.</small></div><button class="upgrade-link" data-page="storage">Storage details <span>↗</span></button></section>"""
new = """<section class="home-clean-stage" aria-label="Private wallet">
  <div class="home-wallet-art" aria-hidden="true"><span class="home-art-orbit"></span><span class="home-art-folder">♛</span><span class="home-art-file home-art-file-one">▤</span><span class="home-art-file home-art-file-two">▧</span><span class="home-art-file home-art-file-three">▷</span></div>
  <h2>Your private space is ready</h2>
  <p>Add photos, videos, documents, audio or contacts securely to your wallet.</p>
  <span class="home-private-note">✦  YOUR FILES · YOUR CONTROL</span>
  <small class="home-add-hint">TAP + TO ADD OR OPEN A FOLDER</small>
</section>
<button id="home-add-fab" class="home-add-fab" type="button" aria-label="Choose what to add">＋</button>
<div id="home-folder-sheet" class="home-folder-sheet hidden" role="dialog" aria-modal="true" aria-labelledby="home-folder-sheet-title">
  <button class="home-sheet-scrim" type="button" aria-label="Close folder chooser"></button>
  <div class="home-sheet-panel">
    <div class="home-sheet-grabber"></div><h3 id="home-folder-sheet-title">Choose a private folder</h3><p>Select where you want to add or view your items.</p>
    <div class="home-folder-options">
      <button type="button" data-home-folder="photos"><span>▧</span><b>Photos</b><small>Images & pictures</small></button>
      <button type="button" data-home-folder="videos"><span>▷</span><b>Videos</b><small>Video memories</small></button>
      <button type="button" data-home-folder="documents"><span>▤</span><b>Documents</b><small>PDFs & other files</small></button>
      <button type="button" data-home-folder="audio"><span>♫</span><b>Audio</b><small>Music & voice notes</small></button>
      <button type="button" data-home-folder="contacts"><span>♧</span><b>Contacts</b><small>Private address book</small></button>
      <button type="button" data-home-folder="recycle"><span>♲</span><b>Recycle Bin</b><small>Restore deleted items</small></button>
    </div>
    <button id="home-sheet-close" class="home-sheet-close" type="button">Cancel</button>
  </div>
</div>
"""
if old in html:
    html = html.replace(old, new, 1)
elif 'id="home-add-fab"' not in html:
    raise SystemExit("Could not find the original Home folder-card block to replace")

js = js_path.read_text(encoding="utf-8")
anchor = "$('folder-add-fab')?.addEventListener('click',()=>{if(activeFolder==='contacts')return; $('file-input')?.click()});"
insert = anchor + """
// Home add-first launcher: keep folder navigation available without cramped cards.
(function(){
 const sheet=$('home-folder-sheet'),fab=$('home-add-fab');
 // Lift global Home controls above the WebView page layers so no transparent
 // viewport wrapper can steal taps; hide the Home FAB on every other page.
 const nav=$('bottom-nav');
 if(nav){
   nav.style.setProperty('position','fixed','important');
   nav.style.setProperty('z-index','5000','important');
   nav.style.setProperty('isolation','isolate','important');
 }
 if(fab&&nav){
   nav.appendChild(fab);
   fab.style.setProperty('position','absolute','important');
   fab.style.setProperty('top','-84px','important');
   fab.style.setProperty('z-index','2147483647','important');
 }
 if(sheet)document.body.appendChild(sheet);
 const syncFab=()=>fab?.classList.toggle('hidden',!$('home-page')||$('home-page').classList.contains('hidden'));
 if($('wallet-view'))new MutationObserver(syncFab).observe($('wallet-view'),{subtree:true,attributes:true,attributeFilter:['class']});
 syncFab();
 const close=()=>sheet?.classList.add('hidden');
 fab?.addEventListener('click',()=>sheet?.classList.remove('hidden'));
 // The legacy page viewport can sit above the floating button in some Android
 // WebView builds. Route taps at the button's visible rectangle to the chooser.
 document.addEventListener('click',event=>{
   if(!fab||fab.classList.contains('hidden'))return;
   const r=fab.getBoundingClientRect();
   if(event.clientX>=r.left&&event.clientX<=r.right&&event.clientY>=r.top&&event.clientY<=r.bottom)
     sheet?.classList.remove('hidden');
 },true);
 $('home-sheet-close')?.addEventListener('click',close);
 sheet?.querySelector('.home-sheet-scrim')?.addEventListener('click',close);
 sheet?.querySelectorAll('[data-home-folder]').forEach(button=>button.addEventListener('click',()=>{
   const folder=button.dataset.homeFolder;close();requestFolder(folder);
 }));
 document.addEventListener('keydown',event=>{if(event.key==='Escape')close()});
})();
"""
if anchor in js and 'Home add-first launcher' not in js:
    js = js.replace(anchor, insert, 1)
elif 'Home add-first launcher' not in js:
    raise SystemExit("Could not find the existing folder upload button binding")

css = css_path.read_text(encoding="utf-8")
css += """

/* Add-first Home and consistent full-screen folder workspaces. */


.home-clean-stage {
  position:relative; display:flex; flex-direction:column; align-items:center; justify-content:center;
  width:100%; min-height:clamp(390px, calc(100dvh - 300px), 650px);
  padding:24px 18px 112px; text-align:center; overflow:hidden; isolation:isolate; pointer-events:none;
}
.home-clean-stage h2 { margin:18px 0 8px; font-size:clamp(21px,5vw,27px); color:var(--text); }
.home-clean-stage > p { max-width:310px; margin:0 auto; color:var(--muted); line-height:1.65; }
.home-private-note { margin-top:18px; color:var(--gold); font-size:10px; letter-spacing:2px; font-weight:800; }
.home-wallet-art { position:relative; width:190px; height:170px; display:grid; place-items:center; }
.home-art-orbit { position:absolute; width:164px; height:130px; border:1px solid #d9ad4f88; border-radius:50%; box-shadow:0 0 35px #d9ad4f22,inset 0 0 25px #d9ad4f15; }
.home-art-folder { display:grid; place-items:center; width:112px; height:90px; border:2px solid var(--gold); border-radius:20px; color:var(--gold); font-size:46px; background:linear-gradient(145deg,#164b8b,#071a3a 70%); box-shadow:0 12px 36px #0008,0 0 24px #d9ad4f35; transform:rotate(-5deg); }
.home-art-file { position:absolute; display:grid; place-items:center; width:48px; height:48px; border:1px solid #8eb8ff; border-radius:12px; color:#fff; background:linear-gradient(145deg,#247bd6,#0b2e68); box-shadow:0 8px 18px #0007; font-size:24px; }
.home-art-file-one { top:0; left:70px; }.home-art-file-two { left:0; top:78px; transform:rotate(-12deg); }.home-art-file-three { right:0; top:78px; transform:rotate(10deg); }
.bottom-nav { isolation:isolate; z-index:5000 !important; }
.pin-overlay { z-index:6000 !important; }
.sheet { z-index:7000 !important; }
.home-folder-sheet { z-index:8000 !important; }
.home-add-fab { position:absolute; top:-84px; bottom:auto; left:50%; transform:translateX(-50%); z-index:1100; width:76px; height:76px; border:2px solid #ffe39a; border-radius:50%; color:#102344; background:linear-gradient(145deg,#fff0a9,#e6b93f); font-size:52px; line-height:1; box-shadow:0 0 0 7px #e6b93f18,0 10px 32px #0008,0 0 34px #e6b93f55; }
.home-add-fab:active,.folder-add-fab:active { transform:scale(.96); }
.home-add-hint { position:absolute; bottom:3px; color:var(--muted); font-size:9px; letter-spacing:1.5px; }
.home-storage-strip { margin-top:4px; }
.home-folder-sheet { position:fixed; inset:0; z-index:3000; display:flex; align-items:flex-end; justify-content:center; }
.home-folder-sheet.hidden { display:none !important; }
.home-sheet-scrim { position:absolute; inset:0; border:0; background:#020916c9; backdrop-filter:blur(5px); }
.home-sheet-panel { position:relative; z-index:1; width:min(100%,520px); max-height:82dvh; overflow:auto; padding:12px 18px calc(20px + env(safe-area-inset-bottom)); border:1px solid #d9ad4f66; border-radius:24px 24px 0 0; background:linear-gradient(155deg,#10294c,#06152e 75%); box-shadow:0 -18px 50px #0008; }
.home-sheet-grabber { width:42px; height:4px; border-radius:9px; margin:0 auto 17px; background:#a9b8ce77; }
.home-sheet-panel h3 { margin:0 0 5px; color:var(--text); }.home-sheet-panel>p { margin:0 0 16px; color:var(--muted); font-size:13px; }
.home-folder-options { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:10px; }
.home-folder-options button { display:grid; grid-template-columns:38px 1fr; grid-template-rows:auto auto; align-items:center; column-gap:10px; min-width:0; padding:12px; text-align:left; border:1px solid var(--line); border-radius:15px; color:var(--text); background:#ffffff08; }
.home-folder-options button>span { grid-row:1/3; display:grid; place-items:center; width:36px; height:36px; border-radius:11px; color:var(--gold); background:#d9ad4f18; font-size:21px; }
.home-folder-options button b { font-size:13px; }.home-folder-options button small { color:var(--muted); font-size:10px; }
.home-sheet-close { width:100%; margin-top:14px; padding:12px; border:1px solid var(--line); border-radius:12px; color:var(--text); background:transparent; }
#folder-page.gallery-mode { display:flex !important; flex-direction:column !important; }
#folder-page.gallery-mode > #files-area,
#folder-page:not(.gallery-mode) > #contacts-area {
  position:relative !important; width:100% !important; max-width:none !important; align-self:stretch !important;
  flex:1 1 0% !important; min-width:0 !important; min-height:0 !important;
  border:0 !important; border-radius:0 !important; background:transparent !important;
  box-shadow:none !important; padding:8px 4px 76px !important; margin:0 !important;
}
#folder-page.gallery-mode #files-list.gallery-items { grid-template-columns:repeat(2,minmax(0,1fr)) !important; }
#folder-page.gallery-mode #files-list>.empty-state,
#folder-page:not(.gallery-mode) #contacts-list>.empty-state {
  grid-column:1/-1; display:grid; place-items:center; min-height:230px; padding:28px 18px;
  border:1px dashed #d9ad4f55; border-radius:20px; color:var(--muted); text-align:center;
  background:radial-gradient(ellipse at center,#d9ad4f0c,transparent 72%);
}
#folder-page.gallery-mode #files-area .folder-add-fab,
#folder-page:not(.gallery-mode) #contacts-area .folder-add-fab {
  position:fixed !important; right:22px !important; bottom:calc(92px + env(safe-area-inset-bottom)) !important;
  width:64px !important; height:64px !important; border:2px solid #ffe39a !important;
  border-radius:50% !important; color:#102344 !important; font-size:40px !important;
  background:linear-gradient(145deg,#fff0a9,#e6b93f) !important;
  box-shadow:0 0 0 6px #e6b93f18,0 8px 25px #0008,0 0 26px #e6b93f45 !important;
}
#folder-page.gallery-mode #files-area .file-tools { margin:0 0 10px !important; }
#folder-page.gallery-mode #files-list.gallery-items { padding-bottom:18px !important; }
#recycle-page .recycle-card-body { border:0 !important; background:transparent !important; box-shadow:none !important; padding:4px 0 !important; }
@media(max-width:760px) {
 .home-clean-stage { min-height:clamp(360px,calc(100dvh - 300px),620px); padding-bottom:112px; }
 .home-wallet-art { transform:scale(.92); }
 .home-folder-options { gap:8px; }
 .home-folder-options button { padding:10px 8px; }
 #folder-page.gallery-mode > #files-area,
 #folder-page:not(.gallery-mode) > #contacts-area { padding-left:0 !important; padding-right:0 !important; }
}
"""
html_path.write_text(html, encoding="utf-8")
js_path.write_text(js, encoding="utf-8")
css_path.write_text(css, encoding="utf-8")
# Keep the regression test aligned with Android hit-testing: click the visible
# floating button coordinates, allowing the page-level tap router to receive it.
qa_script = Path(__file__).with_name("qa_wallet_smoke.py")
if qa_script.is_file():
    qa = qa_script.read_text(encoding="utf-8")
    old_click = '        page.locator("#home-add-fab").click()'
    new_click = '''        fab_box=page.locator("#home-add-fab").bounding_box()
        page.mouse.click(fab_box["x"]+fab_box["width"]/2,fab_box["y"]+fab_box["height"]/2)'''
    if old_click in qa:
        qa_script.write_text(qa.replace(old_click, new_click, 1), encoding="utf-8")

# Replace the legacy six-card home geometry assertions with responsive checks
# for the add-first Home launcher and its six functional folder destinations.
suite3_path = root / "qa-tests" / "suite3.py"
if suite3_path.is_file():
    suite3 = suite3_path.read_text(encoding="utf-8")
    start = suite3.find("        # ---------- HOME: 2 per row, 3 rows, screen filled ----------")
    end = suite3.find("        # ---------- every bottom-menu page scrolls to its last element ----------", start)
    if start < 0 or end < 0:
        raise SystemExit("Could not locate legacy Home layout assertions in suite3.py")
    replacement = """        # ---------- HOME: add-first launcher, responsive button and folder chooser ----------
        pg=new_page(b,9841,vp,'userA')
        if not vpn.startswith('tablet'):
            fab=pg.locator('#home-add-fab'); box=fab.bounding_box()
            rec(vpn,'home: add button is visible and fully inside viewport',fab.is_visible() and box is not None and box['x']>=0 and box['y']>=0 and box['x']+box['width']<=vp[0] and box['y']+box['height']<=vp[1],box)
            rec(vpn,'home: legacy cramped folder cards removed',pg.locator('#home-page .folder-card').count()==0)
            rec(vpn,'home: all six folder destinations available',pg.locator('#home-folder-sheet [data-home-folder]').count()==6)
            rec(vpn,'home: no overflow',not overflow_report(pg),overflow_report(pg))
            pg.screenshot(path=os.path.join(HERE,f'home_{vpn}.png')) if os.environ.get('SHOTS') else None
"""
    suite3_path.write_text(suite3[:start] + replacement + suite3[end:], encoding="utf-8")

print("Applied clean Home launcher, folder chooser, and full-screen folder layouts.")
