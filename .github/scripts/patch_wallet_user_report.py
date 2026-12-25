#!/usr/bin/env python3
from pathlib import Path
import sys
root=Path(sys.argv[1]).resolve()
app=root/'app.js'; css=root/'style.css'
if not app.is_file() or not css.is_file(): raise SystemExit('Wallet source missing')
s=app.read_text(encoding='utf-8')

# Ensure the shared notice helper exists before preview/report patches run.
# Earlier patch stages can introduce calls to walletActionNotice without defining it.
if 'function walletActionNotice(' not in s:
    anchor='function openPreview('
    pos=s.find(anchor)
    if pos < 0: raise SystemExit('openPreview function anchor missing')
    notice = """
function walletActionNotice(message,isError=false){
 let node=document.getElementById('wallet-action-notice');
 if(!node){node=document.createElement('div');node.id='wallet-action-notice';node.setAttribute('role','status');node.setAttribute('aria-live','polite');const host=document.querySelector('#wallet-view')||document.querySelector('main')||document.body;host.prepend(node)}
 node.textContent=String(message||'');node.classList.toggle('is-error',!!isError);node.classList.add('visible');
 clearTimeout(node._walletNoticeTimer);node._walletNoticeTimer=setTimeout(()=>node.classList.remove('visible'),5000);
}
"""
    s=s[:pos]+notice+'\\n'+s[pos:]

# Reusable in-app dialog: no browser prompt/confirm/alert for preview actions.
if 'function walletActionDialog(' not in s:
    anchor='function walletActionNotice(message,isError=false){'
    start=s.find(anchor)
    if start < 0: raise SystemExit('walletActionNotice helper missing')
    end=s.find('\n}',start)+2
    if end < 2: raise SystemExit('walletActionNotice helper is malformed')
    dialog="""

function walletActionDialog({title,message,placeholder='',confirmLabel='Continue',requireText=false}={}){
 return new Promise(resolve=>{
  const shade=document.createElement('div');shade.className='wallet-action-dialog-backdrop';shade.setAttribute('role','presentation');
  const panel=document.createElement('section');panel.className='wallet-action-dialog';panel.setAttribute('role','dialog');panel.setAttribute('aria-modal','true');panel.setAttribute('aria-label',title||'Confirm action');
  const heading=document.createElement('h3');heading.textContent=title||'Confirm action';
  const body=document.createElement('p');body.textContent=message||'';
  panel.append(heading,body);
  let field=null;
  if(requireText){field=document.createElement('textarea');field.rows=3;field.maxLength=500;field.placeholder=placeholder;field.setAttribute('aria-label',placeholder||'Details');panel.append(field)}
  const actions=document.createElement('div');actions.className='wallet-action-dialog-actions';
  const cancel=document.createElement('button');cancel.type='button';cancel.className='secondary-btn';cancel.textContent='Cancel';
  const confirm=document.createElement('button');confirm.type='button';confirm.className='primary-btn';confirm.textContent=confirmLabel;
  actions.append(cancel,confirm);panel.append(actions);shade.append(panel);document.body.append(shade);
  let finished=false;
  const finish=value=>{if(finished)return;finished=true;document.removeEventListener('keydown',onKey);shade.remove();resolve(value)};
  const onKey=e=>{if(e.key==='Escape'){e.preventDefault();finish(null)}};
  cancel.onclick=()=>finish(null);confirm.onclick=()=>{const value=field?field.value.trim():true;if(requireText&&!value){field.focus();return}finish(value)};
  shade.addEventListener('click',e=>{if(e.target===shade)finish(null)});
  document.addEventListener('keydown',onKey);(field||confirm).focus();
 });
}
"""
    s=s[:end]+dialog+s[end:]

old="if(!url)return alert('A preview link could not be created for this file. Please try again.');"
new="if(!url){walletActionNotice('A preview link could not be created for this file. Please try again.',true);return}"
if old not in s: raise SystemExit('Preview URL error anchor missing')
s=s.replace(old,new,1)

# Preview trash action: replace native confirm with an app-owned dialog and inline errors.
old="if(!confirm('Move this file to the Recycle Bin?'))return;"
new="if(!await walletActionDialog({title:'Move to Recycle Bin?',message:'This file will be moved to your Recycle Bin.',confirmLabel:'Move to Trash'}))return;"
if old not in s: raise SystemExit('Preview trash confirmation anchor missing')
s=s.replace(old,new,1)
old="catch(e){alert('Move to Trash failed: '+(e.message||'Unknown error'))}"
new="catch(e){walletActionNotice('Move to Trash failed: '+(e.message||'Unknown error'),true)}"
if old not in s: raise SystemExit('Preview trash error anchor missing')
s=s.replace(old,new,1)

# Preview download success and errors must use in-app notices, not browser alerts.
old="alert('Download started. Check your Gallery or Downloads.')"
new="walletActionNotice('Download started. Check your Gallery or Downloads.')"
if old not in s: raise SystemExit('Preview download success alert anchor missing')
s=s.replace(old,new,1)
old="catch(e){alert('Download failed: '+(e.message||'Unknown error'))}"
new="catch(e){walletActionNotice('Download failed: '+(e.message||'Unknown error'),true)}"
if old not in s: raise SystemExit('Preview download error anchor missing')
s=s.replace(old,new,1)

# Report flow: app-owned text dialog, then inline success/error notice.
old="async function reportFile(path,category){const reason=prompt('Briefly tell us why this file should be reviewed:');if(!reason)return;const {error}=await client.from('wallet_reports').insert({reporter_id:currentUser.id,object_path:path,category,reason:reason.slice(0,500)});alert(error?error.message:'Report submitted for administrator review.')}"
new="async function reportFile(path,category){const reason=await walletActionDialog({title:'Report this file',message:'Briefly explain why this file should be reviewed.',placeholder:'Reason for report (up to 500 characters)',confirmLabel:'Submit report',requireText:true});if(!reason)return;try{const {error}=await client.from('wallet_reports').insert({reporter_id:currentUser.id,object_path:path,category,reason:reason.slice(0,500)});if(error)throw error;walletActionNotice('Report submitted for administrator review.')}catch(e){walletActionNotice('Report failed: '+(e.message||'Unknown error'),true)}}"
if old not in s: raise SystemExit('Report function anchor missing')
s=s.replace(old,new,1)

# Eliminate window.open from the account-level download fallback too.
old="else window.open(file.download_url,'_blank','noopener,noreferrer')"
new="else{const {data:blob,error}=await client.storage.from('wallet-files').download(file.path||file.name);if(error)throw error;downloadBlob(blob,file.name)}"
if old in s: s=s.replace(old,new,1)

# Fail the build if the targeted preview actions regress to browser modal APIs.
preview=s[s.find('function openPreview('):s.find('function closePreview(')]
if any(x in preview for x in ['confirm(','prompt(','alert(','window.open(']):
    raise SystemExit('Browser modal/popup API remains in preview actions')
report=s[s.find('async function reportFile('):s.find('function formatBytes(')]
if any(x in report for x in ['confirm(','prompt(','alert(']):
    raise SystemExit('Browser modal API remains in report flow')

app.write_text(s,encoding='utf-8')
c=css.read_text(encoding='utf-8')
c += """

/* Final Android correction: compact contacts, exclusive page visibility,
   and native-feeling in-app dialogs/notices for preview actions. */
@media(max-width:760px){
 #folder-page:not(.gallery-mode){width:100%!important;max-width:100%!important;min-width:0!important;margin:0!important;padding-left:0!important;padding-right:0!important;box-sizing:border-box!important;overflow-x:hidden!important}
 #folder-page:not(.gallery-mode) #contacts-area{display:flex!important;flex:1 1 auto!important;flex-direction:column!important;align-self:stretch!important;width:100%!important;max-width:100%!important;min-width:0!important;height:auto!important;min-height:0!important;margin:0!important;padding:0!important;box-sizing:border-box!important;overflow:hidden!important}
 #contacts-area .section-title{width:100%!important;max-width:100%!important;min-width:0!important;margin:0!important;padding:12px!important;box-sizing:border-box!important;overflow-wrap:anywhere!important}
 #contacts-area .section-title h2,#contacts-area .section-title h3,#folder-page:not(.gallery-mode) #folder-heading{font-size:clamp(24px,7vw,32px)!important;line-height:1.12!important;letter-spacing:-.04em!important;white-space:normal!important;overflow-wrap:anywhere!important}
 #contacts-area .section-title p,#contacts-area .section-title small{font-size:13px!important;line-height:1.35!important}
 #contacts-area #contacts-list{width:100%!important;max-width:100%!important;min-width:0!important;margin:0!important;padding:0 8px!important;box-sizing:border-box!important}
 #contacts-area #contacts-list>.contact-card{width:100%!important;max-width:100%!important;min-width:0!important;box-sizing:border-box!important}
 #contacts-area #contacts-pagination{max-width:100%!important;box-sizing:border-box!important}
 #wallet-view>.page.hidden{display:none!important}
 #wallet-view>.page:not(.hidden){display:block!important;position:absolute!important;inset:0!important;width:100%!important;height:100%!important;max-height:100%!important;min-height:0!important;overflow-x:hidden!important;overflow-y:auto!important;box-sizing:border-box!important}
 #wallet-view{position:relative!important;isolation:isolate!important;overflow:hidden!important}
 #wallet-view>.page:not(.hidden)~.page:not(.hidden){display:none!important}
}
#wallet-action-notice{display:none;position:relative;z-index:20;margin:8px 10px;padding:10px 14px;border:1px solid #d8b45b88;border-radius:12px;background:#102544;color:#f4e2ad;font-size:13px;line-height:1.35;text-align:center}
#wallet-action-notice.visible{display:block}
#wallet-action-notice.is-error{border-color:#d97777;color:#ffd0d0}
.wallet-action-dialog-backdrop{position:fixed;inset:0;z-index:9999;display:grid;place-items:center;padding:20px;background:#020817c9}
.wallet-action-dialog{width:min(100%,420px);padding:20px;border:1px solid #d8b45b88;border-radius:18px;background:#102544;color:#f4e8c8;box-shadow:0 18px 60px #0009}
.wallet-action-dialog h3{margin:0 0 10px;font-size:19px}
.wallet-action-dialog p{margin:0 0 14px;line-height:1.45}
.wallet-action-dialog textarea{display:block;width:100%;min-height:86px;resize:vertical;padding:11px;border:1px solid #d8b45b66;border-radius:10px;background:#07182f;color:#fff;box-sizing:border-box;font:inherit}
.wallet-action-dialog-actions{display:flex;justify-content:flex-end;gap:10px;margin-top:16px}
.wallet-action-dialog-actions button{min-height:42px;padding:9px 14px}
"""
css.write_text(c,encoding='utf-8')
print('Applied in-app preview dialogs, report flow, popup-free download fallback, contacts layout and exclusive pages.')
