# CipherGuard

Encrypt a file with a passphrase and recover its contents with the same passphrase. Both editions use the CG01 file format, so you can encrypt in one edition and decrypt in the other.

[Open the browser edition](https://cipherguard.navymotor64.chatgpt.site/)

## Choose an edition

| Edition | Where files go | How to start |
| --- | --- | --- |
| Browser | A Web Worker processes the file on your device. The app does not upload the file or password. | Open the link above or serve the root `index.html` over HTTPS or localhost. |
| Python and Flask | The browser sends your file and password to the local Python process on your computer. | Follow the Windows steps below. |

## Protect and recover a file

1. Drop one file anywhere on Home to see its name and size. A .enc file opens Decrypt File. Other files open Encrypt File. You can also choose a mode and browse for a file. Original files must be non-empty and at most 100 MiB.
2. Enter a unique passphrase twice. Use at least 12 characters. The browser requires a rating of Fair or higher. The meter is an estimate. Both editions reject weak patterns such as `aaaaaaaaaaaa` for new files.
3. Download the encrypted copy. For example, `मेरी फ़ाइल.txt` becomes `मेरी फ़ाइल.txt.enc`. Select **Hide the original name** before encryption to save as `protected.enc` instead. The original name is inside the encrypted payload. Approximate size remains visible.
4. Select **Decrypt File**, choose the encrypted copy and enter the original passphrase. Older files still accept their original passwords.
5. Save the restored file separately and check its contents before removing any original. Keep a backup. There is no password reset.

A wrong password or damaged file prevents recovery. Check the password and try an unchanged copy. Other applications may use different formats for files ending in `.enc`.

## Windows setup for Flask

On Windows, extract the complete folder and double-click **Start-CipherGuard.cmd** to create a local environment, install dependencies and start Flask. Stop any older instance first. The first run needs an internet connection and Python on PATH.

For manual setup, use Python 3.12 with the dependencies in [requirements.txt](requirements.txt), including `cryptography>=50,<51`. Open PowerShell in the folder containing `app.py`.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Open [localhost](http://127.0.0.1:5000/) and press Ctrl+C in the terminal to stop the server. Keep the development server on your own computer. Flask may write temporary files to disk. Closing them does not guarantee secure erasure.

## Privacy and local access

Both pages clear the password fields when processing starts and hide visible passwords when the tab is hidden. The page revokes the result link after a ten-minute timer or on reset. Background tabs can delay timers. Downloaded copies remain on your device. These steps cannot guarantee memory erasure.

Flask accepts localhost and 127.0.0.1 hostnames. POSTs require a matching Origin and multipart form. Each process handles at most two simultaneous file operations. These checks do not authenticate users. Keep Flask on loopback and use the browser edition for public sharing.

## Implementation and limits

- The root [index.html](index.html) includes the Web Crypto implementation, background worker and password meter. Its progress bar shows bytes read, then switches to an activity indicator during cryptographic operations. Flask shows transfer progress and activity while Python processes the file. Large files require available browser memory.
- The browser page uses a hash-based Content Security Policy. Recalculate the corresponding SHA-256 hash in the policy after editing the inline script or style. Use the browser Network panel to check for uploads during processing.
- [app.py](app.py) serves the separate Flask interface from `templates/` and `static/`. It preserves Unicode download names while removing path components and unsafe characters. Names discarded by earlier versions cannot be reconstructed.
- [encryption.py](encryption.py) and [decryption.py](decryption.py) process file data in 1 MiB chunks. Each encryption uses a fresh 16-byte salt and 12-byte IV. PBKDF2-HMAC-SHA256 derives a 256-bit key in 600,000 iterations.
- CG01 stores a 32-byte authenticated header (magic, salt and IV), AES-256-GCM ciphertext and a 16-byte tag. The encrypted payload contains a two-byte big-endian filename length, UTF-8 filename and file contents. The app checks the tag before offering a download.
- CipherGuard has not been independently audited. Use an audited tool for highly sensitive information.

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest -v test_cipherguard test_web
```

The 16 Python tests cover file recovery, tampering, wrong passwords, Flask routes, Hindi filenames, unsafe path components and compatibility with older passwords. For a browser check, try encrypting with a repeated character, then use a unique passphrase and compare the restored file with the original.

## License

[MIT License](LICENSE) · Copyright (c) 2026 Darsheel Ghotekar
