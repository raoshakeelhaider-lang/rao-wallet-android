import os,sys,json
ROOT=os.path.abspath(sys.argv[1])
sys.path.insert(0,os.path.join(ROOT,"qa-tests"))
from harness import serve,new_page
from playwright.sync_api import sync_playwright
PORT=9873
srv=serve(ROOT,PORT)
results=[]
def check(name,ok,detail=""):
 results.append((name,bool(ok),detail))
try:
 with sync_playwright() as p:
  browser=p.chromium.launch()
  for vp in [(360,800),(393,852),(320,568),(820,360),(800,360)]:
   page=new_page(browser,PORT,vp,"admin")
   page.wait_for_timeout(350)
   state=page.evaluate("""()=>{const h=document.querySelector('#home-page'),g=h.querySelector('.folder-grid'),cards=[...h.querySelectorAll('.folder-card')],s=h.querySelector('.storage-strip'),nav=document.querySelector('#bottom-nav').getBoundingClientRect(),hr=h.getBoundingClientRect(),sr=s.getBoundingClientRect(),rr=cards.map(c=>c.getBoundingClientRect());const overlap=rr.some((a,i)=>rr.slice(i+1).some(b=>a.left<b.right-1&&a.right>b.left+1&&a.top<b.bottom-1&&a.bottom>b.top+1));const labels=cards.map(c=>{const t=c.querySelector('.folder-title'),d=c.querySelector('small');return {title:t? t.innerText:'',titleFit:!t||t.scrollHeight<=t.clientHeight+2,descFit:!d||d.scrollHeight<=d.clientHeight+2,rect:c.getBoundingClientRect().toJSON()}});return {active:!h.classList.contains('hidden'),height:h.clientHeight,scroll:h.scrollHeight,homeRect:hr.toJSON(),folders:cards.length,cols:getComputedStyle(g).gridTemplateColumns.split(' ').length,rows:getComputedStyle(g).gridTemplateRows.split(' ').length,storageBottom:sr.bottom,navTop:nav.top,overlap,labels}}""")
   check(f"{vp}: Home fully fits viewport",state["active"] and state["scroll"]<=state["height"]+1 and state["storageBottom"]<=state["navTop"]+1,json.dumps(state))
   check(f"{vp}: six separate folder cards",state["folders"]==6 and not state["overlap"],json.dumps({"folders":state["folders"],"overlap":state["overlap"]}))
   check(f"{vp}: all folder names readable",all(x["title"] and x["titleFit"] for x in state["labels"]),json.dumps(state["labels"]))
   page.context.close()
  browser.close()
finally:srv.shutdown()
bad=[x for x in results if not x[1]]
print(f"HOME FULL-PAGE QA: {len(results)-len(bad)}/{len(results)} passed")
for x in bad:print("FAIL",x[0],x[2])
if bad:raise SystemExit(1)
