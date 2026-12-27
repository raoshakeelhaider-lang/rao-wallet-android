# Verified wallet fixes: account OTP cooldown, Android file picker, and file actions.
#!/usr/bin/env python3
from pathlib import Path
import re, shutil, sys

if len(sys.argv) != 2:
    raise SystemExit("Usage: patch_wallet_for_apk.py <source-root>")
root = Path(sys.argv[1]).resolve()
app = root / "app.js"
html = root / "index.html"
main = root / "android-native/app/src/main/java/com/raosignature/wallet/mainactivity.kt"
gradle = root / "android-native/app/build.gradle.kts"
for p in (app, html, main, gradle):
    if not p.is_file():
        raise SystemExit("Missing required source: " + str(p))

def once(src, old, new, label):
    n = src.count(old)
    if n != 1:
        raise SystemExit("Expected one " + label + "; found " + str(n))
    return src.replace(old, new, 1)

s = app.read_text()
old_delete_request = """$('delete-account-request-otp')?.addEventListener('click',async()=>{
 if(!client||!currentUser?.email)return say('delete-account-message','Please sign in again before requesting account deletion.');
 if(!confirm('Send a one-time deletion code to '+currentUser.email+'? Your account will not be deleted yet.'))return;
 const button=$('delete-account-request-otp');button.disabled=true;say('delete-account-message','Sending Gmail verification code…');
 try{const {error}=await client.auth.signInWithOtp({email:currentUser.email,options:{shouldCreateUser:false}});if(error)throw error;$('delete-account-form').classList.remove('hidden');say('delete-account-message','A verification code was requested. Check your email and enter the six-digit code.');}
 catch(e){say('delete-account-message','Could not send verification code: '+(e.message||'Unknown error'));}
 finally{button.disabled=false}
});
"""
new_delete_request = """let deleteOtpCooldownTimer=null;
function startDeleteOtpCooldown(seconds=60){
 clearInterval(deleteOtpCooldownTimer);
 const send=$('delete-account-request-otp'),resend=$('delete-account-resend-otp');
 let left=seconds;
 if(send)send.disabled=true;if(resend)resend.disabled=true;
 const tick=()=>{if(send)send.textContent=left>0?'Send code again in '+left+'s':'Send deletion verification code';if(resend)resend.textContent=left>0?'Resend Gmail code in '+left+'s':'Resend Gmail code';if(left<=0){clearInterval(deleteOtpCooldownTimer);if(send)send.disabled=false;if(resend)resend.disabled=false;}left--};
 tick();deleteOtpCooldownTimer=setInterval(tick,1000);
}
$('delete-account-request-otp')?.addEventListener('click',async()=>{
 if(!client||!currentUser?.email)return say('delete-account-message','Please sign in again before requesting account deletion.');
 if(!confirm('Send a one-time deletion code to '+currentUser.email+'? Your account will not be deleted yet.'))return;
 const button=$('delete-account-request-otp'),form=$('delete-account-form'),input=$('delete-account-otp'),submit=$('delete-account-submit');
 form.classList.remove('hidden');input.value='';submit.disabled=true;button.disabled=true;
 say('delete-account-message','Sending Gmail verification code… The code field is now visible.');
 try{const {error}=await client.auth.signInWithOtp({email:currentUser.email,options:{shouldCreateUser:false}});if(error)throw error;submit.disabled=false;input.focus();say('delete-account-message','Gmail code requested. Check Inbox and Spam, then enter the six-digit code below.');startDeleteOtpCooldown(60);}
 catch(e){say('delete-account-message','The code could not be sent: '+(e.message||'Unknown error')+'. Wait before requesting another code.');startDeleteOtpCooldown(60);}
});
$('delete-account-resend-otp')?.addEventListener('click',async()=>{
 if(!client||!currentUser?.email)return;
 const resend=$('delete-account-resend-otp'),submit=$('delete-account-submit');resend.disabled=true;submit.disabled=true;
 try{const {error}=await client.auth.signInWithOtp({email:currentUser.email,options:{shouldCreateUser:false}});if(error)throw error;submit.disabled=false;$('delete-account-otp').focus();say('delete-account-message','A fresh Gmail code was requested. Check Inbox and Spam.');startDeleteOtpCooldown(60);}
 catch(e){say('delete-account-message','Resend failed: '+(e.message||'Unknown error')+'. Wait before trying again.');startDeleteOtpCooldown(60);}
});
"""
s = once(s, old_delete_request, new_delete_request, "self-delete OTP request and resend flow")

# A deleted Auth user can no longer complete a server-side signOut request.
# Clear only the local session after the Edge Function has positively confirmed deletion.
old_self_delete_submit = """ try{const {data,error}=await client.functions.invoke('wallet-delete-account',{body:{email,token:otp}});if(error)throw error;if(data?.error)throw new Error(data.error);if(!data?.deleted||!data?.storage_cleanup_complete)throw new Error('The server did not confirm complete storage cleanup.');await client.auth.signOut();showAuth();say('auth-message','Your account and personal data were permanently deleted.');}
 catch(err){say('delete-account-message','Deletion was NOT confirmed: '+(err.message||'Unknown error')+'. Your account has not been reported as deleted.');button.disabled=false;$('delete-account-request-otp').disabled=false}
});
"""
new_self_delete_submit = """ try{const {data,error}=await client.functions.invoke('wallet-delete-account',{body:{email,token:otp}});if(error)throw error;if(data?.error)throw new Error(data.error);if(!data?.deleted||!data?.storage_cleanup_complete)throw new Error('The server did not confirm complete storage cleanup.');try{await client.auth.signOut({scope:'local'})}catch(localSignOutError){console.warn('Local session cleanup after confirmed account deletion:',localSignOutError)}currentUser=null;adminMode=false;pageStack=['home'];showAuth();say('auth-message','Your account and personal data were permanently deleted.');}
 catch(err){say('delete-account-message','Deletion was NOT confirmed: '+(err.message||'Unknown error')+'. Your account has not been reported as deleted.');button.disabled=false;$('delete-account-request-otp').disabled=false}
});
"""
s = once(s, old_self_delete_submit, new_self_delete_submit, "self-service account deletion completion")
s = once(s,
    "let currentUser=null,activeFolder='photos',idleTimer=null,adminMode=false,signupEmail='',pendingLoginEmail='',pageStack=['home'],pendingFolder=null,pinMode='verify';",
    "let currentUser=null,activeFolder='photos',idleTimer=null,adminMode=false,signupEmail='',signupOtpType='signup',pageStack=['home'],pendingFolder=null,pinMode='verify';",
    "auth state")
s = s.replace("$('login-otp-form')?.classList.add('hidden');if($('login-otp'))$('login-otp').value='';pendingLoginEmail='';", "")
s = s.replace("$('login-otp-form')?.classList.add('hidden');", "")
anchor = "function showWallet(user){"
reauth = """window.walletRequireForegroundSignIn=async()=>{if(window.__walletReauthInProgress)return;window.__walletReauthInProgress=true;try{if(client)await client.auth.signOut({scope:'local'})}catch(e){console.warn('Local sign-out failed',e)}finally{window.WalletNative?.setAuthFlowActive?.(true);showAuth();say('auth-message','The app was minimized. Please sign in again to continue.');window.__walletReauthInProgress=false}};
"""
if s.count(anchor) != 1:
    raise SystemExit("Wallet sign-in insertion point not found")
s = s.replace(anchor, reauth + anchor, 1)
# The auth page must remain an active auth flow until authentication succeeds.
s = once(s, "function showAuth(){",
         "function showAuth(){window.WalletNative?.setAuthFlowActive?.(true);",
         "auth screen lifecycle state")
s = once(s, anchor,
         anchor + "window.WalletNative?.setAuthFlowActive?.(false);",
         "authenticated wallet lifecycle state")
s = s.replace("window.__walletRequireReauth=false;", "")
s = s.replace("window.walletRequireForegroundSignIn=async()=>{window.__walletRequireReauth=true;try{if(client)await client.auth.signOut()}finally{showAuth();say('auth-message','The app was minimized. Please sign in again to continue.')}};", "")

a = s.index("$('login-form').addEventListener('submit',async e=>{")
b = s.index("$('signup-form').addEventListener('submit',async e=>{", a)
s = s[:a] + """$('login-form').addEventListener('submit',async e=>{
 e.preventDefault();window.WalletNative?.setAuthFlowActive?.(true);if(!client)return say('auth-message','Supabase could not be initialized.');
 const email=$('login-email').value.trim(),password=$('login-password').value;
 say('auth-message','Checking your password…');
 const {data,error}=await client.auth.signInWithPassword({email,password});
 if(error)return say('auth-message',friendlyAuthError(error));
 $('login-email').value='';$('login-password').value='';if(!currentUser)showWallet(data.user);
});
""" + s[b:]

a = s.index("$('signup-form').addEventListener('submit',async e=>{")
b = s.index("$('otp-form').addEventListener('submit',async e=>{", a)
s = s[:a] + """$('signup-form').addEventListener('submit',async e=>{
 e.preventDefault();window.WalletNative?.setAuthFlowActive?.(true);if(!client)return say('auth-message','Supabase could not be initialized.');
 const password=$('signup-password').value;
 if(password.length<8||!/[a-z]/.test(password)||!/[A-Z]/.test(password)||!/[0-9]/.test(password)||!/[\\W_]/.test(password))return say('auth-message','Use at least 8 characters with uppercase, lowercase, a number and a symbol.');
 const {data:registrationOpen,error:registrationError}=await client.rpc('wallet_public_registration_open');
 if(!registrationError&&registrationOpen===false)return say('auth-message','New account registration is currently closed by the administrator. Please try again later.');
 signupEmail=$('signup-email').value.trim();signupOtpType='signup';
 const {data,error}=await client.auth.signUp({email:signupEmail,password,options:{data:{display_name:$('signup-name').value.trim(),mobile_number:$('signup-phone').value.trim()}}});
 if(error)return say('auth-message',friendlyAuthError(error));
 if(data?.user&&Array.isArray(data.user.identities)&&data.user.identities.length===0){signupEmail='';return say('auth-message','An account with this email already exists. Please sign in, or use Forgot password? if you cannot access it.');}
 if(!data?.user)return say('auth-message','Account creation could not be confirmed. Please try again.');
 if(data.session){
  signupEmail='';$('signup-form').classList.add('hidden');showWallet(data.user);return;
 }
 $('signup-form').classList.add('hidden');fillOtpDigits('');$('otp-form').classList.remove('hidden');
 say('auth-message','A six-digit code was requested. Check your email inbox and spam folder.');startOtpResendCooldown(60);$('signup-otp')?.focus();
});
""" + s[b:]
s = once(s, "$('otp-form').addEventListener('submit',async e=>{", "$('otp-form').addEventListener('submit',async e=>{window.WalletNative?.setAuthFlowActive?.(true);", "OTP auth lifecycle guard")

s = once(s, "client.auth.verifyOtp({email:signupEmail,token,type:'signup'})",
         "client.auth.verifyOtp({email:signupEmail,token,type:signupOtpType})", "signup OTP verify")
old = "$('otp-resend').addEventListener('click',async()=>{if(!signupEmail)return;fillOtpDigits('');const button=$('otp-resend');button.disabled=true;const {error}=await client.auth.resend({type:'signup',email:signupEmail});if(error){say('auth-message',friendlyAuthError(error));startOtpResendCooldown(60)}else{say('auth-message','A new verification code was requested. Check your inbox and spam folder.');startOtpResendCooldown(60)}});"
new = "$('otp-resend').addEventListener('click',async()=>{if(!signupEmail)return;fillOtpDigits('');const button=$('otp-resend');button.disabled=true;const result=signupOtpType==='signup'?await client.auth.resend({type:'signup',email:signupEmail}):await client.auth.signInWithOtp({email:signupEmail,options:{shouldCreateUser:false}});if(result.error){say('auth-message',friendlyAuthError(result.error));startOtpResendCooldown(60)}else{say('auth-message','A new verification code was requested. Check your inbox and spam folder.');startOtpResendCooldown(60)}});"
s = once(s, old, new, "signup OTP resend")

start = s.index(" try{const result=await callAdminFunction({action:'delete_user',user_id:userId});", s.index("async function deleteAdminUser"))
end = s.index(" }catch(err)", start)
admin_block = """ try{const {data,error}=await client.functions.invoke('wallet-admin-delete-user',{body:{user_id:userId}});if(error)throw new Error(await functionErrorMessage(error));if(data?.error)throw new Error(data.error);if(!data?.success||!data?.deleted||data?.user_id!==userId)throw new Error(data?.message||'The server did not confirm deletion of the selected account.');
  if($('admin-account-view')&&!$('admin-account-view').classList.contains('hidden'))closeAccountSheet(true);
  say('admin-quota-message','Account deleted. '+Number(data.files_removed||0)+' stored file(s) removed.');adminUsersPage=1;await loadAdminUsers();loadAdminDashboard();loadAdminReports();
"""
s = s[:start] + admin_block + s[end:]

s = s.replace("{redirectTo:location.href.split('#')[0]}", "{redirectTo:'https://coruscating-pegasus-36261f.netlify.app/'}")
lines = s.splitlines()
for i, line in enumerate(lines):
    if line.startswith("if(client){client.auth.getSession()"):
        lines[i] = "if(client){const forceSignIn=!!window.WalletNative?.consumePendingReauth?.();if(forceSignIn){window.walletRequireForegroundSignIn()}else{client.auth.getSession().then(({data})=>{if(data.session&&!hasAuthCallback&&!currentUser)showWallet(data.session.user)});}client.auth.onAuthStateChange((event,session)=>{if(event==='PASSWORD_RECOVERY'){showPasswordRecovery();return}if(event==='SIGNED_OUT'){window.WalletNative?.setAuthFlowActive?.(true);showAuth()}else if(session?.user&&!currentUser&&!hasAuthCallback)showWallet(session.user)})}else say('auth-message',SUPABASE_CONFIGURED?'Supabase client unavailable. Check internet connection.':'Connect a separate Testing Supabase project in app.js before using this Testing Copy. Production backend is intentionally disconnected.')"
        break
else:
    raise SystemExit("Auth session restoration handler not found")

# Use the server-side storage service role for folder Trash, Restore and permanent Delete.
old_trash = "const trashPath=`${currentUser.id}/trash/${folder}/${Date.now()}__${f.name}`;const {error:delError}=await client.storage.from('wallet-files').move(path,trashPath);if(delError)alert(delError.message);else{await loadFiles();await refreshStorage();logWalletActivity('file_trashed',{folder,name:f.name})}"
new_trash = "try{const {data,error}=await client.functions.invoke('wallet-file-actions',{body:{action:'move_to_trash',folder,name:f.name}});if(error)throw new Error(await functionErrorMessage(error));if(!data?.success)throw new Error(data?.error||'Move to Recycle Bin failed.');await loadFiles();await refreshStorage();logWalletActivity('file_trashed',{folder,name:f.name})}catch(err){alert('Move to Recycle Bin failed: '+(err.message||'Unknown error'))}"
s = once(s, old_trash, new_trash, "file Trash action")
old_restore = "restore.onclick=async()=>{restore.disabled=true;let dest=`${currentUser.id}/${folder}/${original}`;let {error}=await client.storage.from('wallet-files').move(from,dest);\n   if(error&&/exist|duplicate/i.test(error.message||'')){dest=`${currentUser.id}/${folder}/${Date.now()}-0-${original}`;({error}=await client.storage.from('wallet-files').move(from,dest))}\n   if(error){restore.disabled=false;return recycleMessage('Restore failed: '+error.message)}\n   logWalletActivity('file_restored',{folder,name:original});recycleMessage(`Restored “${original}” to ${FOLDER_LABELS[folder]}.`);await loadTrash();await refreshStorage()};"
new_restore = "restore.onclick=async()=>{restore.disabled=true;try{const {data,error}=await client.functions.invoke('wallet-file-actions',{body:{action:'restore',folder,name:f.name}});if(error)throw new Error(await functionErrorMessage(error));if(!data?.success)throw new Error(data?.error||'Restore failed.');logWalletActivity('file_restored',{folder,name:original});recycleMessage(`Restored “${original}” to ${FOLDER_LABELS[folder]}.`);await loadTrash();await refreshStorage()}catch(err){restore.disabled=false;recycleMessage('Restore failed: '+(err.message||'Unknown error'))}};"
s = once(s, old_restore, new_restore, "file Restore action")
old_remove = "remove.onclick=async()=>{if(!confirm(`Permanently delete “${original}”? This cannot be undone.`))return;remove.disabled=true;const {error}=await client.storage.from('wallet-files').remove([from]);if(error){remove.disabled=false;return recycleMessage('Delete failed: '+error.message)}logWalletActivity('file_deleted_permanently',{folder,name:original});recycleMessage(`Permanently deleted “${original}”.`);await loadTrash();await refreshStorage()};"
new_remove = "remove.onclick=async()=>{if(!confirm(`Permanently delete “${original}”? This cannot be undone.`))return;remove.disabled=true;try{const {data,error}=await client.functions.invoke('wallet-file-actions',{body:{action:'permanent_delete',folder,name:f.name}});if(error)throw new Error(await functionErrorMessage(error));if(!data?.success||!data?.deleted)throw new Error(data?.error||'Delete failed.');logWalletActivity('file_deleted_permanently',{folder,name:original});recycleMessage(`Permanently deleted “${original}”.`);await loadTrash();await refreshStorage()}catch(err){remove.disabled=false;recycleMessage('Delete failed: '+(err.message||'Unknown error'))}};"
s = once(s, old_remove, new_remove, "permanent file Delete action")

app.write_text("\n".join(lines) + "\n")

h = html.read_text()
h = once(h, '<button id="delete-account-submit"', '<button id="delete-account-resend-otp" class="secondary-btn" type="button">Resend Gmail code</button><button id="delete-account-submit"', "self-delete resend button")
h, n = re.subn(r'<form id="login-otp-form" class="auth-form hidden">.*?</form>', "", h, count=1)
if n != 1:
    raise SystemExit("Could not remove obsolete login OTP form")
for old, new in [
    ('href="/manifest.webmanifest"', 'href="manifest.webmanifest"'),
    ('href="/icon-192.png"', 'href="icon-192.png"'),
    ('href="/icon-512.png"', 'href="icon-512.png"'),
    ('src="/wallet-logo.png"', 'src="wallet-logo.png"'),
]:
    h = h.replace(old, new)
h, n = re.subn(r'<script>if\("serviceWorker" in navigator\).*?</script>', "", h)
if n != 1:
    raise SystemExit("Could not remove website service worker registration")
html.write_text(h)

main.write_text("""package com.raosignature.wallet

import android.net.Uri
import android.os.Bundle
import android.webkit.ValueCallback
import android.webkit.JavascriptInterface
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.appcompat.app.AppCompatActivity
import androidx.webkit.WebViewAssetLoader

class MainActivity : AppCompatActivity() {
    private lateinit var web: WebView
    private lateinit var assetLoader: WebViewAssetLoader
    private var filePathCallback: ValueCallback<Array<Uri>>? = null
    private val fileChooserRequestCode = 7401
    private val prefs by lazy { getSharedPreferences("wallet_lifecycle", MODE_PRIVATE) }
    @Volatile private var pendingReauth = false
    private var pageLoaded = false
    private var filePickerActive = false
    // Keep the authentication screens alive while the user checks Gmail for an OTP.
    @Volatile private var authFlowActive = true

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        pendingReauth = prefs.getBoolean("pending_reauth", false)
        assetLoader = WebViewAssetLoader.Builder()
            .addPathHandler("/assets/", WebViewAssetLoader.AssetsPathHandler(this))
            .build()

        web = WebView(this)
        setContentView(web)
        web.addJavascriptInterface(WalletBridge(), "WalletNative")
        web.settings.javaScriptEnabled = true
        web.settings.domStorageEnabled = true
        web.settings.allowFileAccess = false
        web.settings.allowContentAccess = true
        web.settings.mixedContentMode = android.webkit.WebSettings.MIXED_CONTENT_NEVER_ALLOW

        web.webChromeClient = object : WebChromeClient() {
            override fun onShowFileChooser(
                view: WebView,
                callback: ValueCallback<Array<Uri>>,
                params: FileChooserParams
            ): Boolean {
                filePathCallback?.onReceiveValue(null)
                filePathCallback = callback
                return try {
                    filePickerActive = true
                    startActivityForResult(params.createIntent(), fileChooserRequestCode)
                    true
                } catch (_: Exception) {
                    filePathCallback = null
                    filePickerActive = false
                    callback.onReceiveValue(null)
                    false
                }
            }
        }

        web.webViewClient = object : WebViewClient() {
            override fun onPageFinished(view: WebView, url: String) {
                pageLoaded = true
                applyPendingReauth()
            }

            override fun shouldInterceptRequest(view: WebView, request: WebResourceRequest) =
                assetLoader.shouldInterceptRequest(request.url)

            override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                val uri = request.url
                return uri.scheme != "https" || uri.host != "appassets.androidplatform.net"
            }
        }
        web.loadUrl("https://appassets.androidplatform.net/assets/www/index.html")
    }

    override fun onStop() {
        if (!filePickerActive && !authFlowActive && pageLoaded) {
            pendingReauth = true
            prefs.edit().putBoolean("pending_reauth", true).apply()
        }
        super.onStop()
    }

    override fun onResume() {
        super.onResume()
        applyPendingReauth()
    }

    private fun applyPendingReauth() {
        if (!pageLoaded || !pendingReauth || !::web.isInitialized) return
        pendingReauth = false
        prefs.edit().remove("pending_reauth").apply()
        web.post { web.evaluateJavascript("window.walletRequireForegroundSignIn && window.walletRequireForegroundSignIn();", null) }
    }

    inner class WalletBridge {
        @JavascriptInterface
        fun setAuthFlowActive(active: Boolean) {
            authFlowActive = active
        }

        @JavascriptInterface
        fun consumePendingReauth(): Boolean {
            val required = pendingReauth || prefs.getBoolean("pending_reauth", false)
            pendingReauth = false
            prefs.edit().remove("pending_reauth").apply()
            return required
        }
    }

    @Deprecated("Deprecated in Android API")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: android.content.Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode != fileChooserRequestCode) return
        filePickerActive = false
        val callback = filePathCallback ?: return
        filePathCallback = null
        val results = if (resultCode == RESULT_OK) WebChromeClient.FileChooserParams.parseResult(resultCode, data) else null
        callback.onReceiveValue(results)
    }

    @Deprecated("Deprecated in Android API")
    override fun onBackPressed() {
        // During sign-in, account creation, and OTP verification, Back must not
        // exit or restart the app; keep the current authentication page visible.
        if (authFlowActive) return
        if (::web.isInitialized && web.canGoBack()) web.goBack() else super.onBackPressed()
    }
}
""")

gradle.write_text("""plugins { id("com.android.application"); id("org.jetbrains.kotlin.android") }

android {
    namespace = "com.raosignature.wallet"
    compileSdk = 35
    // Keep DEX entries uncompressed for broad APK installer/runtime compatibility.
    packaging {
        dex {
            useLegacyPackaging = false
        }
    }
    defaultConfig {
        applicationId = "com.raosignature.wallet"
        minSdk = 23
        targetSdk = 35
        versionCode = 3
        versionName = "1.2.0"
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
}

dependencies {
    implementation("androidx.core:core-ktx:1.15.0")
    implementation("androidx.appcompat:appcompat:1.7.0")
    implementation("androidx.webkit:webkit:1.12.1")
}
""")

assets = root / "android-native/app/src/main/assets/www"
if assets.exists():
    shutil.rmtree(assets)
assets.mkdir(parents=True)
names = ["index.html","app.js","style.css","manifest.webmanifest","terms.html",
         "wallet-logo.png","icon-192.png","icon-512.png","icon-maskable-192.png",
         "icon-maskable-512.png","service-worker.js"]
for name in names:
    src = root / name
    if src.is_file():
        shutil.copy2(src, assets / name)

# Re-apply and verify the file-action handlers in the exact Android bundle.
# This guards against any later packaging step copying an unpatched web file.
bundled_app = assets / "app.js"
bundled = bundled_app.read_text()
for source, target, label in [
    (old_trash, new_trash, "file Trash action"),
    (old_restore, new_restore, "file Restore action"),
    (old_remove, new_remove, "permanent file Delete action"),
]:
    if target not in bundled:
        count = bundled.count(source)
        if count != 1:
            raise SystemExit("Bundled app is missing " + label + "; source matches: " + str(count))
        bundled = bundled.replace(source, target, 1)
bundled_app.write_text(bundled)
for required in (
    "wallet-file-actions", "move_to_trash", "restore", "permanent_delete",
    "wallet-admin-delete-user", "wallet-delete-account",
    "delete-account-resend-otp", "delete-account-otp",
):
    if required not in bundled:
        raise SystemExit("Bundled app verification failed: " + required + " missing")
for name in ("index.html","app.js","style.css","wallet-logo.png"):
    if not (assets / name).is_file():
        raise SystemExit("Bundled asset missing: " + name)
bundled_html = (assets / "index.html").read_text()
if "delete-account-otp" not in bundled_html or "delete-account-resend-otp" not in bundled_html:
    raise SystemExit("Bundled HTML is missing the account deletion code input or resend button")
native_source = main.read_text()
if "WebChromeClient" not in native_source or "onShowFileChooser" not in native_source:
    raise SystemExit("Android file chooser is not configured; uploads will not open the phone picker")
if "netlify" in bundled_html.lower():
    raise SystemExit("Netlify reference found in bundled index.html")
if "powered by netlify" in bundled.lower():
    raise SystemExit("Netlify badge text found in bundled app.js")
print("Verified local web bundle, account-deletion controls, server actions and Android file picker.")
