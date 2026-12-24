#!/usr/bin/env python3
from pathlib import Path
import re, sys
root=Path(sys.argv[1]).resolve()
app=root/"app.js"; html=root/"index.html"; css=root/"style.css"
for p in (app,html,css):
    if not p.is_file(): raise SystemExit("Missing gallery source: "+str(p))
s=app.read_text()
m=re.search(r"function showFolder\(folder\)\{.*?\n",s)
if not m: raise SystemExit("showFolder function not found")
show="""function showFolder(folder){
 if(folder==='recycle'){openPage('recycle');return}
 activeFolder=folder;filePage=1;trashMode=false;const galleryMode=folder!=='contacts';
 $('folder-page').classList.toggle('gallery-mode',galleryMode);
 if($('file-search'))$('file-search').classList.toggle('hidden',galleryMode);
 const [title,sub,icon]=folderInfo[folder];$('folder-heading').textContent=title;$('folder-subtitle').textContent=sub.toLowerCase();$('folder-heading-icon').textContent=icon;
 $('contacts-area').classList.toggle('hidden',galleryMode);$('files-area').classList.toggle('hidden',!galleryMode);
 $('file-input').accept=folder==='photos'?'image/*':folder==='videos'?'video/*':folder==='audio'?'audio/*':'';$('file-input').multiple=true;$('file-input').value='';
 openPage('folder');if(folder==='contacts')loadContacts();else loadFiles()
}
"""
s=s[:m.start()]+show+s[m.end():]
a=s.find("async function renderFilesPage(){"); b=s.find("function buildFileRow(",a)
if a<0 or b<0: raise SystemExit("Gallery render functions not found")
render="""async function renderFilesPage(){
 const list=$('files-list');if(!list||!currentUser||activeFolder==='contacts')return;
 const rt=++filesRenderToken,folder=activeFolder,q=($('file-search')?.value||'').trim().toLowerCase();
 const all=loadedFiles.filter(f=>!q||f.name.toLowerCase().includes(q));
 say('folder-file-count',all.length+' item'+(all.length===1?'':'s'));
 list.classList.add('gallery-items');list.replaceChildren();list.onscroll=null;
 if(!all.length){empty(list,q?'No matching files in this folder.':'No files yet. Tap ＋ to add some.');return}
 let nextIndex=0,busy=false,done=false;
 const loadMore=async()=>{
  if(busy||done||rt!==filesRenderToken||folder!==activeFolder)return;
  busy=true;
  const batch=all.slice(nextIndex,nextIndex+24);
  try{
   const rows=await Promise.all(batch.map(async f=>{
    const path=currentUser.id+'/'+folder+'/'+f.name;
    const {data:signed,error}=await client.storage.from('wallet-files').createSignedUrl(path,600);
    return {f,path,url:error?null:signed?.signedUrl};
   }));
   if(rt!==filesRenderToken||folder!==activeFolder)return;
   rows.forEach(({f,path,url})=>list.append(buildFileRow(folder,f,path,url)));
   nextIndex+=batch.length;done=nextIndex>=all.length;
  }catch(e){
   if(rt===filesRenderToken)empty(list,'Could not load files: '+(e.message||'Please try again.'));
   done=true;
  }finally{busy=false}
  // Further batches load only after the user scrolls; never auto-fetch the entire folder.
 };
 list.onscroll=()=>{if(!busy&&!done&&list.scrollTop+list.clientHeight>=list.scrollHeight-260)loadMore()};
 await loadMore();
}
"""
s=s[:a]+render+s[b:]
a=s.find("function buildFileRow("); b=s.find("// ---- Recycle Bin",a)
if a<0 or b<0: raise SystemExit("File row/recycle boundary not found")
row="""function buildFileRow(folder,f,path,url){
 const kind=fileKind(folder,f),row=document.createElement('article');row.className='file-row gallery-file';
 const thumb=document.createElement('button');thumb.type='button';thumb.className='file-thumb';thumb.setAttribute('aria-label','Open '+f.name);thumb.disabled=!url;
 if(url&&kind==='image'){const img=document.createElement('img');img.src=url;img.alt='';img.loading='lazy';img.onerror=()=>{thumb.replaceChildren(Object.assign(document.createElement('span'),{className:'file-glyph',textContent:'IMG'}))};thumb.append(img)}
 else if(url&&kind==='video'){const v=document.createElement('video');v.src=url+'#t=0.1';v.preload='metadata';v.muted=true;v.playsInline=true;thumb.append(v)}
 else{const g=document.createElement('span');g.className='file-glyph';g.textContent=fileGlyph(kind,f.name);thumb.append(g)}
 const context={path,folder,name:f.name,filename:f.name.replace(/^\\d{10,}-\\d+-/,'')};
 thumb.onclick=()=>openPreview(f.name,url,kind,context);
 const meta=document.createElement('div');meta.className='file-meta';const name=document.createElement('strong');name.textContent=context.filename;name.title=context.filename;meta.append(name);
 row.append(thumb,meta);return row
}
"""
s=s[:a]+row+s[b:]
a=s.find("let previewUrl='';"); b=s.find("$('preview-close')?.addEventListener",a)
if a<0 or b<0: raise SystemExit("Preview viewer boundary not found")
preview="""let previewUrl='',previewContext=null;
function openPreview(name,url,kind,context){
 if(!url)return alert('A preview link could not be created for this file. Please try again.');
 previewUrl=url;previewContext=context||null;$('preview-title').textContent=name;
 const body=$('preview-body');body.replaceChildren();let el;
 if(kind==='image'){el=document.createElement('img');el.src=url;el.alt=name}
 else if(kind==='video'){el=document.createElement('video');el.src=url;el.controls=true;el.playsInline=true;el.preload='metadata'}
 else if(kind==='audio'){el=document.createElement('audio');el.src=url;el.controls=true;el.preload='metadata'}
 else{el=document.createElement('p');el.className='preview-note';el.textContent='This file type cannot be shown inside the app. Use Download below.'}
 body.append(el);const foot=$('preview-foot');foot.replaceChildren();
 const action=(icon,label,fn)=>{const b=document.createElement('button');b.type='button';b.className='preview-action';const mark=document.createElement('span');mark.className='preview-action-icon';mark.textContent=icon;const caption=document.createElement('span');caption.className='preview-action-label';caption.textContent=label;b.append(mark,caption);b.onclick=fn;foot.append(b)};
 action('⇩','Download',async()=>{if(!previewContext)return;try{const {data,error}=await client.storage.from('wallet-files').download(previewContext.path);if(error)throw error;downloadBlob(data,previewContext.filename)}catch(e){alert('Download failed: '+(e.message||'Unknown error'))}});
 action('⚠','Report',()=>{if(previewContext)reportFile(previewContext.path,previewContext.folder)});
 action('⌫','Move to Trash',async()=>{if(!previewContext)return;if(!confirm('Move this file to the Recycle Bin?'))return;const c=previewContext;try{const {data,error}=await client.functions.invoke('wallet-file-actions',{body:{action:'move_to_trash',folder:c.folder,name:c.name}});if(error)throw new Error(await functionErrorMessage(error));if(!data?.success||!data?.moved)throw new Error(data?.error||'Server did not confirm the move.');logWalletActivity('file_moved_to_trash',{folder:c.folder,name:c.name});closePreview();await loadFiles();await refreshStorage()}catch(e){alert('Move to Trash failed: '+(e.message||'Unknown error'))}});
 $('preview-overlay').classList.remove('hidden')
}
function closePreview(){const o=$('preview-overlay');if(!o)return;o.classList.add('hidden');$('preview-body').replaceChildren();$('preview-foot').replaceChildren();previewUrl='';previewContext=null}
"""
s=s[:a]+preview+s[b:]
s=s.replace("$('preview-open-tab')?.addEventListener('click',()=>{if(previewUrl)window.open(previewUrl,'_blank','noopener,noreferrer')});","")
app.write_text(s)
h=html.read_text().replace('<button id="preview-open-tab" class="secondary-btn" type="button">Open in browser</button>','')
h,n=re.subn(r'<div class="preview-foot"></div>','<div id="preview-foot" class="preview-foot"></div>',h,count=1)
if n!=1: raise SystemExit("Preview action container was not assigned its required id")
html.write_text(h)
with css.open("a") as f:
 f.write("""
/* Full-screen gallery for all folders except My Contacts. */
#folder-page.gallery-mode{display:flex!important;flex-direction:column!important;gap:0!important;height:calc(100vh - 190px)!important;height:calc(100dvh - 190px)!important;min-height:0!important;max-height:calc(100dvh - 190px)!important;overflow:hidden!important}
#folder-page.gallery-mode>.back-link,#folder-page.gallery-mode>.page-heading{display:none!important}
#folder-page.gallery-mode>#files-area{position:relative!important;display:flex!important;flex:1 1 auto!important;flex-direction:column!important;min-height:0!important;height:100%!important;overflow:hidden!important;padding:0 0 68px!important;margin:0!important}
#folder-page.gallery-mode #files-area .file-tools,#folder-page.gallery-mode #files-area #files-pagination{display:none!important}
#folder-page.gallery-mode #files-list.gallery-items{display:grid!important;grid-template-columns:repeat(2,minmax(0,1fr))!important;grid-auto-flow:row!important;grid-auto-rows:140px!important;gap:8px!important;align-content:start!important;align-items:start!important;flex:0 0 auto!important;min-height:120px!important;height:calc(100vh - 320px)!important;height:calc(100dvh - 320px)!important;max-height:calc(100dvh - 320px)!important;overflow-y:auto!important;overflow-x:hidden!important;padding:8px 2px 16px!important}
#folder-page.gallery-mode #files-list>.gallery-file{display:flex!important;flex-direction:column!important;min-width:0!important;height:140px!important;min-height:140px!important;padding:0!important;overflow:hidden!important;border:1px solid var(--line)!important;border-radius:13px!important;background:var(--panel2)!important}
#folder-page.gallery-mode #files-list .file-thumb{display:grid!important;flex:0 0 112px!important;width:100%!important;height:112px!important;min-height:112px!important;aspect-ratio:auto!important;border:0!important;border-radius:0!important;background:#06152b!important;overflow:hidden!important}
#folder-page.gallery-mode #files-list .file-thumb img,#folder-page.gallery-mode #files-list .file-thumb video{width:100%!important;height:100%!important;object-fit:cover!important}
#folder-page.gallery-mode #files-list .file-meta{padding:5px 7px!important;min-width:0!important}
#folder-page.gallery-mode #files-list .file-meta strong{display:block!important;font-size:10px!important;white-space:nowrap!important;overflow:hidden!important;text-overflow:ellipsis!important}
#folder-page.gallery-mode #files-area .folder-add-fab{position:absolute!important;right:12px!important;bottom:9px!important;z-index:6!important;width:49px!important;height:49px!important}
#folder-page.gallery-mode #files-area .upload-status{position:absolute!important;left:8px!important;right:68px!important;bottom:8px!important;z-index:5!important;max-height:38px!important;overflow:auto!important;margin:0!important}
#folder-page.gallery-mode #files-list>.empty-state{grid-column:1/-1!important}
.preview-card{width:100%!important;height:100dvh!important;max-height:100dvh!important;border-radius:0!important}
.preview-foot{display:grid!important;grid-template-columns:repeat(3,minmax(0,1fr))!important;gap:10px!important;padding:12px 6px max(12px,env(safe-area-inset-bottom))!important}
.preview-action{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:7px;min-height:76px;border:1px solid #d9b45b66;border-radius:15px;background:#0a1b37;color:var(--text);font-weight:700}
.preview-action-icon{display:grid;place-items:center;width:42px;height:42px;border-radius:50%;background:linear-gradient(145deg,#f8dfa0,#c99a3e);color:#10213a;font-size:23px}
.preview-action-label{font-size:11px;text-align:center}
@media(max-width:390px){#folder-page.gallery-mode #files-list.gallery-items{gap:6px!important;padding:6px 1px 12px!important}#folder-page.gallery-mode #files-list .file-thumb{aspect-ratio:1.25/1!important}.preview-foot{gap:6px!important}.preview-action-label{font-size:10px}}
""")
print("Gallery UI patch applied; My Contacts remains unchanged.")
