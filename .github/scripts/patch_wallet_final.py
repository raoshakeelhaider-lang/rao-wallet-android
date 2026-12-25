#!/usr/bin/env python3
from pathlib import Path
import re, sys
root=Path(sys.argv[1]).resolve()
app=root/'app.js'; html=root/'index.html'; css=root/'style.css'
kt=root/'android-native/app/src/main/java/com/raosignature/wallet/mainactivity.kt'
for p in (app,html,css,kt):
    if not p.is_file(): raise SystemExit('Missing required file: '+str(p))
s=app.read_text(); h=html.read_text(); c=css.read_text(); k=kt.read_text()
# Retry only idempotent reads on weak mobile connections; uploads have their own guarded retry loop.
old_client="const client=(window.supabase&&SUPABASE_CONFIGURED)?window.supabase.createClient(SUPABASE_URL,SUPABASE_ANON_KEY):null;"
new_client="""const walletResilientFetch=async(input,init={})=>{const method=String(init.method||input?.method||'GET').toUpperCase();if(method!=='GET'&&method!=='HEAD')return fetch(input,init);let last;for(let attempt=0;attempt<3;attempt++){if(init.signal?.aborted)throw new DOMException('The operation was aborted','AbortError');try{const response=await fetch(input,init);if(response.status<500&&response.status!==429)return response;last=new Error('Temporary server response '+response.status)}catch(e){last=e}if(attempt<2)await new Promise(resolve=>setTimeout(resolve,500*(attempt+1)))}throw last||new Error('Network unavailable')};
const client=(window.supabase&&SUPABASE_CONFIGURED)?window.supabase.createClient(SUPABASE_URL,SUPABASE_ANON_KEY,{global:{fetch:walletResilientFetch}}):null;"""
if old_client in s:
    s=s.replace(old_client,new_client,1)
elif 'walletResilientFetch' not in s:
    raise SystemExit('Supabase client initialization anchor missing')

# Shared header indicator.
if 'id="network-status"' not in h:
    old='<small>YOUR PRIVATE DIGITAL SPACE</small>'
    new='<small>YOUR PRIVATE DIGITAL SPACE <span id="network-status" class="network-status offline" role="status" aria-live="polite">OFFLINE</span></small>'
    if h.count(old)!=1: raise SystemExit('Brand tagline insertion point missing')
    h=h.replace(old,new,1)
elif 'network-status' in h and 'top-actions' in h:
    h=h.replace('<span id="network-status" class="network-status offline" role="status" aria-live="polite">OFFLINE</span>','',1)
    old='<small>YOUR PRIVATE DIGITAL SPACE</small>'
    new='<small>YOUR PRIVATE DIGITAL SPACE <span id="network-status" class="network-status offline" role="status" aria-live="polite">OFFLINE</span></small>'
    if h.count(old)!=1: raise SystemExit('Brand tagline relocation point missing')
    h=h.replace(old,new,1)
# Check actual Supabase reachability, not just Android network state.
if 'async function updateWalletNetworkStatus' not in s:
    anchor="function say(id,msg){if($(id))$(id).textContent=msg}\n"
    block="""function setWalletNetworkStatus(online){const el=$('network-status');if(!el)return;el.textContent=online?'ONLINE':'OFFLINE';el.classList.toggle('online',online);el.classList.toggle('offline',!online)}
async function updateWalletNetworkStatus(){if(!navigator.onLine||!SUPABASE_CONFIGURED){setWalletNetworkStatus(false);return}const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),5000);try{const r=await fetch(SUPABASE_URL+'/auth/v1/health',{headers:{apikey:SUPABASE_ANON_KEY},cache:'no-store',signal:controller.signal});setWalletNetworkStatus(r.ok)}catch{setWalletNetworkStatus(false)}finally{clearTimeout(timer)}}
window.addEventListener('online',updateWalletNetworkStatus);window.addEventListener('offline',()=>setWalletNetworkStatus(false));updateWalletNetworkStatus();setInterval(updateWalletNetworkStatus,20000);
"""
    if s.count(anchor)!=1: raise SystemExit('Network insertion point missing')
    s=s.replace(anchor,anchor+block,1)
# Android DownloadManager saves files into the relevant public media folder.
old="action('⇩','Download',async()=>{if(!previewContext)return;try{const {data,error}=await client.storage.from('wallet-files').download(previewContext.path);if(error)throw error;downloadBlob(data,previewContext.filename)}catch(e){alert('Download failed: '+(e.message||'Unknown error'))}});"
new="action('⇩','Download',async()=>{if(!previewContext)return;try{const {data,error}=await client.storage.from('wallet-files').createSignedUrl(previewContext.path,3600);if(error||!data?.signedUrl)throw error||new Error('Could not create a download link');const mime=({image:'image/*',video:'video/*',audio:'audio/*'})[kind]||'application/octet-stream';if(window.WalletNative?.downloadFile){if(!window.WalletNative.downloadFile(data.signedUrl,previewContext.filename,mime))throw new Error('Android could not start the download');alert('Download started. Check your Gallery or Downloads.')}else{const {data:blob,error:de}=await client.storage.from('wallet-files').download(previewContext.path);if(de)throw de;downloadBlob(blob,previewContext.filename)}}catch(e){alert('Download failed: '+(e.message||'Unknown error'))}});"
if old in s: s=s.replace(old,new,1)
elif 'WalletNative?.downloadFile' not in s: raise SystemExit('Download action not found')
# Retry transient storage failures so uploads tolerate unstable mobile networks.
upload = """async function uploadSelectedFiles(files){
 if(!client||!currentUser||!files?.length)return;
 let done=0,failed=[];const total=files.length;
 for(let i=0;i<total;i++){
  const f=files[i];
  if(f.size>50*1024*1024){failed.push(f.name+': exceeds 50 MB');continue}
  if(f.size<=0){failed.push(f.name+': empty file');continue}
  const safe=f.name.replace(/[^a-zA-Z0-9._-]/g,'_');
  const path=currentUser.id+'/'+activeFolder+'/'+Date.now()+'-'+i+'-'+safe;
  let reserved=false,uploaded=false,lastError=null;
  try{
   const status=$('upload-message');status?.classList.add('is-loading');say('upload-message','Loading...');
   const {error:reserveError}=await client.rpc('wallet_reserve_storage_upload',{p_object_name:path,p_expected_size:f.size});
   if(reserveError)throw new Error('Storage reservation failed: '+reserveError.message);
   reserved=true;
   for(let attempt=1;attempt<=3&&!uploaded;attempt++){
    const {error}=await client.storage.from('wallet-files').upload(path,f,{upsert:false,contentType:f.type||'application/octet-stream'});
    if(!error){uploaded=true;break}
    lastError=error;
    try{
     const {data:existing,error:listError}=await client.storage.from('wallet-files').list(currentUser.id+'/'+activeFolder,{search:path.split('/').pop(),limit:5});
     if(!listError&&existing?.some(x=>x.id!==null&&x.name===path.split('/').pop())){uploaded=true;break}
    }catch{}
    if(attempt<3){say('upload-message','Connection interrupted. Retrying '+f.name+' ('+(attempt+1)+'/3)…');await new Promise(resolve=>setTimeout(resolve,1200*attempt))}
   }
   if(!uploaded)throw new Error('Upload failed after 3 attempts: '+(lastError?.message||'Network or storage error'));
   done++;reserved=false;logWalletActivity('file_uploaded',{folder:activeFolder,name:f.name,size:f.size});
  }catch(e){
   if(reserved){try{await client.rpc('wallet_release_storage_upload',{p_object_name:path})}catch(cleanupError){console.warn('Upload reservation cleanup failed',cleanupError)}}
   failed.push(f.name+': '+(e.message||'Unknown error'));
  }
 }
 $('upload-message')?.classList.remove('is-loading');say('upload-message',done+' of '+total+' file(s) uploaded.'+(failed.length?' Errors: '+failed.join(' | '):''));
 filePage=1;await loadFiles();await refreshStorage();
}
"""
s,n=re.subn(r"async function uploadSelectedFiles\(files\)\{.*?(?=\$\('file-input'\)\.addEventListener)",upload,s,count=1,flags=re.S)
if n!=1: raise SystemExit("Could not install retry-capable uploader")

# No Previous/Next bar inside scrolling folders.
s=s.replace("$('files-prev')?.addEventListener('click',()=>{if(filePage>1){filePage--;if($('files-list'))$('files-list').scrollTop=0;renderFilesPage()}});$('files-next')?.addEventListener('click',()=>{filePage++;if($('files-list'))$('files-list').scrollTop=0;renderFilesPage()});","")
# Native bridge for secure signed download links.
if 'fun downloadFile(url: String, filename: String, mimeType: String): Boolean' not in k:
    anchor='import android.net.Uri\n'
    if anchor not in k: raise SystemExit('Kotlin import anchor missing')
    k=k.replace(anchor,anchor+'import android.app.DownloadManager\nimport android.os.Environment\nimport android.content.Context\nimport android.webkit.MimeTypeMap\n',1)
    anchor='''        @JavascriptInterface
        fun consumePendingReauth(): Boolean {
            val required = pendingReauth || prefs.getBoolean("pending_reauth", false)
            pendingReauth = false
            prefs.edit().remove("pending_reauth").apply()
            return required
        }
'''
    method='''        @JavascriptInterface
        fun downloadFile(url: String, filename: String, mimeType: String): Boolean {
            return try {
                val uri = Uri.parse(url)
                if (uri.scheme != "https" || uri.host != "dofovgqooxcittjbvmxa.supabase.co") return false
                val safeName = filename.substringAfterLast('/').substringAfterLast('\\\\').replace(Regex("[^A-Za-z0-9._-]"), "_").take(140).ifBlank { "wallet-file" }
                val extension = safeName.substringAfterLast('.', "").lowercase()
                val inferredType = MimeTypeMap.getSingleton().getMimeTypeFromExtension(extension)
                val type = inferredType ?: mimeType.takeIf { it.contains('/') && !it.endsWith("/*") } ?: "application/octet-stream"
                val directory = when {
                    type.startsWith("image/") -> Environment.DIRECTORY_PICTURES
                    type.startsWith("video/") -> Environment.DIRECTORY_MOVIES
                    type.startsWith("audio/") -> Environment.DIRECTORY_MUSIC
                    else -> Environment.DIRECTORY_DOWNLOADS
                }
                val request = DownloadManager.Request(uri).setTitle(safeName).setDescription("My Personal Wallet download").setMimeType(type).setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED).setAllowedOverMetered(true).setAllowedOverRoaming(false).setDestinationInExternalPublicDir(directory, safeName)
                (getSystemService(Context.DOWNLOAD_SERVICE) as DownloadManager).enqueue(request)
                true
            } catch (_: Exception) { false }
        }
'''
    if k.count(anchor)!=1: raise SystemExit('WalletBridge insertion point missing')
    k=k.replace(anchor,anchor+method,1)
# Preserve Android content-URI grants and handle providers that return ClipData.
old_picker = "startActivityForResult(params.createIntent(), fileChooserRequestCode)"
new_picker = """val pickerIntent = params.createIntent()
                    pickerIntent.addFlags(android.content.Intent.FLAG_GRANT_READ_URI_PERMISSION)
                    if (params.mode == WebChromeClient.FileChooserParams.MODE_OPEN_MULTIPLE) {
                        pickerIntent.putExtra(android.content.Intent.EXTRA_ALLOW_MULTIPLE, true)
                    }
                    startActivityForResult(pickerIntent, fileChooserRequestCode)"""
if old_picker in k:
    k = k.replace(old_picker, new_picker, 1)
old_result = "val results = if (resultCode == RESULT_OK) WebChromeClient.FileChooserParams.parseResult(resultCode, data) else null"
new_result = """val results = if (resultCode == RESULT_OK) {
            val picked = mutableListOf<Uri>()
            val clip = data?.clipData
            if (clip != null) {
                for (index in 0 until clip.itemCount) picked.add(clip.getItemAt(index).uri)
            }
            if (picked.isEmpty()) data?.data?.let { picked.add(it) }
            if (picked.isNotEmpty()) picked.distinct().toTypedArray()
            else WebChromeClient.FileChooserParams.parseResult(resultCode, data)
        } else null"""
if old_result in k:
    k = k.replace(old_result, new_result, 1)

# Fill the available folder card with one continuous scrollable grid.
c += """
/* Continuous folder gallery: no pagination footer or blank gap. */
@keyframes wallet-upload-spin{to{transform:rotate(360deg)}}
.upload-status.is-loading{color:#e27689!important;font-weight:700!important}
.upload-status.is-loading:after{content:'';display:inline-block;width:9px;height:9px;margin-left:8px;border:2px dotted currentColor;border-radius:50%;vertical-align:middle;animation:wallet-upload-spin .8s linear infinite}

#folder-page.gallery-mode{height:calc(100dvh - 190px)!important;min-height:0!important;max-height:calc(100dvh - 190px)!important}
#folder-page.gallery-mode>#files-area{padding:0!important;margin:0!important;gap:0!important;flex:1 1 auto!important;min-height:0!important;height:100%!important;overflow:hidden!important}
#folder-page.gallery-mode #files-area .file-tools,#folder-page.gallery-mode #files-area #files-pagination{display:none!important}
#folder-page.gallery-mode #files-list.gallery-items{display:grid!important;grid-template-columns:repeat(2,minmax(0,1fr))!important;grid-auto-rows:180px!important;gap:8px!important;flex:1 1 auto!important;width:100%!important;min-height:0!important;height:auto!important;max-height:none!important;overflow-y:auto!important;overflow-x:hidden!important;align-content:start!important;overscroll-behavior:contain!important;-webkit-overflow-scrolling:touch!important;padding:8px 2px!important;margin:0!important}
#folder-page.gallery-mode #files-list>.gallery-file{display:flex!important;flex-direction:column!important;min-width:0!important;height:180px!important;min-height:180px!important;padding:0!important;overflow:hidden!important;border:1px solid var(--line)!important;border-radius:13px!important;background:var(--panel2)!important}
#folder-page.gallery-mode #files-list .file-thumb{display:grid!important;flex:0 0 150px!important;width:100%!important;height:150px!important;min-height:150px!important;aspect-ratio:auto!important;border:0!important;border-radius:0!important;background:#06152b!important;overflow:hidden!important}
#folder-page.gallery-mode #files-list .file-thumb img,#folder-page.gallery-mode #files-list .file-thumb video{width:100%!important;height:100%!important;object-fit:cover!important}
#folder-page.gallery-mode #files-area .upload-status{position:absolute!important;left:8px!important;right:68px!important;bottom:8px!important;z-index:5!important;max-height:36px!important;overflow:hidden!important;margin:0!important}
.brand small .network-status{display:inline!important;font-size:inherit!important;font-weight:800!important;letter-spacing:.35px!important;white-space:nowrap!important}.brand small .network-status.online{color:#75dfa0!important}.brand small .network-status.offline{color:#e27689!important}
@media(max-width:600px){.brand small .network-status{font-size:inherit!important;letter-spacing:.2px!important}}
"""
# Native Android export for generated CSV/ZIP blobs (Android 10+).
old_blob = "function downloadBlob(blob,filename){const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=filename;a.style.display='none';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),30000)}"
new_blob = """function downloadBlob(blob,filename){
 const fallback=()=>{const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=filename;a.style.display='none';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),30000)};
 if(window.WalletNative?.saveBlob&&blob?.size<=45*1024*1024){
  const reader=new FileReader();
  reader.onload=()=>{const raw=String(reader.result||''),comma=raw.indexOf(',');let saved=false;try{if(comma>=0)saved=!!window.WalletNative.saveBlob(raw.slice(comma+1),filename,blob.type||'application/octet-stream')}catch(e){console.warn('Native file save failed',e)}if(!saved)fallback()};
  reader.onerror=fallback;reader.readAsDataURL(blob);return;
 }
 fallback();
}"""
if old_blob in s: s=s.replace(old_blob,new_blob,1)
elif 'window.WalletNative?.saveBlob' not in s: raise SystemExit('Blob download function anchor missing')

# Admin account file downloads must use Android DownloadManager inside WebView.
old_admin = "if(file.download_url){const dl=document.createElement('button');dl.className='small-action';dl.type='button';dl.textContent='Download';dl.onclick=()=>window.open(file.download_url,'_blank','noopener,noreferrer');actions.append(dl)}"
new_admin = """if(file.download_url){const dl=document.createElement('button');dl.className='small-action';dl.type='button';dl.textContent='Download';dl.onclick=async()=>{const ext=(file.name.split('.').pop()||'').toLowerCase(),mime=({jpg:'image/jpeg',jpeg:'image/jpeg',png:'image/png',gif:'image/gif',webp:'image/webp',mp4:'video/mp4',mov:'video/quicktime',mp3:'audio/mpeg',m4a:'audio/mp4',pdf:'application/pdf'})[ext]||'application/octet-stream';if(window.WalletNative?.downloadFile){if(!window.WalletNative.downloadFile(file.download_url,file.name,mime))alert('Android could not start this download. Please retry.')}else window.open(file.download_url,'_blank','noopener,noreferrer')};actions.append(dl)}"""
if old_admin in s: s=s.replace(old_admin,new_admin,1)
elif "window.WalletNative.downloadFile(file.download_url,file.name,mime)" not in s: raise SystemExit('Admin account download action anchor missing')

# Add a MediaStore bridge for small generated files such as CSV and ZIP exports.
for old,new in [
 ('import android.content.Context\n','import android.content.ContentValues\nimport android.content.Context\n'),
 ('import android.os.Bundle\n','import android.os.Build\nimport android.os.Bundle\n'),
 ('import android.webkit.MimeTypeMap\n','import android.provider.MediaStore\nimport android.util.Base64\nimport android.webkit.MimeTypeMap\n')
]:
 if old in k and new not in k: k=k.replace(old,new,1)
save_method = """
        @JavascriptInterface
        fun saveBlob(base64Data: String, filename: String, mimeType: String): Boolean {
            if (Build.VERSION.SDK_INT < Build.VERSION_CODES.Q || base64Data.length > 65000000) return false
            var savedUri: Uri? = null
            return try {
                val bytes = Base64.decode(base64Data, Base64.DEFAULT)
                val safeName = filename.substringAfterLast('/').substringAfterLast('\\\\').replace(Regex("[^A-Za-z0-9._-]"), "_").take(140).ifBlank { "wallet-export" }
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
                savedUri = uri
                contentResolver.openOutputStream(uri)?.use { it.write(bytes) } ?: throw IllegalStateException("Could not open the destination file.")
                val complete = ContentValues().apply { put(MediaStore.MediaColumns.IS_PENDING, 0) }
                contentResolver.update(uri, complete, null, null)
                true
            } catch (_: Exception) {
                savedUri?.let { contentResolver.delete(it, null, null) }
                false
            }
        }
"""
bridge_end = """        }
    }

    @Deprecated("Deprecated in Android API")"""
if 'fun saveBlob(base64Data: String' not in k:
 if k.count(bridge_end)!=1: raise SystemExit('WalletBridge end anchor missing')
 k=k.replace(bridge_end,"        }\n"+save_method+"    }\n\n    @Deprecated(\"Deprecated in Android API\")",1)


app.write_text(s); html.write_text(h); css.write_text(c); kt.write_text(k)
print('Applied network status, continuous gallery scrolling and native Android downloads.')
