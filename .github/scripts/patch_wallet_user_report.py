#!/usr/bin/env python3
from pathlib import Path
import sys
root=Path(sys.argv[1]).resolve()
app=root/'app.js'; css=root/'style.css'
if not app.is_file() or not css.is_file(): raise SystemExit('Wallet source missing')
s=app.read_text(encoding='utf-8')
# Keep file actions inside the app: no JavaScript alert popup for routine download status.
old="alert('Download started. Check your Gallery or Downloads.')"
if old in s: s=s.replace(old,"walletActionNotice('Download started. Check Gallery or Downloads.')",1)
old="alert('Download failed: '+(e.message||'Unknown error'))"
if old in s: s=s.replace(old,"walletActionNotice('Download failed: '+(e.message||'Unknown error'),true)",1)
# The older gallery renderer uses the Blob download path; route its status/errors to the same in-app notice.
s=s.replace("alert('Download failed: '+(e.message||'Unknown error'))","walletActionNotice('Download failed: '+(e.message||'Unknown error'),true)")
if 'function walletActionNotice(' not in s:
    anchor="let previewUrl="
    helper="""function walletActionNotice(message,isError=false){
 const card=$('preview-card')||$('preview-overlay')||document.body;
 let note=$('wallet-action-notice');
 if(!note){note=document.createElement('div');note.id='wallet-action-notice';note.setAttribute('role','status');note.setAttribute('aria-live','polite');card.append(note)}
 note.textContent=message;note.classList.toggle('is-error',!!isError);note.classList.add('visible');
 clearTimeout(window.__walletActionNoticeTimer);window.__walletActionNoticeTimer=setTimeout(()=>note.classList.remove('visible'),4200);
}
"""
    if anchor not in s: raise SystemExit('Preview initialization anchor not found')
    s=s.replace(anchor,helper+anchor,1)
app.write_text(s,encoding='utf-8')
c=css.read_text(encoding='utf-8')
c += """
/* Final Android correction: My Contacts must fit the viewport without negative
   margins or enlarged overflow; page views must be mutually exclusive. */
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
"""
css.write_text(c,encoding='utf-8')
print('Applied final contacts, isolated page visibility and in-app file action notice fixes.')
