#!/usr/bin/env python3
from pathlib import Path
import sys

root=Path(sys.argv[1]).resolve()
app=root/'app.js'
if not app.is_file():
    raise SystemExit('Wallet app.js missing')
s=app.read_text(encoding='utf-8')

# Restore the exact ZIP layout emitted by createWalletBackup().
start=s.find('async function restoreWalletBackup(file){')
end=s.find("\n$('wallet-backup-btn')", start)
if start < 0 or end < 0:
    raise SystemExit('Backup restore function anchors not found')
restore = r'''
async function restoreWalletBackup(file){
 if(!client||!currentUser||!file)return;
 if(!window.JSZip)return say('backup-message','Backup library could not load. Connect to the internet and try again.');
 if(!await walletActionDialog({title:'Restore wallet backup',message:'Data from this ZIP will be added to your current account. Existing files will not be overwritten.',confirmLabel:'Restore'}))return;
 say('backup-message','Checking backup ZIP…');
 try{
  const zip=await JSZip.loadAsync(file),manifestEntry=zip.file('backup-manifest.json');
  if(!manifestEntry)throw new Error('This ZIP does not contain a valid My Personal Wallet backup manifest.');
  const manifest=JSON.parse(await manifestEntry.async('string'));
  if(!String(manifest.format||'').includes('My Personal Wallet'))throw new Error('Unsupported backup format.');
  const uid=currentUser.id;
  let contactsAdded=0,filesRestored=0,filesSkipped=0,activityAdded=0,reportsAdded=0;
  const contactEntry=zip.file('account/contacts.json')||zip.file('contacts.json');
  if(contactEntry){
   const contacts=JSON.parse(await contactEntry.async('string'));
   if(!Array.isArray(contacts))throw new Error('Contacts backup data is invalid.');
   const {data:existing,error:existingError}=await client.from('contacts').select('contact_name,phone').eq('user_id',uid);
   if(existingError)throw new Error('Could not check existing contacts: '+existingError.message);
   const keys=new Set((existing||[]).map(c=>String(c.contact_name||'').trim().toLowerCase()+'|'+String(c.phone||'').trim()));
   const rows=contacts.filter(c=>c.contact_name).map(c=>({user_id:uid,contact_name:String(c.contact_name).slice(0,120),phone:String(c.phone||'').slice(0,32)})).filter(c=>{const k=c.contact_name.trim().toLowerCase()+'|'+c.phone;if(keys.has(k))return false;keys.add(k);return true});
   for(let i=0;i<rows.length;i+=100){const {error}=await client.from('contacts').insert(rows.slice(i,i+100));if(error)throw new Error('Contacts restore failed: '+error.message);contactsAdded+=Math.min(100,rows.length-i)}
  }
  let sourceUid=uid;
  const profileEntry=zip.file('account/profile.json');
  if(profileEntry){
   const profile=JSON.parse(await profileEntry.async('string'));
   if(typeof profile.user_id==='string'&&profile.user_id)sourceUid=profile.user_id;
   const metadata=profile.account_metadata||{},updates={...(currentUser.user_metadata||{})};
   if(metadata.display_name)updates.display_name=String(metadata.display_name).slice(0,120);
   if(metadata.mobile_number)updates.mobile_number=String(metadata.mobile_number).slice(0,32);
   if(Object.keys(updates).length){const {data,error}=await client.auth.updateUser({data:updates});if(error)throw new Error('Profile restore failed: '+error.message);if(data?.user)currentUser=data.user}
   if(profile.appearance?.theme){try{localStorage.setItem('mpw-theme',String(profile.appearance.theme))}catch{}}
  }
  const mappings=[
   ['storage/Recycle Bin/Photos/','trash/photos'],['storage/Recycle Bin/Videos/','trash/videos'],
   ['storage/Recycle Bin/Documents/','trash/documents'],['storage/Recycle Bin/Audio/','trash/audio'],
   ['storage/Photos/','photos'],['storage/Videos/','videos'],['storage/Documents/','documents'],
   ['storage/Audio/','audio'],['storage/Profile/','profile'],
   ['trash/photos/','trash/photos'],['trash/videos/','trash/videos'],
   ['trash/documents/','trash/documents'],['trash/audio/','trash/audio'],
   ['photos/','photos'],['videos/','videos'],['documents/','documents'],['audio/','audio'],['profile/','profile']
  ];
  const jobs=[];
  for(const entry of Object.values(zip.files)){
   if(entry.dir)continue;
   const match=mappings.find(m=>entry.name.startsWith(m[0]));
   if(!match)continue;
   const filename=entry.name.slice(match[0].length);
   if(!filename||filename.split('/').some(part=>!part||part==='.'||part==='..')){filesSkipped++;continue}
   jobs.push({entry,folder:match[1],filename});
  }
  let cursor=0;
  async function restoreWorker(){
   while(cursor<jobs.length){
    const job=jobs[cursor++],blob=await job.entry.async('blob');
    if(!blob.size){filesSkipped++;continue}
    if(blob.size>50*1024*1024){filesSkipped++;continue}
    const path=uid+'/'+job.folder+'/'+job.filename;
    let reserved=false;
    try{
     const {error:reserveError}=await client.rpc('wallet_reserve_storage_upload',{p_object_name:path,p_expected_size:blob.size});
     if(reserveError){if(/already exists/i.test(reserveError.message)){filesSkipped++;continue}throw new Error('Storage quota/reservation failed: '+reserveError.message)}
     reserved=true;
     const {error}=await client.storage.from('wallet-files').upload(path,blob,{upsert:false,contentType:blob.type||'application/octet-stream'});
     if(error){if(/already exists/i.test(error.message)){filesSkipped++;await client.rpc('wallet_release_storage_upload',{p_object_name:path});reserved=false;continue}throw error}
     reserved=false;filesRestored++;
     say('backup-message','Restoring files… '+filesRestored+' of '+jobs.length);
    }catch(e){if(reserved){try{await client.rpc('wallet_release_storage_upload',{p_object_name:path})}catch{}}throw new Error('Could not restore '+job.filename+': '+(e.message||'upload failed'))}
   }
  }
  await Promise.all(Array.from({length:Math.min(3,jobs.length)},()=>restoreWorker()));
  const activityEntry=zip.file('account/activity.json');
  if(activityEntry){
   const activity=JSON.parse(await activityEntry.async('string'));
   if(Array.isArray(activity)&&activity.length){
    const rows=activity.filter(a=>a.action).map(a=>({user_id:uid,action:String(a.action).slice(0,80),details:a.details&&typeof a.details==='object'?a.details:{},created_at:a.created_at||new Date().toISOString()}));
    for(let i=0;i<rows.length;i+=100){const {error}=await client.from('wallet_activity_log').insert(rows.slice(i,i+100));if(error)break;activityAdded+=Math.min(100,rows.length-i)}
   }
  }
  const reportsEntry=zip.file('account/my-reports.json');
  if(reportsEntry){
   const reports=JSON.parse(await reportsEntry.async('string'));
   if(Array.isArray(reports)&&reports.length){
    const {data:existingReports,error:existingReportsError}=await client.from('wallet_reports').select('object_path,category,reason').eq('reporter_id',uid);
    if(existingReportsError)throw new Error('Could not check existing reports: '+existingReportsError.message);
    const reportKeys=new Set((existingReports||[]).map(r=>String(r.object_path||'')+'|'+String(r.category||'')+'|'+String(r.reason||'')));
    const rows=reports.map(r=>{
     const oldPath=String(r.object_path||'');
     const objectPath=oldPath.startsWith(sourceUid+'/')?uid+oldPath.slice(sourceUid.length):(oldPath.startsWith(uid+'/')?oldPath:'');
     return {reporter_id:uid,object_path:objectPath,category:String(r.category||''),reason:String(r.reason||'').slice(0,500),status:['open','dismissed','removed'].includes(r.status)?r.status:'open',created_at:r.created_at||new Date().toISOString()};
    }).filter(r=>{
     if(!r.object_path||!['photos','videos','documents','audio'].includes(r.category)||!r.reason.trim())return false;
     const k=r.object_path+'|'+r.category+'|'+r.reason;if(reportKeys.has(k))return false;reportKeys.add(k);return true;
    });
    for(let i=0;i<rows.length;i+=100){const {error}=await client.from('wallet_reports').insert(rows.slice(i,i+100));if(error)throw new Error('Reports restore failed: '+error.message);reportsAdded+=Math.min(100,rows.length-i)}
   }
  }
  await refreshStorage();
  logWalletActivity('backup_restored',{files:filesRestored,contacts:contactsAdded,reports:reportsAdded});
  say('backup-message','Restore complete: '+filesRestored+' files, '+contactsAdded+' contacts, '+reportsAdded+' reports, '+filesSkipped+' skipped, '+activityAdded+' activity records imported. Existing files were kept.');
 }catch(e){say('backup-message','Restore failed: '+(e.message||'Invalid or incomplete backup ZIP'))}
}
'''
s=s[:start]+restore+s[end:]

# Improve multi-file uploads using a small bounded pool while retaining quota reservations and retries.
start=s.find('async function uploadSelectedFiles(files){')
end=s.find("\n$('file-input')", start)
if start < 0 or end < 0:
    raise SystemExit('Upload function anchors not found')
upload = r'''
async function uploadSelectedFiles(files){
 if(!client||!currentUser||!files?.length)return;
 const uid=currentUser.id,folder=activeFolder,total=files.length;
 let done=0,failed=[],cursor=0;
 $('upload-message')?.classList.add('is-loading');
 async function worker(){
  while(cursor<total){
   const i=cursor++,f=files[i];
   if(f.size>50*1024*1024){failed.push(f.name+': exceeds 50 MB');continue}
   if(f.size<=0){failed.push(f.name+': empty file');continue}
   const safe=f.name.replace(/[^a-zA-Z0-9._-]/g,'_');
   const path=uid+'/'+folder+'/'+Date.now()+'-'+i+'-'+safe;
   let reserved=false,uploaded=false,lastError=null;
   try{
    say('upload-message','Uploading… '+done+' of '+total+' complete');
    const {error:reserveError}=await client.rpc('wallet_reserve_storage_upload',{p_object_name:path,p_expected_size:f.size});
    if(reserveError)throw new Error('Storage reservation failed: '+reserveError.message);
    reserved=true;
    for(let attempt=1;attempt<=3&&!uploaded;attempt++){
     const {error}=await client.storage.from('wallet-files').upload(path,f,{upsert:false,contentType:f.type||'application/octet-stream'});
     if(!error){uploaded=true;break}
     lastError=error;
     try{const {data:existing,error:listError}=await client.storage.from('wallet-files').list(uid+'/'+folder,{search:path.split('/').pop(),limit:5});if(!listError&&existing?.some(x=>x.id!==null&&x.name===path.split('/').pop())){uploaded=true;break}}catch{}
     if(attempt<3)await new Promise(resolve=>setTimeout(resolve,700*attempt));
    }
    if(!uploaded)throw new Error('Upload failed after 3 attempts: '+(lastError?.message||'Network or storage error'));
    reserved=false;done++;logWalletActivity('file_uploaded',{folder,name:f.name,size:f.size});
   }catch(e){
    if(reserved){try{await client.rpc('wallet_release_storage_upload',{p_object_name:path})}catch(cleanupError){console.warn('Upload reservation cleanup failed',cleanupError)}}
    failed.push(f.name+': '+(e.message||'Unknown error'));
   }
  }
 }
 await Promise.all(Array.from({length:Math.min(3,total)},()=>worker()));
 $('upload-message')?.classList.remove('is-loading');
 say('upload-message',done+' of '+total+' file(s) uploaded.'+(failed.length?' Errors: '+failed.join(' | '):''));
 filePage=1;await loadFiles();await refreshStorage();
}
'''
s=s[:start]+upload+s[end:]
app.write_text(s,encoding='utf-8')
print('Applied ZIP restore compatibility and bounded-concurrency uploads.')
