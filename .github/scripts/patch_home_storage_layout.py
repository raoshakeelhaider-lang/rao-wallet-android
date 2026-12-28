#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1])
css = root / "style.css"
s = css.read_text(encoding="utf-8")
marker = "/* Rao: keep all six Home folders and Storage Strip inside one viewport. */"
if marker not in s:
    s += """

/* Rao: keep all six Home folders and Storage Strip inside one viewport. */
@media (max-height:500px) and (max-width:1000px) {
  #wallet-view > #home-page:not(.hidden) {
    position:fixed!important; top:46px!important; right:10px!important;
    bottom:54px!important; left:10px!important; width:auto!important;
    height:auto!important; min-height:0!important; max-height:none!important;
    margin:0!important; padding:0!important; box-sizing:border-box!important;
    display:flex!important; flex-direction:column!important; overflow:hidden!important;
  }
  #home-page .folder-grid {
    flex:1 1 0!important; min-height:0!important; height:auto!important;
    grid-template-columns:repeat(3,minmax(0,1fr))!important;
    grid-template-rows:repeat(2,minmax(0,1fr))!important;
    grid-auto-rows:minmax(0,1fr)!important; overflow:hidden!important;
  }
  #home-page .storage-strip {
    flex:0 0 42px!important; height:42px!important; min-height:42px!important;
    max-height:42px!important; margin:0 0 2px!important;
  }
}

/* Short portrait screens: retain the six-folder grid and visible Storage Strip. */
@media (max-width:380px) and (max-height:620px) {
  #wallet-view > #home-page:not(.hidden) {
    display:flex!important; flex-direction:column!important;
    min-height:0!important; max-height:100%!important; overflow:hidden!important;
  }
  #home-page .folder-grid {
    display:grid!important; flex:1 1 0!important; min-height:0!important;
    height:auto!important; grid-template-columns:repeat(2,minmax(0,1fr))!important;
    grid-template-rows:repeat(3,minmax(0,1fr))!important;
    grid-auto-rows:minmax(0,1fr)!important; gap:5px!important;
    overflow:hidden!important;
  }
  #home-page .folder-grid > .folder-card {
    min-height:0!important; height:100%!important; max-height:none!important;
    padding:6px!important; overflow:hidden!important;
  }
  #home-page .folder-icon {width:25px!important;height:25px!important;flex-basis:25px!important;margin-bottom:3px!important}
  #home-page .folder-title {font-size:10px!important;line-height:1.05!important}
  #home-page .folder-card small {font-size:7px!important}
  #home-page .storage-strip {
    flex:0 0 44px!important; height:44px!important; min-height:44px!important;
    max-height:44px!important; margin:0!important; padding:3px 6px!important;
  }
  #home-page .storage-ring {width:30px!important;height:30px!important}
  #home-page .storage-info small {font-size:6px!important}
}

/* Compact Create Account fields on short portrait phones without introducing scrolling. */
@media (max-width:380px) and (max-height:620px) {
  #auth-view.auth-layout {min-height:0!important;height:100%!important;padding:0!important;overflow:hidden!important}
  #auth-view .auth-card {width:100%!important;max-width:none!important;max-height:100%!important;
    min-height:0!important;padding:6px 9px!important;overflow:hidden!important;border-radius:14px!important}
  #auth-view .auth-tabs {margin:0 0 4px!important;padding:2px!important}
  #auth-view .tab {padding:5px!important;font-size:10px!important}
  #auth-view .auth-form {gap:3px!important}
  #auth-view .auth-form h2 {font-size:16px!important;line-height:1.05!important;margin:0!important}
  #auth-view .auth-form>p {font-size:8px!important;line-height:1.1!important;margin:0!important}
  #auth-view .auth-form label {display:flex!important;flex-direction:column!important;gap:2px!important;
    font-size:8px!important;line-height:1.05!important;margin:0!important}
  #auth-view .auth-form input {height:25px!important;min-height:25px!important;padding:2px 7px!important;font-size:10px!important}
  #auth-view .primary-btn {height:27px!important;min-height:27px!important;padding:3px 7px!important;
    margin-top:0!important;font-size:9px!important}
  #auth-view .tiny {font-size:6px!important;line-height:1.05!important;margin:0!important}
  #auth-view .message {font-size:7px!important;min-height:0!important;margin:0!important}
}
"""
    css.write_text(s, encoding="utf-8")
print("HOME STORAGE / SHORT-PHONE AUTH PATCH APPLIED")
