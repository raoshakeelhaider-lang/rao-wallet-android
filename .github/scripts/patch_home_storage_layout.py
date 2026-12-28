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


# Final responsive layout: use explicit grid tracks so fixed chrome cannot push
# the storage strip below the visible viewport on compact portrait/landscape screens.
css = root / "style.css"
s = css.read_text(encoding="utf-8")
marker = "/* Rao final: deterministic compact viewport layout v4. */"
if marker not in s:
    s += """
/* Rao final: deterministic compact viewport layout v4. */
@media (max-width: 360px) {
  #wallet-view:not(.hidden) { position:absolute!important; inset:0!important; width:100%!important; height:100%!important; min-height:0!important; max-height:100%!important; overflow:hidden!important; box-sizing:border-box!important; }
  #wallet-view > #home-page:not(.hidden) {
    position:absolute!important; inset:0!important; display:grid!important;
    grid-template-columns:minmax(0,1fr)!important;
    grid-template-rows:48px 22px minmax(0,1fr) 44px!important;
    gap:0!important; width:100%!important; height:100%!important;
    min-height:0!important; max-height:100%!important; min-width:0!important;
    margin:0!important; padding:0!important; overflow:hidden!important;
    align-content:stretch!important; box-sizing:border-box!important;
  }
  #home-page .profile-hero { grid-row:1!important; height:48px!important; min-height:48px!important; max-height:48px!important; margin:0!important; padding:2px!important; overflow:hidden!important; }
  #home-page > .section-title { grid-row:2!important; height:22px!important; min-height:22px!important; max-height:22px!important; margin:0!important; padding:0!important; display:flex!important; align-items:center!important; overflow:hidden!important; }
  #home-page .folder-grid {
    grid-row:3!important; display:grid!important; width:100%!important; height:100%!important;
    min-height:0!important; max-height:none!important; min-width:0!important;
    grid-template-columns:repeat(2,minmax(0,1fr))!important;
    grid-template-rows:repeat(3,minmax(0,1fr))!important;
    gap:5px!important; margin:0!important; padding:0!important;
    overflow:hidden!important; align-content:stretch!important; box-sizing:border-box!important;
  }
  #home-page .folder-grid > .folder-card { position:relative!important; inset:auto!important; width:100%!important; height:100%!important; min-width:0!important; min-height:0!important; max-height:none!important; margin:0!important; padding:5px 7px!important; transform:none!important; float:none!important; overflow:hidden!important; display:flex!important; flex-direction:column!important; align-items:flex-start!important; justify-content:center!important; }
  #home-page .folder-icon { width:23px!important; height:23px!important; flex:0 0 23px!important; font-size:13px!important; margin:0 0 3px!important; }
  #home-page .folder-title { font-size:10px!important; line-height:1.05!important; }
  #home-page .folder-card small { font-size:6px!important; line-height:1.05!important; margin-top:1px!important; }
  #home-page .folder-arrow { font-size:8px!important; right:4px!important; top:3px!important; }
  #home-page .home-lower { display:none!important; }
  #home-page .storage-strip { grid-row:4!important; display:flex!important; width:100%!important; height:44px!important; min-height:44px!important; max-height:44px!important; margin:0!important; padding:3px 5px!important; gap:5px!important; overflow:hidden!important; box-sizing:border-box!important; }
  #home-page .storage-ring { width:30px!important; height:30px!important; flex:0 0 30px!important; }
  #home-page .storage-ring span, #home-page .storage-line, #home-page .storage-line span { font-size:7px!important; }
  #home-page .storage-info small { font-size:5px!important; }
  #home-page .upgrade-link { font-size:6px!important; padding:1px!important; }
  #auth-view:not(.hidden) { display:flex!important; width:100%!important; height:100%!important; min-height:0!important; max-height:100%!important; margin:0!important; padding:0!important; overflow:hidden!important; align-items:center!important; justify-content:center!important; box-sizing:border-box!important; }
  #auth-view .welcome-panel { display:none!important; }
  #auth-view .auth-card { display:block!important; width:100%!important; max-width:440px!important; height:auto!important; max-height:100%!important; min-height:0!important; margin:0 auto!important; padding:5px 8px!important; overflow:hidden!important; box-sizing:border-box!important; }
  #auth-view .auth-tabs { margin:0 0 3px!important; padding:2px!important; }
  #auth-view .auth-form { gap:3px!important; margin:0!important; }
  #auth-view .auth-form h2 { font-size:15px!important; line-height:1!important; margin:0!important; }
  #auth-view .auth-form > p { font-size:6px!important; line-height:1.05!important; margin:0!important; }
  #auth-view .auth-form label { display:grid!important; gap:1px!important; font-size:7px!important; line-height:1!important; margin:0!important; }
  #auth-view .auth-form input { width:100%!important; height:25px!important; min-height:25px!important; padding:2px 6px!important; font-size:10px!important; border-radius:7px!important; box-sizing:border-box!important; }
  #auth-view .primary-btn { min-height:25px!important; padding:3px 6px!important; margin:0!important; font-size:8px!important; }
  #auth-view .text-btn { font-size:7px!important; padding:1px!important; }
  #auth-view .tiny { font-size:5px!important; line-height:1!important; margin:0!important; }
  #auth-view .message { min-height:0!important; font-size:6px!important; margin:0!important; }
  #auth-view:has(#signup-form:not(.hidden)) #wallet-recovery-open,
  #auth-view:has(#signup-form:not(.hidden)) a[href*="github.com"],
  #auth-view:has(#signup-form:not(.hidden)) > .auth-card > #auth-message { display:none!important; }
}
@media (max-height: 420px) and (min-width: 361px) and (max-width: 1000px) {
  #wallet-view:not(.hidden) {
    position:fixed!important; top:46px!important; bottom:52px!important;
    left:10px!important; right:10px!important; width:auto!important;
    height:auto!important; min-height:0!important; max-height:none!important;
    margin:0!important; padding:0!important; overflow:hidden!important;
    box-sizing:border-box!important;
  }
  #wallet-view > #home-page:not(.hidden) {
    position:absolute!important; inset:0!important; display:grid!important;
    grid-template-columns:minmax(0,1fr)!important;
    grid-template-rows:38px 16px minmax(0,1fr) 32px!important;
    gap:0!important; width:100%!important; height:100%!important;
    min-height:0!important; max-height:none!important; min-width:0!important;
    margin:0!important; padding:0!important; overflow:hidden!important;
    align-content:stretch!important; box-sizing:border-box!important;
  }
  #home-page .profile-hero { grid-row:1!important; flex:none!important; height:38px!important; min-height:38px!important; max-height:38px!important; margin:0!important; padding:1px 3px!important; gap:5px!important; overflow:hidden!important; }
  #home-page .profile-avatar-wrap,#home-page .profile-avatar-wrap img { width:32px!important; height:32px!important; }
  #home-page .profile-copy h1 { font-size:11px!important; line-height:1!important; margin:0!important; }
  #home-page .profile-copy p,#home-page .profile-copy .eyebrow { font-size:5px!important; line-height:1!important; margin:1px 0!important; }
  #home-page > .section-title { grid-row:2!important; height:16px!important; min-height:16px!important; max-height:16px!important; margin:0!important; padding:0!important; overflow:hidden!important; }
  #home-page > .section-title h2 { font-size:10px!important; line-height:1!important; margin:0!important; }
  #home-page .folder-grid { grid-row:3!important; display:grid!important; width:100%!important; height:100%!important; min-height:0!important; max-height:none!important; grid-template-columns:repeat(3,minmax(0,1fr))!important; grid-template-rows:repeat(2,minmax(0,1fr))!important; gap:3px!important; margin:0!important; padding:0!important; overflow:hidden!important; }
  #home-page .folder-grid > .folder-card { position:relative!important; inset:auto!important; display:flex!important; flex-direction:column!important; align-items:flex-start!important; justify-content:center!important; width:100%!important; height:100%!important; min-width:0!important; min-height:0!important; margin:0!important; padding:2px 4px!important; transform:none!important; float:none!important; overflow:hidden!important; }
  #home-page .folder-icon { width:17px!important; height:17px!important; flex:0 0 17px!important; font-size:10px!important; margin:0 0 1px!important; }
  #home-page .folder-title { font-size:7px!important; line-height:1!important; }
  #home-page .folder-card small { font-size:4px!important; line-height:1!important; margin-top:1px!important; }
  #home-page .folder-arrow,#home-page .home-lower { display:none!important; }
  #home-page .storage-strip { grid-row:4!important; display:flex!important; width:100%!important; height:32px!important; min-height:32px!important; max-height:32px!important; margin:0!important; padding:2px 4px!important; gap:4px!important; overflow:hidden!important; box-sizing:border-box!important; }
  #home-page .storage-ring { width:24px!important; height:24px!important; flex:0 0 24px!important; }
  #home-page .storage-ring span,#home-page .storage-line,#home-page .storage-line span { font-size:5px!important; }
  #home-page .storage-info small,#home-page .upgrade-link { font-size:4px!important; }
}
"""
    css.write_text(s, encoding="utf-8")
print("FINAL DETERMINISTIC HOME / SIGNUP RESPONSIVE LAYOUT V4 APPLIED")


# Rao v5: final cascade override for short landscape phones.
# Keep the Home grid and Storage Strip inside the viewport between fixed app bars.
css = root / "style.css"
s = css.read_text(encoding="utf-8")
marker = "/* Rao v5: final short-landscape Home grid override. */"
if marker not in s:
    s += """
/* Rao v5: final short-landscape Home grid override. */
@media (max-height:420px) and (min-width:361px) and (max-width:1000px) {
  #wallet-view:not(.hidden) {
    position:fixed!important; top:46px!important; bottom:52px!important;
    left:10px!important; right:10px!important; width:auto!important;
    height:auto!important; min-height:0!important; max-height:none!important;
    margin:0!important; padding:0!important; overflow:hidden!important;
    box-sizing:border-box!important;
  }
  #wallet-view > #home-page:not(.hidden) {
    position:absolute!important; inset:0!important; display:grid!important;
    grid-template-columns:minmax(0,1fr)!important;
    grid-template-rows:38px 16px minmax(0,1fr) 32px!important;
    grid-auto-rows:0!important; gap:0!important;
    width:100%!important; height:100%!important; min-height:0!important;
    max-height:100%!important; margin:0!important; padding:0!important;
    overflow:hidden!important; align-content:stretch!important;
    box-sizing:border-box!important;
  }
  #wallet-view > #home-page:not(.hidden) > .profile-hero {
    position:relative!important; inset:auto!important; grid-column:1!important;
    grid-row:1!important; align-self:stretch!important; flex:none!important;
    width:100%!important; height:38px!important; min-height:38px!important;
    max-height:38px!important; margin:0!important; padding:1px 3px!important;
    overflow:hidden!important; box-sizing:border-box!important;
  }
  #wallet-view > #home-page:not(.hidden) > .section-title {
    position:relative!important; inset:auto!important; grid-column:1!important;
    grid-row:2!important; align-self:stretch!important; width:100%!important;
    height:16px!important; min-height:16px!important; max-height:16px!important;
    margin:0!important; padding:0!important; overflow:hidden!important;
  }
  #wallet-view > #home-page:not(.hidden) > .folder-grid {
    position:relative!important; inset:auto!important; grid-column:1!important;
    grid-row:3!important; align-self:stretch!important; display:grid!important;
    width:100%!important; height:100%!important; min-width:0!important;
    min-height:0!important; max-height:none!important; margin:0!important;
    padding:0!important; grid-template-columns:repeat(3,minmax(0,1fr))!important;
    grid-template-rows:repeat(2,minmax(0,1fr))!important;
    grid-auto-flow:row!important; gap:3px!important; overflow:hidden!important;
    box-sizing:border-box!important;
  }
  #wallet-view > #home-page:not(.hidden) > .folder-grid > .folder-card {
    position:relative!important; inset:auto!important; display:flex!important;
    width:100%!important; height:100%!important; min-width:0!important;
    min-height:0!important; max-height:none!important; margin:0!important;
    padding:2px 4px!important; transform:none!important; float:none!important;
    flex-direction:column!important; align-items:flex-start!important;
    justify-content:center!important; overflow:hidden!important;
  }
  #wallet-view > #home-page:not(.hidden) > .home-lower { display:none!important; }
  #wallet-view > #home-page:not(.hidden) > .storage-strip {
    position:relative!important; inset:auto!important; grid-column:1!important;
    grid-row:4!important; align-self:stretch!important; display:flex!important;
    width:100%!important; height:32px!important; min-height:32px!important;
    max-height:32px!important; margin:0!important; padding:2px 4px!important;
    gap:4px!important; transform:none!important; overflow:hidden!important;
    box-sizing:border-box!important;
  }
  #wallet-view > #home-page:not(.hidden) .storage-ring {
    width:24px!important; height:24px!important; flex:0 0 24px!important;
  }
  #wallet-view > #home-page:not(.hidden) .storage-ring span,
  #wallet-view > #home-page:not(.hidden) .storage-line,
  #wallet-view > #home-page:not(.hidden) .storage-line span { font-size:5px!important; }
  #wallet-view > #home-page:not(.hidden) .storage-info small,
  #wallet-view > #home-page:not(.hidden) .upgrade-link { font-size:4px!important; }
}
"""
    css.write_text(s, encoding="utf-8")
print("FINAL SHORT-LANDSCAPE HOME GRID V5 APPLIED")
