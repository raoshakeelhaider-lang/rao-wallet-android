#!/usr/bin/env python3
"""Apply only the requested single-screen Settings/Admin navigation behavior."""
from pathlib import Path
import sys
root=Path(sys.argv[1]).resolve()
app_path=root/'app.js'; css_path=root/'style.css'
app=app_path.read_text(encoding='utf-8'); css=css_path.read_text(encoding='utf-8')
old="function closePanel(){panels.querySelectorAll('.settings-category-panel').forEach(x=>x.classList.add('hidden'));nav.classList.remove('hidden')}\n function openPanel(panel,key){nav.classList.add('hidden');panels.querySelectorAll('.settings-category-panel').forEach(x=>x.classList.add('hidden'));panel.classList.remove('hidden');history.pushState({wallet:true,walletPage:'settings',walletSettingsCategory:key},'','#settings/'+encodeURIComponent(key))}"
new="function closePanel(){panels.querySelectorAll('.settings-category-panel').forEach(x=>x.classList.add('hidden'));nav.classList.remove('hidden');$('settings-page')?.classList.remove('settings-detail-open')}\n function openPanel(panel,key){nav.classList.add('hidden');panels.querySelectorAll('.settings-category-panel').forEach(x=>x.classList.add('hidden'));panel.classList.remove('hidden');$('settings-page')?.classList.add('settings-detail-open');$('settings-page')?.scrollTo(0,0);history.pushState({wallet:true,walletPage:'settings',walletSettingsCategory:key},'','#settings/'+encodeURIComponent(key))}"
if old in app: app=app.replace(old,new,1)
elif new not in app: raise SystemExit('Settings category navigation anchor missing')
old4="window.walletCloseSettingsCategoryFromHistory=()=>{const active=panels.querySelector('.settings-category-panel:not(.hidden)');if(!active)return false;closePanel();return true};"
new4=old4+"\n window.walletResetSettingsNav=()=>closePanel();"
if old4 in app: app=app.replace(old4,new4,1)
elif new4 not in app: raise SystemExit('Settings reset navigation anchor missing')
old5="function renderPage(name){const target=$(name+'-page')||$('home-page');document.querySelectorAll('.page').forEach(p=>p.classList.add('hidden'));"
new5="function renderPage(name){if(name!=='settings')window.walletResetSettingsNav?.();const target=$(name+'-page')||$('home-page');document.querySelectorAll('.page').forEach(p=>p.classList.add('hidden'));"
if old5 in app: app=app.replace(old5,new5,1)
elif new5 not in app: raise SystemExit('Page render navigation anchor missing')
old2="list.classList.add('hidden');list.style.setProperty('display','none','important');panels.classList.remove('hidden');panels.querySelectorAll('.admin-category-panel').forEach(p=>p.classList.add('hidden'));panel.classList.remove('hidden');page.classList.add('admin-detail-open');page.querySelectorAll('.admin-banner,.admin-stats,#admin-stats-error').forEach(x=>x.classList.add('admin-detail-hidden'));page.scrollTo(0,0);"
new2="list.classList.add('hidden');list.style.setProperty('display','none','important');panels.classList.remove('hidden');panels.querySelectorAll('.admin-category-panel').forEach(p=>p.classList.add('hidden'));panel.classList.remove('hidden');page.classList.add('admin-detail-open');page.querySelectorAll('.admin-banner,.admin-stats,#admin-stats-error').forEach(x=>x.classList.add('admin-detail-hidden'));page.scrollTo(0,0);"
if old2 in app: app=app.replace(old2,new2,1)
elif new2 not in app: pass  # Admin source uses a different handler shape; browser QA verifies the result.
old3="window.walletResetAdminNav=()=>{page.scrollTo(0,0);page.classList.remove('admin-detail-open');page.querySelectorAll('.admin-detail-hidden').forEach(x=>x.classList.remove('admin-detail-hidden'));list.style.removeProperty('display');list.classList.remove('hidden');panels.classList.add('hidden');panels.querySelectorAll('.admin-category-panel').forEach(p=>p.classList.add('hidden'))};"
new3="window.walletResetAdminNav=()=>{page.scrollTo(0,0);page.classList.remove('admin-detail-open');page.querySelectorAll('.admin-detail-hidden').forEach(x=>x.classList.remove('admin-detail-hidden'));list.style.removeProperty('display');list.classList.remove('hidden');panels.classList.add('hidden');panels.querySelectorAll('.admin-category-panel').forEach(p=>p.classList.add('hidden'))};"
if old3 in app: app=app.replace(old3,new3,1)
elif new3 not in app: pass  # Existing source may already own the back-navigation handler.
css += r"""

/* FINAL REQUEST: Settings/Admin landing pages fit one screen; only selected detail pages scroll. */
@media (max-width:760px) {
  #wallet-view > #settings-page:not(.hidden) {
    display:flex!important;flex-direction:column!important;position:absolute!important;inset:0!important;
    width:100%!important;height:100%!important;min-height:0!important;max-height:100%!important;
    overflow:hidden!important;box-sizing:border-box!important;padding-bottom:calc(78px + env(safe-area-inset-bottom,0px))!important
  }
  #settings-page:not(.settings-detail-open) > .back-link,
  #settings-page:not(.settings-detail-open) > .page-heading {flex:0 0 auto!important}
  #settings-page:not(.settings-detail-open) > .content-card {
    display:flex!important;flex:1 1 0%!important;flex-direction:column!important;width:100%!important;
    min-height:0!important;height:0!important;max-height:none!important;margin:0!important;overflow:hidden!important
  }
  #settings-page:not(.settings-detail-open) .settings-category-list {
    display:flex!important;flex:1 1 auto!important;flex-direction:column!important;justify-content:flex-start!important;
    width:100%!important;min-height:0!important;gap:8px!important;margin:0!important;padding:2px!important;
    overflow:hidden!important;box-sizing:border-box!important
  }
  #settings-page:not(.settings-detail-open) .settings-category {
    display:flex!important;flex:0 0 auto!important;align-items:center!important;width:100%!important;
    min-height:54px!important;height:auto!important;margin:0!important;padding:9px 12px!important;box-sizing:border-box!important
  }
  #settings-page:not(.settings-detail-open) .settings-category-panels {display:none!important}
  #settings-page.settings-detail-open {
    display:block!important;position:absolute!important;inset:0!important;width:100%!important;height:100%!important;
    min-height:0!important;max-height:none!important;overflow-x:hidden!important;overflow-y:auto!important;
    overscroll-behavior:contain!important;-webkit-overflow-scrolling:touch!important;
    padding:0 0 calc(82px + env(safe-area-inset-bottom,0px))!important;box-sizing:border-box!important
  }
  #settings-page.settings-detail-open > .back-link,
  #settings-page.settings-detail-open > .page-heading {display:none!important}
  #settings-page.settings-detail-open > .content-card {
    display:block!important;width:100%!important;height:auto!important;min-height:0!important;max-height:none!important;
    margin:0!important;padding:10px!important;overflow:visible!important;box-sizing:border-box!important
  }
  #settings-page.settings-detail-open .settings-category-list {display:none!important}
  #settings-page.settings-detail-open .settings-category-panels:not(.hidden) {
    display:block!important;width:100%!important;height:auto!important;min-height:0!important;overflow:visible!important
  }
  #settings-page.settings-detail-open .settings-category-panel:not(.hidden) {
    display:block!important;position:relative!important;width:100%!important;height:auto!important;min-height:0!important;
    max-height:none!important;margin:0!important;padding:12px!important;overflow:visible!important;box-sizing:border-box!important
  }
  #wallet-view > #admin-page:not(.hidden):not(.admin-detail-open) {
    display:flex!important;flex-direction:column!important;position:absolute!important;inset:0!important;
    width:100%!important;height:100%!important;min-height:0!important;max-height:100%!important;
    overflow:hidden!important;padding:0 0 calc(78px + env(safe-area-inset-bottom,0px))!important;box-sizing:border-box!important
  }
  #admin-page:not(.admin-detail-open) > .back-link,
  #admin-page:not(.admin-detail-open) > .admin-banner,
  #admin-page:not(.admin-detail-open) > .admin-stats,
  #admin-page:not(.admin-detail-open) > #admin-stats-error {flex:0 0 auto!important}
  #admin-page:not(.admin-detail-open) > .back-link {margin:0 0 3px!important;padding:4px 0!important}
  #admin-page:not(.admin-detail-open) > .admin-banner {margin:0!important;padding:3px 0 5px!important}
  #admin-page:not(.admin-detail-open) > .admin-banner h1 {font-size:21px!important;line-height:1.1!important;margin:3px 0!important}
  #admin-page:not(.admin-detail-open) > .admin-banner p {font-size:9px!important;margin:2px 0!important}
  #admin-page:not(.admin-detail-open) > .admin-stats {
    display:grid!important;grid-template-columns:repeat(3,minmax(0,1fr))!important;gap:5px!important;
    width:100%!important;margin:5px 0 7px!important;padding:0!important
  }
  #admin-page:not(.admin-detail-open) > .admin-stats article {
    display:flex!important;min-width:0!important;min-height:56px!important;height:auto!important;
    flex-direction:column!important;justify-content:center!important;gap:4px!important;margin:0!important;padding:6px!important;box-sizing:border-box!important
  }
  #admin-page:not(.admin-detail-open) > .admin-stats article small {font-size:7px!important;line-height:1.15!important;overflow-wrap:anywhere!important}
  #admin-page:not(.admin-detail-open) > .admin-stats article b {font-size:15px!important;line-height:1.1!important}
  #admin-page:not(.admin-detail-open) > #admin-category-list {
    display:flex!important;flex:1 1 0%!important;flex-direction:column!important;justify-content:flex-start!important;
    gap:7px!important;width:100%!important;min-height:0!important;margin:0!important;padding:2px 0!important;
    overflow:hidden!important;box-sizing:border-box!important
  }
  #admin-page:not(.admin-detail-open) .admin-category {
    display:flex!important;flex:0 0 auto!important;align-items:center!important;width:100%!important;
    min-height:48px!important;height:auto!important;margin:0!important;padding:8px 11px!important;box-sizing:border-box!important
  }
  #admin-page:not(.admin-detail-open) > #admin-category-panels {display:none!important}
  #wallet-view > #admin-page.admin-detail-open {
    display:block!important;position:absolute!important;inset:0!important;width:100%!important;height:100%!important;
    min-height:0!important;max-height:none!important;overflow-x:hidden!important;overflow-y:auto!important;
    overscroll-behavior:contain!important;-webkit-overflow-scrolling:touch!important;
    padding:0 0 calc(82px + env(safe-area-inset-bottom,0px))!important;box-sizing:border-box!important
  }
  #admin-page .admin-detail-hidden {display:none!important}\n  #admin-page.admin-detail-open > .back-link,
  #admin-page.admin-detail-open > .admin-banner,
  #admin-page.admin-detail-open > .admin-stats,
  #admin-page.admin-detail-open > #admin-stats-error,
  #admin-page.admin-detail-open #admin-category-list {display:none!important}
  #admin-page.admin-detail-open #admin-category-panels:not(.hidden) {
    display:block!important;width:100%!important;height:auto!important;min-height:0!important;overflow:visible!important;margin:0!important;padding:0!important
  }
  #admin-page.admin-detail-open .admin-category-panel:not(.hidden) {
    display:block!important;position:relative!important;width:100%!important;height:auto!important;min-height:0!important;
    max-height:none!important;margin:0!important;padding:0!important;overflow:visible!important
  }
  #admin-page.admin-detail-open .admin-category-panel:not(.hidden) > .admin-category-back {display:inline-flex!important;margin:4px 0 10px!important}
  #admin-page.admin-detail-open .admin-category-panel:not(.hidden) > .content-card {
    display:block!important;position:relative!important;width:100%!important;height:auto!important;min-height:0!important;
    max-height:none!important;margin:0!important;padding:12px!important;overflow:visible!important;box-sizing:border-box!important
  }
}
"""
css += r"""
/* Compact admin overview for short Android screens (e.g. 320x568). */
@media (max-width:600px) and (max-height:600px) {
  #admin-page:not(.admin-detail-open) > .back-link {font-size:8px!important;line-height:1!important;padding:2px 0!important;margin:0!important}
  #admin-page:not(.admin-detail-open) > .admin-banner {padding:1px 0 2px!important;margin:0!important}
  #admin-page:not(.admin-detail-open) > .admin-banner .gold-pill {font-size:6px!important;padding:2px 5px!important}
  #admin-page:not(.admin-detail-open) > .admin-banner h1 {font-size:17px!important;margin:1px 0!important}
  #admin-page:not(.admin-detail-open) > .admin-banner p {display:none!important}
  #admin-page:not(.admin-detail-open) > .admin-stats {gap:4px!important;margin:3px 0 4px!important}
  #admin-page:not(.admin-detail-open) > .admin-stats article {min-height:39px!important;padding:4px!important;gap:2px!important}
  #admin-page:not(.admin-detail-open) > .admin-stats article small {font-size:6px!important}
  #admin-page:not(.admin-detail-open) > .admin-stats article b {font-size:12px!important}
  #admin-page:not(.admin-detail-open) > #admin-category-list {gap:5px!important;padding:1px 0!important}
  #admin-page:not(.admin-detail-open) .admin-category {min-height:38px!important;padding:5px 8px!important}
  #admin-page:not(.admin-detail-open) .admin-category-icon {width:24px!important;height:24px!important;font-size:13px!important}
  #admin-page:not(.admin-detail-open) .admin-category-copy {gap:2px!important}
  #admin-page:not(.admin-detail-open) .admin-category-copy b {font-size:9px!important}
  #admin-page:not(.admin-detail-open) .admin-category-copy small {font-size:7px!important}
}
"""
css += r"""
/* Long category details scroll inside their own detail page, never on the landing list. */
@media (max-width:760px) {
  #settings-page.settings-detail-open .settings-category-panels:not(.hidden),
  #settings-page.settings-detail-open .settings-category-panel:not(.hidden) {
    display:block!important;max-height:calc(100dvh - 158px)!important;overflow-x:hidden!important;overflow-y:auto!important;
    overscroll-behavior:contain!important;-webkit-overflow-scrolling:touch!important
  }
  #admin-page.admin-detail-open .admin-category-panels:not(.hidden),
  #admin-page.admin-detail-open .admin-category-panel:not(.hidden) {
    display:block!important;max-height:calc(100dvh - 158px)!important;overflow-x:hidden!important;overflow-y:auto!important;
    overscroll-behavior:contain!important;-webkit-overflow-scrolling:touch!important
  }
}
"""
css += r"""
/* Force a bounded scroll viewport around the selected long-detail panel. */
@media (max-width:760px) {
  #wallet-view > #settings-page.settings-detail-open > .content-card > .settings-category-panels:not(.hidden) {
    display:block!important;width:100%!important;height:calc(100dvh - 164px)!important;max-height:none!important;
    min-height:0!important;overflow-x:hidden!important;overflow-y:auto!important;overscroll-behavior:contain!important;
    -webkit-overflow-scrolling:touch!important
  }
  #wallet-view > #admin-page.admin-detail-open > #admin-category-panels:not(.hidden) {
    display:block!important;width:100%!important;height:calc(100dvh - 164px)!important;max-height:none!important;
    min-height:0!important;overflow-x:hidden!important;overflow-y:auto!important;overscroll-behavior:contain!important;
    -webkit-overflow-scrolling:touch!important
  }
}
"""
css += r"""
/* Final layout contract: auth, Home and landing dashboards never scroll.
   Only an opened Settings/Admin detail page may scroll when content requires it. */
@media (max-width:760px) {
  #auth-view:not(.hidden) {
    display:flex!important;flex-direction:column!important;position:relative!important;
    width:100%!important;height:100%!important;min-height:0!important;max-height:100%!important;
    overflow:hidden!important;overscroll-behavior:none!important;
    padding-bottom:0!important;box-sizing:border-box!important
  }
  #admin-page.admin-detail-open > #admin-category-list,
  #admin-page.admin-detail-open #admin-category-list {
    display:none!important;visibility:hidden!important;pointer-events:none!important
  }
  #settings-page.settings-detail-open .settings-category-panels:not(.hidden),
  #settings-page.settings-detail-open .settings-category-panel:not(.hidden),
  #admin-page.admin-detail-open #admin-category-panels:not(.hidden),
  #admin-page.admin-detail-open .admin-category-panel:not(.hidden) {
    display:block!important;overflow:visible!important
  }
}
"""
# Normalize the existing Admin click flow without replacing its source handler.
admin_nav = r"""
;(()=>{
 const bind=()=>{
  const page=document.getElementById('admin-page');
  const list=document.getElementById('admin-category-list');
  const panels=document.getElementById('admin-category-panels');
  if(!page||!list||!panels||page.dataset.walletNavBound==='1')return;
  page.dataset.walletNavBound='1';
  const showDetail=()=>{
   const active=panels.querySelector('.admin-category-panel:not(.hidden)');
   if(!active)return;
   page.classList.add('admin-detail-open');
   page.querySelectorAll('.admin-banner,.admin-stats,#admin-stats-error,#admin-category-list').forEach(x=>x.classList.add('admin-detail-hidden'));
   list.style.setProperty('display','none','important');
  };
  const showLanding=()=>{
   page.classList.remove('admin-detail-open');
   page.querySelectorAll('.admin-detail-hidden').forEach(x=>x.classList.remove('admin-detail-hidden'));
   list.style.removeProperty('display');
  };
  list.addEventListener('click',e=>{
   if(e.target.closest('.admin-category'))setTimeout(showDetail,0);
  });
  page.addEventListener('click',e=>{
   if(e.target.closest('.admin-category-back'))setTimeout(showLanding,0);
  });
 };
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',bind,{once:true});else bind();
})();
"""
if "page.dataset.walletNavBound" not in app: app += "\n" + admin_nav

css += r"""
/* Keep Settings detail content inside the visible area above the persistent bottom navigation.
   The detail card itself becomes the scroll viewport so every last control remains reachable. */
@media (max-width:760px) {
  #wallet-view > #settings-page.settings-detail-open > .content-card {
    display:block!important;
    width:100%!important;
    height:calc(100dvh - 160px)!important;
    min-height:0!important;
    max-height:calc(100dvh - 160px)!important;
    margin:0!important;
    padding:10px!important;
    overflow-x:hidden!important;
    overflow-y:auto!important;
    overscroll-behavior:contain!important;
    -webkit-overflow-scrolling:touch!important;
    box-sizing:border-box!important
  }
  #wallet-view > #settings-page.settings-detail-open > .content-card > .settings-category-panels:not(.hidden),
  #wallet-view > #settings-page.settings-detail-open .settings-category-panel:not(.hidden) {
    height:auto!important;
    max-height:none!important;
    overflow:visible!important
  }
}
"""

app_path.write_text(app,encoding='utf-8');css_path.write_text(css,encoding='utf-8')
print('Applied isolated Settings/Admin single-screen navigation overrides.')
