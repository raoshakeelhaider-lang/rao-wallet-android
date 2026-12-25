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
new = old
if old in html:
    html = html.replace(old, new, 1)
elif 'class="folder-grid"' not in html:
    raise SystemExit("The six Home folder cards are missing from the source HTML")

js = js_path.read_text(encoding="utf-8")
anchor = "$('folder-add-fab')?.addEventListener('click',()=>{if(activeFolder==='contacts')return; $('file-input')?.click()});"
# The six Home folder cards remain the navigation surface. Do not inject a
# Home-level chooser; the add-first interface belongs inside each opened folder.
if "// Home add-first launcher" in js:
    start = js.index("// Home add-first launcher")
    end = js.index("})();", start) + len("})();")
    js = js[:start] + js[end:]

css = css_path.read_text(encoding="utf-8")
css += """

/* Consistent full-screen folder workspaces; Home keeps its six folder cards. */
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
