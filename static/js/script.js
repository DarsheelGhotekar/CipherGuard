'use strict';
const form = document.querySelector('#file-form');
if (form) {
  const file = document.querySelector('#file'), drop = document.querySelector('#drop');
  const info = document.querySelector('#file-info'), status = document.querySelector('#status');
  const download = document.querySelector('#download'), submit = document.querySelector('#submit');
  const password = document.querySelector('#password'), confirm = document.querySelector('#confirm');
  const toggle = document.querySelector('#toggle');
  let resultUrl = null, expiry;
  function mask() {
    password.type = 'password';
    if (confirm) confirm.type = 'password';
    toggle.textContent = 'Show';
  }
  document.addEventListener('visibilitychange', () => { if (document.hidden) mask(); });
  form.addEventListener('input', () => { clearResult(); show(''); });
  function clearResult() { clearTimeout(expiry); if (resultUrl) URL.revokeObjectURL(resultUrl); resultUrl = null; download.hidden = true; download.removeAttribute('href'); }
  function show(message, type = '') { status.textContent = message; status.className = type; }
  function selected() { clearResult(); show(''); const f = file.files[0]; info.textContent = f ? `${f.name} · ${(f.size / 1024).toFixed(1)} KiB` : 'No file selected'; }
  file.addEventListener('change', selected);
  for (const event of ['dragover','dragenter']) drop.addEventListener(event, e => { e.preventDefault(); drop.classList.add('active'); });
  drop.addEventListener('dragleave', () => drop.classList.remove('active'));
  drop.addEventListener('drop', e => { e.preventDefault(); drop.classList.remove('active'); if (submit.disabled) return; if (e.dataTransfer.files.length !== 1) { show('Select one file only.', 'error'); return; } file.files = e.dataTransfer.files; selected(); });
  toggle.addEventListener('click', () => { const visible = password.type === 'password'; password.type = visible ? 'text' : 'password'; if (confirm) confirm.type = password.type; toggle.textContent = visible ? 'Hide' : 'Show'; });
  form.addEventListener('reset', () => { clearResult(); show(''); info.textContent = 'No file selected'; password.type = 'password'; if (confirm) confirm.type = 'password'; toggle.textContent = 'Show'; });
  form.addEventListener('submit', async e => {
    e.preventDefault(); clearResult();
    if (!file.files[0] || !file.files[0].size) { show('Select a non-empty file.', 'error'); return; }
    if (confirm && password.value !== confirm.value) { show('Passwords do not match.', 'error'); return; }
    const data = new FormData(form);
    mask();
    password.value = '';
    if (confirm) confirm.value = '';
    const controls = [...form.querySelectorAll('input,button')]; controls.forEach(c => c.disabled = true); show('Processing securely…');
    try {
      const response = await fetch(location.pathname, {method:'POST', body:data, redirect:'error', mode:'same-origin'});
      if (!response.ok) { const error = await response.json().catch(() => ({})); throw new Error(error.error || 'Request failed.'); }
      const disposition = response.headers.get('Content-Disposition') || '';
      // Flask sends a Unicode filename* alongside a plain ASCII fallback.
      const utf8 = /(?:^|;)\s*filename\*=UTF-8''([^;]+)/i.exec(disposition);
      const match = /filename="([^"]+)"|filename=([^;]+)/i.exec(disposition);
      download.download = utf8 ? decodeURIComponent(utf8[1]) : match ? (match[1] || match[2]).trim() : 'cipherguard-result';
      resultUrl = URL.createObjectURL(await response.blob()); download.href = resultUrl; download.hidden = false;
      show('Ready to download. This link expires in 10 minutes.', 'success');
      expiry = setTimeout(() => { form.reset(); show('Link expired. Select your file again.'); }, 600000);
    } catch (error) { show(error.message, 'error'); }
    finally { controls.forEach(c => c.disabled = false); }
  });
  window.addEventListener('pagehide', () => form.reset());
}
