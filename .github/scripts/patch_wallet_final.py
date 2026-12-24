#!/usr/bin/env python3
from pathlib import Path
import sys
root=Path(sys.argv[1]).resolve()
app=root/'app.js'; html=root/'index.html'; css=root/'style.css'
kt=root/'android-native/app/src/main/java/com/raosignature/wallet/mainactivity.kt'
for p in (app,html,css,kt):
    if not p.is_file(): raise SystemExit('Missing required file: '+str(p))
s=app.read_text(); h=html.read_text(); c=css.read_text(); k=kt.read_text()
# Shared header indicator.
if 'id="network-status"' not in h:
    old='<div class="top-actions"><span id="user-label"'
    new='<div class="top-actions"><span id="network-status" class="network-status offline" role="status" aria-live="polite">OFFLINE</span><span id="user-label"'
    if h.count(old)!=1: raise SystemExit('Topbar insertion point missing')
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
# No Previous/Next bar inside scrolling folders.
s=s.replace("$('files-prev')?.addEventListener('click',()=>{if(filePage>1){filePage--;if($('files-list'))$('files-list').scrollTop=0;renderFilesPage()}});$('files-next')?.addEventListener('click',()=>{filePage++;if($('files-list'))$('files-list').scrollTop=0;renderFilesPage()});","")
# Native bridge for secure signed download links.
if 'fun downloadFile(url: String, filename: String, mimeType: String): Boolean' not in k:
    anchor='import android.net.Uri\n'
    if anchor not in k: raise SystemExit('Kotlin import anchor missing')
    k=k.replace(anchor,anchor+'import android.app.DownloadManager\nimport android.os.Environment\nimport android.content.Context\n',1)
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
                val type = mimeType.takeIf { it.contains('/') } ?: "application/octet-stream"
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
# Fill the available folder card with one continuous scrollable grid.
c += """
/* Continuous folder gallery: no pagination footer or blank gap. */
#folder-page.gallery-mode{height:calc(100dvh - 190px)!important;min-height:0!important;max-height:calc(100dvh - 190px)!important}
#folder-page.gallery-mode>#files-area{padding:0!important;margin:0!important;gap:0!important;flex:1 1 auto!important;min-height:0!important;height:100%!important;overflow:hidden!important}
#folder-page.gallery-mode #files-area .file-tools,#folder-page.gallery-mode #files-area #files-pagination{display:none!important}
#folder-page.gallery-mode #files-list.gallery-items{display:grid!important;grid-template-columns:repeat(2,minmax(0,1fr))!important;grid-auto-rows:140px!important;gap:8px!important;flex:1 1 auto!important;width:100%!important;min-height:0!important;height:auto!important;max-height:none!important;overflow-y:auto!important;overflow-x:hidden!important;align-content:start!important;overscroll-behavior:contain!important;-webkit-overflow-scrolling:touch!important;padding:8px 2px!important;margin:0!important}
#folder-page.gallery-mode #files-area .upload-status{position:absolute!important;left:8px!important;right:68px!important;bottom:8px!important;z-index:5!important;max-height:36px!important;overflow:hidden!important;margin:0!important}
@media(max-width:600px){.network-status{font-size:7px!important;letter-spacing:.5px!important;font-weight:800!important;white-space:nowrap!important}.network-status.online{color:#75dfa0!important}.network-status.offline{color:#f08080!important}}
"""
app.write_text(s); html.write_text(h); css.write_text(c); kt.write_text(k)
print('Applied network status, continuous gallery scrolling and native Android downloads.')
