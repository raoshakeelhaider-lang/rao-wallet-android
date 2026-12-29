#!/usr/bin/env python3
"""Final Home-only responsive layout override; preserves app behavior and other pages."""
from pathlib import Path
import sys
root=Path(sys.argv[1]).resolve()
css=root/"style.css"
s=css.read_text(encoding="utf-8")
marker="/* Rao approved Home full-page layout v1: no clipped content. */"
if marker in s:
    s = s[:s.index(marker)].rstrip()
if True:
    s += r"""
/* Rao approved Home full-page layout v1: no clipped content. */
@media (max-width:760px) {
  #wallet-view:not(.hidden) {
    position:fixed!important; top:46px!important; bottom:64px!important;
    left:10px!important; right:10px!important; width:auto!important;
    height:auto!important; min-height:0!important; max-height:none!important;
    margin:0!important; padding:0!important; overflow:hidden!important;
    box-sizing:border-box!important;
  }
  #wallet-view > #home-page:not(.hidden) {
    position:absolute!important; inset:0!important; display:grid!important;
    grid-template-columns:minmax(0,1fr)!important;
    grid-template-rows:48px 22px minmax(0,1fr) 44px!important;
    grid-auto-rows:0!important; gap:2px!important;
    width:100%!important; height:100%!important; min-width:0!important;
    min-height:0!important; max-height:100%!important;
    margin:0!important; padding:2px!important; overflow:hidden!important;
    align-content:stretch!important; box-sizing:border-box!important;
  }
  #wallet-view > #home-page:not(.hidden) > .profile-hero {
    position:relative!important; inset:auto!important; grid-column:1!important;
    grid-row:1!important; display:flex!important; width:100%!important;
    height:48px!important; min-height:48px!important; max-height:48px!important;
    margin:0!important; padding:4px 6px!important; overflow:hidden!important;
    box-sizing:border-box!important;
  }
  #home-page .profile-avatar-wrap,#home-page .profile-avatar-wrap img {
    width:38px!important;height:38px!important;flex:0 0 38px!important;
  }
  #home-page .profile-copy {min-width:0!important;overflow:hidden!important}
  #home-page .profile-copy h1 {font-size:clamp(11px,3.6vw,15px)!important;line-height:1.12!important;overflow-wrap:anywhere!important}
  #home-page .profile-copy p,#home-page .profile-copy .eyebrow {font-size:8px!important;line-height:1.15!important}
  #wallet-view > #home-page:not(.hidden) > .section-title {
    position:relative!important; inset:auto!important; grid-column:1!important;
    grid-row:2!important; display:flex!important; align-items:center!important;
    justify-content:space-between!important; width:100%!important;
    height:22px!important; min-height:22px!important; max-height:22px!important;
    margin:0!important; padding:0 2px!important; overflow:hidden!important;
  }
  #home-page > .section-title h2 {font-size:12px!important;line-height:1.15!important;margin:0!important}
  #wallet-view > #home-page:not(.hidden) > .folder-grid {
    position:relative!important; inset:auto!important; grid-column:1!important;
    grid-row:3!important; display:grid!important; align-self:stretch!important;
    width:100%!important; height:100%!important; min-width:0!important;
    min-height:0!important; max-height:none!important; margin:0!important;
    padding:0!important; grid-template-columns:repeat(3,minmax(0,1fr))!important;
    grid-template-rows:repeat(2,minmax(0,1fr))!important;
    grid-auto-flow:row!important; gap:7px!important;
    overflow:hidden!important; box-sizing:border-box!important;
  }
  #wallet-view > #home-page:not(.hidden) > .folder-grid > .folder-card {
    position:relative!important; inset:auto!important; display:flex!important;
    flex-direction:column!important; align-items:center!important;
    justify-content:center!important; text-align:center!important;
    width:100%!important; height:100%!important; min-width:0!important;
    min-height:0!important; max-height:none!important; margin:0!important;
    padding:7px 4px!important; transform:none!important; float:none!important;
    overflow:hidden!important; box-sizing:border-box!important;
  }
  #home-page .folder-icon {width:clamp(22px,7vw,30px)!important;height:clamp(22px,7vw,30px)!important;flex:0 0 auto!important;font-size:clamp(16px,5vw,22px)!important;margin:0 0 5px!important}
  #home-page .folder-title {display:block!important;width:100%!important;font-size:clamp(8px,2.65vw,11px)!important;line-height:1.2!important;white-space:normal!important;overflow-wrap:anywhere!important;word-break:normal!important}
  #home-page .folder-card small {display:block!important;width:100%!important;font-size:clamp(6px,1.9vw,8px)!important;line-height:1.2!important;white-space:normal!important;overflow-wrap:anywhere!important;margin-top:3px!important}
  #home-page .folder-arrow {font-size:10px!important;right:5px!important;top:4px!important}
  #wallet-view > #home-page:not(.hidden) > .home-lower {display:none!important}
  #wallet-view > #home-page:not(.hidden) > .storage-strip {
    position:relative!important; inset:auto!important; grid-column:1!important;
    grid-row:4!important; display:flex!important; align-self:stretch!important;
    width:100%!important; height:44px!important; min-height:44px!important;
    max-height:44px!important; margin:0!important; padding:5px 7px!important;
    gap:7px!important; overflow:hidden!important; box-sizing:border-box!important;
  }
  #home-page .storage-ring {width:30px!important;height:30px!important;flex:0 0 30px!important}
  #home-page .storage-info {min-width:0!important;overflow:hidden!important}
  #home-page .storage-line,#home-page .storage-line span {font-size:8px!important;line-height:1.15!important}
  #home-page .storage-info small {font-size:7px!important;line-height:1.15!important;white-space:normal!important}
  #home-page .upgrade-link {font-size:8px!important;white-space:normal!important;padding:3px!important}
}
@media (max-width:360px) and (max-height:640px) {
  #wallet-view > #home-page:not(.hidden) {
    grid-template-rows:46px 20px minmax(0,1fr) 42px!important;gap:3px!important;padding:3px!important;
  }
  #wallet-view > #home-page:not(.hidden) > .profile-hero {height:46px!important;min-height:46px!important;max-height:46px!important}
  #home-page .profile-avatar-wrap,#home-page .profile-avatar-wrap img {width:36px!important;height:36px!important}
  #wallet-view > #home-page:not(.hidden) > .section-title {height:20px!important;min-height:20px!important;max-height:20px!important}
  #wallet-view > #home-page:not(.hidden) > .storage-strip {height:42px!important;min-height:42px!important;max-height:42px!important}
  #home-page .folder-grid {gap:5px!important}
  #home-page .folder-grid > .folder-card {padding:4px 2px!important}
  #home-page .folder-icon {margin-bottom:3px!important}
}
@media (max-height:500px) and (min-width:361px) and (max-width:1000px) {
  #wallet-view:not(.hidden) {position:fixed!important;top:46px!important;bottom:64px!important;left:10px!important;right:10px!important;width:auto!important;height:auto!important;min-height:0!important;max-height:none!important;margin:0!important;padding:0!important;overflow:hidden!important;box-sizing:border-box!important}
  #wallet-view > #home-page:not(.hidden) {position:absolute!important;inset:0!important;display:grid!important;grid-template-columns:minmax(0,1fr)!important;grid-template-rows:38px 18px minmax(0,1fr) 36px!important;gap:3px!important;width:100%!important;height:100%!important;min-height:0!important;max-height:100%!important;margin:0!important;padding:3px!important;overflow:hidden!important;box-sizing:border-box!important}
  #wallet-view > #home-page:not(.hidden) > .profile-hero {grid-row:1!important;height:38px!important;min-height:38px!important;max-height:38px!important;padding:1px 4px!important;margin:0!important}
  #home-page .profile-avatar-wrap,#home-page .profile-avatar-wrap img {width:32px!important;height:32px!important}
  #wallet-view > #home-page:not(.hidden) > .section-title {grid-row:2!important;height:18px!important;min-height:18px!important;max-height:18px!important;margin:0!important}
  #wallet-view > #home-page:not(.hidden) > .folder-grid {grid-row:3!important;display:grid!important;grid-template-columns:repeat(3,minmax(0,1fr))!important;grid-template-rows:repeat(2,minmax(0,1fr))!important;gap:4px!important;width:100%!important;height:100%!important;min-height:0!important;margin:0!important;padding:0!important}
  #wallet-view > #home-page:not(.hidden) > .folder-grid > .folder-card {display:flex!important;position:relative!important;inset:auto!important;width:100%!important;height:100%!important;min-width:0!important;min-height:0!important;margin:0!important;padding:2px!important;transform:none!important;overflow:visible!important;align-items:center!important;justify-content:center!important;text-align:center!important}
  #home-page .folder-icon {width:18px!important;height:18px!important;font-size:12px!important;margin:0 0 2px!important}
  #home-page .folder-title {font-size:7px!important;line-height:1.1!important;white-space:normal!important;overflow-wrap:anywhere!important}
  #home-page .folder-card small {font-size:5px!important;line-height:1.1!important;white-space:normal!important}
  #home-page .home-lower {display:none!important}
  #wallet-view > #home-page:not(.hidden) > .storage-strip {grid-row:4!important;height:36px!important;min-height:36px!important;max-height:36px!important;margin:0!important;padding:2px 5px!important}
}
"""
    css.write_text(s,encoding="utf-8")

# Keep a small clear gap above the fixed bottom navigation on portrait phones.
css = root/"style.css"
s = css.read_text(encoding="utf-8")
s += r"""
@media (max-width:760px) {
  #wallet-view > #home-page:not(.hidden) {
    padding-bottom:12px!important;
  }
}
"""

# Keep Settings detail content fully above the persistent bottom navigation.
# This patch is intentionally limited to the opened Settings detail view.
css = root/"style.css"
s = css.read_text(encoding="utf-8")
s += r"""
@media (max-width:760px) {
  #wallet-view > #settings-page.settings-detail-open {
    transform:translateY(-20px)!important;
  }
  #wallet-view > #settings-page.settings-detail-open > .content-card {
    max-height:calc(100% - 20px)!important;
  }
}
"""
css.write_text(s,encoding="utf-8")

print("APPROVED HOME LAYOUT + SETTINGS DETAIL NAV CLEARANCE APPLIED")
