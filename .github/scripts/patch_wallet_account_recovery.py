#!/usr/bin/env python3
from pathlib import Path
import sys

root=Path(sys.argv[1]).resolve()
app=root/'app.js'
css=root/'style.css'
if not app.is_file() or not css.is_file():
    raise SystemExit('Wallet source files missing')
s=app.read_text(encoding='utf-8')
if 'WALLET_ACCOUNT_RECOVERY_V1' in s:
    raise SystemExit('Account recovery patch already applied')

s += r"""
/* WALLET_ACCOUNT_RECOVERY_V1 */
(()=>{
 const el=(tag,cls,text)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=text;return n};
 function makeDialog(title){
  const shade=el('div','wallet-recovery-shade'),panel=el('section','wallet-recovery-panel'),head=el('h3','',title),close=el('button','wallet-recovery-close','×');
  close.type='button';close.onclick=()=>shade.remove();panel.append(head,close);shade.append(panel);document.body.append(shade);return {shade,panel};
 }
 function addRecoverySetup(){
  const settings=document.getElementById('settings-page'),profile=document.getElementById('profile-form');
  if(!settings||!profile||document.getElementById('wallet-recovery-setup'))return;
  const section=el('section','wallet-recovery-tools');section.id='wallet-recovery-setup';
  section.append(el('h3','', 'Account recovery code'));
  section.append(el('p','tiny muted','Create a one-time backup code now. If you later lose access to your Gmail, this code can help you set a new account password. Keep it somewhere private and separate from this phone.'));
  const generate=el('button','secondary-btn','Generate / replace recovery code');generate.type='button';
  const status=el('p','message','');status.setAttribute('role','status');
  generate.onclick=async()=>{
   if(!client||!currentUser)return status.textContent='Sign in again before creating a recovery code.';
   if(!await walletActionDialog({title:'Create a new recovery code?',message:'A new code will replace any previous code. The code is shown only once. Save it somewhere private.',confirmLabel:'Generate code'}))return;
   generate.disabled=true;status.textContent='Creating secure recovery code…';
   try{
    const {data,error}=await client.functions.invoke('wallet-account-recovery',{body:{action:'create_code'}});
    if(error)throw new Error(await functionErrorMessage(error));
    if(!data?.success||!data?.recovery_code)throw new Error(data?.error||'The server did not return a recovery code.');
    const dlg=makeDialog('Your one-time recovery code');
    const note=el('p','tiny muted','Copy and save this code in a secure place outside this phone. It will not be shown again.');
    const field=el('textarea','wallet-recovery-code',data.recovery_code);field.readOnly=true;field.rows=3;
    const copy=el('button','primary-btn','Copy recovery code');copy.type='button';
    const saved=el('p','message','');copy.onclick=async()=>{try{await navigator.clipboard.writeText(data.recovery_code);saved.textContent='Copied. Now save it in a secure place.'}catch{field.focus();field.select();try{document.execCommand('copy');saved.textContent='Copied. Now save it in a secure place.'}catch{saved.textContent='Select the code above and copy it manually.'}}};
    dlg.panel.append(note,field,copy,saved);
    status.textContent='Recovery code created. Save it before leaving this screen.';
   }catch(e){status.textContent='Could not create recovery code: '+(e.message||'Unknown error')}
   finally{generate.disabled=false}
  };
  section.append(generate,status);profile.after(section);
 }
 function addRecoveryLoginLink(){
  const form=document.getElementById('login-form');
  if(!form||document.getElementById('wallet-recovery-login'))return;
  const b=el('button','text-btn','Recover account with backup code');b.id='wallet-recovery-login';b.type='button';b.onclick=openRecoveryForm;
  const forgot=document.getElementById('forgot-btn');if(forgot)forgot.after(b);else form.append(b);
 }
 function openRecoveryForm(){
  if(!client)return;
  const dlg=makeDialog('Recover your wallet account');
  const form=el('form','wallet-recovery-form');
  const emailLabel=el('label','','Account Gmail');const email=el('input');email.type='email';email.required=true;email.autocomplete='email';email.value=document.getElementById('login-email')?.value||'';emailLabel.append(email);
  const codeLabel=el('label','','64-character backup recovery code');const code=el('input');code.type='text';code.required=true;code.minLength=64;code.maxLength=64;code.autocomplete='off';code.spellcheck=false;codeLabel.append(code);
  const passLabel=el('label','','New password (at least 8 characters)');const pass=el('input');pass.type='password';pass.required=true;pass.minLength=8;pass.maxLength=128;pass.autocomplete='new-password';passLabel.append(pass);
  const confirmLabel=el('label','','Confirm new password');const confirm=el('input');confirm.type='password';confirm.required=true;confirm.minLength=8;confirm.maxLength=128;confirm.autocomplete='new-password';confirmLabel.append(confirm);
  const submit=el('button','primary-btn','Verify code and set new password');submit.type='submit';
  const status=el('p','message','');status.setAttribute('role','status');
  form.append(emailLabel,codeLabel,passLabel,confirmLabel,submit,status);dlg.panel.append(el('p','tiny muted','This method works only if you created and safely saved a recovery code before losing Gmail access.'),form);
  form.onsubmit=async e=>{
   e.preventDefault();
   if(pass.value!==confirm.value){status.textContent='The two passwords do not match.';return}
   submit.disabled=true;status.textContent='Verifying recovery code…';
   try{
    const {data,error}=await client.functions.invoke('wallet-account-recovery',{body:{action:'recover',email:email.value.trim(),recovery_code:code.value.trim(),new_password:pass.value}});
    if(error)throw new Error(await functionErrorMessage(error));
    if(!data?.success)throw new Error(data?.error||'Recovery could not be verified.');
    dlg.shade.remove();
    const loginEmail=document.getElementById('login-email'),loginPassword=document.getElementById('login-password');
    if(loginEmail)loginEmail.value=email.value.trim();if(loginPassword)loginPassword.value='';
    say('auth-message','Password updated. Sign in with your email and new password.');
   }catch(err){status.textContent=err.message||'Recovery failed.'}
   finally{submit.disabled=false}
  };
 }
 addRecoverySetup();addRecoveryLoginLink();
 const observer=new MutationObserver(()=>{addRecoverySetup();addRecoveryLoginLink()});
 observer.observe(document.body,{childList:true,subtree:true});
})();
"""
app.write_text(s,encoding='utf-8')
c=css.read_text(encoding='utf-8')+r"""
.wallet-recovery-tools{margin:14px 0;padding:14px;border:1px solid #d8b45b66;border-radius:13px;background:#1025440d}
.wallet-recovery-tools h3{margin-top:0}
.wallet-recovery-shade{position:fixed;inset:0;z-index:10020;display:grid;place-items:center;padding:14px;background:#020817dd}
.wallet-recovery-panel{position:relative;display:flex;flex-direction:column;gap:10px;width:min(100%,460px);max-height:90dvh;overflow:auto;padding:20px;border:1px solid #d8b45b;border-radius:16px;background:#102544;color:#f4e8c8;box-shadow:0 18px 60px #0009}
.wallet-recovery-panel h3{margin:0 34px 4px 0}
.wallet-recovery-close{position:absolute;right:12px;top:10px;border:0;background:transparent;color:inherit;font-size:26px}
.wallet-recovery-form{display:grid;gap:11px}
.wallet-recovery-form label{display:grid;gap:5px;font-size:13px}
.wallet-recovery-form input,.wallet-recovery-code{width:100%;box-sizing:border-box;padding:11px;border:1px solid #d8b45b66;border-radius:9px;background:#07182f;color:#fff;font:inherit}
.wallet-recovery-code{font-family:monospace;overflow-wrap:anywhere}
.wallet-recovery-form button,.wallet-recovery-panel>.primary-btn{min-height:42px}
"""
css.write_text(c,encoding='utf-8')
print('Added one-time backup-code account recovery UI.')
