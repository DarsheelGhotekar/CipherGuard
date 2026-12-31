'use strict';

function readableSize(n) {
  if (n < 1024) return n + (n === 1 ? ' byte' : ' bytes');
  return n < 1048576 ? (n/1024).toFixed(1)+' KiB' : (n/1048576).toFixed(2)+' MiB';
}
function describeFile(input, info) {
  const f = input.files[0];
  info.classList.toggle('chosen', !!f);
  info.textContent = f ? f.name+' · '+readableSize(f.size) : 'No file selected';
}
function fileDrag(e) {
  return Array.from(e.dataTransfer.types).includes('Files');
}
function dismissDrop() { document.body.classList.remove('dragging'); }
window.addEventListener('dragover', e => {
  if (!fileDrag(e)) return;
  e.preventDefault();
  const busy = document.querySelector('#file:disabled');
  e.dataTransfer.dropEffect = busy ? 'none' : 'copy';
  if (!busy) document.body.classList.add('dragging');
});
window.addEventListener('dragleave', e => { if (!e.relatedTarget) dismissDrop(); });
window.addEventListener('blur', dismissDrop);
window.addEventListener('dragend', dismissDrop);
window.addEventListener('drop', async e => {
  dismissDrop();
  if (!fileDrag(e)) return;
  e.preventDefault();
  if (document.querySelector('#file:disabled')) return;
  const files = e.dataTransfer.files;
  const picked = files[0];
  const directory = e.dataTransfer.items[0]?.webkitGetAsEntry?.()?.isDirectory;
  const problem = files.length !== 1 || directory ? 'Drop one file at a time, not a folder.'
    : !picked.size ? 'Choose a non-empty file.' : '';
  const decrypt = /\.enc$/i.test(picked?.name || '');
  // Copy the file while the drop event still grants access.
  const transfer = new DataTransfer();
  if (!problem) transfer.items.add(picked);
  let input = document.querySelector('#file');
  if (!input) {
    const route = decrypt ? '/decrypt' : '/encrypt';
    const page = location.href;
    if (opening) return;
    opening = true;
    try {
      const response = await fetch(route, {mode:'same-origin', redirect:'error'});
      const doc = new DOMParser().parseFromString(await response.text(), 'text/html');
      if (!response.ok || !doc.querySelector('#file-form')) throw new Error();
      if (location.href !== page) return;
      history.pushState(null, '', route);
      window.addEventListener('popstate', () => location.reload(), {once:true});
      document.querySelector('main').replaceChildren(doc.querySelector('.formwrap'));
      setup(document.querySelector('#file-form'));
      input = document.querySelector('#file');
    } catch {
      window.alert('Could not open the file form. Open Encrypt File or Decrypt File and try again.');
      return;
    } finally { opening = false; }
  }
  input.files = transfer.files;
  input.dispatchEvent(new Event('change'));
  if (problem || (!decrypt && location.pathname === '/decrypt')) {
    const status = document.querySelector('#status');
    status.className='error';
    status.textContent=problem || 'Choose a .enc file for decryption.';
  }
  document.querySelector('#drop').scrollIntoView({block:'nearest'});
});

let opening = false;
const initial = document.querySelector('#file-form');
if (initial) setup(initial);
function setup(form) {
  const bar = document.querySelector('#bar');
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
  function clearResult() { bar.hidden = true; clearTimeout(expiry); if (resultUrl) URL.revokeObjectURL(resultUrl); resultUrl = null; download.hidden = true; download.removeAttribute('href'); }
  function show(message, type = '') { status.textContent = message; status.className = type; }
  file.addEventListener('change', () => {
    clearResult();
    show('');
    describeFile(file,info);
  });
  toggle.addEventListener('click', () => { const visible = password.type === 'password'; password.type = visible ? 'text' : 'password'; if (confirm) confirm.type = password.type; toggle.textContent = visible ? 'Hide' : 'Show'; });
  form.addEventListener('reset', () => { clearResult(); show(''); info.classList.remove('chosen'); info.textContent = 'No file selected'; password.type = 'password'; if (confirm) confirm.type = 'password'; toggle.textContent = 'Show'; });
  function send(data) {
    return new Promise((resolve,reject) => {
      const xhr = new XMLHttpRequest();
      xhr.open('POST',location.pathname);
      xhr.responseType = 'blob';
      const progress = (event,label) => {
        if (event.lengthComputable && event.total) {
          bar.value = Math.floor(100*event.loaded/event.total);
          show(label+' · '+bar.value+'%');
        } else {
          bar.removeAttribute('value');
          show(label+' · '+readableSize(event.loaded));
        }
      };
      xhr.upload.onprogress = e => progress(e,'Sending to local Python');
      xhr.upload.onload = () => {
        bar.removeAttribute('value');
        show(confirm ? 'Encrypting…' : 'Decrypting and verifying…');
      };
      xhr.onprogress = e => progress(e,'Receiving result');
      xhr.onerror = xhr.onabort = () => reject(new Error('Connection to local Python interrupted.'));
      xhr.onload = () => resolve(new Response(xhr.response, {
        status:xhr.status, headers:{'Content-Disposition':xhr.getResponseHeader('Content-Disposition') || ''}
      }));
      bar.hidden = false;
      bar.value = 0;
      xhr.send(data);
    });
  }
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
      const response = await send(data);
      if (!response.ok) { const error = await response.json().catch(() => ({})); throw new Error(error.error || 'Request failed.'); }
      const disposition = response.headers.get('Content-Disposition') || '';
      // Flask sends a Unicode filename* alongside a plain ASCII fallback.
      const utf8 = /(?:^|;)\s*filename\*=UTF-8''([^;]+)/i.exec(disposition);
      const match = /filename="([^"]+)"|filename=([^;]+)/i.exec(disposition);
      download.download = utf8 ? decodeURIComponent(utf8[1]) : match ? (match[1] || match[2]).trim() : 'cipherguard-result';
      resultUrl = URL.createObjectURL(await response.blob()); download.href = resultUrl; download.hidden = false;
      bar.value = 100; show('100% · Ready to download. This link expires in 10 minutes.', 'success');
      expiry = setTimeout(() => { form.reset(); show('Link expired. Select your file again.'); }, 600000);
    } catch (error) { bar.hidden = true; show(error.message, 'error'); }
    finally { controls.forEach(c => c.disabled = false); }
  });
  window.addEventListener('pagehide', () => form.reset());
}
