#!/usr/bin/env python3
from pathlib import Path
import re, sys

root = Path(sys.argv[1]).resolve()
app = root / "app.js"
css = root / "style.css"
if not app.is_file() or not css.is_file():
    raise SystemExit("Wallet JS/CSS source missing")
s = app.read_text()

render = """async function renderFilesPage(){
 const list=$('files-list');if(!list||!currentUser||activeFolder==='contacts')return;
 const token=++filesRenderToken,folder=activeFolder,q=($('file-search')?.value||'').trim().toLowerCase();
 const all=loadedFiles.filter(f=>!q||f.name.toLowerCase().includes(q));
 const pageSize=16,pages=Math.max(1,Math.ceil(all.length/pageSize));
 filePage=Math.min(Math.max(1,filePage),pages);
 say('folder-file-count',all.length+' item'+(all.length===1?'':'s'));
 say('files-page-number',`Page ${filePage} of ${pages}`);
 if($('files-prev'))$('files-prev').disabled=filePage<=1;
 if($('files-next'))$('files-next').disabled=filePage>=pages;
 list.classList.add('gallery-items');list.replaceChildren();list.onscroll=null;
 if(!all.length){empty(list,q?'No matching files in this folder.':'No files yet. Tap ＋ to add some.');return}
 const batch=all.slice((filePage-1)*pageSize,filePage*pageSize);
 try{
  const rows=await Promise.all(batch.map(async f=>{
   const path=currentUser.id+'/'+folder+'/'+f.name;
   const {data:signed,error}=await client.storage.from('wallet-files').createSignedUrl(path,600);
   return {f,path,url:error?null:signed?.signedUrl};
  }));
  if(token!==filesRenderToken||folder!==activeFolder)return;
  rows.forEach(({f,path,url})=>list.append(buildFileRow(folder,f,path,url)));
 }catch(e){
  if(token===filesRenderToken)empty(list,'Could not load files: '+(e.message||'Please try again.'));
 }
}
"""
s,n=re.subn(r"async function renderFilesPage\(\)\{.*?(?=function buildFileRow\()",render,s,count=1,flags=re.S)
if n!=1: raise SystemExit("Could not replace gallery pagination renderer")

upload = """async function uploadSelectedFiles(files){
 if(!client||!currentUser||!files?.length)return;
 let done=0,failed=[];const total=files.length;
 for(let i=0;i<total;i++){
  const f=files[i];
  if(f.size>50*1024*1024){failed.push(`${f.name}: exceeds 50 MB`);continue}
  if(f.size<=0){failed.push(`${f.name}: empty file`);continue}
  const safe=f.name.replace(/[^a-zA-Z0-9._-]/g,'_');
  const path=`${currentUser.id}/${activeFolder}/${Date.now()}-${i}-${safe}`;
  let reserved=false;
  try{
   say('upload-message',`Uploading ${done+1} of ${total}: ${f.name}`);
   const {error:reserveError}=await client.rpc('wallet_reserve_storage_upload',{p_object_name:path,p_expected_size:f.size});
   if(reserveError)throw new Error('Storage reservation failed: '+reserveError.message);
   reserved=true;
   const {error}=await client.storage.from('wallet-files').upload(path,f,{upsert:false,contentType:f.type||'application/octet-stream'});
   if(error)throw new Error('Upload failed: '+error.message+(error.statusCode?' ('+error.statusCode+')':''));
   done++;reserved=false;logWalletActivity('file_uploaded',{folder:activeFolder,name:f.name,size:f.size});
  }catch(e){
   if(reserved){try{await client.rpc('wallet_release_storage_upload',{p_object_name:path})}catch(cleanupError){console.warn('Upload reservation cleanup failed',cleanupError)}}
   failed.push(`${f.name}: ${e.message||'Unknown error'}`);
  }
 }
 say('upload-message',`${done} of ${total} file(s) uploaded.${failed.length?' Errors: '+failed.join(' | '):''}`);
 filePage=1;await loadFiles();await refreshStorage();
}
"""
s,n=re.subn(r"async function uploadSelectedFiles\(files\)\{.*?(?=\$\('file-input'\)\.addEventListener)",upload,s,count=1,flags=re.S)
if n!=1: raise SystemExit("Could not replace file upload handler")
old = "$('file-input').addEventListener('change',async e=>{const files=[...(e.target.files||[])];e.target.value='';await uploadSelectedFiles(files)});"
new = "$('file-input').addEventListener('change',async e=>{const files=[...(e.target.files||[])];e.target.value='';if(!files.length){say('upload-message','No file was returned by Android. Reopen ＋ and select a file again.');return}await uploadSelectedFiles(files)});"
if old not in s: raise SystemExit("File picker change handler not found")
s=s.replace(old,new,1)
old = "$('files-prev')?.addEventListener('click',()=>{if(filePage>1){filePage--;renderFilesPage()}});$('files-next')?.addEventListener('click',()=>{filePage++;renderFilesPage()});"
new = "$('files-prev')?.addEventListener('click',()=>{if(filePage>1){filePage--;if($('files-list'))$('files-list').scrollTop=0;renderFilesPage()}});$('files-next')?.addEventListener('click',()=>{filePage++;if($('files-list'))$('files-list').scrollTop=0;renderFilesPage()});"
if old not in s: raise SystemExit("File pagination handlers not found")
s=s.replace(old,new,1)
app.write_text(s)

with css.open("a") as f:
 f.write("""
/* Wallet navigation, folder scrolling and real file pagination. */
@media(max-width:600px){
 #folder-page.gallery-mode #files-area{padding-bottom:92px!important}
 #folder-page.gallery-mode #files-list.gallery-items{flex:1 1 auto!important;height:auto!important;min-height:0!important;max-height:none!important;overflow-y:auto!important;overflow-x:hidden!important;overscroll-behavior:contain!important;-webkit-overflow-scrolling:touch!important}
 #folder-page.gallery-mode #files-area #files-pagination{display:flex!important;position:absolute!important;left:8px!important;right:68px!important;bottom:8px!important;z-index:7!important;flex:none!important;justify-content:space-between!important;align-items:center!important;margin:0!important;padding:4px!important;background:var(--panel)!important;border-radius:10px!important}
 #folder-page.gallery-mode #files-area .upload-status{bottom:50px!important;max-height:34px!important}
 #folder-page.gallery-mode #files-area .folder-add-fab{bottom:8px!important;z-index:8!important}
 #recycle-page #recycle-list{overflow-y:auto!important;overflow-x:hidden!important;min-height:0!important;-webkit-overflow-scrolling:touch!important}
 #admin-page,#settings-page{overflow-y:auto!important;overflow-x:hidden!important;-webkit-overflow-scrolling:touch!important}
 #admin-page .admin-category-panels,#admin-page .admin-category-panel{overflow-y:auto!important;min-height:0!important;-webkit-overflow-scrolling:touch!important}
}
""")
print("Applied scroll, working file pagination, and safer upload error handling.")
