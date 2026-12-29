import os, sys, json
ROOT=os.path.abspath(sys.argv[1])
sys.path.insert(0, os.path.join(ROOT, 'qa-tests'))
from harness import serve, new_page
from playwright.sync_api import sync_playwright
PORT=9867
srv=serve(ROOT,PORT)
results=[]
def check(label, ok, detail=""):
    results.append((label,bool(ok),detail))
try:
  with sync_playwright() as p:
    browser=p.chromium.launch()
    for vp in [(820,360),(800,360)]:
      page=new_page(browser,PORT,vp,'admin')
      page.wait_for_timeout(500)
      # Home: six cards and storage strip must remain visible within wallet viewport.
      home=page.evaluate("""()=>{const root=document.querySelector('#home-page'),cards=[...root.querySelectorAll('.folder-card')],s=root.querySelector('.storage-strip'),nav=document.querySelector('#bottom-nav').getBoundingClientRect(),rs=cards.map(x=>x.getBoundingClientRect());return {count:cards.length,visible:cards.every(x=>{const r=x.getBoundingClientRect();return r.width>0&&r.height>0&&r.top>=0&&r.bottom<=innerHeight}),storage:s.getBoundingClientRect().toJSON(),navTop:nav.top,cols:getComputedStyle(root.querySelector('.folder-grid')).gridTemplateColumns.split(' ').length,rows:getComputedStyle(root.querySelector('.folder-grid')).gridTemplateRows.split(' ').length,overlap:rs.some((a,i)=>rs.slice(i+1).some(b=>a.left<b.right-1&&a.right>b.left+1&&a.top<b.bottom-1&&a.bottom>b.top+1))}}""")
      check(f"{vp}: home six cards and storage visible",home['count']==6 and home['visible'] and home['storage']['bottom']<=home['navTop']+1 and home['cols']==3 and home['rows']==2 and not home['overlap'],json.dumps(home))
      page.click('#admin-shortcut')
      page.wait_for_timeout(500)
      # Cycle every category repeatedly. After each return, every category must be visible and clickable.
      for cycle in range(3):
        state=page.evaluate("""()=>{const p=document.querySelector('#admin-page'),l=document.querySelector('#admin-category-list'),bs=[...l.querySelectorAll('.admin-category')],nav=document.querySelector('#bottom-nav').getBoundingClientRect();const rr=bs.map(x=>x.getBoundingClientRect());return {count:bs.length,display:getComputedStyle(l).display,visible:bs.every(x=>{const r=x.getBoundingClientRect();return r.width>0&&r.height>0&&r.top>=0&&r.bottom<=innerHeight}),belowNav:Math.max(...rr.map(r=>r.bottom))<=nav.top+1,overlap:rr.some((a,i)=>rr.slice(i+1).some(b=>a.left<b.right-1&&a.right>b.left+1&&a.top<b.bottom-1&&a.bottom>b.top+1)),stats:document.querySelector('#admin-page .admin-stats').getBoundingClientRect().toJSON()}}""")
        check(f"{vp}: admin category list visible cycle {cycle+1}",state['count']==5 and state['display']=='grid' and state['visible'] and state['belowNav'] and not state['overlap'],json.dumps(state))
        for i in range(5):
          btn=page.locator('#admin-category-list .admin-category').nth(i)
          check(f"{vp}: category {i+1} clickable cycle {cycle+1}",btn.is_visible())
          btn.click()
          page.wait_for_timeout(80)
          opened=page.locator('#admin-page.admin-detail-open .admin-category-panel:not(.hidden)')
          check(f"{vp}: category {i+1} opens cycle {cycle+1}",opened.count()==1 and opened.locator('.content-card').count()==1)
          page.evaluate("window.walletResetAdminNav()")
          page.wait_for_timeout(60)
        # Ensure nav still visible after all open/close operations.
      check(f"{vp}: no JavaScript errors",not page.errors,"; ".join(page.errors))
      page.context.close()
    browser.close()
finally:
  srv.shutdown()
bad=[x for x in results if not x[1]]
print(f"STABILITY QA: {len(results)-len(bad)}/{len(results)} passed")
for x in bad: print("FAIL",x[0],x[2])
if bad: raise SystemExit(1)
