#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1])
css = root / "style.css"
s = css.read_text(encoding="utf-8")
marker = "/* Rao: compact six-folder layout with guaranteed visible storage strip. */"
if marker not in s:
    s += """
    
/* Rao: compact six-folder layout with guaranteed visible storage strip. */
@media (max-height:500px) and (max-width:1000px) {
  #wallet-view #home-page:not(.hidden) {
    position:absolute!important; inset:0!important; display:flex!important;
    flex-direction:column!important; width:100%!important; height:100%!important;
    min-height:0!important; max-height:100%!important; overflow:hidden!important;
    padding:0!important; box-sizing:border-box!important;
  }
  #wallet-view #home-page .profile-hero {
    flex:0 0 42px!important; min-height:42px!important; padding:2px 4px!important;
    gap:7px!important; margin:0!important;
  }
  #wallet-view #home-page .profile-avatar-wrap,
  #wallet-view #home-page .profile-avatar-wrap img {width:36px!important;height:36px!important}
  #wallet-view #home-page .profile-copy h1 {font-size:13px!important;line-height:1.05!important;margin:0!important}
  #wallet-view #home-page .profile-copy p {font-size:7px!important;line-height:1.05!important;margin:1px 0!important}
  #wallet-view #home-page > .section-title {flex:0 0 auto!important;margin:1px 0 3px!important}
  #wallet-view #home-page > .section-title h2 {font-size:12px!important;line-height:1.1!important;margin:0!important}
  #wallet-view #home-page .folder-grid {
    display:grid!important; flex:0 0 132px!important; height:132px!important;
    min-height:132px!important; max-height:132px!important;
    grid-template-columns:repeat(3,minmax(0,1fr))!important;
    grid-template-rows:repeat(2,minmax(0,1fr))!important;
    gap:4px!important; margin:0 0 3px!important; overflow:hidden!important;
  }
  #wallet-view #home-page .folder-grid > .folder-card {
    display:flex!important; position:relative!important; width:100%!important;
    height:100%!important; min-width:0!important; min-height:0!important;
    max-height:none!important; padding:4px 6px!important; margin:0!important;
    flex-direction:column!important; align-items:flex-start!important;
    justify-content:center!important; overflow:hidden!important;
  }
  #wallet-view #home-page .folder-icon {width:22px!important;height:22px!important;flex:0 0 22px!important;font-size:12px!important;margin:0 0 3px!important}
  #wallet-view #home-page .folder-title {font-size:9px!important;line-height:1.05!important}
  #wallet-view #home-page .folder-card small {font-size:6px!important;line-height:1.05!important;margin-top:1px!important}
  #wallet-view #home-page .folder-arrow {font-size:8px!important;right:4px!important;top:3px!important}
  #wallet-view #home-page .home-lower {display:none!important}
  #wallet-view #home-page .storage-strip {
    display:flex!important; flex:0 0 38px!important; height:38px!important;
    min-height:38px!important; max-height:38px!important; margin:auto 0 0!important;
    padding:3px 6px!important; gap:5px!important; overflow:hidden!important;
  }
  #wallet-view #home-page .storage-ring {width:28px!important;height:28px!important;flex:0 0 28px!important}
  #wallet-view #home-page .storage-ring span {font-size:7px!important}
  #wallet-view #home-page .storage-line,
  #wallet-view #home-page .storage-line span {font-size:6px!important}
  #wallet-view #home-page .storage-info small {font-size:5px!important}
  #wallet-view #home-page .upgrade-link {font-size:6px!important;padding:1px!important}
}
"""
css.write_text(s, encoding="utf-8")
print("HOME STORAGE / SHORT-PHONE AUTH PATCH APPLIED")


# Landscape phones: anchor Home to the actual space between the top bar and bottom nav.
# This avoids inheriting the oversized content height from nested main/wallet wrappers.
css = root / "style.css"
s = css.read_text(encoding="utf-8")
marker = "/* Rao: landscape home viewport anchor v2. */"
if marker not in s:
    s += """
/* Rao: landscape home viewport anchor v2. */
@media (max-height:500px) and (max-width:1000px) {
  #wallet-view:not(.hidden) {
    position:fixed!important; top:48px!important; bottom:54px!important;
    left:10px!important; right:10px!important; width:auto!important;
    height:auto!important; min-height:0!important; max-height:none!important;
    margin:0!important; padding:0!important; overflow:hidden!important;
    box-sizing:border-box!important;
  }
  #wallet-view > #home-page:not(.hidden) {
    position:absolute!important; inset:0!important; display:flex!important;
    flex-direction:column!important; width:100%!important; height:100%!important;
    min-height:0!important; max-height:none!important; overflow:hidden!important;
    margin:0!important; padding:0!important; box-sizing:border-box!important;
  }
  #home-page .profile-hero {
    flex:0 0 40px!important; min-height:40px!important; max-height:40px!important;
    margin:0 0 2px!important; padding:1px 4px!important; gap:6px!important;
  }
  #home-page .profile-avatar-wrap,#home-page .profile-avatar-wrap img {
    width:34px!important;height:34px!important;
  }
  #home-page .profile-copy h1 {font-size:12px!important;line-height:1!important;margin:0!important}
  #home-page .profile-copy p {font-size:6px!important;line-height:1!important;margin:1px 0!important}
  #home-page > .section-title {flex:0 0 17px!important;min-height:17px!important;margin:0 0 2px!important}
  #home-page > .section-title h2 {font-size:11px!important;line-height:1!important;margin:0!important}
  #home-page .folder-grid {
    display:grid!important; position:relative!important; flex:1 1 0!important;
    width:100%!important; height:auto!important; min-height:72px!important;
    max-height:none!important; grid-template-columns:repeat(3,minmax(0,1fr))!important;
    grid-template-rows:repeat(2,minmax(0,1fr))!important; grid-auto-flow:row!important;
    gap:4px!important; margin:0 0 3px!important; overflow:hidden!important;
  }
  #home-page .folder-grid > .folder-card {
    position:relative!important; inset:auto!important; display:flex!important;
    flex-direction:column!important; align-items:flex-start!important; justify-content:center!important;
    width:100%!important;height:100%!important;min-width:0!important;min-height:0!important;
    max-height:none!important;margin:0!important;padding:3px 5px!important;
    transform:none!important;float:none!important;overflow:hidden!important;
  }
  #home-page .folder-icon {width:19px!important;height:19px!important;flex:0 0 19px!important;font-size:11px!important;margin:0 0 2px!important}
  #home-page .folder-title {font-size:8px!important;line-height:1!important}
  #home-page .folder-card small {font-size:5px!important;line-height:1!important;margin-top:1px!important}
  #home-page .folder-arrow {font-size:7px!important;right:3px!important;top:2px!important}
  #home-page .home-lower {display:none!important}
  #home-page .storage-strip {
    display:flex!important; position:relative!important; flex:0 0 36px!important;
    width:100%!important;height:36px!important;min-height:36px!important;max-height:36px!important;
    margin:0!important;padding:3px 6px!important;gap:5px!important;overflow:hidden!important;
    box-sizing:border-box!important;
  }
  #home-page .storage-ring {width:26px!important;height:26px!important;flex:0 0 26px!important}
  #home-page .storage-ring span {font-size:7px!important}
  #home-page .storage-line,#home-page .storage-line span {font-size:6px!important}
  #home-page .storage-info small {font-size:5px!important}
  #home-page .upgrade-link {font-size:6px!important;padding:1px!important}
}
"""
    css.write_text(s, encoding="utf-8")
print("LANDSCAPE HOME VIEWPORT ANCHOR V2 APPLIED")
