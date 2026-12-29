from pathlib import Path
import sys

root = Path(sys.argv[1])
css = root / "style.css"
s = css.read_text(encoding="utf-8")
marker = "/* Rao stability fix: deterministic landscape Home and Admin dashboard layout. */"
if marker not in s:
    s += r"""
/* Rao stability fix: deterministic landscape Home and Admin dashboard layout. */
@media (max-height:500px) and (min-width:361px) and (max-width:1000px) {
  #wallet-view:not(.hidden) {
    position:fixed!important; top:46px!important; bottom:54px!important;
    left:10px!important; right:10px!important; width:auto!important;
    height:auto!important; min-height:0!important; max-height:none!important;
    margin:0!important; padding:0!important; overflow:hidden!important;
    box-sizing:border-box!important;
  }
  #wallet-view > #home-page:not(.hidden) {
    position:absolute!important; inset:0!important; display:grid!important;
    grid-template-columns:minmax(0,1fr)!important;
    grid-template-rows:38px 18px minmax(0,1fr) 38px!important;
    grid-auto-rows:0!important; gap:0!important; width:100%!important;
    height:100%!important; min-height:0!important; max-height:100%!important;
    margin:0!important; padding:0!important; overflow:hidden!important;
    align-content:stretch!important; box-sizing:border-box!important;
  }
  #wallet-view > #home-page:not(.hidden) > .profile-hero {
    grid-column:1!important; grid-row:1!important; display:flex!important;
    width:100%!important; height:38px!important; min-height:38px!important;
    max-height:38px!important; margin:0!important; padding:1px 4px!important;
    overflow:hidden!important; box-sizing:border-box!important;
  }
  #wallet-view > #home-page:not(.hidden) > .section-title {
    grid-column:1!important; grid-row:2!important; display:flex!important;
    align-items:center!important; width:100%!important; height:18px!important;
    min-height:18px!important; max-height:18px!important; margin:0!important;
    padding:0!important; overflow:hidden!important;
  }
  #wallet-view > #home-page:not(.hidden) > .folder-grid {
    grid-column:1!important; grid-row:3!important; display:grid!important;
    width:100%!important; height:100%!important; min-width:0!important;
    min-height:0!important; max-height:none!important; margin:0!important;
    padding:0!important; grid-template-columns:repeat(3,minmax(0,1fr))!important;
    grid-template-rows:repeat(2,minmax(0,1fr))!important;
    grid-auto-flow:row!important; gap:4px!important; overflow:hidden!important;
    box-sizing:border-box!important;
  }
  #wallet-view > #home-page:not(.hidden) > .folder-grid > .folder-card {
    position:relative!important; inset:auto!important; display:flex!important;
    flex-direction:column!important; align-items:flex-start!important;
    justify-content:center!important; width:100%!important; height:100%!important;
    min-width:0!important; min-height:0!important; max-height:none!important;
    margin:0!important; padding:3px 5px!important; transform:none!important;
    float:none!important; overflow:hidden!important; box-sizing:border-box!important;
  }
  #wallet-view > #home-page:not(.hidden) > .home-lower {display:none!important}
  #wallet-view > #home-page:not(.hidden) > .storage-strip {
    grid-column:1!important; grid-row:4!important; display:flex!important;
    align-self:stretch!important; width:100%!important; height:38px!important;
    min-height:38px!important; max-height:38px!important; margin:0!important;
    padding:3px 5px!important; gap:5px!important; overflow:hidden!important;
    box-sizing:border-box!important;
  }

  /* Admin landing is a five-row grid: back, heading, stats, optional notice, categories. */
  #wallet-view > #admin-page:not(.hidden):not(.admin-detail-open) {
    position:absolute!important; inset:0!important; display:grid!important;
    grid-template-columns:minmax(0,1fr)!important;
    grid-template-rows:14px auto auto auto minmax(0,1fr)!important;
    grid-auto-rows:0!important; gap:3px!important; width:100%!important;
    height:100%!important; min-height:0!important; max-height:100%!important;
    margin:0!important; padding:0!important; overflow:hidden!important;
    align-content:stretch!important; box-sizing:border-box!important;
  }
  #admin-page:not(.admin-detail-open) > .back-link {
    grid-column:1!important; grid-row:1!important; align-self:center!important;
    display:block!important; min-height:0!important; margin:0!important;
    padding:0 2px!important; font-size:7px!important; line-height:12px!important;
  }
  #admin-page:not(.admin-detail-open) > .admin-banner {
    grid-column:1!important; grid-row:2!important; display:block!important;
    min-height:0!important; margin:0!important; padding:1px 4px!important;
    overflow:hidden!important; box-sizing:border-box!important;
  }
  #admin-page:not(.admin-detail-open) > .admin-banner .gold-pill {
    display:inline-block!important; font-size:5px!important; line-height:1!important;
    margin:0!important; padding:2px 4px!important;
  }
  #admin-page:not(.admin-detail-open) > .admin-banner h1 {
    font-size:13px!important; line-height:1!important; margin:1px 0!important;
  }
  #admin-page:not(.admin-detail-open) > .admin-banner p {
    font-size:6px!important; line-height:1.1!important; margin:0!important;
  }
  #admin-page:not(.admin-detail-open) > .admin-stats {
    grid-column:1!important; grid-row:3!important; display:grid!important;
    grid-template-columns:repeat(5,minmax(0,1fr))!important; gap:3px!important;
    min-height:0!important; margin:0!important; padding:0!important;
  }
  #admin-page:not(.admin-detail-open) > .admin-stats article {
    display:flex!important; flex-direction:column!important; justify-content:center!important;
    min-width:0!important; min-height:32px!important; margin:0!important;
    padding:2px!important; gap:1px!important; overflow:hidden!important;
  }
  #admin-page:not(.admin-detail-open) > .admin-stats article small {
    font-size:5px!important; line-height:1.05!important;
  }
  #admin-page:not(.admin-detail-open) > .admin-stats article b {
    font-size:10px!important; line-height:1!important;
  }
  #admin-page:not(.admin-detail-open) > #admin-stats-error {
    grid-column:1!important; grid-row:4!important; min-height:0!important;
    margin:0!important; padding:2px 4px!important; font-size:6px!important;
    overflow:hidden!important;
  }
  #admin-page:not(.admin-detail-open) > #admin-category-list {
    position:relative!important; inset:auto!important; grid-column:1!important;
    grid-row:5!important; display:grid!important; grid-template-columns:repeat(2,minmax(0,1fr))!important;
    grid-template-rows:repeat(3,minmax(0,1fr))!important; grid-auto-flow:row!important;
    align-self:stretch!important; width:100%!important; height:100%!important;
    min-width:0!important; min-height:0!important; max-height:none!important;
    margin:0!important; padding:0!important; gap:4px!important;
    overflow:hidden!important; z-index:20!important; pointer-events:auto!important;
    box-sizing:border-box!important;
  }
  #admin-page:not(.admin-detail-open) > #admin-category-list > .admin-category {
    position:relative!important; inset:auto!important; display:flex!important;
    flex-direction:row!important; align-items:center!important; justify-content:flex-start!important;
    width:100%!important; height:100%!important; min-width:0!important;
    min-height:0!important; max-height:none!important; margin:0!important;
    padding:3px 5px!important; gap:5px!important; transform:none!important;
    float:none!important; overflow:hidden!important; z-index:1!important;
    pointer-events:auto!important; touch-action:manipulation!important;
    box-sizing:border-box!important;
  }
  #admin-page:not(.admin-detail-open) .admin-category-icon {
    width:19px!important; height:19px!important; flex:0 0 19px!important;
    font-size:10px!important;
  }
  #admin-page:not(.admin-detail-open) .admin-category-copy {
    display:grid!important; min-width:0!important; flex:1 1 0!important; gap:1px!important;
  }
  #admin-page:not(.admin-detail-open) .admin-category-copy b {
    font-size:7px!important; line-height:1.05!important; overflow-wrap:anywhere!important;
  }
  #admin-page:not(.admin-detail-open) .admin-category-copy small {
    font-size:5px!important; line-height:1.05!important; overflow-wrap:anywhere!important;
  }
  #admin-page:not(.admin-detail-open) .admin-category-arrow {font-size:13px!important}
  #admin-page:not(.admin-detail-open) > #admin-category-panels {display:none!important}
  #admin-page.admin-detail-open {
    position:absolute!important; inset:0!important; display:block!important;
    width:100%!important; height:100%!important; min-height:0!important;
    max-height:none!important; overflow-x:hidden!important; overflow-y:auto!important;
    padding:0 0 54px!important; box-sizing:border-box!important;
  }
  #admin-page.admin-detail-open > #admin-category-list,
  #admin-page.admin-detail-open > .admin-banner,
  #admin-page.admin-detail-open > .admin-stats,
  #admin-page.admin-detail-open > #admin-stats-error {display:none!important}
  #admin-page.admin-detail-open > #admin-category-panels {
    display:block!important; position:static!important; inset:auto!important;
    width:100%!important; min-height:0!important; overflow:visible!important;
    pointer-events:auto!important;
  }
  #admin-page.admin-detail-open .admin-category-panel:not(.hidden) {
    display:block!important; position:static!important; width:100%!important;
    min-height:0!important; overflow:visible!important;
  }
  #admin-page.admin-detail-open .admin-category-panel:not(.hidden) > .content-card {
    display:block!important; height:auto!important; min-height:0!important;
    max-height:none!important; overflow:visible!important; margin:0!important;
    padding:7px!important;
  }
}
"""
    css.write_text(s, encoding="utf-8")

# Use explicit inline display states for Admin navigation. This prevents the
# dashboard category list from inheriting conflicting responsive CSS after
# a detail panel is opened, closed, or the Admin page is re-entered.
app = root / "app.js"
js = app.read_text(encoding="utf-8")
old_create = 'const list=document.createElement(\'div\');list.id=\'admin-category-list\';list.className=\'admin-category-list\';\n const panels=document.createElement(\'div\');panels.id=\'admin-category-panels\';panels.className=\'admin-category-panels hidden\';'
new_create = old_create + "\n list.style.setProperty('display','grid','important');\n panels.style.setProperty('display','none','important');"
if old_create in js:
    js = js.replace(old_create, new_create, 1)
elif new_create not in js:
    raise SystemExit("Admin category creation anchor missing")
old_open = "list.classList.add('hidden');panels.classList.remove('hidden');panels.querySelectorAll('.admin-category-panel').forEach(p=>p.classList.add('hidden'));panel.classList.remove('hidden');"
new_open = "list.classList.add('hidden');list.style.setProperty('display','none','important');panels.classList.remove('hidden');panels.style.setProperty('display','block','important');panels.querySelectorAll('.admin-category-panel').forEach(p=>p.classList.add('hidden'));panel.classList.remove('hidden');"
if old_open in js:
    js = js.replace(old_open, new_open, 1)
elif new_open not in js:
    raise SystemExit("Admin category open anchor missing")
old_reset = "window.walletResetAdminNav=()=>{page.scrollTop=0;page.classList.remove('admin-detail-open');list.classList.remove('hidden');panels.classList.add('hidden');panels.querySelectorAll('.admin-category-panel').forEach(p=>p.classList.add('hidden'))};"
new_reset = "window.walletResetAdminNav=()=>{page.scrollTop=0;page.classList.remove('admin-detail-open');list.classList.remove('hidden');list.style.setProperty('display','grid','important');panels.classList.add('hidden');panels.style.setProperty('display','none','important');panels.querySelectorAll('.admin-category-panel').forEach(p=>p.classList.add('hidden'))};"
if old_reset in js:
    js = js.replace(old_reset, new_reset, 1)
elif new_reset not in js:
    raise SystemExit("Admin category reset anchor missing")
app.write_text(js, encoding="utf-8")
print("ADMIN CATEGORY DISPLAY STATE MADE EXPLICIT")

print("STABLE LANDSCAPE HOME AND ADMIN LAYOUT APPLIED")
