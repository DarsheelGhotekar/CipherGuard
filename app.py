"""Local Flask application. No accounts, persistent uploads or download IDs."""
import re
from threading import BoundedSemaphore
import tempfile
from flask import Flask, render_template, request, send_file, jsonify
from werkzeug.exceptions import RequestEntityTooLarge
from encryption import encrypt_file, LIMIT
from decryption import decrypt_file

app = Flask(__name__)
app.config.update(
    TRUSTED_HOSTS=['localhost', '127.0.0.1'],
    MAX_CONTENT_LENGTH=LIMIT + 2 * 1024 * 1024,
    MAX_FORM_MEMORY_SIZE=256 * 1024,
    MAX_FORM_PARTS=4,
)
# Bound concurrent parsing and key derivation in the local process.
jobs = BoundedSemaphore(2)


def download_name(name):
    """Preserve Unicode in attachment names. Never use these names as disk paths."""
    leaf = name.replace('\\', '/').rsplit('/', 1)[-1]
    leaf = re.sub(r'[:*?"<>|\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]', '_', leaf).strip(' .')
    stem = leaf.partition('.')[0].rstrip()
    if re.fullmatch(r'CON|PRN|AUX|NUL|(?:COM|LPT)[0-9¹²³]', stem, re.I):
        leaf = '_' + leaf
    return leaf or 'file'


def weak_password(value):
    """Match the browser meter's Weak category for new encryption only."""
    return (len(value) < 12 or len(set(value)) < 6
            or value.lower().startswith(('password', 'qwerty', '123456', 'letmein',
                                         'cipherguard', 'abc123', 'admin', 'welcome'))
            or bool(re.fullmatch(r'(.{1,12})\1+', value, re.I)))


@app.after_request
def security_headers(response):
    response.headers['Referrer-Policy'] = 'same-origin'
    response.headers['Cross-Origin-Resource-Policy'] = 'same-origin'
    response.headers['Cross-Origin-Opener-Policy'] = 'same-origin'
    response.headers['Permissions-Policy'] = 'camera=(), microphone=(), geolocation=()'
    response.headers['Cache-Control'] = 'no-store'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['Content-Security-Policy'] = "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    return response

@app.errorhandler(RequestEntityTooLarge)
def too_large(error):
    return jsonify(error='Upload exceeds the allowed size.'), 413

@app.get('/')
def home():
    return render_template('index.html')

@app.get('/about')
def about():
    return render_template('about.html')

@app.route('/encrypt', methods=['GET', 'POST'])
@app.route('/decrypt', methods=['GET', 'POST'])
def process():
    encrypting = request.path == '/encrypt'
    if request.method == 'GET':
        return render_template('encrypt.html' if encrypting else 'decrypt.html')
    # Reject cross-origin browser submissions to this local service.
    if (request.headers.get('Origin') != request.host_url.rstrip('/')
            or request.headers.get('Sec-Fetch-Site', 'same-origin') != 'same-origin'):
        return jsonify(error='Cross-site request rejected.'), 403
    if request.mimetype != 'multipart/form-data':
        return jsonify(error='Use the file upload form.'), 415
    if not jobs.acquire(blocking=False):
        return jsonify(error='Busy processing files. Try again shortly.'), 429
    try:
        return handle_upload(encrypting)
    finally:
        jobs.release()


def handle_upload(encrypting):
    if (list(request.files) != ['file'] or len(request.files.getlist('file')) != 1
            or set(request.form) - {'password', 'confirm', 'private_name'}
            or any(len(request.form.getlist(k)) != 1 for k in request.form)):
        return jsonify(error='Use one file and one value per field.'), 400
    upload = request.files.get('file')
    password = request.form.get('password', '')
    if not upload or not upload.filename:
        return jsonify(error='Select a file.'), 400
    if not password or len(password) > 1024:
        return jsonify(error='Enter a valid password.'), 400
    if encrypting and (len(password) < 12 or password != request.form.get('confirm')):
        return jsonify(error='Use at least 12 characters and matching passwords.'), 400
    if encrypting and weak_password(password):
        return jsonify(error='Choose a stronger password. Try several unrelated words.'), 400
    if not encrypting and not upload.filename.lower().endswith('.enc'):
        return jsonify(error='Select a .enc file.'), 400
    output = tempfile.TemporaryFile()
    try:
        if encrypting:
            name = download_name(upload.filename)
            encrypt_file(upload.stream, output, password, name)
            name = 'protected.enc' if request.form.get('private_name') else name + '.enc'
        else:
            name = download_name(decrypt_file(upload.stream, output, password))
        response = send_file(output, as_attachment=True, download_name=name,
                             mimetype='application/octet-stream', conditional=False)
        # Werkzeug's file wrapper closes the temporary stream after transmission.
        return response
    except UnicodeError:
        output.close()
        return jsonify(error='Invalid filename encoding.'), 400
    except ValueError as exc:
        output.close()
        return jsonify(error=str(exc)), 400
    except Exception:
        output.close()
        app.logger.error('File processing failed.')
        return jsonify(error='File processing failed. Please try again.'), 500

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=False)
