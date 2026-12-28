#!/usr/bin/env python3
import os,sys
root=os.path.abspath(sys.argv[1]);sys.path.insert(0,os.path.join(root,'qa-tests'))
from harness import *
srv=serve(root,9857);rows=[]
def check(vp,name,ok,detail=''): rows.append((vp,name,bool(ok),str(detail)[:180]))
with sync_playwright() as p:
 b=p.chromium.launch()
 for vpn in ['android-360x740','small-320x568','landscape-820x360']:
  vp={'width':820,'height':360} if vpn=='landscape-820x360' else VIEWPORTS[vpn]
  pg=new_page(b,9857,vp,'userA')
  auth=pg.evaluate("""()=>{const e=document.getElementById('auth-view');return{present:!!e,hidden:!e||e.classList.contains('hidden'),overflow:e?getComputedStyle(e).overflowY:'missing',height:e?.clientHeight||0,scroll:e?.scrollHeight||0}}""")
  check(vpn,'Sign-in/Create-account area does not scroll and fits when active',auth['present'] and (auth['hidden'] or (auth['overflow']=='hidden' and auth['height']>0 and auth['scroll']<=auth['height'])),auth)
  pg.click('#bottom-nav [data-page=settings]');pg.wait_for_timeout(250)
  landing=pg.evaluate("""()=>{const e=document.getElementById('settings-page'),n=e.querySelector('.settings-category-list');const last=n?.lastElementChild?.getBoundingClientRect(),navb=document.getElementById('bottom-nav').getBoundingClientRect();return{overflow:getComputedStyle(e).overflowY,lastBottom:last?Math.round(last.bottom):0,navTop:Math.round(navb.top),nav:n&&!n.classList.contains('hidden'),buttons:n?.querySelectorAll('.settings-category').length||0,visiblePanels:[...e.querySelectorAll('.settings-category-panel')].filter(x=>!x.classList.contains('hidden')).length}}""")
  check(vpn,'Settings landing is fixed and non-scrollable',landing['overflow']=='hidden' and landing['lastBottom']<=landing['navTop'] and landing['nav'] and landing['visiblePanels']==0,landing)
  check(vpn,'Settings category list is complete',landing['buttons']>=4,landing['buttons'])
  pg.locator('#settings-page .settings-category').first.click();pg.wait_for_timeout(150)
  detail=pg.evaluate("""()=>{const e=document.getElementById('settings-page');return{detail:e.classList.contains('settings-detail-open'),panels:[...e.querySelectorAll('.settings-category-panel')].filter(x=>!x.classList.contains('hidden')).length,back:!!e.querySelector('.settings-category-panel:not(.hidden) .settings-back')}}""")
  check(vpn,'Settings tap opens only one separate detail page',detail['detail'] and detail['panels']==1 and detail['back'],detail)
  pg.locator('#settings-page .settings-category-panel:not(.hidden) .settings-back').click();pg.wait_for_timeout(200)
  check(vpn,'Settings back returns to category list',pg.locator('#settings-page .settings-category-list:not(.hidden)').count()==1 and pg.locator('#settings-page.settings-detail-open').count()==0)
  pg.context.close()
  pg=new_page(b,9857,vp,'admin');pg.click('#admin-shortcut');pg.wait_for_timeout(900)
  adm=pg.evaluate("""()=>{const e=document.getElementById('admin-page'),l=document.getElementById('admin-category-list');const last=l?.lastElementChild?.getBoundingClientRect(),nav=document.getElementById('bottom-nav').getBoundingClientRect();return{overflow:getComputedStyle(e).overflowY,lastBottom:last?Math.round(last.bottom):0,navTop:Math.round(nav.top),stats:[...e.querySelectorAll('.admin-stats article')].filter(x=>x.getBoundingClientRect().width>0).length,list:!!l&&!l.classList.contains('hidden'),count:l?.querySelectorAll('.admin-category').length||0,panels:[...e.querySelectorAll('.admin-category-panel')].filter(x=>!x.classList.contains('hidden')).length}}""")
  check(vpn,'Admin landing keeps dashboard figures and categories on one non-scroll page',adm['overflow']=='hidden' and adm['lastBottom']<=adm['navTop'] and adm['stats']==5 and adm['list'] and adm['count']>=4 and adm['panels']==0,adm)
  pg.locator('#admin-category-list .admin-category').nth(1).click();pg.wait_for_timeout(150)
  detail=pg.evaluate("""()=>{const e=document.getElementById('admin-page');const l=e.querySelector('#admin-category-list');return{detail:e.classList.contains('admin-detail-open'),stats:e.querySelector('.admin-stats').classList.contains('admin-detail-hidden'),list:e.querySelector('#admin-category-list').classList.contains('admin-detail-hidden'),listDisplay:l?getComputedStyle(l).display:'missing',panels:[...e.querySelectorAll('.admin-category-panel')].filter(x=>!x.classList.contains('hidden')).length,back:!!e.querySelector('.admin-category-panel:not(.hidden) .admin-category-back')}}""")
  check(vpn,'Admin category opens its own detail page only',detail['detail'] and detail['panels']==1 and detail['back'] and detail['stats'] and detail['list'] and detail['listDisplay']=='none',detail)
  pg.locator('#admin-page .admin-category-panel:not(.hidden) .admin-category-back').click();pg.wait_for_timeout(200)
  check(vpn,'Admin back returns to dashboard and category list',pg.locator('#admin-page.admin-detail-open').count()==0 and pg.locator('#admin-category-list:not(.hidden)').count()==1)
  check(vpn,'No JavaScript errors during Settings/Admin navigation',not pg.errors,pg.errors)
  pg.context.close()
 b.close()
bad=[x for x in rows if not x[2]]
print(f'NAVIGATION QA: {len(rows)-len(bad)}/{len(rows)} passed; {len(bad)} failed')
for x in bad: print('FAIL',x)
if bad: raise SystemExit(1)
