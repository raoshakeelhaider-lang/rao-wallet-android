#!/usr/bin/env python3
from pathlib import Path
import sys
root=Path(sys.argv[1]).resolve()
app=root/'app.js'; css=root/'style.css'
if not app.is_file() or not css.is_file(): raise SystemExit('Wallet source missing')
s=app.read_text(encoding='utf-8')
if 'WALLET_SUPPORT_CENTER_V1' in s:
    old_button="function button(page,id,label){if(!page||page.classList.contains('hidden')||document.getElementById(id))return;const b=el('button','wallet-support-entry',label);b.id=id;b.onclick=open;page.append(b)}"
    new_button="function button(page,id,label){if(!page||page.classList.contains('hidden')||document.getElementById(id))return;const b=el('button','wallet-support-entry',label);b.id=id;b.onclick=open;const host=page.querySelector(page.id==='admin-page'?'#admin-category-list':'.settings-category-list')||page;host.append(b)}"
    if old_button in s:
        s=s.replace(old_button,new_button)
    elif new_button not in s:
        raise SystemExit('Existing support entry function was not found')
    settings_anchor=" root.replaceChildren(nav,panels);"
    settings_insert=""" const helpButton=document.createElement('button');helpButton.type='button';helpButton.className='settings-category wallet-support-entry';helpButton.id='wallet-support-user';const helpIcon=document.createElement('span');helpIcon.className='settings-category-icon';helpIcon.textContent='✉';const helpCopy=document.createElement('span');const helpTitle=document.createElement('b');helpTitle.textContent='Help Center / شکایت درج کریں';const helpHint=document.createElement('small');helpHint.textContent='Send a message to the administrator';helpCopy.append(helpTitle,helpHint);const helpArrow=document.createElement('span');helpArrow.className='settings-category-arrow';helpArrow.textContent='›';helpButton.append(helpIcon,helpCopy,helpArrow);helpButton.addEventListener('click',()=>window.walletOpenSupportCenter?.());nav.append(helpButton);
 root.replaceChildren(nav,panels);"""
    if "helpButton.id='wallet-support-user'" not in s:
        if settings_anchor not in s: raise SystemExit('Settings category insertion point not found')
        s=s.replace(settings_anchor,settings_insert,1)
    admin_anchor=" const anchor=$('admin-stats-error');if(anchor){anchor.after(list,panels)}else page.append(list,panels);"
    admin_insert=""" const inboxButton=document.createElement('button');inboxButton.type='button';inboxButton.className='admin-category wallet-support-entry';inboxButton.id='wallet-support-admin';const inboxIcon=document.createElement('span');inboxIcon.className='admin-category-icon';inboxIcon.textContent='✉';const inboxCopy=document.createElement('span');inboxCopy.className='admin-category-copy';const inboxTitle=document.createElement('b');inboxTitle.textContent='Support Inbox / صارفین کے پیغامات';const inboxHint=document.createElement('small');inboxHint.textContent='Read and reply to user messages';inboxCopy.append(inboxTitle,inboxHint);const inboxArrow=document.createElement('span');inboxArrow.className='admin-category-arrow';inboxArrow.textContent='›';inboxButton.append(inboxIcon,inboxCopy,inboxArrow);inboxButton.addEventListener('click',()=>window.walletOpenSupportCenter?.());list.append(inboxButton);
 const anchor=$('admin-stats-error');if(anchor){anchor.after(list,panels)}else page.append(list,panels);"""
    if "inboxButton.id='wallet-support-admin'" not in s:
        if admin_anchor not in s: raise SystemExit('Admin category insertion point not found')
        s=s.replace(admin_anchor,admin_insert,1)
    app.write_text(s,encoding='utf-8')
    c=css.read_text(encoding='utf-8')
    extra="\n.admin-category-list .wallet-support-entry{display:flex;align-items:center;width:100%;min-height:48px;margin:0;padding:8px 11px;box-sizing:border-box;text-align:left}\n.settings-category-list .wallet-support-entry{display:flex;align-items:center;width:100%;min-height:48px;margin:0;box-sizing:border-box;text-align:left}\n"
    if '.admin-category-list .wallet-support-entry' not in c:
        c+=extra
    css.write_text(c,encoding='utf-8')
    print('Support Center category entries updated')
    raise SystemExit(0)
s += r"""
/* WALLET_SUPPORT_CENTER_V1 */
(()=>{
 const el=(tag,cls,txt)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(txt!==undefined)n.textContent=txt;return n};
 let shade=null,thread=null;
 const admin=()=>currentUser?.app_metadata?.role==='admin';
 function button(page,id,label){if(!page||page.classList.contains('hidden')||document.getElementById(id))return;const b=el('button','wallet-support-entry',label);b.id=id;b.onclick=open;const host=page.querySelector(page.id==='admin-page'?'#admin-category-list':'.settings-category-list')||page;host.append(b)}
 function entries(){if(!client||!currentUser)return;button(document.getElementById('settings-page'),'wallet-support-user','Help Center / شکایت درج کریں');if(admin())button(document.getElementById('admin-page'),'wallet-support-admin','Support Inbox / صارفین کے پیغامات')}
 function note(t,bad){const n=shade?.querySelector('.wallet-support-note');if(n){n.textContent=t;n.classList.toggle('bad',!!bad)}}
 function close(){shade?.remove();shade=null;thread=null}
 async function open(){
  if(!client||!currentUser)return;close();shade=el('div','wallet-support-shade');const panel=el('section','wallet-support-panel');
  const head=el('header','',admin()?'Support Inbox':'Help Center');const x=el('button','','×');x.onclick=close;head.append(x);
  const body=el('div','wallet-support-body'),list=el('nav','wallet-support-list'),chat=el('div','wallet-support-chat'),messages=el('div','wallet-support-messages'),form=el('form','wallet-support-compose'),field=el('textarea');field.maxLength=4000;field.required=true;field.placeholder=admin()?'Write a reply…':'اپنی شکایت یا سوال لکھیں…';const send=el('button','',admin()?'Send reply':'Send message');send.type='submit';form.append(field,send);chat.append(messages,form);body.append(list,chat);const noteBox=el('p','wallet-support-note');panel.append(head,body,noteBox);shade.append(panel);document.body.append(shade);
  x.onclick=close;form.onsubmit=sendMessage;await refresh();
 }
 async function refresh(){
  if(!shade)return;const list=shade.querySelector('.wallet-support-list');list.textContent='Loading…';
  try{let q=client.from('wallet_support_messages').select('id,thread_id,user_id,sender_role,body,status,created_at').order('created_at',{ascending:true}).limit(500);if(!admin())q=q.eq('user_id',currentUser.id);const {data,error}=await q;if(error)throw error;
   const groups=new Map();for(const m of data||[]){if(!groups.has(m.thread_id))groups.set(m.thread_id,[]);groups.get(m.thread_id).push(m)}
   const rows=[...groups].map(([id,msgs])=>({id,msgs,last:msgs[msgs.length-1]})).sort((a,b)=>Date.parse(b.last.created_at)-Date.parse(a.last.created_at));
   list.replaceChildren();if(!admin()){const fresh=el('button','wallet-support-new','+ New complaint');fresh.onclick=()=>{thread=crypto.randomUUID();render([])};list.append(fresh)}
   for(const row of rows){const b=el('button','wallet-support-thread',(admin()?'User '+row.last.user_id.slice(0,8)+' · ':'')+row.last.body.slice(0,55)+' · '+row.last.status);b.onclick=()=>{thread=row.id;render(row.msgs);if(admin())addStatus(row.last.status)};list.append(b)}
   if(rows.length&&!rows.some(r=>r.id===thread)){thread=rows[0].id;render(rows[0].msgs);if(admin())addStatus(rows[0].last.status)}
   if(!rows.length&&!admin()){thread=crypto.randomUUID();render([])}
  }catch(e){list.textContent='Could not load: '+e.message;note('Messages could not be loaded.',true)}
 }
 function render(rows){if(!shade)return;const box=shade.querySelector('.wallet-support-messages');box.replaceChildren();for(const m of rows){const item=el('article','wallet-support-message '+m.sender_role);const meta=el('small','',(m.sender_role==='admin'?'Administrator':'User')+' · '+new Date(m.created_at).toLocaleString());const p=el('p','',m.body);item.append(meta,p);box.append(item)}box.scrollTop=box.scrollHeight}
 function addStatus(value){const form=shade?.querySelector('form');if(!form||form.querySelector('select'))return;const sel=el('select');[['open','Open'],['in_progress','In progress'],['resolved','Resolved']].forEach(x=>{const o=el('option','',x[1]);o.value=x[0];sel.append(o)});sel.value=value;sel.onchange=async()=>{const {error}=await client.from('wallet_support_messages').update({status:sel.value}).eq('thread_id',thread);if(error)note(error.message,true)};form.prepend(sel)}
 async function sendMessage(e){e.preventDefault();const form=e.currentTarget,field=form.querySelector('textarea'),body=field.value.trim();if(!body||!thread)return;const send=form.querySelector('button');send.disabled=true;try{let uid=currentUser.id;if(admin()){const r=await client.from('wallet_support_messages').select('user_id').eq('thread_id',thread).limit(1).single();if(r.error)throw r.error;uid=r.data.user_id}const {error}=await client.from('wallet_support_messages').insert({thread_id:thread,user_id:uid,sender_role:admin()?'admin':'user',body});if(error)throw error;field.value='';note('Message sent.');await refresh()}catch(err){note('Send failed: '+err.message,true)}finally{send.disabled=false}}
 const mo=new MutationObserver(entries);mo.observe(document.body,{subtree:true,attributes:true,attributeFilter:['class']});setInterval(entries,1500);window.walletOpenSupportCenter=open;
})();
"""
s += r"""
/* Connect file reports to the same two-way support inbox so the administrator
   can reply and the reporting user can read the response in Help Center. */
async function reportFile(path,category){
 const reason=await walletActionDialog({title:'Report this file',message:'Briefly explain why this file should be reviewed. You can receive the administrator reply in Help Center.',placeholder:'Reason for report (up to 500 characters)',confirmLabel:'Submit report',requireText:true});
 if(!reason)return;
 try{
  const {error:reportError}=await client.from('wallet_reports').insert({reporter_id:currentUser.id,object_path:path,category,reason:reason.slice(0,500)});
  if(reportError)throw reportError;
  const threadId=crypto.randomUUID();
  const message='FILE REPORT\nFolder: '+category+'\nFile: '+path+'\nReason: '+reason.slice(0,500)+'\n\nPlease reply to this report here.';
  const {error:messageError}=await client.from('wallet_support_messages').insert({thread_id:threadId,user_id:currentUser.id,sender_role:'user',body:message,status:'open'});
  if(messageError)throw new Error('Report saved, but support conversation could not be opened: '+messageError.message);
  walletActionNotice('Report submitted. Administrator replies will appear in Settings → Help Center.');
 }catch(e){walletActionNotice('Report failed: '+(e.message||'Unknown error'),true)}
}
""";

settings_anchor=" root.replaceChildren(nav,panels);"
settings_insert=""" const helpButton=document.createElement('button');helpButton.type='button';helpButton.className='settings-category wallet-support-entry';helpButton.id='wallet-support-user';const helpIcon=document.createElement('span');helpIcon.className='settings-category-icon';helpIcon.textContent='✉';const helpCopy=document.createElement('span');const helpTitle=document.createElement('b');helpTitle.textContent='Help Center / شکایت درج کریں';const helpHint=document.createElement('small');helpHint.textContent='Send a message to the administrator';helpCopy.append(helpTitle,helpHint);const helpArrow=document.createElement('span');helpArrow.className='settings-category-arrow';helpArrow.textContent='›';helpButton.append(helpIcon,helpCopy,helpArrow);helpButton.addEventListener('click',()=>window.walletOpenSupportCenter?.());nav.append(helpButton);
 root.replaceChildren(nav,panels);"""
if "helpButton.id='wallet-support-user'" not in s:
    if settings_anchor not in s: raise SystemExit('Settings category insertion point not found')
    s=s.replace(settings_anchor,settings_insert,1)
admin_anchor=" const anchor=$('admin-stats-error');if(anchor){anchor.after(list,panels)}else page.append(list,panels);"
admin_insert=""" const inboxButton=document.createElement('button');inboxButton.type='button';inboxButton.className='admin-category wallet-support-entry';inboxButton.id='wallet-support-admin';const inboxIcon=document.createElement('span');inboxIcon.className='admin-category-icon';inboxIcon.textContent='✉';const inboxCopy=document.createElement('span');inboxCopy.className='admin-category-copy';const inboxTitle=document.createElement('b');inboxTitle.textContent='Support Inbox / صارفین کے پیغامات';const inboxHint=document.createElement('small');inboxHint.textContent='Read and reply to user messages';inboxCopy.append(inboxTitle,inboxHint);const inboxArrow=document.createElement('span');inboxArrow.className='admin-category-arrow';inboxArrow.textContent='›';inboxButton.append(inboxIcon,inboxCopy,inboxArrow);inboxButton.addEventListener('click',()=>window.walletOpenSupportCenter?.());list.append(inboxButton);
 const anchor=$('admin-stats-error');if(anchor){anchor.after(list,panels)}else page.append(list,panels);"""
if "inboxButton.id='wallet-support-admin'" not in s:
    if admin_anchor not in s: raise SystemExit('Admin category insertion point not found')
    s=s.replace(admin_anchor,admin_insert,1)
app.write_text(s,encoding='utf-8')
c=css.read_text(encoding='utf-8')+r"""
.wallet-support-entry{display:block;width:calc(100% - 20px);margin:8px 10px;padding:12px;border:1px solid #d8b45b;border-radius:12px;background:#102544;color:#f4e8c8;font-weight:700}
.admin-category-list .wallet-support-entry{display:flex;align-items:center;width:100%;min-height:48px;margin:0;padding:8px 11px;box-sizing:border-box;text-align:left}
.settings-category-list .wallet-support-entry{display:flex;align-items:center;width:100%;min-height:48px;margin:0;box-sizing:border-box;text-align:left}
.wallet-support-shade{position:fixed;inset:0;z-index:10000;display:grid;place-items:center;padding:10px;background:#020817dd}
.wallet-support-panel{display:flex;flex-direction:column;width:min(100%,650px);height:min(90dvh,760px);background:#0c1c34;color:#f4e8c8;border:1px solid #d8b45b;border-radius:16px;overflow:hidden}
.wallet-support-panel>header{display:flex;justify-content:space-between;padding:14px;border-bottom:1px solid #d8b45b55;font-weight:700}
.wallet-support-panel>header button{background:transparent;border:0;color:inherit;font-size:24px}
.wallet-support-body{display:grid;grid-template-columns:minmax(105px,34%) 1fr;flex:1;min-height:0}
.wallet-support-list{overflow:auto;padding:7px;border-right:1px solid #d8b45b44}
.wallet-support-thread,.wallet-support-new{display:block;width:100%;padding:9px;margin-bottom:7px;text-align:left;overflow-wrap:anywhere;border:1px solid #d8b45b55;border-radius:9px;background:#142b49;color:#f4e8c8}
.wallet-support-new{background:#59451d}
.wallet-support-chat{display:flex;flex-direction:column;min-width:0;min-height:0}
.wallet-support-messages{flex:1;overflow:auto;padding:10px}
.wallet-support-message{max-width:95%;padding:9px;margin:0 0 9px;border-radius:10px;background:#1a3454;overflow-wrap:anywhere}
.wallet-support-message.admin{margin-left:auto;background:#493b1d}
.wallet-support-message p{white-space:pre-wrap;margin:5px 0 0}
.wallet-support-compose{display:flex;flex-direction:column;gap:7px;padding:9px;border-top:1px solid #d8b45b44}
.wallet-support-compose textarea{width:100%;min-height:70px;box-sizing:border-box;padding:9px;border:1px solid #d8b45b66;border-radius:9px;background:#07182f;color:#fff;font:inherit}
.wallet-support-compose button{align-self:flex-end;padding:10px 15px;border:0;border-radius:9px;background:#c49b42;color:#111;font-weight:700}
.wallet-support-compose select{padding:8px;background:#102544;color:#fff}
.wallet-support-note{min-height:18px;margin:0;padding:0 10px 7px;font-size:12px;color:#e9ce8c}
.wallet-support-note.bad{color:#ffaaaa}
@media(max-width:480px){.wallet-support-body{grid-template-columns:100px 1fr}}
"""
css.write_text(c,encoding='utf-8')
print('Support Center patch applied')
