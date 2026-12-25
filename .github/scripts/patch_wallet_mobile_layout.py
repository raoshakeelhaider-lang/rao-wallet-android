#!/usr/bin/env python3
"""Fix Android wallet mobile gallery viewport and bottom navigation hit targets."""
from pathlib import Path
import sys

if len(sys.argv) != 2:
    raise SystemExit("Usage: patch_wallet_mobile_layout.py <source-root>")
root = Path(sys.argv[1]).resolve()
app = root / "app.js"
css = root / "style.css"
for path in (app, css):
    if not path.is_file():
        raise SystemExit("Missing required source: " + str(path))

js = app.read_text(encoding="utf-8")
anchor = "document.querySelectorAll('[data-page]:not(.back-link)').forEach(b=>b.addEventListener('click',()=>openPage(b.dataset.page)));"
if js.count(anchor) != 1:
    raise SystemExit("Expected exactly one bottom navigation binding point")
replacement = "document.querySelectorAll('[data-page]:not(.back-link):not(.nav-item)').forEach(b=>b.addEventListener('click',()=>openPage(b.dataset.page)));"+"""
// Android WebView touch fallback: route bottom navigation taps from the nav container.
const walletBottomNav = $('bottom-nav');
walletBottomNav?.addEventListener('click', event => {
 const button = event.target.closest('button.nav-item[data-page]');
 if (!button || button.disabled || button.classList.contains('hidden')) return;
 event.preventDefault();
 event.stopPropagation();
 event.stopImmediatePropagation();
 openPage(button.dataset.page);
});
"""
js = js.replace(anchor, replacement, 1)
app.write_text(js, encoding="utf-8")

styles = css.read_text(encoding="utf-8")
styles += """

/* Android mobile layout correction: let the folder gallery consume the real
   space above the fixed bottom navigation instead of subtracting a guessed
   viewport height. Keep modal sheets above the navigation hit target. */
@media (max-width: 760px) {
  html, body { height: 100%; min-height: 100%; }
  body { height: 100dvh; min-height: 100dvh; overflow: hidden; }
  .app-shell {
    height: 100dvh !important;
    max-height: 100dvh !important;
    min-height: 0 !important;
    display: flex !important;
    flex-direction: column !important;
    overflow: hidden !important;
  }
  .topbar { flex: 0 0 78px !important; }
  main {
    display: flex !important;
    flex: 1 1 auto !important;
    min-height: 0 !important;
    height: auto !important;
    overflow: hidden !important;
    padding: 4px 0 calc(76px + env(safe-area-inset-bottom)) !important;
  }
  main > .page {
    flex: 1 1 auto !important;
    min-height: 0 !important;
    height: 100% !important;
    max-height: 100% !important;
  }
  #folder-page.gallery-mode {
    flex: 1 1 auto !important;
    width: 100% !important;
    height: auto !important;
    min-height: 0 !important;
    max-height: none !important;
    overflow: hidden !important;
  }
  #folder-page.gallery-mode > #files-area {
    flex: 1 1 auto !important;
    min-height: 0 !important;
    height: 100% !important;
    padding: 0 !important;
    margin: 0 !important;
    overflow: hidden !important;
  }
  #folder-page.gallery-mode #files-list.gallery-items {
    flex: 1 1 auto !important;
    min-height: 0 !important;
    height: auto !important;
    max-height: none !important;
    overflow-y: auto !important;
    overflow-x: hidden !important;
    overscroll-behavior: contain !important;
    -webkit-overflow-scrolling: touch !important;
  }
  .bottom-nav {
    position: fixed !important;
    z-index: 10 !important;
    pointer-events: auto !important;
    bottom: max(5px, env(safe-area-inset-bottom)) !important;
    touch-action: manipulation !important;
  }
  .bottom-nav .nav-item {
    position: relative !important;
    z-index: 11 !important;
    pointer-events: auto !important;
    touch-action: manipulation !important;
    flex: 1 1 0 !important;
  }
}
"""

styles += """
/* Final bounded-scroll correction: flex children must be allowed to shrink
   below their content size so the grid itself, not the page, scrolls. */
@media (max-width: 760px) {
  main > .page { min-height: 0 !important; overflow: hidden !important; }
  #folder-page.gallery-mode {
    display: flex !important;
    flex-direction: column !important;
    flex: 1 1 0% !important;
    min-height: 0 !important;
    height: 100% !important;
    max-height: 100% !important;
    overflow: hidden !important;
  }
  #folder-page.gallery-mode > #files-area {
    display: flex !important;
    flex: 1 1 0% !important;
    min-height: 0 !important;
    height: 0 !important;
    max-height: none !important;
    overflow: hidden !important;
  }
  #folder-page.gallery-mode #files-list.gallery-items {
    display: grid !important;
    flex: 1 1 0% !important;
    min-height: 0 !important;
    height: 0 !important;
    max-height: none !important;
    grid-auto-rows: 140px !important;
    align-content: start !important;
    overflow-x: hidden !important;
    overflow-y: auto !important;
    overscroll-behavior: contain !important;
    -webkit-overflow-scrolling: touch !important;
  }
}
""";
styles += """

/* Stable Android viewport, full-width Contacts, isolated media tiles and
   non-overlapping navigation hit targets. These rules intentionally override
   earlier legacy mobile declarations rather than stacking competing heights. */
@media (max-width: 760px) {
  .app-shell { width:100%; max-width:none; padding-left:8px !important; padding-right:8px !important; }
  #folder-page:not(.gallery-mode) { width:100% !important; max-width:none !important; margin-left:0 !important; margin-right:0 !important; }
  main { min-width:0; padding-bottom:calc(88px + env(safe-area-inset-bottom)) !important; }
  main > .page, #folder-page { width:100% !important; max-width:none !important; min-width:0 !important; margin-left:0 !important; margin-right:0 !important; }
  #folder-page:not(.gallery-mode) { display:flex !important; flex-direction:column !important; }
  #folder-page:not(.gallery-mode) > #contacts-area {
    display:flex !important; flex:1 1 0% !important; flex-direction:column !important;
    align-self:stretch !important; width:calc(100% + 40px) !important; max-width:none !important;
    min-width:0 !important; min-height:0 !important; height:auto !important;
    overflow:hidden !important; margin:0 0 0 -20px !important;
    box-sizing:border-box !important;
  }
  #contacts-area .section-title { flex:0 0 auto !important; width:100% !important; }
  #contacts-area #contacts-list {
    display:flex !important; flex:1 1 0% !important; flex-direction:column !important;
    align-items:stretch !important; width:100% !important; min-width:0 !important;
    min-height:0 !important; height:0 !important; overflow-y:auto !important;
    overflow-x:hidden !important; overscroll-behavior:contain !important;
    -webkit-overflow-scrolling:touch !important;
  }
  #contacts-area #contacts-list > .contact-card {
    display:flex !important; flex:0 0 auto !important; width:100% !important;
    min-width:0 !important; height:auto !important; min-height:62px !important;
    flex-direction:row !important; align-items:center !important;
  }
  #contacts-area #contacts-pagination { flex:0 0 auto !important; width:auto !important; }
  #folder-page.gallery-mode {
    display:flex !important; flex-direction:column !important; flex:1 1 0% !important;
    width:100% !important; max-width:none !important; min-width:0 !important;
    min-height:0 !important; height:100% !important; max-height:100% !important;
    overflow:hidden !important;
  }
  #folder-page.gallery-mode > #files-area {
    display:flex !important; flex:1 1 0% !important; flex-direction:column !important;
    width:100% !important; min-width:0 !important; min-height:0 !important;
    height:0 !important; max-height:none !important; overflow:hidden !important;
    padding:0 0 62px !important; margin:0 !important;
  }
  #folder-page.gallery-mode #files-list.gallery-items {
    display:grid !important; grid-template-columns:repeat(2,minmax(0,1fr)) !important;
    grid-auto-flow:row !important; grid-auto-rows:176px !important;
    align-content:start !important; align-items:stretch !important;
    flex:1 1 0% !important; width:100% !important; min-width:0 !important;
    min-height:0 !important; height:0 !important; max-height:none !important;
    gap:8px !important; overflow-y:auto !important; overflow-x:hidden !important;
    overscroll-behavior:contain !important; -webkit-overflow-scrolling:touch !important;
    padding:8px 2px 14px !important; margin:0 !important;
  }
  #folder-page.gallery-mode #files-list > .gallery-file {
    display:flex !important; position:relative !important; flex:0 0 176px !important;
    flex-direction:column !important; width:100% !important; min-width:0 !important;
    height:176px !important; min-height:176px !important; margin:0 !important;
    overflow:hidden !important;
  }
  #folder-page.gallery-mode #files-list .file-thumb {
    display:grid !important; flex:0 0 142px !important; width:100% !important;
    height:142px !important; min-height:142px !important; overflow:hidden !important;
  }
  #folder-page.gallery-mode #files-list .file-thumb img,
  #folder-page.gallery-mode #files-list .file-thumb video {
    display:block !important; width:100% !important; height:100% !important;
    max-width:100% !important; max-height:100% !important; object-fit:cover !important;
  }
  #folder-page.gallery-mode #files-list .file-meta { flex:1 1 auto !important; min-width:0 !important; overflow:hidden !important; }
  #folder-page.gallery-mode #files-list .file-meta strong { white-space:nowrap !important; overflow:hidden !important; text-overflow:ellipsis !important; }
  .bottom-nav {
    position:fixed !important; z-index:1000 !important; isolation:isolate !important;
    pointer-events:auto !important; touch-action:manipulation !important;
    bottom:max(5px,env(safe-area-inset-bottom)) !important;
  }
  .bottom-nav .nav-item {
    position:relative !important; z-index:1001 !important; flex:1 1 0 !important;
    min-width:0 !important; pointer-events:auto !important;
    touch-action:manipulation !important;
  }
}

"""
styles += """
/* Correct the eight responsive failures: the generic page overflow:hidden
   rule was overriding the page scrollers. Keep each page bounded to the
   viewport, but allow its own content to scroll above the fixed nav. */
@media (max-width: 760px) {
  main > #storage-page,
  main > #security-page,
  main > #settings-page,
  main > #about-page,
  main > #admin-page {
    display: block !important;
    flex: 1 1 auto !important;
    width: 100% !important;
    min-width: 0 !important;
    min-height: 0 !important;
    height: 100% !important;
    max-height: 100% !important;
    box-sizing: border-box !important;
    overflow-x: hidden !important;
    overflow-y: auto !important;
    overscroll-behavior-y: contain !important;
    -webkit-overflow-scrolling: touch !important;
    padding-bottom: calc(104px + env(safe-area-inset-bottom)) !important;
  }
  #storage-page > .content-card,
  #security-page > .content-card,
  #settings-page > .content-card,
  #about-page > .content-card {
    display: block !important;
    flex: none !important;
    width: 100% !important;
    height: auto !important;
    max-height: none !important;
    min-height: 0 !important;
    overflow: visible !important;
  }
  #admin-page .admin-category-panels,
  #admin-page .admin-category-panel {
    min-height: 0 !important;
    max-height: none !important;
    overflow: visible !important;
  }
  #admin-page .admin-stats {
    display: grid !important;
    position: relative !important;
    width: 100% !important;
    min-height: 0 !important;
    grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
    align-items: stretch !important;
    overflow: visible !important;
  }
  #admin-page > .admin-banner,
  #admin-page > .admin-stats,
  #admin-page > .content-card {
    display: block !important;
    flex: none !important;
    height: auto !important;
    max-height: none !important;
    overflow: visible !important;
  }
  #admin-page > .admin-stats { display: grid !important; }
  #admin-page .admin-stats article {
    display: block !important;
    min-height: 88px !important;
    visibility: visible !important;
  }
  #admin-page #admin-total-users { display: inline-block !important; visibility: visible !important; }
}
""";
css.write_text(styles, encoding="utf-8")

styles += """

/* Root cause fix: the page had no bounded scrollport because main retained
   min-height sizing instead of a fixed flex viewport. Bound main first, then
   let each long-form page own its vertical scroll area above bottom navigation. */
@media (max-width: 760px) {
  html, body { width:100%; height:100%; min-height:100%; overflow:hidden !important; }
  .app-shell {
    display:flex !important; flex-direction:column !important;
    width:100% !important; height:100dvh !important;
    min-height:0 !important; max-height:100dvh !important;
    overflow:hidden !important;
  }
  .app-shell > .topbar { flex:0 0 78px !important; min-height:78px !important; }
  .app-shell > main {
    display:block !important; position:relative !important;
    flex:1 1 0% !important; height:0 !important;
    min-height:0 !important; max-height:none !important;
    overflow:hidden !important;
    padding:4px 0 calc(88px + env(safe-area-inset-bottom, 0px)) !important;
    box-sizing:border-box !important;
  }
  .app-shell > main > .page:not(.hidden) {
    display:block !important; position:relative !important;
    width:100% !important; height:100% !important;
    min-height:0 !important; max-height:100% !important;
    margin:0 auto !important; flex:1 1 0% !important;
    overflow-x:hidden !important; overflow-y:auto !important;
    overscroll-behavior-y:contain !important;
    -webkit-overflow-scrolling:touch !important;
    padding:0 0 20px !important;
    box-sizing:border-box !important;
  }
  .app-shell > main > .page:not(.hidden) > .content-card {
    display:block !important; width:100% !important;
    height:auto !important; min-height:0 !important;
    max-height:none !important; overflow:visible !important;
    flex:none !important;
  }
  #settings-page .settings-category-panels,
  #settings-page .settings-category-panel,
  #settings-page .settings-category-list {
    height:auto !important; max-height:none !important;
    min-height:0 !important; overflow:visible !important;
  }
  #admin-page:not(.admin-detail-open) > .admin-banner,
  #admin-page:not(.admin-detail-open) > .admin-stats,
  #admin-page:not(.admin-detail-open) > #admin-stats-error,
  #admin-page:not(.admin-detail-open) > #admin-category-list {
    display:block !important; visibility:visible !important;
  }
  #admin-page:not(.admin-detail-open) > .admin-stats {
    display:grid !important; grid-template-columns:repeat(2,minmax(0,1fr)) !important;
    width:100% !important; height:auto !important; min-height:0 !important;
    overflow:visible !important;
  }
  #admin-page:not(.admin-detail-open) > .admin-stats article {
    display:block !important; visibility:visible !important;
    min-width:0 !important; min-height:88px !important;
  }
  #admin-page:not(.admin-detail-open) #admin-total-users {
    display:block !important; visibility:visible !important; opacity:1 !important;
  }
}
"""


styles += """

/* Correct DOM hierarchy: wallet pages are children of #wallet-view, which is
   itself inside main. Earlier direct-main selectors matched no page elements.
   Bound the wallet viewport and give every long page its own real scrollport. */
@media (max-width: 760px) {
  .app-shell > main {
    display: flex !important; flex: 1 1 0% !important; flex-direction: column !important;
    width: 100% !important; height: 0 !important; min-height: 0 !important;
    max-height: none !important; overflow: hidden !important;
    box-sizing: border-box !important;
    padding: 4px 0 calc(88px + env(safe-area-inset-bottom, 0px)) !important;
  }
  .app-shell > main > #wallet-view:not(.hidden) {
    display: block !important; position: relative !important; flex: 1 1 0% !important;
    width: 100% !important; height: 0 !important; min-height: 0 !important;
    max-height: none !important; overflow: hidden !important; box-sizing: border-box !important;
  }
  #wallet-view > #storage-page:not(.hidden),
  #wallet-view > #security-page:not(.hidden),
  #wallet-view > #settings-page:not(.hidden),
  #wallet-view > #about-page:not(.hidden),
  #wallet-view > #admin-page:not(.hidden),
  #wallet-view > #recycle-page:not(.hidden) {
    display: block !important; position: absolute !important; inset: 0 !important;
    width: 100% !important; height: 100% !important; min-width: 0 !important;
    min-height: 0 !important; max-height: 100% !important;
    overflow-x: hidden !important; overflow-y: auto !important;
    overscroll-behavior-y: contain !important; -webkit-overflow-scrolling: touch !important;
    padding: 0 0 24px !important; margin: 0 !important; box-sizing: border-box !important;
  }
  #wallet-view > #storage-page:not(.hidden) > .content-card,
  #wallet-view > #security-page:not(.hidden) > .content-card,
  #wallet-view > #settings-page:not(.hidden) > .content-card,
  #wallet-view > #about-page:not(.hidden) > .content-card,
  #wallet-view > #admin-page:not(.hidden) > .content-card,
  #wallet-view > #recycle-page:not(.hidden) > .content-card {
    display: block !important; position: relative !important; flex: none !important;
    width: 100% !important; height: auto !important; min-height: 0 !important;
    max-height: none !important; overflow: visible !important; box-sizing: border-box !important;
  }
  #wallet-view > #admin-page:not(.hidden) > .admin-banner,
  #wallet-view > #admin-page:not(.hidden) > .admin-stats,
  #wallet-view > #admin-page:not(.hidden) > #admin-stats-error,
  #wallet-view > #admin-page:not(.hidden) > #admin-category-list {
    display: block !important; position: relative !important; visibility: visible !important;
    flex: none !important; height: auto !important; max-height: none !important; overflow: visible !important;
  }
  #wallet-view > #admin-page:not(.hidden) > .admin-stats {
    display: grid !important; grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
    width: 100% !important; min-height: 0 !important;
  }
  #wallet-view > #admin-page:not(.hidden) .admin-stats article,
  #wallet-view > #admin-page:not(.hidden) #admin-total-users {
    display: block !important; visibility: visible !important; opacity: 1 !important;
  }
  #wallet-view > #settings-page:not(.hidden) .settings-category-panels,
  #wallet-view > #settings-page:not(.hidden) .settings-category-panel,
  #wallet-view > #settings-page:not(.hidden) .settings-category-list {
    height: auto !important; min-height: 0 !important; max-height: none !important; overflow: visible !important;
  }
}
"""

css.write_text(styles, encoding="utf-8")

print("Applied mobile page scrolling, settings reachability and admin dashboard visibility.")
