#!/usr/bin/env python3
"""Move support into a dedicated user page and complete in-app thread handling."""
from pathlib import Path
import re, sys

root=Path(sys.argv[1]).resolve()
app_path=root/'app.js'
html_path=root/'index.html'
css_path=root/'style.css'
app=app_path.read_text(encoding='utf-8')
html=html_path.read_text(encoding='utf-8')
css=css_path.read_text(encoding='utf-8')

# Keep Support out of Settings; it is moved into its own page at runtime.
html=html.replace(
    '<label>Your message<textarea id="wallet-support-input"',
    '<label>Request type<select id="wallet-support-type"><option value="message">General message</option><option value="report">Report a problem</option></select></label><label>Your message<textarea id="wallet-support-input"',
    1
)
html=html.replace(
    '<div id="wallet-admin-support-messages" class="item-list"></div><label>Reply',
    '<div id="wallet-admin-support-messages" class="item-list"></div><label>Thread status<select id="wallet-admin-support-status-select"><option value="open">Open</option><option value="in_progress">In progress</option><option value="resolved">Resolved</option></select></label><button id="wallet-admin-support-status-save" class="secondary-btn" type="button">Update report status</button><label>Reply',
    1
)

# Query includes the request type, and user submissions explicitly identify reports.
old="select('id,thread_id,user_id,sender_role,body,status,created_at')"
new="select('id,thread_id,user_id,sender_role,body,message_type,status,created_at')"
if old not in app: raise SystemExit('Support query anchor missing')
app=app.replace(old,new,1)

old="const b=document.createElement('b');b.textContent=m.sender_role==='admin'?'Support team':'You';const p=document.createElement('p');p.textContent=m.body;const sm=document.createElement('small');sm.textContent=new Date(m.created_at).toLocaleString()+' • '+m.status;d.append(b,p,sm);"
new="const b=document.createElement('b');b.textContent=m.sender_role==='admin'?'Support team':'You';const kind=document.createElement('small');kind.textContent=m.message_type==='report'?'Problem report':'General message';const p=document.createElement('p');p.textContent=m.body;const sm=document.createElement('small');sm.textContent=new Date(m.created_at).toLocaleString()+' • '+m.status;d.append(b,kind,p,sm);"
if old not in app: raise SystemExit('Support message rendering anchor missing')
app=app.replace(old,new,1)

old="const b=document.createElement('button');b.type='button';b.className='secondary-btn wallet-support-thread';b.textContent=rows[0].body.slice(0,100)+' ('+rows.length+' messages)';"
new="const b=document.createElement('button');b.type='button';b.className='secondary-btn wallet-support-thread';b.textContent=(rows[0].message_type==='report'?'[REPORT] ':'[MESSAGE] ')+rows[0].body.slice(0,90)+' ('+rows.length+' messages · '+(rows[rows.length-1].status||'open')+')';"
if old not in app: raise SystemExit('Support thread list anchor missing')
app=app.replace(old,new,1)

old="const {error}=await client.from('wallet_support_messages').insert({thread_id:thread,user_id:userId,sender_role:admin?'admin':'user',body,status:'open'});"
new="const {error}=await client.from('wallet_support_messages').insert({thread_id:thread,user_id:userId,sender_role:admin?'admin':'user',body,message_type:admin?'message':($('wallet-support-type')?.value==='report'?'report':'message'),status:'open'});"
if old not in app: raise SystemExit('Support insert anchor missing')
app=app.replace(old,new,1)

# Status updates are restricted by the existing database admin-only UPDATE policy.
if 'async function walletSupportUpdateStatus()' not in app:
    app += r"""
async function walletSupportUpdateStatus(){
 if(!client||!currentUser||!isAdmin(currentUser)||!walletSupportThread)return;
 const next=$('wallet-admin-support-status-select')?.value;
 if(!['open','in_progress','resolved'].includes(next))return;
 const {error}=await client.from('wallet_support_messages').update({status:next}).eq('thread_id',walletSupportThread);
 if(error)return say('wallet-admin-support-status','Status update failed: '+error.message);
 say('wallet-admin-support-status','Report status updated.');
 walletSupportLoad(walletSupportThread);
}
$('wallet-admin-support-status-save')?.addEventListener('click',walletSupportUpdateStatus);
"""

# Relocate the existing user support panel into a dedicated full-screen page.
if "function walletEnsureSupportPage()" not in app:
    app += r"""
function walletEnsureSupportPage(){
 const host=$('wallet-view'),panel=$('wallet-support-panel');
 if(!host||!panel||$('admin-support-page'))return;
 const page=document.createElement('section');page.id='admin-support-page';page.className='page hidden';
 const back=document.createElement('button');back.type='button';back.className='back-link';back.textContent='← Back to Home';
 back.addEventListener('click',()=>renderPage('home'));
 page.append(back,panel);host.append(page);
 const previous=panel.previousElementSibling;if(previous?.tagName==='HR')previous.remove();
}
function walletConfigureSupportShortcut(){
 const shortcut=$('admin-shortcut');if(!shortcut||!currentUser)return;
 if(shortcut.dataset.walletSupportBound==='1'){
  shortcut.textContent=isAdmin(currentUser)?'Admin Panel':'Admin Support';
  return;
 }
 const replacement=shortcut.cloneNode(true);
 replacement.dataset.walletSupportBound='1';
 replacement.textContent=isAdmin(currentUser)?'Admin Panel':'Admin Support';
 replacement.removeAttribute('onclick');replacement.onclick=null;
 shortcut.replaceWith(replacement);
 replacement.addEventListener('click',event=>{
  event.preventDefault();event.stopPropagation();if(!currentUser)return;
  renderPage(isAdmin(currentUser)?'admin':'admin-support');
 });
}
if(typeof renderPage==='function'&&!window.walletSupportRenderWrapped){
 const walletOriginalRenderPage=renderPage;
 renderPage=function(name){
  walletEnsureSupportPage();
  walletConfigureSupportShortcut();
  const target=name==='admin-support'&&isAdmin(currentUser)?'admin':name;
  const result=walletOriginalRenderPage(target);
  if(target==='admin-support')walletSupportLoad(walletSupportThread);
  return result;
 };
 window.walletSupportRenderWrapped=true;
}
"""
app=app.replace("if(name==='settings')walletSupportLoad();","if(name==='admin-support')walletSupportLoad();",1)

# Make sure the support page cannot be nested in or displayed through Settings.
css += r"""

/* In-app Admin Support: dedicated page, independent of Settings navigation. */
#admin-support-page{padding:12px 12px calc(84px + env(safe-area-inset-bottom,0px));box-sizing:border-box;overflow-x:hidden;overflow-y:auto}
#admin-support-page #wallet-support-panel{display:block!important;width:100%;max-width:100%;margin:0;padding:12px;box-sizing:border-box}
#admin-support-page #wallet-support-input{width:100%;min-height:92px;box-sizing:border-box}
#wallet-support-type,#wallet-admin-support-status-select{width:100%;min-height:42px;margin:6px 0 10px;padding:8px;border-radius:10px}
#wallet-admin-support-status-save{margin:6px 0 12px}
.wallet-support-message small{display:block;opacity:.8;margin:4px 0}
"""

app_path.write_text(app,encoding='utf-8')
html_path.write_text(html,encoding='utf-8')
css_path.write_text(css,encoding='utf-8')

# New installable build must use a higher Android version code and release tag.
gradle=root/'android-native/app/build.gradle.kts'
if gradle.exists():
    g=gradle.read_text(encoding='utf-8')
    g=re.sub(r'versionCode\s*=\s*\d+','versionCode = 5',g)
    g=re.sub(r'versionName\s*=\s*"[^"]+"','versionName = "1.2.2"',g)
    gradle.write_text(g,encoding='utf-8')

# Static build guards for the intended in-app-only workflow.
for token in ("walletEnsureSupportPage","Admin Support","walletSupportUpdateStatus","message_type"):
    if token not in app: raise SystemExit('Missing support implementation: '+token)
if 'mailto:' in html[html.find('wallet-support-panel'):html.find('wallet-support-panel')+1800] or 'sms:' in html[html.find('wallet-support-panel'):html.find('wallet-support-panel')+1800]:
    raise SystemExit('External email/SMS routing must not be added to in-app support')
print('IN-APP SUPPORT PATCH: dedicated user page, admin inbox, typed reports, status updates.')
