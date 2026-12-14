"""Phone2Clip: send images, text, files and videos from your phone straight to the Windows clipboard.

Receives HTTP POSTs on port 8765 (protected by the secret key in token.txt) and puts each item
on the clipboard: text as text, images as images, files/videos as pasteable files.
Normally started by the 'Phone2Clip' scheduled task that install.ps1 creates. See README.md."""
import ctypes, http.server, io, os, re, struct, threading, time, urllib.parse
from ctypes import wintypes as W

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = 8765
TOKEN_FILE = os.path.join(HERE, "token.txt")
if not os.path.exists(TOKEN_FILE):
    import secrets
    open(TOKEN_FILE, "w").write(secrets.token_urlsafe(16))
TOKEN = open(TOKEN_FILE).read().strip()
SAVE = os.path.join(os.path.expanduser("~"), "Pictures", "FromPhone")
os.makedirs(SAVE, exist_ok=True)

try:
    from PIL import Image
except ImportError:
    Image = None
try:
    import pillow_heif
    pillow_heif.register_heif_opener()
    HEIF = True
except ImportError:
    HEIF = False

# ---------- Windows clipboard (in-process, no PowerShell) ----------
u32 = ctypes.WinDLL("user32", use_last_error=True)
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
u32.OpenClipboard.argtypes = [W.HWND]; u32.OpenClipboard.restype = W.BOOL
u32.EmptyClipboard.restype = W.BOOL
u32.CloseClipboard.restype = W.BOOL
u32.SetClipboardData.argtypes = [W.UINT, W.HANDLE]; u32.SetClipboardData.restype = W.HANDLE
u32.RegisterClipboardFormatW.argtypes = [W.LPCWSTR]; u32.RegisterClipboardFormatW.restype = W.UINT
k32.GlobalAlloc.argtypes = [W.UINT, ctypes.c_size_t]; k32.GlobalAlloc.restype = W.HGLOBAL
k32.GlobalLock.argtypes = [W.HGLOBAL]; k32.GlobalLock.restype = W.LPVOID
k32.GlobalUnlock.argtypes = [W.HGLOBAL]
CF_UNICODETEXT, CF_DIB, CF_HDROP = 13, 8, 15
CF_PNG = u32.RegisterClipboardFormatW("PNG")
CLIP_LOCK = threading.Lock()


def _hglobal(data: bytes):
    h = k32.GlobalAlloc(0x0002, len(data))  # GMEM_MOVEABLE
    p = k32.GlobalLock(h)
    ctypes.memmove(p, data, len(data))
    k32.GlobalUnlock(h)
    return h


def set_clipboard(items):
    """items: list of (format, bytes). Replaces the clipboard contents."""
    with CLIP_LOCK:
        for _ in range(40):
            if u32.OpenClipboard(None):
                break
            time.sleep(0.05)
        else:
            raise RuntimeError("clipboard busy")
        try:
            u32.EmptyClipboard()
            for fmt, data in items:
                u32.SetClipboardData(fmt, _hglobal(data))
        finally:
            u32.CloseClipboard()


def clip_text(text):
    set_clipboard([(CF_UNICODETEXT, (text + "\0").encode("utf-16-le"))])


def clip_image(path):
    im = Image.open(path)
    im.load()
    if im.format == "PNG":
        png = open(path, "rb").read()  # already PNG: no re-encode
    else:
        buf = io.BytesIO()
        im.convert("RGBA" if "A" in im.getbands() else "RGB").save(buf, "PNG", compress_level=0)
        png = buf.getvalue()
    bmp = io.BytesIO()
    im.convert("RGB").save(bmp, "BMP")
    set_clipboard([(CF_DIB, bmp.getvalue()[14:]), (CF_PNG, png)])


BATCH = []          # items sent back to back get pasted together
BATCH_GAP = 20      # seconds allowed between the end of one upload and the next
LAST_DONE = [0.0]


def add_to_batch(path, started):
    if started - LAST_DONE[0] > BATCH_GAP:  # gap = previous finished -> this one started
        BATCH.clear()
    BATCH.append(path)
    return len(BATCH)


u32.GetClipboardData.argtypes = [W.UINT]; u32.GetClipboardData.restype = W.HANDLE
u32.IsClipboardFormatAvailable.argtypes = [W.UINT]; u32.IsClipboardFormatAvailable.restype = W.BOOL
# Password managers mark secrets with these formats; we never hand those out.
PRIVATE_FORMATS = [u32.RegisterClipboardFormatW(n) for n in
                   ("ExcludeClipboardContentFromMonitorProcessing", "Clipboard Viewer Ignore")]
MAX_SEND = 300 * 1024 * 1024


def read_clipboard():
    """Returns (kind, payload): ('private'|'empty', None), ('text', str), ('image', PIL.Image) or ('files', [paths])."""
    with CLIP_LOCK:
        for _ in range(40):
            if u32.OpenClipboard(None):
                break
            time.sleep(0.05)
        else:
            raise RuntimeError("clipboard busy")
        try:
            if any(u32.IsClipboardFormatAvailable(f) for f in PRIVATE_FORMATS):
                return "private", None
            has_files = u32.IsClipboardFormatAvailable(CF_HDROP)
            has_image = u32.IsClipboardFormatAvailable(CF_DIB) or u32.IsClipboardFormatAvailable(CF_PNG)
            text = None
            if not (has_files or has_image) and u32.IsClipboardFormatAvailable(CF_UNICODETEXT):
                h = u32.GetClipboardData(CF_UNICODETEXT)
                p = k32.GlobalLock(h)
                text = ctypes.wstring_at(p)
                k32.GlobalUnlock(h)
        finally:
            u32.CloseClipboard()
    if text:
        return "text", text
    if (has_files or has_image) and Image:
        from PIL import ImageGrab
        got = ImageGrab.grabclipboard()
        if isinstance(got, list) and got:
            return "files", got
        if got is not None and not isinstance(got, list):
            return "image", got
    return "empty", None


def pack_files(paths):
    """One file -> (name, bytes); several files or a folder -> a zip."""
    import zipfile
    if len(paths) == 1 and os.path.isfile(paths[0]):
        if os.path.getsize(paths[0]) > MAX_SEND:
            raise ValueError("file is over 300 MB")
        return os.path.basename(paths[0]), open(paths[0], "rb").read()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
        for p in paths:
            if os.path.isdir(p):
                for root, _, files in os.walk(p):
                    for f in files:
                        full = os.path.join(root, f)
                        z.write(full, os.path.relpath(full, os.path.dirname(p)))
            else:
                z.write(p, os.path.basename(p))
            if buf.tell() > MAX_SEND:
                raise ValueError("files are over 300 MB")
    return "From laptop.zip", buf.getvalue()


def clip_files(paths):
    data = "".join(p + "\0" for p in paths) + "\0"
    dropfiles = struct.pack("<IiiII", 20, 0, 0, 0, 1)  # pFiles, pt.x, pt.y, fNC, fWide
    set_clipboard([(CF_HDROP, dropfiles + data.encode("utf-16-le"))])


# ---------- type detection ----------
def sniff(head, name):
    if head.startswith(b"\x89PNG"): return "image", ".png"
    if head.startswith(b"\xff\xd8\xff"): return "image", ".jpg"
    if head[:6] in (b"GIF87a", b"GIF89a"): return "image", ".gif"
    if head.startswith(b"BM"): return "image", ".bmp"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP": return "image", ".webp"
    if head[4:8] == b"ftyp":
        brand = head[8:12]
        if brand in (b"heic", b"heix", b"mif1", b"msf1", b"heim", b"hevc"):
            return "image", ".heic"
        return "video", ".mov" if brand == b"qt  " else ".mp4"
    if head.startswith(b"%PDF"): return "file", ".pdf"
    return None, None


def safe_name(name):
    name = os.path.basename(urllib.parse.unquote(name or "")).strip()
    return re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name)[:120]


PAGE = """<!doctype html><html><head><meta name=viewport content="width=device-width,initial-scale=1">
<title>To Laptop</title><style>
body{font-family:-apple-system,sans-serif;margin:16px;background:#111;color:#eee}
.btn{display:block;width:100%;padding:22px;font-size:20px;border-radius:14px;border:0;background:#2b6cff;color:#fff;margin:10px 0;text-align:center;box-sizing:border-box}
#paste{min-height:120px;border:2px dashed #666;border-radius:14px;padding:16px;font-size:18px;color:#aaa}
#msg{font-size:18px;margin-top:14px;min-height:24px}
</style></head><body>
<label class=btn>Choose photos, videos or files<input id=f type=file multiple hidden></label>
<div id=paste contenteditable>Tap here, hold and Paste (image or text)</div>
<a class=btn style="background:#30d158;text-decoration:none" href="clip?k=__TOKEN__" target=_blank>Get the laptop's clipboard</a>
<div id=msg></div>
<script>
const msg=document.getElementById('msg');
async function send(files){
  for(const [i,file] of [...files].entries()){
    msg.textContent='Sending '+(i+1)+'/'+files.length+'...';
    const r=await fetch('up?k=__TOKEN__&name='+encodeURIComponent(file.name||''),{method:'POST',body:file});
    msg.textContent=(r.ok?'\\u2705 ':'\\u274c ')+await r.text();
  }
}
document.getElementById('f').onchange=e=>{send(e.target.files);e.target.value=''};
const p=document.getElementById('paste');
p.addEventListener('paste',e=>{
  e.preventDefault();
  const fs=[...e.clipboardData.items].filter(x=>x.kind==='file').map(x=>x.getAsFile());
  if(fs.length)return send(fs);
  const t=e.clipboardData.getData('text/plain');
  if(t)send([new File([t],'text.txt',{type:'text/plain'})]);else msg.textContent='Nothing to send';
});
</script></body></html>"""


class H(http.server.BaseHTTPRequestHandler):
    def reply(self, code, text):
        body = text.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)

    def authed(self):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        if q.get("k", [""])[0] == TOKEN or self.headers.get("X-Key") == TOKEN:
            return q
        self.reply(404, "Wrong key")

    def send_clip(self):
        """Laptop -> phone: hand out whatever is on the Windows clipboard right now."""
        t0 = time.time()
        try:
            kind, data = read_clipboard()
            if kind in ("private", "empty"):
                # 204 = nothing to copy; the Shortcut shows a notice instead of overwriting the phone clipboard
                self.send_response(204)
                self.send_header("X-Phone2Clip", "Laptop clipboard is " + ("private (password manager)" if kind == "private" else "empty"))
                self.end_headers()
                info = kind
            elif kind == "text":
                body = data.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers(); self.wfile.write(body)
                info = f"text {len(data)} chars"
            elif kind == "image":
                buf = io.BytesIO()
                data.save(buf, "PNG")
                body = buf.getvalue()
                self.send_response(200)
                self.send_header("Content-Type", "image/png")
                self.send_header("Content-Disposition", 'inline; filename="From laptop.png"')
                self.send_header("Content-Length", str(len(body)))
                self.end_headers(); self.wfile.write(body)
                info = f"image {len(body)//1024} KB"
            else:
                import mimetypes
                name, body = pack_files(data)
                ctype = mimetypes.guess_type(name)[0] or "application/octet-stream"
                self.send_response(200)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Disposition", "attachment; filename*=UTF-8''" + urllib.parse.quote(name))
                self.send_header("Content-Length", str(len(body)))
                self.end_headers(); self.wfile.write(body)
                info = f"files {len(data)} -> {name} {len(body)//1024} KB"
        except Exception as e:
            self.reply(500, f"Laptop error: {e}")
            info = f"ERROR {e!r}"
        self.log(f"SEND {info} {int((time.time()-t0)*1000)}ms")

    def do_GET(self):
        if self.authed() is None: return
        if urllib.parse.urlparse(self.path).path.rstrip("/").endswith("/clip"):
            return self.send_clip()
        body = PAGE.replace("__TOKEN__", TOKEN).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)

    def do_POST(self):
        q = self.authed()
        if q is None: return
        t0 = time.time()
        name = safe_name(q.get("name", [""])[0])
        stamp = time.strftime("%Y%m%d-%H%M%S") + f"-{int(time.time()*1000)%1000}"
        tmp = os.path.join(SAVE, stamp + ".part")
        left = int(self.headers.get("Content-Length", 0))
        head = b""
        with open(tmp, "wb") as f:
            while left > 0:
                chunk = self.rfile.read(min(left, 1 << 20))
                if not chunk: break
                if len(head) < 64: head += chunk[:64]
                f.write(chunk); left -= len(chunk)
        size = os.path.getsize(tmp)
        info = f"name={name!r} type={self.headers.get('Content-Type')}"
        if size == 0:
            os.remove(tmp)
            self.reply(400, "Phone sent an empty item (nothing changed on the laptop)")
            return self.log(f"EMPTY {info}")
        # A shared/copied link: iOS downloads the page and sends its HTML, but the
        # link itself arrives as the name. Copy the link, not the page.
        raw_name = self.path.split("name=", 1)[1] if "name=" in self.path else ""
        link = urllib.parse.unquote(raw_name).strip()
        if re.match(r"https?://\S+$", link) and "html" in (self.headers.get("Content-Type") or "").lower():
            os.remove(tmp)
            BATCH.clear()
            clip_text(link)
            self.reply(200, f"Link copied: {link[:60]}")
            return self.log(f"link {link[:80]!r} ({size}B page ignored)")
        kind, ext = sniff(head, name)
        name_ext = os.path.splitext(name)[1].lower()
        try:
            if kind is None and size < 2_000_000:
                raw = open(tmp, "rb").read()
                try:
                    text = raw.decode("utf-8-sig")
                    if "\0" not in text:
                        kind = "text"
                except UnicodeDecodeError:
                    pass
            if kind == "text":
                os.remove(tmp)
                BATCH.clear()
                clip_text(text)
                msg = f"Text copied ({len(text)} chars)"
            else:
                kind = kind or "file"
                if not name_ext and ext:
                    name = (name or stamp) + ext
                final = os.path.join(SAVE, f"{stamp}-{name}" if name else stamp + (ext or ".bin"))
                os.replace(tmp, final)
                n = add_to_batch(final, t0)
                what = {"image": "Image", "video": "Video"}.get(kind, "File")
                if n > 1:
                    clip_files(BATCH)
                    msg = f"{n} items ready to paste together ({what} {size//1024} KB)"
                elif kind == "image" and Image and (ext != ".heic" or HEIF):
                    clip_image(final)
                    msg = f"Image on clipboard ({size//1024} KB)"
                else:
                    clip_files(BATCH)
                    msg = f"{what} ready to paste ({size//1024} KB)"
            self.reply(200, msg)
        except Exception as e:
            self.reply(500, f"Laptop error: {e}")
            msg = f"ERROR {e!r}"
        LAST_DONE[0] = time.time()
        self.log(f"{kind} {size}B {int((time.time()-t0)*1000)}ms {info} -> {msg}")

    def log(self, line):
        with open(os.path.join(HERE, "log.txt"), "a", encoding="utf-8") as f:
            f.write(time.strftime("%H:%M:%S ") + line.replace(TOKEN, "KEY") + "\n")

    def log_message(self, fmt, *a):
        self.log(fmt % a)


class Server(http.server.ThreadingHTTPServer):
    allow_reuse_address = False  # a second copy fails to bind and exits
    daemon_threads = True


if __name__ == "__main__":
    try:
        srv = Server(("0.0.0.0", PORT), H)
    except OSError:
        raise SystemExit(0)  # already running
    while True:
        try:
            srv.serve_forever()
        except Exception as e:
            H.log(None, f"SERVER ERROR {e!r}, restarting")
            time.sleep(2)
