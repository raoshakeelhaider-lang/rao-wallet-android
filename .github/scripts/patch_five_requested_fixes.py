#!/usr/bin/env python3
from pathlib import Path
import re,sys
r=Path(sys.argv[1]); a=r/'app.js'; h=r/'index.html'; c=r/'style.css'
s=a.read_text(); html=h.read_text(); css=c.read_text()
# Complete v2 ZIP restore, preserving folder paths and Recycle Bin; quota reservation + bounded concurrency.
start=s.find('async function restoreWalletBackup(file)')
end=s.find("$('wallet-backup-btn')?.addEventListener",start)
if start<0 or end<0: raise SystemExit('restore anchors missing')
restore=r"""
async function restoreWalletBackup(file){
 if(!client||!currentUser||!file)return;if(!window.JSZip)return say('backup-message','Backup library unavailable.');
 if(!confirm('Restore this backup into your current account? Existing files will not be overwritten.'))return;
 const input=$('wallet-restore-input');if(input)input.disabled=true;
 try{
  const zip=await JSZip.loadAsync(file),m=zip.file('backup-manifest.json');if(!m)throw Error('Backup manifest missing.');
  const manifest=JSON.parse(await m.async('string'));if(manifest.format!=='My Personal Wallet complete user-data export'||Number(manifest.version)!==2)throw Error('Unsupported backup format.');
  const uid=currentUser.id;let contacts=0,restored=0,skipped=0,bytes=0;
  const ce=zip.file('account/contacts.json');if(ce){const rows=JSON.parse(await ce.async('string'));if(!Array.isArray(rows))throw Error('Contacts data invalid.');
   for(const x of rows){if(!x?.contact_name||!x?.phone)continue;const row={user_id:uid,contact_name:String(x.contact_name).slice(0,120),phone:String(x.phone).slice(0,32)};
    const {data:old,error:check}=await client.from('contacts').select('id').eq('user_id',uid).eq('contact_name',row.contact_name).eq('phone',row.phone).limit(1);if(check)throw check;if(old?.length)continue;
    const {error}=await client.from('contacts').insert(row);if(error)throw error;contacts++}}
  const map=[['storage/Photos/','photos'],['storage/Videos/','videos'],['storage/Documents/','documents'],['storage/Audio/','audio'],['storage/Profile/','profile'],['storage/Recycle Bin/Photos/','trash/photos'],['storage/Recycle Bin/Videos/','trash/videos'],['storage/Recycle Bin/Documents/','trash/documents'],['storage/Recycle Bin/Audio/','trash/audio']];
  const tasks=[];for(const e of Object.values(zip.files)){if(e.dir)continue;const m=map.find(x=>e.name.startsWith(x[0]));if(!m)continue;const name=e.name.slice(m[0].length);if(!name||name.split('/').some(p=>!p||p==='.'||p==='..'))throw Error('Unsafe backup path.');tasks.push({e,folder:m[1],name})}
  let i=0;const worker=async()=>{while(i<tasks.length){const t=tasks[i++],blob=await t.e.async('blob'),path=uid+'/'+t.folder+'/'+t.name;
   const {error:reserve}=await client.rpc('wallet_reserve_storage_upload',{p_object_name:path,p_expected_size:blob.size});if(reserve){if(/already exists|duplicate/i.test(reserve.message||'')){skipped++;continue}throw Error('Quota reservation failed: '+reserve.message)}
   const {error}=await client.storage.from('wallet-files').upload(path,blob,{upsert:false,contentType:blob.type||'application/octet-stream'});
   if(error){await client.rpc('wallet_release_storage_upload',{p_object_name:path});if(/already exists|duplicate/i.test(error.message||'')){skipped++;continue}throw Error('Restore failed for '+t.name+': '+error.message)}
   restored++;bytes+=blob.size;
  }};
  await Promise.all(Array.from({length:Math.min(3,Math.max(1,tasks.length))},worker));
  const pe=zip.file('account/profile.json');if(pe){const p=JSON.parse(await pe.async('string')),d={};if(p.account_metadata?.display_name)d.display_name=String(p.account_metadata.display_name).slice(0,60);if(p.account_metadata?.mobile_number)d.mobile_number=String(p.account_metadata.mobile_number).slice(0,24);const avatar=tasks.find(t=>t.folder==='profile');if(avatar)d.avatar_path=uid+'/profile/'+avatar.name;if(Object.keys(d).length){const {error}=await client.auth.updateUser({data:d});if(error)throw error}}
  const ae=zip.file('account/activity.json');let activity=0;if(ae){const x=JSON.parse(await ae.async('string'));activity=Array.isArray(x)?x.length:0}
  say('backup-message',`Restore completed: ${restored} files, ${contacts} contacts; ${skipped} existing files skipped. ${formatBytes(bytes)} restored. ${activity} activity entries remain available in the archive for reference.`);
  await refreshStorage();await loadContacts();logWalletActivity('backup_restored',{files:restored,contacts,skipped,bytes});
 }catch(e){say('backup-message','Restore failed: '+(e.message||'Invalid backup ZIP'))}finally{if(input)input.disabled=false}
}
"""
s=s[:start]+restore+s[end:]
# Three-way concurrent upload queue, retaining quota controls and retries.
start=s.find('async function uploadSelectedFiles(files){');end=s.find("$('file-input').addEventListener",start)
if start<0 or end<0: raise SystemExit('upload anchors missing')
upload=r"""
async function uploadSelectedFiles(files){
 if(!client||!currentUser||!files?.length)return;const q=[...files],total=q.length;let next=0,done=0,failed=[];
 const worker=async()=>{while(next<q.length){const i=next++,f=q[i];if(f.size>50*1024*1024||f.size<=0){failed.push(f.name+': invalid size');continue}
 const safe=f.name.replace(/[^a-zA-Z0-9._-]/g,'_'),path=currentUser.id+'/'+activeFolder+'/'+Date.now()+'-'+i+'-'+safe;let reserved=false,ok=false;
 try{const {error:r}=await client.rpc('wallet_reserve_storage_upload',{p_object_name:path,p_expected_size:f.size});if(r)throw Error(r.message);reserved=true;
 for(let n=0;n<3&&!ok;n++){const {error}=await client.storage.from('wallet-files').upload(path,f,{upsert:false,contentType:f.type||'application/octet-stream'});if(!error){ok=true;break}if(n<2)await new Promise(x=>setTimeout(x,700*(n+1)))}
 if(!ok)throw Error('Upload failed after 3 attempts');reserved=false;done++;logWalletActivity('file_uploaded',{folder:activeFolder,name:f.name,size:f.size});
 }catch(e){if(reserved)await client.rpc('wallet_release_storage_upload',{p_object_name:path});failed.push(f.name+': '+(e.message||'failed'))}
 }};
 await Promise.all(Array.from({length:Math.min(3,total)},worker));$('upload-message')?.classList.remove('is-loading');say('upload-message',done+' of '+total+' file(s) uploaded.'+(failed.length?' Errors: '+failed.join(' | '):''));filePage=1;await loadFiles();await refreshStorage();
}
"""
s=s[:start]+upload+s[end:]
# User Help Center + Admin reply inbox; existing RLS policies are used.
if 'walletSupportLoad' not in s:
 s += r"""
let walletSupportThread=null;
async function walletSupportLoad(thread){if(!client||!currentUser)return;const admin=isAdmin(currentUser),box=$(admin?'wallet-admin-support-messages':'wallet-support-messages');if(!box)return;box.replaceChildren();let q=client.from('wallet_support_messages').select('id,thread_id,user_id,sender_role,body,status,created_at').order('created_at',{ascending:true}).limit(250);if(admin){if(thread)q=q.eq('thread_id',thread)}else q=q.eq('user_id',currentUser.id);const {data,error}=await q;if(error){box.textContent='Could not load messages: '+error.message;return}const groups=new Map();for(const m of data||[]){if(!groups.has(m.thread_id))groups.set(m.thread_id,[]);groups.get(m.thread_id).push(m)}box.replaceChildren();if(admin&&!thread){for(const [id,rows] of groups){const b=document.createElement('button');b.type='button';b.className='secondary-btn wallet-support-thread';b.textContent=rows[0].body.slice(0,100)+' ('+rows.length+' messages)';b.onclick=()=>{walletSupportThread=id;$('wallet-admin-support-user-id').value=rows[0].user_id;walletSupportLoad(id)};box.append(b)}if(!groups.size)box.textContent='No user support requests.';return}const rows=thread?(groups.get(thread)||[]):(data||[]);for(const m of rows){const d=document.createElement('article');d.className='wallet-support-message '+m.sender_role;const b=document.createElement('b');b.textContent=m.sender_role==='admin'?'Support team':'You';const p=document.createElement('p');p.textContent=m.body;const sm=document.createElement('small');sm.textContent=new Date(m.created_at).toLocaleString()+' • '+m.status;d.append(b,p,sm);box.append(d)}if(!admin&&rows.length)walletSupportThread=rows[0].thread_id}
async function walletSupportSend(){if(!client||!currentUser)return;const admin=isAdmin(currentUser),input=$(admin?'wallet-admin-support-input':'wallet-support-input'),status=admin?'wallet-admin-support-status':'wallet-support-status',body=input.value.trim();if(!body||body.length>4000)return say(status,'Enter a message of 1–4,000 characters.');const userId=admin?$('wallet-admin-support-user-id').value:currentUser.id;if(!userId)return say(status,'Select a user request first.');const thread=walletSupportThread||crypto.randomUUID();const {error}=await client.from('wallet_support_messages').insert({thread_id:thread,user_id:userId,sender_role:admin?'admin':'user',body,status:'open'});if(error)return say(status,'Message failed: '+error.message);walletSupportThread=thread;input.value='';say(status,'Message sent.');walletSupportLoad(thread)}
$('wallet-support-send')?.addEventListener('click',walletSupportSend);$('wallet-admin-support-send')?.addEventListener('click',walletSupportSend);
$('wallet-support-refresh')?.addEventListener('click',()=>walletSupportLoad(walletSupportThread));$('wallet-admin-support-refresh')?.addEventListener('click',()=>walletSupportLoad(walletSupportThread));
"""
 marker='</div></section>\n<section id="security-page"'
 panel='<hr><section id="wallet-support-panel"><h3>Help Center & Support</h3><p class="tiny muted">Send a private message or complaint to the support team. Replies appear here.</p><div id="wallet-support-messages" class="item-list"></div><label>Your message<textarea id="wallet-support-input" maxlength="4000" rows="3"></textarea></label><button id="wallet-support-send" class="secondary-btn" type="button">Send to Support</button><button id="wallet-support-refresh" class="text-btn" type="button">Refresh messages</button><p id="wallet-support-status" class="message"></p></section>'
 if marker not in html: raise SystemExit('settings insertion marker missing')
 html=html.replace(marker,panel+marker,1)
 marker='<div class="glass content-card" data-admin-title="Settings"'
 admin='<div class="glass content-card" data-admin-title="Support Inbox" data-admin-icon="✉" data-admin-desc="Read user requests and reply securely"><h2>Support Inbox</h2><input id="wallet-admin-support-user-id" type="hidden"><div id="wallet-admin-support-messages" class="item-list"></div><label>Reply<textarea id="wallet-admin-support-input" maxlength="4000" rows="3"></textarea></label><button id="wallet-admin-support-send" class="secondary-btn" type="button">Send reply</button><button id="wallet-admin-support-refresh" class="text-btn" type="button">Refresh</button><p id="wallet-admin-support-status" class="message"></p></div>'
 if marker not in html: raise SystemExit('admin insertion marker missing')
 html=html.replace(marker,admin+marker,1)
# Recovery code: issue and verify using existing secured Edge Function.
if 'wallet-account-recovery-form' not in html:
 marker='<p id="auth-message" class="message" role="status"></p>'
 form='<form id="wallet-account-recovery-form" class="auth-form hidden"><h2>Recover wallet access</h2><label>Original account email<input id="wallet-recovery-email" type="email" required></label><label>64-character recovery code<input id="wallet-recovery-code" minlength="64" maxlength="64" required></label><label>New password<input id="wallet-recovery-password" type="password" minlength="8" required></label><button class="primary-btn full" type="submit">Verify and reset password</button><button id="wallet-recovery-back" class="text-btn" type="button">Back to sign in</button><p id="wallet-recovery-message" class="message"></p></form><button id="wallet-recovery-open" class="text-btn" type="button">Recover with backup code</button>'+marker
 if marker not in html: raise SystemExit('auth marker missing')
 html=html.replace(marker,form,1)
 marker='<button id="change-password-btn"'
 rec='<hr><h3>Account Recovery Backup Code</h3><p class="tiny muted">Create a one-time recovery code and keep it separately from your Gmail. It can reset your wallet password when you cannot access that mailbox, if you still know the original email address.</p><button id="wallet-recovery-code-create" class="secondary-btn" type="button">Create recovery code</button><p id="wallet-recovery-code-output" class="message"></p><button id="wallet-recovery-code-disable" class="text-btn" type="button">Disable recovery code</button>'
 if marker not in html: raise SystemExit('settings recovery marker missing')
 html=html.replace(marker,rec+marker,1)
 s+=r"""
$('wallet-recovery-open')?.addEventListener('click',()=>{$('login-form').classList.add('hidden');$('signup-form').classList.add('hidden');$('otp-form').classList.add('hidden');$('wallet-account-recovery-form').classList.remove('hidden')});
$('wallet-recovery-back')?.addEventListener('click',()=>{$('wallet-account-recovery-form').classList.add('hidden');$('login-form').classList.remove('hidden')});
$('wallet-account-recovery-form')?.addEventListener('submit',async e=>{e.preventDefault();const email=$('wallet-recovery-email').value.trim(),code=$('wallet-recovery-code').value.trim(),password=$('wallet-recovery-password').value;const {data,error}=await client.functions.invoke('wallet-account-recovery',{body:{action:'recover',email,recovery_code:code,new_password:password}});if(error||!data?.success)return say('wallet-recovery-message',data?.error||error?.message||'Recovery failed.');const {data:login,error:loginError}=await client.auth.signInWithPassword({email,password});if(loginError)return say('wallet-recovery-message','Password reset; sign in with your new password.');$('wallet-account-recovery-form').classList.add('hidden');showWallet(login.user)});
$('wallet-recovery-code-create')?.addEventListener('click',async()=>{const {data,error}=await client.functions.invoke('wallet-account-recovery',{body:{action:'create_code'}});say('wallet-recovery-code-output',error||!data?.success?'Could not create recovery code.':'SAVE THIS ONE-TIME CODE: '+data.recovery_code)});
$('wallet-recovery-code-disable')?.addEventListener('click',async()=>{if(!confirm('Disable the recovery code?'))return;const {data,error}=await client.functions.invoke('wallet-account-recovery',{body:{action:'disable'}});say('wallet-recovery-code-output',error||!data?.success?'Could not disable code.':'Recovery code disabled.')});
"""
# Refresh support when relevant page opens.
if "if(name==='settings')walletSupportLoad" not in s:
 s=s.replace("if(name==='storage')refreshStorage();if(name==='recycle')","if(name==='storage')refreshStorage();if(name==='settings')walletSupportLoad();if(name==='admin')setTimeout(()=>walletSupportLoad(),0);if(name==='recycle')",1)
# Official app download route and search metadata; published release workflow supplies the permanent asset.
if 'releases/latest/download/app-release.apk' not in html:
 html=html.replace('<p id="auth-message" class="message" role="status"></p>','<a class="text-btn" href="https://github.com/raoshakeelhaider-lang/rao-wallet-android/releases/latest/download/app-release.apk" rel="noopener">Download Android app</a><p id="auth-message" class="message" role="status"></p>',1)
if 'name="description"' not in html:
 html=html.replace('<meta charset="utf-8">','<meta charset="utf-8"><meta name="description" content="My Personal Wallet — a private digital space for your personal files and contacts."><meta name="robots" content="index,follow"><link rel="canonical" href="https://my-personal-wallet-rao.netlify.app/">',1)
css += "\n".join(["/* Compact non-scrolling landing layouts for short Android viewports. */","@media (max-width:380px) and (max-height:620px) {"," #settings-page:not(.settings-detail-open) > .back-link {margin:0!important;padding:2px 0!important;font-size:9px!important}"," #settings-page:not(.settings-detail-open) > .page-heading {font-size:17px!important;line-height:1.05!important;margin:2px 0 4px!important}"," #settings-page:not(.settings-detail-open) > .content-card {padding:5px!important}"," #settings-page:not(.settings-detail-open) .settings-category-list {gap:5px!important;padding:1px!important}"," #settings-page:not(.settings-detail-open) .settings-category {min-height:42px!important;padding:6px 9px!important}"," #settings-page:not(.settings-detail-open) .settings-category * {line-height:1.15!important}"," #admin-page:not(.admin-detail-open) > .back-link {font-size:8px!important;padding:1px 0!important;margin:0!important}"," #admin-page:not(.admin-detail-open) > .admin-banner {padding:0 0 2px!important}"," #admin-page:not(.admin-detail-open) > .admin-banner h1 {font-size:16px!important;margin:1px 0!important}"," #admin-page:not(.admin-detail-open) > .admin-stats {gap:3px!important;margin:2px 0 3px!important}"," #admin-page:not(.admin-detail-open) > .admin-stats article {min-height:34px!important;padding:3px!important;gap:1px!important}"," #admin-page:not(.admin-detail-open) > .admin-stats article small {font-size:6px!important}"," #admin-page:not(.admin-detail-open) > .admin-stats article b {font-size:11px!important}"," #admin-page:not(.admin-detail-open) > #admin-category-list {gap:4px!important;padding:0!important}"," #admin-page:not(.admin-detail-open) .admin-category {min-height:35px!important;padding:4px 7px!important}"," #admin-page:not(.admin-detail-open) .admin-category-icon {width:21px!important;height:21px!important;font-size:11px!important}"," #admin-page:not(.admin-detail-open) .admin-category-copy {gap:1px!important}"," #admin-page:not(.admin-detail-open) .admin-category-copy b {font-size:8px!important}"," #admin-page:not(.admin-detail-open) .admin-category-copy small {font-size:6px!important}","}","#wallet-support-messages,#wallet-admin-support-messages{display:flex;flex-direction:column;gap:8px;max-height:280px;overflow:auto;padding:8px 0}.wallet-support-message{padding:10px;border:1px solid var(--line);border-radius:12px;background:var(--panel2)}.wallet-support-message.admin{align-self:flex-end}.wallet-support-message p{white-space:pre-wrap;overflow-wrap:anywhere}.wallet-support-thread{display:block;width:100%;margin:5px 0;text-align:left}#wallet-support-input,#wallet-admin-support-input,#wallet-recovery-code{width:100%;box-sizing:border-box}"]) + "\n"
a.write_text(s);h.write_text(html);c.write_text(css)
# Release version bump only.
g=r/'android-native/app/build.gradle.kts'
if g.exists():
 t=g.read_text()
 t=re.sub(r'versionCode\s*=\s*\d+', 'versionCode = 4', t)
 t=re.sub(r'versionName\s*=\s*"[^"]+"', 'versionName = "1.2.1"', t)
 g.write_text(t)
print('Targeted wallet changes applied.')
