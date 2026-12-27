#!/usr/bin/env python3
"""Apply only the requested wallet viewport, panel, account and export fixes."""
from pathlib import Path
import sys
import re

if len(sys.argv) != 2:
    raise SystemExit("Usage: patch_requested_wallet_fixes.py <source-root>")
root = Path(sys.argv[1]).resolve()
app_path, html_path, css_path = root / "app.js", root / "index.html", root / "style.css"
kt_path = root / "android-native/app/src/main/java/com/raosignature/wallet/mainactivity.kt"
for p in (app_path, html_path, css_path, kt_path):
    if not p.is_file():
        raise SystemExit("Missing required wallet source: " + str(p))

app = app_path.read_text(encoding="utf-8")
html = html_path.read_text(encoding="utf-8")
css = css_path.read_text(encoding="utf-8")

# A folder page must occupy the whole wallet viewport. Keep its own list as the
# scroll container; the home page itself remains a fixed, non-scrolling screen.
old_search = "if($('file-search'))$('file-search').classList.toggle('hidden',galleryMode);"
new_search = "if($('file-search'))$('file-search').classList.toggle('hidden',galleryMode);"
if old_search in app:
    app = app.replace(old_search, new_search, 1)
elif new_search not in app:
    raise SystemExit("Folder search visibility anchor not found")

# The previous APK patch called a non-existent Edge Function. The deployed
# wallet-admin-users function is the supported secure admin endpoint.
old_admin = "client.functions.invoke('wallet-admin-delete-user',{body:{user_id:userId}})"
new_admin = "client.functions.invoke('wallet-admin-users',{body:{action:'delete_user',user_id:userId}})"
if old_admin in app:
    app = app.replace(old_admin, new_admin, 1)
elif new_admin not in app:
    raise SystemExit("Admin delete endpoint anchor not found")
old_check = "if(!data?.success||!data?.deleted||data?.user_id!==userId)throw new Error(data?.message||'The server did not confirm deletion of the selected account.');"
new_check = "if(!data?.deleted||!data?.storage_cleanup_complete)throw new Error(data?.error||'The server did not confirm account and storage deletion.');"
if old_check in app:
    app = app.replace(old_check, new_check, 1)
elif new_check not in app:
    raise SystemExit("Admin delete response validation anchor not found")

# Replace the limited contacts/files ZIP with a complete user-data export.
start = app.find("async function createWalletBackup(){")
end = app.find("async function restoreWalletBackup(file)", start)
if start < 0 or end < 0:
    raise SystemExit("Wallet backup function boundaries not found")
backup = r'''async function createWalletBackup(){
 const btn=$('wallet-backup-btn');if(!client||!currentUser)return;
 if(!window.JSZip)return say('backup-message','Backup library could not load. Connect to the internet and try again.');
 btn.disabled=true;
 const old=btn.textContent;btn.textContent='Preparing complete backup…';
 say('backup-message','Collecting profile, contacts, activity, Photos, Videos, Documents, Audio, profile image and Recycle Bin…');
 try{
  const zip=new JSZip(),uid=currentUser.id,counts={},warnings=[];
  const profile={
   user_id:uid,email:currentUser.email||'',display_name:displayName(currentUser),
   mobile_number:displayPhone(currentUser),created_at:currentUser.created_at||null,
   account_metadata:{
    display_name:currentUser.user_metadata?.display_name||'',
    mobile_number:currentUser.user_metadata?.mobile_number||currentUser.user_metadata?.phone||'',
    avatar_path:currentUser.user_metadata?.avatar_path||''
   },
   appearance:{theme:(()=>{try{return localStorage.getItem('mpw-theme')||'midnight'}catch{return'midnight'}})()}
  };
  zip.file('account/profile.json',JSON.stringify(profile,null,2));
  const {data:contacts,error:contactError}=await client.from('contacts').select('contact_name,phone,created_at').eq('user_id',uid).order('contact_name',{ascending:true});
  if(contactError)throw new Error('Contacts export failed: '+contactError.message);
  zip.file('account/contacts.json',JSON.stringify(contacts||[],null,2));
  const {data:activity,error:activityError}=await client.from('wallet_activity_log').select('action,details,created_at').eq('user_id',uid).order('created_at',{ascending:false});
  if(activityError)warnings.push('Activity history was not available: '+activityError.message);
  zip.file('account/activity.json',JSON.stringify(activity||[],null,2));
  const {data:quota,error:quotaError}=await client.from('wallet_user_quotas').select('quota_bytes,used_bytes').eq('user_id',uid).maybeSingle();
  if(!quotaError&&quota)zip.file('account/storage-usage.json',JSON.stringify(quota,null,2));
  const {data:reports,error:reportsError}=await client.from('wallet_reports').select('object_path,category,reason,status,created_at').eq('reporter_id',uid).order('created_at',{ascending:false});
  if(!reportsError)zip.file('account/my-reports.json',JSON.stringify(reports||[],null,2));
  let filesCount=0,totalBytes=0;
  const locations=[
   ['photos','Photos'],['videos','Videos'],['documents','Documents'],['audio','Audio'],
   ['profile','Profile'],['trash/photos','Recycle Bin/Photos'],['trash/videos','Recycle Bin/Videos'],
   ['trash/documents','Recycle Bin/Documents'],['trash/audio','Recycle Bin/Audio']
  ];
  for(const [storageFolder,archiveFolder] of locations){
   const prefix=uid+'/'+storageFolder;
   let offset=0,folderCount=0;
   while(true){
    const {data,error}=await client.storage.from('wallet-files').list(prefix,{limit:1000,offset,sortBy:{column:'name',order:'asc'}});
    if(error)throw new Error('Could not list '+archiveFolder+': '+error.message);
    const entries=(data||[]).filter(x=>x.id&&x.name&&!x.name.startsWith('.'));
    for(const item of entries){
     const path=prefix+'/'+item.name;
     let blob=null,downloadError=null;
     // Storage listings can briefly contain stale entries. Retry the exact
     // object path before failing the export; never silently omit a real file.
     for(let attempt=0;attempt<3;attempt++){
      const result=await client.storage.from('wallet-files').download(path);
      blob=result.data;downloadError=result.error;
      if(!downloadError&&blob)break;
      if(attempt<2)await new Promise(resolve=>setTimeout(resolve,500*(attempt+1)));
     }
     if(downloadError||!blob)throw new Error('Backup stopped: file is listed but its stored object cannot be downloaded ('+path+'). '+(downloadError?.message||'Empty file response')+'. No complete ZIP was created; do not delete this account.');
     zip.file('storage/'+archiveFolder+'/'+item.name,blob);
     folderCount++;filesCount++;totalBytes+=Number(item.metadata?.size||blob?.size||0);
    }
    if(!data||data.length<1000)break;
    offset+=1000;
   }
   counts[archiveFolder]=folderCount;
  }
  zip.file('backup-manifest.json',JSON.stringify({
   format:'My Personal Wallet complete user-data export',version:2,created_at:new Date().toISOString(),
   account_email:currentUser.email||'',files_count:filesCount,source_bytes:totalBytes,
   included:{profile:true,contacts:true,activity:!!activity,storage_folders:counts,profile_image:true,recycle_bin:true,reports:!reportsError,appearance:true},
   excluded_for_security:['Folder PIN hashes','Passkey private/authentication credentials','active login/session tokens'],
   warnings
  },null,2));
  zip.file('README.txt',
   'MY PERSONAL WALLET — COMPLETE DATA EXPORT\n\n'+
   'This archive contains your profile metadata, saved contacts, available activity history, your files and profile image, and the contents of your Recycle Bin.\n'+
   'Files are grouped under storage/. Account records are under account/.\n'+
   'For security, PIN hashes, passkey authentication credentials and active session tokens are not exported. Set up new PINs and authentication methods after restoring data to another account.\n'+
   (warnings.length?'\nExport notes:\n'+warnings.join('\n'):'')
  );
  say('backup-message','Building ZIP archive…');
  const blob=await zip.generateAsync({type:'blob',compression:'DEFLATE',compressionOptions:{level:3}});
  downloadBlob(blob,'rao-personal-wallet-complete-data.zip');
  const contactsCount=(contacts||[]).length;
  const note=warnings.length?' Some optional records were unavailable; see README.txt.':'';
  say('backup-message','Complete export ready: '+filesCount+' files, '+contactsCount+' contacts, including Profile and Recycle Bin.'+note);
  say('delete-account-backup-message','Complete data ZIP prepared. Verify it is saved before deleting your account.');
  logWalletActivity('complete_data_exported',{files:filesCount,contacts:contactsCount,bytes:totalBytes});
 }catch(e){
  const msg='Complete data export failed: '+(e.message||'Unknown error');
  say('backup-message',msg);say('delete-account-backup-message',msg);
 }finally{btn.disabled=false;btn.textContent=old}
}
'''
app = app[:start] + backup + app[end:]

# Replace the old contacts-only pre-deletion export with the same full archive.
marker = "// Export a fresh contacts snapshot before the user chooses permanent account deletion."
handler_end = "// Self-service deletion: the Edge Function re-verifies a fresh Gmail OTP for this exact signed-in user."
a = app.find(marker)
b = app.find(handler_end, a)
if a < 0 or b < 0:
    raise SystemExit("Pre-deletion export handler boundaries not found")
app = app[:a] + """// The pre-deletion download is the same complete archive offered in Backup & Restore.
$('delete-account-export-contacts')?.addEventListener('click',()=>{
 if(!client||!currentUser)return say('delete-account-backup-message','Please sign in again before exporting your data.');
 createWalletBackup();
});

""" + app[b:]

# Clear, accurate labels and warning: export first, delete account separately.
html_replacements = [
 ('Create a ZIP backup of saved contacts and files in Photos, Videos, Documents and Audio, or restore one. Profile photos, Trash contents, activity and security settings are not included.',
  'Download a complete ZIP of your profile, contacts, available activity, profile image, all four file folders and Recycle Bin, or restore an existing backup. Authentication secrets are excluded for security.'),
 ('Create contacts & files backup','Download all my data (ZIP)'),
 ('First export your contacts below. For Photos, Videos, Documents and Audio, open each folder and use its Download action for every file you want to keep. Download anything you want to keep before continuing. Your files, contacts and account are permanently deleted after verification. This action cannot be undone.',
  'First download and verify the complete data ZIP below. It includes your profile, contacts, available activity, profile image, Photos, Videos, Documents, Audio and Recycle Bin. After Gmail verification, your account and stored data are permanently deleted. This action cannot be undone.'),
 ('Download contacts backup (CSV)','Download complete data backup (ZIP)'),
 ('File backup: open each of the four file folders and download the items you want to keep.',
  'Download and verify the complete ZIP before requesting permanent account deletion.')
]
for old,new in html_replacements:
    if old in html: html=html.replace(old,new,1)
    elif new not in html: raise SystemExit("Settings/export text anchor missing: "+old[:70])

# Final mobile layout overrides: fixed Home, full-height folders, independently
# scrollable folder content, and properly separated Admin/Settings sections.
css += r"""

/* REQUESTED FIXES — final mobile layout overrides */
@media (max-width:760px) {
  .app-shell {height:100dvh!important;max-height:100dvh!important;min-height:0!important;overflow:hidden!important}
  .app-shell > main {display:block!important;position:relative!important;flex:1 1 auto!important;height:auto!important;min-height:0!important;max-height:none!important;overflow:hidden!important;padding:0 0 calc(88px + env(safe-area-inset-bottom,0px))!important;box-sizing:border-box!important}
  .app-shell > main > #wallet-view:not(.hidden) {position:relative!important;display:block!important;width:100%!important;height:100%!important;min-height:0!important;max-height:none!important;overflow:hidden!important}
  #wallet-view > #home-page:not(.hidden) {
    position:absolute!important;inset:0!important;display:flex!important;flex-direction:column!important;
    width:100%!important;height:100%!important;min-height:0!important;max-height:100%!important;
    overflow:hidden!important;padding:0 0 4px!important;box-sizing:border-box!important
  }
  #home-page .profile-hero {flex:0 0 auto!important;min-height:0!important;gap:9px!important;padding:7px 0 9px!important;margin:0!important}
  #home-page .profile-avatar-wrap,#home-page .profile-avatar-wrap img {width:54px!important;height:54px!important}
  #home-page .profile-avatar-wrap img {border-radius:15px!important}
  #home-page .profile-copy {min-width:0!important}
  #home-page .profile-copy h1 {font-size:clamp(17px,5vw,21px)!important;line-height:1.08!important;margin:3px 0!important;white-space:nowrap!important;overflow:hidden!important;text-overflow:ellipsis!important}
  #home-page .profile-copy p {font-size:10px!important;line-height:1.2!important;margin:2px 0!important}
  #home-page .profile-copy .eyebrow {font-size:8px!important}
  #home-page .profile-more {width:42px!important;height:42px!important;flex:0 0 42px!important}
  #home-page > .section-title {flex:0 0 auto!important;margin:2px 0 7px!important;padding:0!important}
  #home-page > .section-title h2 {font-size:clamp(20px,5.5vw,25px)!important;margin:2px 0!important}
  #home-page .folder-grid {
    display:grid!important;grid-template-columns:repeat(2,minmax(0,1fr))!important;
    grid-template-rows:repeat(3,minmax(0,1fr))!important;grid-auto-flow:row!important;
    flex:1 1 0%!important;width:100%!important;min-width:0!important;min-height:0!important;
    gap:7px!important;margin:0!important;overflow:hidden!important
  }
  #home-page .folder-card {display:flex!important;position:relative!important;flex-direction:column!important;justify-content:center!important;
    width:100%!important;min-width:0!important;min-height:0!important;height:auto!important;padding:8px 10px!important;
    border-radius:13px!important;overflow:hidden!important}
  #home-page .folder-icon {width:32px!important;height:32px!important;flex:0 0 32px!important;margin:0 0 5px!important;font-size:17px!important}
  #home-page .folder-title {font-size:clamp(12px,3.6vw,15px)!important;line-height:1.1!important;white-space:normal!important}
  #home-page .folder-card small {font-size:clamp(8px,2.5vw,10px)!important;line-height:1.15!important;margin-top:3px!important}
  #home-page .folder-arrow {top:7px!important;right:8px!important;font-size:12px!important}
  #home-page .home-lower {display:none!important}
  #home-page .storage-strip {display:flex!important;flex:0 0 auto!important;min-height:44px!important;max-height:52px!important;
    margin:7px 0 0!important;padding:6px 9px!important;gap:8px!important;overflow:hidden!important}
  #home-page .storage-ring {width:30px!important;height:30px!important;flex:0 0 30px!important}
  #home-page .storage-info {min-width:0!important;gap:1px!important}
  #home-page .storage-line {font-size:9px!important;line-height:1.1!important}
  #home-page .storage-info small {font-size:8px!important;line-height:1.1!important;white-space:nowrap!important;overflow:hidden!important;text-overflow:ellipsis!important}
  #home-page .upgrade-link {font-size:8px!important;white-space:nowrap!important}
  #wallet-view > #folder-page:not(.hidden) {
    position:absolute!important;inset:0!important;display:flex!important;flex-direction:column!important;
    width:100%!important;height:100%!important;min-width:0!important;min-height:0!important;max-height:none!important;
    overflow:hidden!important;padding:0!important;margin:0!important;box-sizing:border-box!important
  }
  #folder-page.gallery-mode > .back-link,#folder-page.gallery-mode > .page-heading {display:flex!important;flex:0 0 auto!important}
  #folder-page > .back-link {align-self:flex-start!important;margin:2px 0 7px!important;padding:7px 0!important}
  #folder-page > .page-heading {align-items:center!important;justify-content:space-between!important;gap:10px!important;margin:0 0 9px!important;padding:0 2px!important}
  #folder-page > .page-heading h1 {font-size:clamp(23px,6.5vw,30px)!important;line-height:1.1!important;margin:2px 0!important}
  #folder-page > .page-heading p {font-size:10px!important;margin:3px 0!important}
  #folder-page.gallery-mode > #files-area {
    display:flex!important;position:relative!important;flex:1 1 0%!important;flex-direction:column!important;
    width:100%!important;height:0!important;min-width:0!important;min-height:0!important;max-height:none!important;
    overflow:hidden!important;padding:0 0 60px!important;margin:0!important;box-sizing:border-box!important
  }
  #folder-page.gallery-mode #files-area .file-tools {display:flex!important;flex:0 0 auto!important;align-items:center!important;gap:8px!important;margin:0 0 8px!important}
  #folder-page.gallery-mode #file-search {display:block!important;flex:1 1 auto!important;min-width:0!important}
  #folder-page.gallery-mode #files-area #files-pagination {display:flex!important;position:absolute!important;left:5px!important;right:66px!important;bottom:7px!important;z-index:7!important;flex:0 0 auto!important;justify-content:space-between!important;gap:6px!important;margin:0!important;padding:4px!important}
  #folder-page.gallery-mode #files-list.gallery-items {
    display:grid!important;grid-template-columns:repeat(2,minmax(0,1fr))!important;grid-auto-flow:row!important;grid-auto-rows:clamp(118px,22dvh,164px)!important;
    flex:1 1 0%!important;width:100%!important;height:0!important;min-width:0!important;min-height:0!important;max-height:none!important;
    gap:8px!important;align-content:start!important;align-items:stretch!important;overflow-x:hidden!important;overflow-y:auto!important;
    overscroll-behavior:contain!important;-webkit-overflow-scrolling:touch!important;padding:4px 2px 12px!important;margin:0!important
  }
  #folder-page.gallery-mode #files-list > .gallery-file {display:flex!important;flex-direction:column!important;position:relative!important;flex:0 0 auto!important;
    width:100%!important;height:clamp(118px,22dvh,164px)!important;min-width:0!important;min-height:0!important;margin:0!important;overflow:hidden!important}
  #folder-page.gallery-mode #files-list .file-thumb {display:grid!important;flex:1 1 auto!important;width:100%!important;height:auto!important;min-height:0!important;overflow:hidden!important}
  #folder-page.gallery-mode #files-list .file-thumb img,#folder-page.gallery-mode #files-list .file-thumb video {display:block!important;width:100%!important;height:100%!important;object-fit:cover!important}
  #folder-page.gallery-mode #files-list .file-meta {flex:0 0 auto!important;min-width:0!important;padding:5px 7px!important;overflow:hidden!important}
  #folder-page.gallery-mode #files-list .file-meta strong {display:block!important;font-size:10px!important;white-space:nowrap!important;overflow:hidden!important;text-overflow:ellipsis!important}
  #folder-page.gallery-mode #files-area .folder-add-fab {position:absolute!important;right:7px!important;bottom:7px!important;z-index:9!important;width:52px!important;height:52px!important}
  #folder-page.gallery-mode #files-area .upload-status {position:absolute!important;left:6px!important;right:66px!important;bottom:8px!important;z-index:6!important;max-height:42px!important;overflow:auto!important;margin:0!important}
  #folder-page:not(.gallery-mode) > #contacts-area {display:flex!important;position:relative!important;flex:1 1 0%!important;flex-direction:column!important;
    width:100%!important;height:0!important;min-width:0!important;min-height:0!important;max-height:none!important;overflow:hidden!important;padding:0 0 62px!important;margin:0!important}
  #contacts-area .section-title {display:flex!important;flex:0 0 auto!important;align-items:center!important;gap:8px!important}
  #contacts-area #contacts-list {display:flex!important;flex:1 1 0%!important;flex-direction:column!important;width:100%!important;height:0!important;min-height:0!important;overflow-x:hidden!important;overflow-y:auto!important;overscroll-behavior:contain!important;-webkit-overflow-scrolling:touch!important}
  #contacts-area #contacts-pagination {display:flex!important;flex:0 0 auto!important}
  #contacts-area #contact-add-fab {position:absolute!important;right:7px!important;bottom:7px!important;z-index:9!important}
  #wallet-view > #recycle-page:not(.hidden) {position:absolute!important;inset:0!important;width:100%!important;height:100%!important;min-height:0!important;max-height:none!important;overflow-x:hidden!important;overflow-y:auto!important;padding-bottom:24px!important}
  #wallet-view > #admin-page:not(.hidden),#wallet-view > #settings-page:not(.hidden) {overflow-x:hidden!important;overflow-y:auto!important}
  #admin-page .admin-stats {display:grid!important;grid-template-columns:repeat(2,minmax(0,1fr))!important;gap:10px!important;align-items:stretch!important;margin:12px 0 18px!important}
  #admin-page .admin-stats article {position:relative!important;display:flex!important;flex-direction:column!important;justify-content:space-between!important;gap:9px!important;
    min-width:0!important;min-height:100px!important;height:auto!important;margin:0!important;padding:13px!important;overflow:hidden!important}
  #admin-page .admin-category-list {display:grid!important;grid-template-columns:repeat(2,minmax(0,1fr))!important;gap:10px!important;margin:16px 0!important}
  #admin-page .admin-category-panels {display:block!important;width:100%!important;min-width:0!important;min-height:0!important;margin:0!important;padding:0!important;overflow:visible!important}
  #admin-page .admin-category-panel {display:block!important;position:relative!important;clear:both!important;width:100%!important;min-width:0!important;min-height:0!important;margin:0 0 18px!important;padding:0!important;overflow:visible!important}
  #admin-page .admin-category-panel > .content-card {display:block!important;position:relative!important;width:100%!important;height:auto!important;min-height:0!important;max-height:none!important;margin:0!important;padding:14px!important;overflow:visible!important}
  #admin-page .admin-category-panel .section-title {display:flex!important;position:relative!important;flex-wrap:wrap!important;align-items:flex-start!important;justify-content:space-between!important;gap:10px!important;width:100%!important;margin:0 0 14px!important;padding:0 0 12px!important;border-bottom:1px solid var(--line)!important}
  #admin-page .admin-users-tools {display:flex!important;flex:1 1 100%!important;flex-wrap:wrap!important;gap:8px!important;width:100%!important}
  #admin-page .admin-users-tools input {flex:1 1 100%!important;min-width:0!important}
  #admin-page .admin-category-panel .item-list {display:grid!important;grid-template-columns:minmax(0,1fr)!important;gap:10px!important;width:100%!important}
  #admin-page .admin-category-panel .item-row {display:flex!important;position:relative!important;align-items:flex-start!important;flex-wrap:wrap!important;gap:10px!important;width:100%!important;min-width:0!important;margin:0!important;padding:12px!important;border:1px solid var(--line)!important;border-radius:12px!important}
  #admin-page .admin-category-panel .report-details {flex:1 1 100%!important;min-width:0!important;overflow-wrap:anywhere!important}
  #admin-page .admin-category-panel .row-actions {display:flex!important;flex:1 1 100%!important;flex-wrap:wrap!important;gap:8px!important;width:100%!important}
  #admin-page .admin-category-panel .small-action {flex:1 1 auto!important;min-width:0!important}
  #settings-page .settings-category-list {display:grid!important;gap:10px!important;width:100%!important}
  #settings-page .settings-category-panels {display:block!important;width:100%!important;min-width:0!important;min-height:0!important;overflow:visible!important}
  #settings-page .settings-category-panel {display:block!important;position:relative!important;clear:both!important;width:100%!important;min-width:0!important;min-height:0!important;margin:0!important;padding:14px!important;border:1px solid var(--line)!important;border-radius:16px!important;background:var(--panel)!important;overflow:visible!important}
  #settings-page .settings-category-panel > h3 {display:block!important;position:relative!important;margin:18px 0 10px!important;padding:0 0 9px!important;border-bottom:1px solid var(--line)!important;line-height:1.3!important}
  #settings-page .settings-category-panel > hr {display:block!important;position:relative!important;width:100%!important;height:0!important;margin:18px 0!important;border:0!important;border-top:1px solid var(--line)!important}
  #settings-page .settings-category-panel > form,#settings-page .settings-category-panel > .backup-tools,
  #settings-page .settings-category-panel > .notice,#settings-page .settings-category-panel > p,
  #settings-page .settings-category-panel > button {display:block!important;position:relative!important;width:100%!important;margin:10px 0!important}
  #settings-page .settings-category-panel .profile-form {display:grid!important;grid-template-columns:minmax(0,1fr)!important;gap:12px!important}
  #settings-page .settings-category-panel .backup-tools {display:block!important;padding:12px!important;border:1px solid var(--line)!important;border-radius:12px!important}
  #settings-page .settings-category-panel .backup-tools > * {position:relative!important;margin:10px 0!important}
}
@media(max-width:380px) {
 #home-page .profile-avatar-wrap,#home-page .profile-avatar-wrap img {width:48px!important;height:48px!important}
 #home-page .profile-copy h1 {font-size:16px!important}
 #home-page .folder-grid {gap:6px!important}
 #home-page .folder-card {padding:6px 8px!important}
 #home-page .folder-icon {width:28px!important;height:28px!important;flex-basis:28px!important}
 #home-page .folder-title {font-size:12px!important}
 #home-page .folder-card small {font-size:8px!important}
}
"""

# The previous overrides accidentally re-enabled gallery headings/search/pagination and
# forced every Admin/Settings panel open. Respect the existing .hidden state and use
# the gallery's already-implemented infinite-scroll loader instead of page controls.
css += r"""

/* FINAL REQUESTED UI BEHAVIOUR */
@media (max-width:760px) {
  /* Non-Contacts folders: files only, with full-height scrolling gallery. */
  #folder-page.gallery-mode > .back-link,
  #folder-page.gallery-mode > .page-heading,
  #folder-page.gallery-mode #files-area .file-tools,
  #folder-page.gallery-mode #files-area #file-search,
  #folder-page.gallery-mode #files-area #files-pagination {
    display:none!important;
    visibility:hidden!important;
    height:0!important;
    min-height:0!important;
    max-height:0!important;
    margin:0!important;
    padding:0!important;
    border:0!important;
  }
  #folder-page.gallery-mode > #files-area {
    display:flex!important;
    flex:1 1 0%!important;
    width:100%!important;
    height:0!important;
    min-height:0!important;
    max-height:none!important;
    padding:0 0 60px!important;
    margin:0!important;
    overflow:hidden!important;
  }
  #folder-page.gallery-mode #files-list.gallery-items {
    display:grid!important;
    flex:1 1 0%!important;
    width:100%!important;
    height:0!important;
    min-height:0!important;
    max-height:none!important;
    overflow-x:hidden!important;
    overflow-y:auto!important;
    overscroll-behavior-y:contain!important;
    -webkit-overflow-scrolling:touch!important;
    padding:4px 2px 12px!important;
    margin:0!important;
  }

  /* Show the Admin dashboard figures and category buttons, not every panel. */
  #admin-page .admin-category-panel.hidden,
  #admin-page .admin-category-panels .admin-category-panel.hidden,
  #settings-page .settings-category-panel.hidden,
  #settings-page .settings-category-panels .settings-category-panel.hidden {
    display:none!important;
    visibility:hidden!important;
  }
  #admin-page .admin-category-panel:not(.hidden),
  #settings-page .settings-category-panel:not(.hidden) {
    display:block!important;
    visibility:visible!important;
  }
  #admin-page .admin-category-panels,
  #settings-page .settings-category-panels {
    display:block!important;
    width:100%!important;
    min-width:0!important;
    min-height:0!important;
  }
  #admin-page .admin-category-list,
  #settings-page .settings-category-list {
    display:grid!important;
    width:100%!important;
    min-width:0!important;
    gap:10px!important;
    margin:14px 0!important;
  }
  #admin-page .admin-category-list {grid-template-columns:repeat(2,minmax(0,1fr))!important}
  #settings-page .settings-category-list {grid-template-columns:minmax(0,1fr)!important}
  #admin-page .admin-category,
  #settings-page .settings-category {
    display:flex!important;
    position:relative!important;
    align-items:center!important;
    justify-content:space-between!important;
    gap:10px!important;
    width:100%!important;
    min-width:0!important;
    min-height:58px!important;
    margin:0!important;
    padding:12px!important;
    border:1px solid var(--line)!important;
    border-radius:13px!important;
    overflow-wrap:anywhere!important;
  }
  #admin-page .admin-category-panel:not(.hidden),
  #settings-page .settings-category-panel:not(.hidden) {
    position:relative!important;
    clear:both!important;
    width:100%!important;
    min-width:0!important;
    min-height:0!important;
    height:auto!important;
    max-height:none!important;
    margin:12px 0 18px!important;
    padding:14px!important;
    border:1px solid var(--line)!important;
    border-radius:16px!important;
    overflow:visible!important;
  }
  #admin-page .admin-category-panel:not(.hidden) > .content-card,
  #settings-page .settings-category-panel:not(.hidden) > .content-card {
    display:block!important;
    position:relative!important;
    width:100%!important;
    min-width:0!important;
    height:auto!important;
    min-height:0!important;
    max-height:none!important;
    margin:0!important;
    overflow:visible!important;
  }
  #admin-page .admin-category-panel:not(.hidden) .item-list,
  #settings-page .settings-category-panel:not(.hidden) .item-list {
    display:grid!important;
    grid-template-columns:minmax(0,1fr)!important;
    gap:10px!important;
    width:100%!important;
  }
  #admin-page .admin-category-panel:not(.hidden) .item-row,
  #settings-page .settings-category-panel:not(.hidden) .item-row {
    position:relative!important;
    display:flex!important;
    flex-wrap:wrap!important;
    align-items:flex-start!important;
    gap:10px!important;
    width:100%!important;
    min-width:0!important;
    margin:0!important;
    padding:12px!important;
    border:1px solid var(--line)!important;
    border-radius:12px!important;
    overflow-wrap:anywhere!important;
  }
}
"""

# Large ZIP exports stream directly into Android MediaStore in small base64 chunks.
# This avoids a 45 MB cap and does not hold a second full base64 copy in memory.
download_start = app.find("function downloadBlob(blob,filename){")
download_end = app.find("function csvCell(value)", download_start)
if download_start < 0 or download_end < 0:
    raise SystemExit("downloadBlob function boundaries not found")
download_fn = r"""function downloadBlob(blob,filename){
 const fallback=()=>{const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=filename;a.style.display='none';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),30000)};
 const mime=blob?.type||'application/octet-stream';
 if(window.WalletNative?.beginBlobSave&&blob?.size>45*1024*1024){
  (async()=>{
   if(!window.WalletNative.beginBlobSave(filename,mime))throw new Error('Android could not create the export file.');
   const chunkSize=192*1024;
   for(let offset=0;offset<blob.size;offset+=chunkSize){
    const bytes=new Uint8Array(await blob.slice(offset,offset+chunkSize).arrayBuffer());
    let binary='';for(let i=0;i<bytes.length;i++)binary+=String.fromCharCode(bytes[i]);
    if(!window.WalletNative.appendBlobChunk(btoa(binary)))throw new Error('Android stopped while writing the export.');
   }
   if(!window.WalletNative.finishBlobSave())throw new Error('Android could not finish saving the export.');
   walletActionNotice('Complete data ZIP saved to Downloads / My Personal Wallet.');
  })().catch(e=>{try{window.WalletNative?.cancelBlobSave?.()}catch{}walletActionNotice('Large export could not be saved: '+(e.message||'Unknown error'),true)});
  return;
 }
 if(window.WalletNative?.saveBlob&&blob?.size<=45*1024*1024){
  const reader=new FileReader();
  reader.onload=()=>{const raw=String(reader.result||''),comma=raw.indexOf(',');let saved=false;try{if(comma>=0)saved=!!window.WalletNative.saveBlob(raw.slice(comma+1),filename,mime)}catch(e){console.warn('Native file save failed',e)}if(!saved)fallback()};
  reader.onerror=fallback;reader.readAsDataURL(blob);return;
 }
 fallback();
}
"""
app = app[:download_start] + download_fn + app[download_end:]

kt = kt_path.read_text(encoding="utf-8")
stream_methods = r"""
        private var pendingBlobUri: Uri? = null
        private var pendingBlobStream: java.io.OutputStream? = null

        @JavascriptInterface
        @Synchronized
        fun beginBlobSave(filename: String, mimeType: String): Boolean {
            if (Build.VERSION.SDK_INT < Build.VERSION_CODES.Q) return false
            cancelBlobSave()
            return try {
                val safeName = filename.substringAfterLast('/').substringAfterLast('\\')
                    .replace(Regex("[^A-Za-z0-9._-]"), "_").take(140).ifBlank { "wallet-export.zip" }
                val type = mimeType.takeIf { it.contains('/') && !it.endsWith("/*") } ?: "application/octet-stream"
                val directory = when {
                    type.startsWith("image/") -> Environment.DIRECTORY_PICTURES
                    type.startsWith("video/") -> Environment.DIRECTORY_MOVIES
                    type.startsWith("audio/") -> Environment.DIRECTORY_MUSIC
                    else -> Environment.DIRECTORY_DOWNLOADS
                }
                val collection = when {
                    type.startsWith("image/") -> MediaStore.Images.Media.EXTERNAL_CONTENT_URI
                    type.startsWith("video/") -> MediaStore.Video.Media.EXTERNAL_CONTENT_URI
                    type.startsWith("audio/") -> MediaStore.Audio.Media.EXTERNAL_CONTENT_URI
                    else -> MediaStore.Downloads.EXTERNAL_CONTENT_URI
                }
                val values = ContentValues().apply {
                    put(MediaStore.MediaColumns.DISPLAY_NAME, safeName)
                    put(MediaStore.MediaColumns.MIME_TYPE, type)
                    put(MediaStore.MediaColumns.RELATIVE_PATH, directory + "/My Personal Wallet")
                    put(MediaStore.MediaColumns.IS_PENDING, 1)
                }
                val uri = contentResolver.insert(collection, values) ?: return false
                pendingBlobUri = uri
                pendingBlobStream = contentResolver.openOutputStream(uri) ?: throw IllegalStateException("Could not open the export destination.")
                true
            } catch (_: Exception) {
                cancelBlobSave()
                false
            }
        }

        @JavascriptInterface
        @Synchronized
        fun appendBlobChunk(base64Chunk: String): Boolean {
            if (base64Chunk.length > 400000) return false
            return try {
                val stream = pendingBlobStream ?: return false
                stream.write(Base64.decode(base64Chunk, Base64.DEFAULT))
                true
            } catch (_: Exception) { false }
        }

        @JavascriptInterface
        @Synchronized
        fun finishBlobSave(): Boolean {
            val uri = pendingBlobUri ?: return false
            return try {
                val stream = pendingBlobStream ?: throw IllegalStateException("Export stream is unavailable.")
                stream.flush()
                stream.close()
                pendingBlobStream = null
                val complete = ContentValues().apply { put(MediaStore.MediaColumns.IS_PENDING, 0) }
                contentResolver.update(uri, complete, null, null)
                pendingBlobUri = null
                true
            } catch (_: Exception) {
                cancelBlobSave()
                false
            }
        }

        @JavascriptInterface
        @Synchronized
        fun cancelBlobSave() {
            try { pendingBlobStream?.close() } catch (_: Exception) {}
            pendingBlobStream = null
            pendingBlobUri?.let { try { contentResolver.delete(it, null, null) } catch (_: Exception) {} }
            pendingBlobUri = null
        }

"""
if "fun beginBlobSave(" not in kt:
    anchor = "        @JavascriptInterface\n        fun saveBlob(base64Data: String"
    if kt.count(anchor) != 1:
        raise SystemExit("Native saveBlob insertion point not found")
    kt = kt.replace(anchor, stream_methods + anchor, 1)

kt_path.write_text(kt, encoding="utf-8")

app_path.write_text(app, encoding="utf-8")
html_path.write_text(html, encoding="utf-8")

# Keep each Admin/Settings category as a true separate page. The source contains
# broad legacy display:block !important rules; these scoped rules deliberately
# outrank them and preserve the .hidden state used by the navigation handlers.
css += r"""

/* ADMIN + APP SETTINGS: separated navigation and single-category detail pages */
@media (max-width:760px) {
  #admin-page .admin-category-panels.hidden,
  #settings-page .settings-category-panels.hidden {
    display:none!important;
    visibility:hidden!important;
  }
  #admin-page .admin-category-panel.hidden,
  #admin-page .admin-category-panels .admin-category-panel.hidden,
  #settings-page .settings-category-panel.hidden,
  #settings-page .settings-category-panels .settings-category-panel.hidden {
    display:none!important;
    visibility:hidden!important;
    position:absolute!important;
    pointer-events:none!important;
  }
  #admin-page .admin-category-panel:not(.hidden),
  #settings-page .settings-category-panel:not(.hidden) {
    display:block!important;
    visibility:visible!important;
    position:relative!important;
    pointer-events:auto!important;
  }
  #admin-page .admin-category-list {
    display:grid!important;
    grid-template-columns:repeat(2,minmax(0,1fr))!important;
    align-items:stretch!important;
    gap:12px!important;
    margin:14px 0 20px!important;
  }
  #admin-page .admin-category {
    display:flex!important;
    align-items:center!important;
    justify-content:flex-start!important;
    gap:10px!important;
    min-width:0!important;
    min-height:68px!important;
    height:auto!important;
    margin:0!important;
    padding:11px!important;
    border:1px solid var(--line)!important;
    border-radius:14px!important;
    position:relative!important;
    overflow:hidden!important;
  }
  #admin-page .admin-category-copy {display:grid!important;gap:4px!important;min-width:0!important;flex:1 1 auto!important}
  #admin-page .admin-category-copy b {display:block!important;line-height:1.2!important;overflow-wrap:anywhere!important}
  #admin-page .admin-category-copy small {display:block!important;line-height:1.25!important;overflow-wrap:anywhere!important}
  #admin-page .admin-category-arrow {flex:0 0 auto!important}
  #admin-page .admin-category-panels:not(.hidden) {
    display:block!important;
    width:100%!important;
    min-width:0!important;
    height:auto!important;
    min-height:0!important;
    margin:0!important;
    padding:0!important;
    overflow:visible!important;
  }
  #admin-page .admin-category-panel:not(.hidden) {
    display:block!important;
    width:100%!important;
    min-width:0!important;
    height:auto!important;
    min-height:0!important;
    margin:0 0 18px!important;
    padding:0!important;
    clear:both!important;
    overflow:visible!important;
  }
  #admin-page .admin-category-panel:not(.hidden) > .admin-category-back {
    display:inline-flex!important;
    position:relative!important;
    margin:0 0 12px!important;
  }
  #admin-page .admin-category-panel:not(.hidden) > .content-card {
    display:block!important;
    position:relative!important;
    width:100%!important;
    min-width:0!important;
    height:auto!important;
    min-height:0!important;
    max-height:none!important;
    margin:0!important;
    padding:14px!important;
    border:1px solid var(--line)!important;
    border-radius:16px!important;
    overflow:visible!important;
    box-sizing:border-box!important;
  }
  #admin-page .admin-category-panel:not(.hidden) .admin-users-heading {
    display:flex!important;
    flex-direction:column!important;
    align-items:stretch!important;
    gap:12px!important;
    width:100%!important;
    margin:0 0 14px!important;
    padding:0 0 12px!important;
    border-bottom:1px solid var(--line)!important;
  }
  #admin-page .admin-category-panel:not(.hidden) .admin-users-heading > div:first-child {
    display:block!important;
    position:relative!important;
    width:100%!important;
    margin:0!important;
  }
  #admin-page .admin-category-panel:not(.hidden) .admin-users-heading h2 {
    display:block!important;
    margin:4px 0 0!important;
    line-height:1.2!important;
    overflow-wrap:anywhere!important;
  }
  #admin-page .admin-category-panel:not(.hidden) .admin-users-tools {
    display:grid!important;
    grid-template-columns:repeat(2,minmax(0,1fr))!important;
    align-items:stretch!important;
    gap:9px!important;
    width:100%!important;
    margin:0!important;
  }
  #admin-page .admin-category-panel:not(.hidden) .admin-users-tools input {
    display:block!important;
    grid-column:1/-1!important;
    width:100%!important;
    min-width:0!important;
    max-width:none!important;
    margin:0!important;
  }
  #admin-page .admin-category-panel:not(.hidden) .admin-users-tools button {
    display:block!important;
    width:100%!important;
    min-width:0!important;
    min-height:40px!important;
    margin:0!important;
    white-space:normal!important;
  }
  #admin-page .admin-category-panel:not(.hidden) #admin-users.item-list {
    display:grid!important;
    grid-template-columns:minmax(0,1fr)!important;
    align-items:stretch!important;
    gap:12px!important;
    width:100%!important;
    min-width:0!important;
    margin:0!important;
    padding:0!important;
    overflow:visible!important;
  }
  #admin-page .admin-category-panel:not(.hidden) #admin-users .admin-user-row {
    display:grid!important;
    grid-template-columns:minmax(0,1fr)!important;
    align-items:start!important;
    gap:12px!important;
    width:100%!important;
    min-width:0!important;
    margin:0!important;
    padding:13px!important;
    border:1px solid var(--line)!important;
    border-radius:13px!important;
    background:var(--panel2)!important;
    position:relative!important;
    box-sizing:border-box!important;
  }
  #admin-page .admin-category-panel:not(.hidden) #admin-users .report-details {
    display:grid!important;
    grid-template-columns:minmax(0,1fr)!important;
    gap:6px!important;
    width:100%!important;
    min-width:0!important;
    margin:0!important;
    overflow-wrap:anywhere!important;
  }
  #admin-page .admin-category-panel:not(.hidden) #admin-users .report-details strong {
    display:block!important;
    line-height:1.3!important;
    overflow-wrap:anywhere!important;
  }
  #admin-page .admin-category-panel:not(.hidden) #admin-users .report-details p {
    display:block!important;
    margin:0!important;
    line-height:1.35!important;
    overflow-wrap:anywhere!important;
  }
  #admin-page .admin-category-panel:not(.hidden) #admin-users .admin-user-actions {
    display:grid!important;
    grid-template-columns:repeat(2,minmax(0,1fr))!important;
    gap:9px!important;
    width:100%!important;
    margin:0!important;
  }
  #admin-page .admin-category-panel:not(.hidden) #admin-users .admin-user-actions button {
    display:block!important;
    width:100%!important;
    min-width:0!important;
    min-height:40px!important;
    margin:0!important;
    white-space:normal!important;
  }
  #admin-page .admin-category-panel:not(.hidden) .admin-pagination {
    display:flex!important;
    align-items:center!important;
    justify-content:space-between!important;
    gap:10px!important;
    width:100%!important;
    margin:14px 0!important;
    padding:10px 0!important;
    border-top:1px solid var(--line)!important;
  }
  #admin-page .admin-category-panel:not(.hidden) .notice,
  #admin-page .admin-category-panel:not(.hidden) .message {
    display:block!important;
    position:relative!important;
    width:100%!important;
    margin:12px 0 0!important;
    line-height:1.45!important;
    overflow-wrap:anywhere!important;
  }

  #settings-page .settings-category-list {
    display:grid!important;
    grid-template-columns:minmax(0,1fr)!important;
    align-content:start!important;
    gap:11px!important;
    width:100%!important;
    margin:12px 0!important;
    padding:2px!important;
  }
  #settings-page .settings-category {
    display:flex!important;
    position:relative!important;
    align-items:center!important;
    gap:12px!important;
    width:100%!important;
    min-width:0!important;
    min-height:64px!important;
    height:auto!important;
    margin:0!important;
    padding:12px!important;
    border:1px solid var(--line)!important;
    border-radius:14px!important;
    box-sizing:border-box!important;
  }
  #settings-page .settings-category-copy,
  #settings-page .settings-category > span:nth-child(2) {
    display:block!important;
    min-width:0!important;
    flex:1 1 auto!important;
  }
  #settings-page .settings-category b,
  #settings-page .settings-category small {
    display:block!important;
    line-height:1.3!important;
    overflow-wrap:anywhere!important;
  }
  #settings-page .settings-category small {margin-top:4px!important}
  #settings-page .settings-category-panels:not(.hidden) {
    display:block!important;
    width:100%!important;
    min-width:0!important;
    height:auto!important;
    min-height:0!important;
    overflow:visible!important;
  }
  #settings-page .settings-category-panel:not(.hidden) {
    display:block!important;
    position:relative!important;
    width:100%!important;
    min-width:0!important;
    height:auto!important;
    min-height:0!important;
    max-height:none!important;
    margin:0!important;
    padding:14px!important;
    border:1px solid var(--line)!important;
    border-radius:16px!important;
    box-sizing:border-box!important;
    overflow:visible!important;
  }
  #settings-page .settings-category-panel:not(.hidden) > .settings-back {
    display:inline-flex!important;
    position:relative!important;
    margin:0 0 14px!important;
  }
  #settings-page .settings-category-panel:not(.hidden) > h3 {
    display:block!important;
    position:relative!important;
    margin:16px 0 10px!important;
    padding:0 0 9px!important;
    border-bottom:1px solid var(--line)!important;
    line-height:1.3!important;
  }
  #settings-page .settings-category-panel:not(.hidden) > form,
  #settings-page .settings-category-panel:not(.hidden) > .backup-tools,
  #settings-page .settings-category-panel:not(.hidden) > p,
  #settings-page .settings-category-panel:not(.hidden) > button,
  #settings-page .settings-category-panel:not(.hidden) > hr {
    position:relative!important;
    width:100%!important;
    margin:12px 0!important;
    box-sizing:border-box!important;
  }
  #settings-page .settings-category-panel:not(.hidden) .profile-form {
    display:grid!important;
    grid-template-columns:minmax(0,1fr)!important;
    gap:12px!important;
    margin:12px 0!important;
  }
  #settings-page .settings-category-panel:not(.hidden) .profile-form label {
    display:grid!important;
    gap:6px!important;
    margin:0!important;
  }
  #settings-page .settings-category-panel:not(.hidden) .backup-tools {
    display:grid!important;
    grid-template-columns:minmax(0,1fr)!important;
    gap:10px!important;
    padding:13px!important;
    margin:14px 0!important;
    border:1px solid var(--line)!important;
    border-radius:13px!important;
  }
  #settings-page .settings-category-panel:not(.hidden) .backup-tools > * {
    position:relative!important;
    width:100%!important;
    margin:0!important;
  }
  #settings-page .settings-category-panel:not(.hidden) .activity-tools {
    display:flex!important;
    flex-wrap:wrap!important;
    gap:9px!important;
    margin:8px 0!important;
  }
  #settings-page .settings-category-panel:not(.hidden) .item-list {
    display:grid!important;
    grid-template-columns:minmax(0,1fr)!important;
    gap:10px!important;
    margin:10px 0!important;
  }

  /* Admin account detail sheet: readable summary and separated folder sections. */
  #admin-account-view:not(.hidden) {
    display:grid!important;
    position:fixed!important;
    inset:0!important;
    z-index:120!important;
    width:100vw!important;
    height:100dvh!important;
    padding:0!important;
    overflow-x:hidden!important;
    overflow-y:auto!important;
    background:var(--bg)!important;
    place-items:start center!important;
  }
  #admin-account-view .account-sheet-card {
    display:grid!important;
    grid-template-columns:minmax(0,1fr)!important;
    align-content:start!important;
    gap:13px!important;
    width:100%!important;
    min-width:0!important;
    min-height:100dvh!important;
    margin:0!important;
    padding:12px 14px calc(28px + env(safe-area-inset-bottom,0px))!important;
    box-sizing:border-box!important;
  }
  #admin-account-view .account-sheet-head {
    display:flex!important;
    position:sticky!important;
    top:0!important;
    align-items:center!important;
    justify-content:space-between!important;
    gap:12px!important;
    width:100%!important;
    margin:0!important;
    padding:10px 0!important;
    background:var(--bg)!important;
    border-bottom:1px solid var(--line)!important;
  }
  #admin-account-view .account-summary {
    display:grid!important;
    grid-template-columns:repeat(2,minmax(0,1fr))!important;
    gap:9px!important;
    width:100%!important;
    margin:0!important;
  }
  #admin-account-view .account-summary > div {
    display:grid!important;
    gap:5px!important;
    min-width:0!important;
    padding:10px!important;
    border:1px solid var(--line)!important;
    border-radius:12px!important;
  }
  #admin-account-view .admin-folder-section {
    display:grid!important;
    grid-template-columns:minmax(0,1fr)!important;
    gap:10px!important;
    width:100%!important;
    min-width:0!important;
    margin:0!important;
    padding:13px!important;
    border:1px solid var(--line)!important;
    border-radius:13px!important;
  }
  #admin-account-view .admin-folder-section h3 {
    display:block!important;
    margin:0!important;
    padding:0 0 8px!important;
    border-bottom:1px solid var(--line)!important;
  }
  #admin-account-view .admin-folder-section .item-row {
    display:grid!important;
    grid-template-columns:minmax(0,1fr)!important;
    gap:9px!important;
    width:100%!important;
    min-width:0!important;
    margin:0!important;
    padding:10px!important;
    border:1px solid var(--line)!important;
    border-radius:11px!important;
    box-sizing:border-box!important;
  }
  #admin-account-view .admin-folder-section .row-actions {
    display:flex!important;
    flex-wrap:wrap!important;
    gap:8px!important;
    width:100%!important;
    margin:0!important;
  }
}
@media(max-width:380px) {
  #admin-page .admin-category-list {gap:9px!important}
  #admin-page .admin-category {min-height:64px!important;padding:9px!important}
  #admin-page .admin-category-copy b {font-size:10px!important}
  #admin-page .admin-category-copy small {font-size:8px!important}
  #admin-page .admin-category-panel:not(.hidden) > .content-card,
  #settings-page .settings-category-panel:not(.hidden) {padding:11px!important}
  #admin-page .admin-category-panel:not(.hidden) #admin-users .admin-user-row {padding:10px!important}
}
"""


# The Admin dashboard itself is a fixed, non-scrolling screen. Only an opened
# Admin setting/detail panel may scroll. App Settings keeps its own page scroll.
css += r"""
@media (max-width:760px) {
  #wallet-view > #admin-page:not(.hidden) {
    display:flex!important; position:absolute!important; inset:0!important;
    flex-direction:column!important; width:100%!important; height:100%!important;
    min-height:0!important; max-height:100%!important;
    overflow:hidden!important; overscroll-behavior:none!important;
    padding:10px 10px calc(78px + env(safe-area-inset-bottom,0px))!important;
    box-sizing:border-box!important;
  }
  #wallet-view > #settings-page:not(.hidden) {
    display:block!important; position:absolute!important; inset:0!important;
    width:100%!important; height:100%!important; min-height:0!important;
    max-height:100%!important; overflow-x:hidden!important; overflow-y:auto!important;
    overscroll-behavior:contain!important; -webkit-overflow-scrolling:touch!important;
    padding:12px 10px calc(100px + env(safe-area-inset-bottom,0px))!important;
    box-sizing:border-box!important;
  }

  /* Admin dashboard/list: fit in the viewport and never create page scrolling. */
  #admin-page > * {flex-shrink:0!important;min-width:0!important}
  #admin-page .admin-category-list {
    display:grid!important; grid-template-columns:repeat(2,minmax(0,1fr))!important;
    gap:8px!important; margin:9px 0 0!important; padding:0!important;
    flex:0 0 auto!important; max-height:none!important; overflow:hidden!important;
  }
  #admin-page .admin-category {
    min-height:54px!important; padding:8px!important; gap:7px!important;
  }
  #admin-page .admin-category-copy b {font-size:11px!important;line-height:1.15!important}
  #admin-page .admin-category-copy small {font-size:9px!important;line-height:1.15!important}

  /* Category container takes remaining space; only the selected detail scrolls. */
  #admin-page .admin-category-panels:not(.hidden) {
    display:block!important; position:relative!important; flex:1 1 0%!important;
    width:100%!important; min-width:0!important; min-height:0!important;
    height:0!important; max-height:none!important; overflow:hidden!important;
  }
  #admin-page .admin-category-panel:not(.hidden) {
    display:block!important; position:absolute!important; inset:0!important;
    width:100%!important; min-width:0!important; height:100%!important;
    min-height:0!important; max-height:100%!important;
    margin:0!important; padding:0 0 6px!important; overflow-x:hidden!important;
    overflow-y:auto!important; overscroll-behavior:contain!important;
    -webkit-overflow-scrolling:touch!important; box-sizing:border-box!important;
  }
  #admin-page .admin-category-panel:not(.hidden) > .content-card {
    display:block!important; position:relative!important; width:100%!important;
    min-width:0!important; height:auto!important; min-height:0!important;
    max-height:none!important; margin:0!important; overflow:visible!important;
    box-sizing:border-box!important;
  }
  #admin-page .admin-category-panel:not(.hidden) > .admin-category-back {
    position:sticky!important; top:0!important; z-index:5!important;
    background:var(--bg)!important; padding:8px 0!important;
  }

  /* App Settings remains scrollable; each selected setting is vertically ordered. */
  #settings-page .settings-category-panels:not(.hidden),
  #settings-page .settings-category-panel:not(.hidden) {
    display:block!important; height:auto!important; min-height:0!important;
    max-height:none!important; overflow:visible!important;
  }
  #settings-page .settings-category-panel:not(.hidden) > .content-card {
    height:auto!important; min-height:0!important; max-height:none!important;
    overflow:visible!important;
  }
  #admin-page .admin-category-panel:not(.hidden) #admin-users,
  #admin-page .admin-category-panel:not(.hidden) .admin-pagination,
  #admin-page .admin-category-panel:not(.hidden) .wallet-support-entry,
  #settings-page .settings-category-panel:not(.hidden) .wallet-support-entry {
    flex-shrink:0!important;
  }
}
"""

css_path.write_text(css, encoding="utf-8")
print("Applied requested folder, Home, Admin/Settings, account-delete and complete-export fixes.")
