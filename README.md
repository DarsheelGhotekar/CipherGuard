# CipherGuard — Secure File Encryption & Decryption

A local college cybersecurity web application using Flask, HTML, CSS, JavaScript and real AES-256-GCM. It processes one explicitly selected file at a time and never modifies the original.

## Windows setup (Python 3.11 or newer)

Extract the ZIP, open the CipherGuard folder in VS Code, and open a Command Prompt terminal in that folder. Run:

```bat
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app.py
```

Open http://127.0.0.1:5000 in your browser. Stop the server with Ctrl+C. No activation or PowerShell execution-policy change is necessary.

## Usage

Choose Encrypt File, select a non-empty file (up to 100 MiB), enter and confirm a unique password of at least 12 characters, and click Encrypt file. Download the .enc result. To recover it, choose Decrypt File, upload the .enc file and enter the same password. Download the restored file. Keep backups. A lost password cannot be recovered by this application.

## Structure

- app.py: Flask routes, upload validation, response security headers, temporary downloads.
- encryption.py: format constants, PBKDF2 and streaming AES-GCM encryption.
- decryption.py: authenticated decryption and metadata validation.
- templates/: dashboard, forms, shared layout and security information.
- static/: responsive styling and interactive upload/download behavior.
- uploads/: reserved, intentionally unused.
- test_cipherguard.py and test_web.py: automated tests.

## How it works

AES is a symmetric block cipher. AES-256 uses a 32-byte key. GCM combines counter-mode encryption with authentication, producing a 16-byte tag. The tag detects changes to ciphertext and authenticated header data. It does not establish the identity of a person who knows the password.

Encryption generates a random 16-byte salt and 12-byte nonce using the operating system random generator. PBKDF2-HMAC-SHA256 runs 600,000 iterations to derive a 32-byte key from the password and salt. The salt prevents identical passwords from automatically producing identical keys; the nonce must not be reused with the same key. Neither needs to be secret. The filename and file contents are encrypted, and the header is authenticated as additional data. Files are processed in 1 MiB chunks.

Format CG01 (binary, big endian): 4-byte magic | 16-byte salt | 12-byte nonce | ciphertext | 16-byte tag. The encrypted plaintext begins with a 2-byte filename length, followed by UTF-8 filename bytes and original file bytes. The format version fixes the KDF parameters. This is a custom format, not compatible with arbitrary .enc files.

Decryption reads the header and tag, derives the same key, and processes ciphertext into a private temporary stream. It verifies the GCM tag before copying any plaintext into the download stream. Incorrect passwords or tampering cause verification failure. The original file bytes are preserved exactly; filenames are sanitized for safe downloads and may change (especially Unicode names).

## Testing

```bat
.venv\Scripts\python.exe -m unittest -v test_cipherguard test_web
```

Manual browser tests: encrypt a real PDF, decrypt it, and compare SHA-256 hashes using `certutil -hashfile "original.pdf" SHA256` and `certutil -hashfile "restored.pdf" SHA256`. The hashes must match. Try a wrong password, a truncated or modified copy of an encrypted file, a PNG/JPG, a ZIP, and a zero-byte file. The first two invalid cases and the empty file must show errors. Test drag-and-drop, show/hide, reset and downloads. Browser download collision handling prevents server-side overwrites; choose a different destination if your browser asks to replace a file.

## Security and limitations

This is a localhost-only educational application, not an audited production service. No persistent upload directory, database, password logging or hardcoded production keys. Downloads are returned only to the initiating request, without public file IDs. Temporary streams close after processing or response transmission. The OS and Flask may spool data to disk; closing files is not secure erasure. Passwords exist transiently in memory and travel over local HTTP. Do not expose the development server to a network; production would require HTTPS, authentication, CSRF protection, rate limiting and deployment hardening. The browser buffers the result as a Blob, so memory use can grow with file size. The 100 MiB cap limits resource consumption. Use strong unique passwords and keep backups. The application does not scan files for malware.

## Build verification

Core tests were executed in the build environment. Flask was not installed there and package installation was blocked by network restrictions, so the included web tests and browser workflow must be run after local installation. No claim of full end-to-end verification is made.
