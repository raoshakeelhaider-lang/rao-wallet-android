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
replacement = anchor + """
// Android WebView touch fallback: route bottom navigation taps from the nav container.
const walletBottomNav = $('bottom-nav');
walletBottomNav?.addEventListener('click', event => {
 const button = event.target.closest('button.nav-item[data-page]');
 if (!button || button.disabled || button.classList.contains('hidden')) return;
 event.preventDefault();
 event.stopPropagation();
 event.stopImmediatePropagation();
 openPage(button.dataset.page);
}, true);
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

/* Final bounded-scroll correction: flex children must be allowed to shrink
   below their content size so the grid itself, not the page, scrolls. */
styles += """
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
css.write_text(styles, encoding="utf-8")
print("Applied mobile gallery sizing and delegated bottom navigation tap handling.")
