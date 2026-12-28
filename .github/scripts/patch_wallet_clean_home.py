#!/usr/bin/env python3
"""Keep all six Home folder cards and normalize the interfaces inside opened folders."""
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
# Prevent overlapping Home folder hitboxes on mobile. The cards must occupy
# independent grid cells; old absolute positioning caused Audio to cover Videos.
css += """
@media (max-width:760px) {
  #home-page .folder-grid {
    display:grid!important; position:relative!important;
    grid-template-columns:repeat(2,minmax(0,1fr))!important;
    grid-auto-rows:minmax(132px,auto)!important;
    grid-auto-flow:row!important; gap:10px!important;
    width:100%!important; height:auto!important; min-height:0!important;
    overflow:visible!important; align-items:stretch!important;
  }
  #home-page .folder-grid > .folder-card {
    position:relative!important; inset:auto!important;
    grid-area:auto!important; grid-column:auto!important; grid-row:auto!important;
    transform:none!important; float:none!important;
    display:flex!important; width:100%!important; min-width:0!important;
    height:100%!important; min-height:132px!important; max-height:none!important;
    margin:0!important; align-self:stretch!important; justify-self:stretch!important;
    z-index:1!important; box-sizing:border-box!important; pointer-events:auto!important;
  }
  #home-page .folder-grid > .folder-card > * { pointer-events:none!important; }
}
"""
html_path.write_text(html, encoding="utf-8")
js_path.write_text(js, encoding="utf-8")
css_path.write_text(css, encoding="utf-8")
print("Restored six Home folders and applied full-screen folder workspaces.")
