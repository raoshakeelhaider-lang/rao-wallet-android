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
    '<label>Inbox filter<select id="wallet-admin-support-filter"><option value="all">All requests</option><option value="open">Open</option><option value="in_progress">In progress</option><option value="resolved">Resolved</option></select></label><div id="wallet-admin-support-messages" class="item-list"></div><label>Thread status<select id="wallet-admin-support-status-select"><option value="open">Open</option><option value="in_progress">In progress</option><option value="resolved">Resolved</option></select></label><button id="wallet-admin-support-status-save" class="secondary-btn" type="button">Update report status</button><button id="wallet-admin-support-delete" class="danger-btn" type="button">Delete conversation/report</button><label>Reply',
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
new="const latest=rows[rows.length-1];const filter=$('wallet-admin-support-filter')?.value||'all';if(filter!=='all'&&(latest.status||'open')!==filter)continue;const b=document.createElement('button');b.type='button';b.className='secondary-btn wallet-support-thread';b.textContent=(rows.some(m=>m.message_type==='report')?'[REPORT] ':'[MESSAGE] ')+rows[0].body.slice(0,90)+' ('+rows.length+' messages · '+(latest.status||'open')+')';"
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
async function walletSupportDeleteThread(){
 if(!client||!currentUser||!isAdmin(currentUser)||!walletSupportThread)return;
 const dialog=document.createElement('dialog');dialog.className='wallet-support-confirm';
 const title=document.createElement('h3');title.textContent='Delete this support conversation?';
 const note=document.createElement('p');note.textContent='This permanently deletes the report and all replies in this conversation. This cannot be undone.';
 const cancel=document.createElement('button');cancel.type='button';cancel.className='secondary-btn';cancel.textContent='Cancel';
 const remove=document.createElement('button');remove.type='button';remove.className='danger-btn';remove.textContent='Delete permanently';
 dialog.append(title,note,cancel,remove);document.body.append(dialog);
 cancel.addEventListener('click',()=>dialog.close());
 remove.addEventListener('click',async()=>{
  remove.disabled=true;remove.textContent='Deleting…';
  const thread=walletSupportThread;
  const {error}=await client.from('wallet_support_messages').delete().eq('thread_id',thread);
  dialog.close();dialog.remove();
  if(error){say('wallet-admin-support-status','Delete failed: '+error.message);return}
  walletSupportThread=null;$('wallet-admin-support-input').value='';$('wallet-admin-support-user-id').value='';
  say('wallet-admin-support-status','Conversation permanently deleted.');
  walletSupportLoad(null);
 });
 dialog.addEventListener('close',()=>dialog.remove(),{once:true});
 dialog.showModal();
}
$('wallet-admin-support-delete')?.addEventListener('click',walletSupportDeleteThread);
$('wallet-admin-support-filter')?.addEventListener('change',()=>{walletSupportThread=null;walletSupportLoad(null)});

"""

# Relocate the existing user support panel into a dedicated full-screen page.
if "function walletEnsureSupportPage()" not in app:
    app += r"""
function walletEnsureSupportPage(){
 const host=$('wallet-view'),panel=$('wallet-support-panel');
 if(!host||!panel)return;
 let page=$('admin-support-page');
 if(!page){
  page=document.createElement('section');page.id='admin-support-page';page.className='page hidden';
  const back=document.createElement('button');back.type='button';back.className='back-link';back.textContent='← Back to Home';
  back.addEventListener('click',()=>renderPage('home'));
  page.append(back);host.append(page);
 }
 if(panel.parentElement!==page)page.append(panel);
 const previous=panel.previousElementSibling;if(previous?.tagName==='HR')previous.remove();
}
function walletConfigureSupportShortcut(){
 if(!currentUser)return;
 const home=$('home-page');if(!home)return;
 let shortcut=$('admin-shortcut');
 if(!shortcut){
  shortcut=document.createElement('button');shortcut.type='button';shortcut.id='admin-shortcut';
  shortcut.className='secondary-btn wallet-support-shortcut';
  const topActions=document.querySelector('.top-actions');
  if(topActions)topActions.prepend(shortcut);else home.prepend(shortcut);
 }
 shortcut.classList.remove('hidden');
 shortcut.textContent=isAdmin(currentUser)?'Admin Panel':'Admin Support';
 shortcut.setAttribute('aria-label',shortcut.textContent);
 shortcut.dataset.walletSupportBound='1';
 shortcut.removeAttribute('onclick');
 shortcut.onclick=event=>{
  event.preventDefault();event.stopPropagation();if(!currentUser)return;
  walletEnsureSupportPage();
  renderPage(isAdmin(currentUser)?'admin':'admin-support');
 };
}
if(typeof renderPage==='function'&&!window.walletSupportRenderWrapped){
 const walletOriginalRenderPage=renderPage;
 renderPage=function(name){
  walletEnsureSupportPage();
  const target=name==='admin-support'&&!isAdmin(currentUser)?'admin-support':name;
  const result=walletOriginalRenderPage(target==='admin-support'?'home':target);
  if(target==='admin-support'){
   const host=$('wallet-view'),page=$('admin-support-page');
   host?.querySelectorAll(':scope > .page').forEach(item=>item.classList.add('hidden'));
   page?.classList.remove('hidden');
   walletSupportLoad(walletSupportThread);
  }
  walletConfigureSupportShortcut();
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
.wallet-support-confirm{max-width:min(92vw,420px);border:1px solid #777;border-radius:16px;padding:20px;background:var(--card-bg,#fff);color:inherit}
.wallet-support-confirm::backdrop{background:rgba(0,0,0,.55)}
.wallet-support-confirm button{margin:6px 6px 0 0}
#wallet-admin-support-delete{margin:6px 0 12px}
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
    g=re.sub(r'versionCode\s*=\s*\d+','versionCode = 7',g)
    g=re.sub(r'versionName\s*=\s*"[^"]+"','versionName = "1.2.4"',g)
    gradle.write_text(g,encoding='utf-8')

# Static build guards for the intended in-app-only workflow.
for token in ("walletEnsureSupportPage","Admin Support","walletSupportUpdateStatus","walletSupportDeleteThread","wallet-admin-support-filter","message_type","wallet-admin-support-delete","wallet-admin-support-status-save"):
    if token not in app and token not in html: raise SystemExit('Missing support implementation: '+token)
if 'wallet-support-type' not in html:
    raise SystemExit('User support request type selector is missing')
if ".delete().eq('thread_id',thread)" not in app:
    raise SystemExit('Admin conversation deletion is not wired to the support database')
if 'mailto:' in html[html.find('wallet-support-panel'):html.find('wallet-support-panel')+1800] or 'sms:' in html[html.find('wallet-support-panel'):html.find('wallet-support-panel')+1800]:
    raise SystemExit('External email/SMS routing must not be added to in-app support')
print('IN-APP SUPPORT PATCH: dedicated user page, typed reports, status filters, admin replies, secure conversation deletion.')


# Final responsive pass for short Android landscape viewports (e.g. 820x360).
# Width-only mobile rules did not run in landscape, so desktop min-heights,
# spacing and scroll containers remained active on the phone.
css = css_path.read_text(encoding='utf-8')
css += r"""
@media (max-height:500px) and (max-width:1000px) {
 html,body{height:100dvh!important;min-height:0!important;overflow:hidden!important}
 .app-shell{display:flex!important;flex-direction:column!important;width:100%!important;height:100dvh!important;min-height:0!important;max-height:100dvh!important;padding:0 10px!important;overflow:hidden!important}
 .topbar{height:46px!important;min-height:46px!important;flex:0 0 46px!important}
 .brand-mark{width:32px!important;height:32px!important}
 .app-shell>main{position:relative!important;display:block!important;flex:1 1 auto!important;width:100%!important;height:auto!important;min-height:0!important;max-height:none!important;padding:2px 0 55px!important;overflow:hidden!important}
 #wallet-view:not(.hidden){display:block!important;position:relative!important;width:100%!important;height:100%!important;min-height:0!important;overflow:hidden!important}
 .bottom-nav{position:fixed!important;left:10px!important;right:10px!important;bottom:2px!important;height:48px!important;min-height:48px!important;padding:3px!important;z-index:30!important}
 .nav-item{min-width:0!important;padding:2px!important;gap:1px!important}.nav-item>span{font-size:16px!important;line-height:1!important}.nav-item small{font-size:7px!important}
 footer{display:none!important}

 body:has(#auth-view:not(.hidden)) .app-shell>main{display:flex!important;padding:2px 0!important}
 #auth-view.auth-layout{display:flex!important;width:100%!important;height:100%!important;min-height:0!important;max-height:100%!important;padding:0!important;align-items:center!important;justify-content:center!important;overflow:hidden!important}
 #auth-view .welcome-panel{display:none!important}
 #auth-view .auth-card{display:block!important;width:min(100%,460px)!important;max-height:100%!important;min-height:0!important;overflow:hidden!important;padding:6px 10px!important;margin:0 auto!important}
 #auth-view .auth-tabs{margin:0 0 4px!important;padding:2px!important}
 #auth-view .tab{padding:4px!important;font-size:10px!important}
 #auth-view .auth-form{gap:3px!important}
 #auth-view .auth-form h2{font-size:15px!important;line-height:1.05!important;margin:1px 0!important}
 #auth-view .auth-form>p{font-size:7px!important;line-height:1.1!important;margin:0!important}
 #auth-view .auth-form label{display:flex!important;gap:2px!important;font-size:8px!important;margin:1px 0!important}
 #auth-view .auth-form input{min-height:25px!important;height:25px!important;padding:2px 6px!important;font-size:11px!important}
 #auth-view .primary-btn{min-height:27px!important;padding:3px 7px!important;font-size:9px!important;margin-top:1px!important}
 #auth-view .text-btn{font-size:8px!important;padding:1px!important}
 #auth-view .tiny{font-size:6px!important;line-height:1.05!important}
 #auth-view .message{font-size:7px!important;min-height:0!important;margin:0!important}

 #wallet-view>#home-page:not(.hidden){position:absolute!important;inset:0!important;display:flex!important;flex-direction:column!important;width:100%!important;height:100%!important;min-height:0!important;max-height:100%!important;overflow:hidden!important;padding:0!important}
 #home-page .profile-hero{flex:0 0 auto!important;gap:7px!important;padding:2px!important}
 #home-page .profile-avatar-wrap,#home-page .profile-avatar-wrap img{width:38px!important;height:38px!important}
 #home-page .profile-copy h1{font-size:14px!important;margin:0!important}
 #home-page .profile-copy p{font-size:7px!important;margin:1px 0!important}
 #home-page .profile-copy .eyebrow{font-size:6px!important}
 #home-page .profile-more{padding:3px 5px!important}
 #home-page>.section-title{flex:0 0 auto!important;margin:2px 0 3px!important}
 #home-page>.section-title h2{font-size:12px!important;margin:0!important}
 #home-page .secure-chip{font-size:6px!important;padding:2px 5px!important}
 #home-page .folder-grid{display:grid!important;position:relative!important;flex:1 1 0!important;min-height:0!important;grid-template-columns:repeat(3,minmax(0,1fr))!important;grid-template-rows:repeat(2,minmax(0,1fr))!important;grid-auto-flow:row!important;gap:4px!important;margin:0 0 3px!important;overflow:hidden!important}
 #home-page .folder-grid>.folder-card{position:relative!important;inset:auto!important;display:flex!important;flex-direction:column!important;width:100%!important;height:100%!important;min-width:0!important;min-height:0!important;max-height:none!important;margin:0!important;padding:4px 6px!important;transform:none!important;float:none!important;align-items:flex-start!important;justify-content:flex-start!important;z-index:1!important}
 #home-page .folder-icon{width:22px!important;height:22px!important;font-size:12px!important;margin:0 0 auto!important}
 #home-page .folder-title{font-size:9px!important;line-height:1.05!important}
 #home-page .folder-card small{font-size:6px!important;line-height:1.05!important;margin-top:1px!important}
 #home-page .folder-arrow{font-size:8px!important;right:4px!important;top:3px!important}
 #home-page .home-lower{display:none!important}
 #home-page .storage-strip{flex:0 0 auto!important;min-height:38px!important;margin:0!important;padding:3px 6px!important;gap:5px!important}
 #home-page .storage-ring{width:28px!important;height:28px!important}
 #home-page .storage-ring span{font-size:7px!important}
 #home-page .storage-line,#home-page .storage-line span{font-size:6px!important}
 #home-page .storage-info small{font-size:5px!important}
 #home-page .upgrade-link{font-size:6px!important;padding:1px!important}

 #wallet-view>#settings-page:not(.hidden):not(.settings-detail-open),#wallet-view>#admin-page:not(.hidden):not(.admin-detail-open){position:absolute!important;inset:0!important;display:flex!important;flex-direction:column!important;width:100%!important;height:100%!important;min-height:0!important;max-height:100%!important;overflow:hidden!important;padding:0 0 52px!important;box-sizing:border-box!important}
 #settings-page:not(.settings-detail-open)>.back-link,#settings-page:not(.settings-detail-open)>.page-heading,#admin-page:not(.admin-detail-open)>.back-link,#admin-page:not(.admin-detail-open)>.admin-banner,#admin-page:not(.admin-detail-open)>.admin-stats,#admin-page:not(.admin-detail-open)>#admin-stats-error{flex:0 0 auto!important}
 #settings-page:not(.settings-detail-open)>.page-heading{margin:2px 0 3px!important}
 #settings-page:not(.settings-detail-open)>.page-heading h1{font-size:16px!important;margin:1px 0!important}
 #settings-page:not(.settings-detail-open)>.page-heading p{font-size:6px!important;margin:0!important}
 #settings-page:not(.settings-detail-open)>.content-card{display:flex!important;flex:1 1 0!important;flex-direction:column!important;min-height:0!important;height:0!important;max-height:none!important;margin:0!important;padding:4px!important;overflow:hidden!important}
 #settings-page:not(.settings-detail-open) .settings-category-list{display:grid!important;grid-template-columns:repeat(2,minmax(0,1fr))!important;grid-auto-rows:minmax(0,1fr)!important;flex:1 1 0!important;min-height:0!important;gap:4px!important;margin:0!important;padding:0!important;overflow:hidden!important}
 #settings-page:not(.settings-detail-open) .settings-category{min-height:0!important;height:100%!important;padding:4px 6px!important;gap:5px!important}
 #settings-page:not(.settings-detail-open) .settings-category-icon{width:21px!important;height:21px!important;font-size:11px!important}
 #settings-page:not(.settings-detail-open) .settings-category b{font-size:8px!important}
 #settings-page:not(.settings-detail-open) .settings-category small{font-size:5px!important;margin-top:1px!important}
 #settings-page:not(.settings-detail-open) .settings-category-panels{display:none!important}

 #admin-page:not(.admin-detail-open)>.back-link{margin:0!important;padding:1px 0!important;font-size:7px!important}
 #admin-page:not(.admin-detail-open)>.admin-banner{margin:0!important;padding:1px 0 2px!important}
 #admin-page:not(.admin-detail-open)>.admin-banner .gold-pill{font-size:5px!important;padding:2px 4px!important}
 #admin-page:not(.admin-detail-open)>.admin-banner h1{font-size:14px!important;line-height:1!important;margin:1px 0!important}
 #admin-page:not(.admin-detail-open)>.admin-banner p{font-size:6px!important;margin:0!important}
 #admin-page:not(.admin-detail-open)>.admin-stats{display:grid!important;grid-template-columns:repeat(5,minmax(0,1fr))!important;gap:3px!important;margin:2px 0 4px!important;padding:0!important}
 #admin-page:not(.admin-detail-open)>.admin-stats article{display:flex!important;flex-direction:column!important;justify-content:center!important;gap:1px!important;min-width:0!important;min-height:30px!important;margin:0!important;padding:2px!important}
 #admin-page:not(.admin-detail-open)>.admin-stats article small{font-size:5px!important;line-height:1!important}
 #admin-page:not(.admin-detail-open)>.admin-stats article b{font-size:10px!important;line-height:1!important}
 #admin-page:not(.admin-detail-open)>#admin-category-list{display:grid!important;grid-template-columns:repeat(2,minmax(0,1fr))!important;grid-auto-rows:minmax(30px,auto)!important;flex:1 1 0!important;min-height:0!important;gap:4px!important;margin:0!important;padding:0!important;overflow:hidden!important}
 #admin-page:not(.admin-detail-open)>.admin-category{min-height:30px!important;height:auto!important;padding:3px 6px!important;gap:5px!important}
 #admin-page:not(.admin-detail-open) .admin-category-icon{width:20px!important;height:20px!important;font-size:10px!important}
 #admin-page:not(.admin-detail-open) .admin-category-copy b{font-size:8px!important}
 #admin-page:not(.admin-detail-open) .admin-category-copy small{font-size:5px!important}
 #admin-page:not(.admin-detail-open)>#admin-category-panels{display:none!important}

 #wallet-view>#settings-page.settings-detail-open,#wallet-view>#admin-page.admin-detail-open{position:absolute!important;inset:0!important;display:block!important;width:100%!important;height:100%!important;min-height:0!important;max-height:none!important;overflow-x:hidden!important;overflow-y:auto!important;padding:0 0 56px!important;box-sizing:border-box!important;-webkit-overflow-scrolling:touch!important}
 #settings-page.settings-detail-open>.content-card,#admin-page.admin-detail-open .admin-category-panel:not(.hidden)>.content-card{display:block!important;height:auto!important;min-height:0!important;max-height:none!important;overflow:visible!important;margin:0!important;padding:7px!important}
 #admin-page.admin-detail-open #admin-category-list,#admin-page.admin-detail-open>.admin-banner,#admin-page.admin-detail-open>.admin-stats{display:none!important}
}
"""
css_path.write_text(css,encoding='utf-8')
css += "\n/* Fix Admin category hit-testing: keep the visible category buttons above\n   decorative/empty dashboard layers so real taps reach the buttons. */\n@media (max-height:500px) and (max-width:1000px) {\n #admin-page:not(.admin-detail-open)>#admin-category-list{position:relative!important;z-index:12!important;pointer-events:auto!important}\n #admin-page:not(.admin-detail-open)>#admin-category-list>.admin-category{position:relative!important;z-index:13!important;pointer-events:auto!important;touch-action:manipulation!important}\n #admin-page:not(.admin-detail-open)>#admin-category-panels{position:absolute!important;inset:0!important;z-index:0!important;pointer-events:none!important}\n #admin-page:not(.admin-detail-open)>.admin-stats{position:relative!important;z-index:2!important}\n}\n"
css_path.write_text(css,encoding='utf-8')
css += r"""
/* Final Admin landing hit-target layout: non-overlapping grid cells and real touch targets. */
@media (max-height:500px) and (max-width:1000px) {
 #admin-page:not(.admin-detail-open) { isolation:isolate!important; }
 #admin-page:not(.admin-detail-open) > #admin-category-list {
  position:relative!important; z-index:20!important; display:grid!important;
  grid-template-columns:repeat(2,minmax(0,1fr))!important;
  grid-template-rows:repeat(3,minmax(34px,1fr))!important;
  grid-auto-flow:row!important; align-content:stretch!important;
  gap:4px!important; min-height:0!important; overflow:hidden!important;
  pointer-events:auto!important; transform:none!important;
 }
 #admin-page:not(.admin-detail-open) > #admin-category-list > .admin-category {
  position:relative!important; inset:auto!important; display:flex!important;
  grid-column:auto!important; grid-row:auto!important; width:100%!important;
  height:100%!important; min-height:34px!important; max-height:none!important;
  margin:0!important; transform:none!important; float:none!important;
  z-index:1!important; pointer-events:auto!important; touch-action:manipulation!important;
 }
 #admin-page:not(.admin-detail-open) > #admin-category-panels.hidden {display:none!important}
}
"""
css_path.write_text(css,encoding='utf-8')
print('ADMIN LANDING FIX: category buttons use three explicit non-overlapping rows with independent touch targets.')

# Reserve the fixed Android bottom navigation within short landscape pages.
css += r"""
@media (max-height:500px) and (max-width:1000px) {
 #wallet-view:not(.hidden) {
  position:relative!important; height:calc(100dvh - 101px)!important;
  min-height:0!important; max-height:calc(100dvh - 101px)!important;
  overflow:hidden!important;
 }
 #wallet-view>#settings-page:not(.hidden):not(.settings-detail-open),
 #wallet-view>#admin-page:not(.hidden):not(.admin-detail-open) {
  top:0!important; bottom:auto!important;
  height:calc(100dvh - 101px)!important;
  min-height:0!important; max-height:calc(100dvh - 101px)!important;
  overflow:hidden!important; box-sizing:border-box!important;
 }
 #settings-page:not(.settings-detail-open)>.content-card {
  min-height:0!important; height:0!important; flex:1 1 0!important;
  overflow:hidden!important;
 }
 #settings-page:not(.settings-detail-open) .settings-category-list {
  min-height:0!important; height:100%!important;
  grid-template-rows:repeat(3,minmax(0,1fr))!important;
  overflow:hidden!important;
 }
 #admin-page:not(.admin-detail-open)>#admin-category-list {
  min-height:0!important; height:auto!important; flex:1 1 0!important;
  grid-template-rows:repeat(3,minmax(30px,1fr))!important;
  overflow:hidden!important;
 }
}
"""
css_path.write_text(css,encoding='utf-8')
print('LANDSCAPE PAGE HEIGHT FIX: Settings and Admin landing pages reserve the fixed bottom navigation area.')

# Anchor the two compact landing pages to the actual viewport. These pages are
# siblings of the wallet home view in the app shell, not children of #wallet-view.
css += r"""
@media (max-height:500px) and (max-width:1000px) {
 #settings-page:not(.hidden):not(.settings-detail-open),
 #admin-page:not(.hidden):not(.admin-detail-open) {
  position:fixed!important; top:46px!important; bottom:54px!important;
  left:10px!important; right:10px!important; width:auto!important;
  height:auto!important; min-height:0!important; max-height:none!important;
  margin:0!important; padding:0!important; box-sizing:border-box!important;
  overflow:hidden!important; display:flex!important; flex-direction:column!important;
 }
 #settings-page:not(.hidden):not(.settings-detail-open)>.content-card {
  flex:1 1 0!important; min-height:0!important; height:0!important;
  max-height:none!important; overflow:hidden!important;
 }
 #settings-page:not(.hidden):not(.settings-detail-open) .settings-category-list {
  flex:1 1 0!important; min-height:0!important; height:100%!important;
  grid-template-columns:repeat(2,minmax(0,1fr))!important;
  grid-template-rows:repeat(3,minmax(0,1fr))!important;
  grid-auto-rows:minmax(0,1fr)!important; overflow:hidden!important;
 }
 #admin-page:not(.hidden):not(.admin-detail-open) > #admin-category-list {
  flex:1 1 0!important; min-height:0!important; height:0!important;
  grid-template-columns:repeat(2,minmax(0,1fr))!important;
  grid-template-rows:repeat(3,minmax(30px,1fr))!important;
  grid-auto-rows:minmax(30px,1fr)!important; overflow:hidden!important;
 }
}
"""
css_path.write_text(css,encoding='utf-8')
print('LANDSCAPE VIEWPORT ANCHOR: Settings/Admin landing pages are fixed between top bar and bottom navigation.')


# Pin compact landing category grids to their actual page boxes. Flex sizing alone
# allowed grid items to retain intrinsic content height beyond the bottom nav.
css = css_path.read_text(encoding='utf-8')
css += r"""
@media (max-height:500px) and (max-width:1000px) {
 #wallet-view>#settings-page:not(.hidden):not(.settings-detail-open) {
  position:fixed!important; top:46px!important; bottom:54px!important;
  left:10px!important; right:10px!important; width:auto!important;
  height:auto!important; min-height:0!important; max-height:none!important;
  display:block!important; overflow:hidden!important; padding:0!important;
  box-sizing:border-box!important;
 }
 #settings-page:not(.hidden):not(.settings-detail-open)>.content-card {
  position:absolute!important; left:0!important; right:0!important;
  top:62px!important; bottom:0!important; width:auto!important;
  height:auto!important; min-height:0!important; max-height:none!important;
  display:block!important; overflow:hidden!important; padding:4px!important;
  box-sizing:border-box!important;
 }
 #settings-page:not(.hidden):not(.settings-detail-open) .settings-category-list {
  position:absolute!important; inset:0!important; width:100%!important;
  height:100%!important; min-height:0!important; max-height:none!important;
  display:grid!important; grid-template-columns:repeat(2,minmax(0,1fr))!important;
  grid-template-rows:repeat(3,minmax(0,1fr))!important;
  grid-auto-rows:minmax(0,1fr)!important; gap:4px!important;
  overflow:hidden!important; align-content:stretch!important;
 }
 #settings-page:not(.hidden):not(.settings-detail-open) .settings-category {
  min-width:0!important; min-height:0!important; height:100%!important;
  max-height:none!important; margin:0!important; overflow:hidden!important;
 }
 #wallet-view>#admin-page:not(.hidden):not(.admin-detail-open) {
  position:fixed!important; top:46px!important; bottom:54px!important;
  left:10px!important; right:10px!important; width:auto!important;
  height:auto!important; min-height:0!important; max-height:none!important;
  display:block!important; overflow:hidden!important; padding:0!important;
  box-sizing:border-box!important;
 }
 #admin-page:not(.hidden):not(.admin-detail-open)>#admin-category-list {
  position:absolute!important; left:0!important; right:0!important;
  top:112px!important; bottom:0!important; width:auto!important;
  height:auto!important; min-height:0!important; max-height:none!important;
  display:grid!important; grid-template-columns:repeat(2,minmax(0,1fr))!important;
  grid-template-rows:repeat(3,minmax(0,1fr))!important;
  grid-auto-rows:minmax(0,1fr)!important; gap:4px!important;
  margin:0!important; padding:0!important; overflow:hidden!important;
  align-content:stretch!important; box-sizing:border-box!important;
 }
 #admin-page:not(.hidden):not(.admin-detail-open)>#admin-category-list>.admin-category {
  position:relative!important; inset:auto!important; min-width:0!important;
  min-height:0!important; width:100%!important; height:100%!important;
  max-height:none!important; margin:0!important; overflow:hidden!important;
 }
}
"""
css_path.write_text(css,encoding='utf-8')
print('LANDSCAPE CATEGORY GRID BOUNDS: Settings/Admin category grids are absolutely constrained inside the visible page area.')
