"""Local browser app for removing image backgrounds and making Full HD PNGs."""

from __future__ import annotations

import io
import json
import os
import threading
import webbrowser
import zipfile
import base64
from datetime import datetime
from email import policy
from email.parser import BytesParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse

from PIL import Image, ImageOps

IS_RENDER = os.environ.get("RENDER", "").lower() == "true"
HOST = "0.0.0.0" if IS_RENDER else "127.0.0.1"
PORT = int(os.environ.get("PORT", "8765"))
MAX_UPLOAD = (20 if IS_RENDER else 500) * 1024 * 1024
APP_DIR = Path(__file__).resolve().parent
STORAGE_DIR = Path(os.environ.get(
    "TOOLKIT_DATA_DIR",
    "/tmp/BackgroundToolkit" if IS_RENDER else r"D:\BackgroundToolkit",
))
MODEL_CACHE = STORAGE_DIR / "model-cache"
OUTPUT_DIR = STORAGE_DIR / "hasil"
MODEL_CACHE.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
os.environ["U2NET_HOME"] = str(MODEL_CACHE)
from rembg import new_session, remove

MODEL_NAME = os.environ.get("REMBG_MODEL", "u2netp" if IS_RENDER else "u2net")
SESSION_LOCK = threading.Lock()
INFERENCE_LOCK = threading.Lock()
_session = None

PAGE = r'''<!doctype html>
<html lang="id"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Background & Full HD Toolkit</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f4f6f8;color:#182230;font:16px/1.5 "Segoe UI",Arial,sans-serif}.wrap{max-width:900px;margin:35px auto;padding:0 18px}.card{background:white;border:1px solid #e2e7ed;border-radius:16px;padding:25px;margin-bottom:18px;box-shadow:0 8px 30px #18304a0c}h1{font-size:27px;margin:0 0 4px}h2{font-size:20px;margin:0 0 12px}p{color:#637083;margin:0 0 18px}.drop{border:2px dashed #b8c7d8;border-radius:12px;padding:20px;background:#f9fbfd}.drop input{display:block;width:100%;margin:12px 0}.row{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin:18px 0}.field label{display:block;font-weight:600;font-size:14px;margin-bottom:6px}select{width:100%;padding:10px;border:1px solid #cbd5e1;border-radius:8px;background:white;font-size:15px}button{border:0;background:#1769e0;color:white;padding:11px 15px;border-radius:9px;font-weight:700;font-size:14px;cursor:pointer}button.secondary{background:#e7edf5;color:#1d344d}button.active{background:#143f85}button:disabled{opacity:.55;cursor:wait}.hint,.small{font-size:13px;color:#657387;margin:12px 0 0}.status{margin-top:14px;min-height:25px;color:#2457a6}.preview-tools{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:14px 0}.preview-tools label{font-size:14px;font-weight:600}.preview-tools input{width:150px}.preview-stage{display:grid;place-items:center;min-height:280px;max-height:600px;overflow:auto;border:1px solid #d5dce5;border-radius:10px;padding:14px;background-color:#fff;background-image:linear-gradient(45deg,#e8edf2 25%,transparent 25%),linear-gradient(-45deg,#e8edf2 25%,transparent 25%),linear-gradient(45deg,transparent 75%,#e8edf2 75%),linear-gradient(-45deg,transparent 75%,#e8edf2 75%);background-size:24px 24px;background-position:0 0,0 12px,12px -12px,-12px 0}.preview-stage canvas{display:block;max-width:100%;max-height:560px;width:auto;height:auto;touch-action:none;cursor:crosshair}.hidden{display:none}.row-preview{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:14px}@media(max-width:650px){.row{grid-template-columns:1fr}.row-preview{grid-template-columns:1fr}.card{padding:18px}}
</style></head><body><main class="wrap"><section class="card"><h1>Background & Full HD Toolkit</h1><p>Hapus background, tinjau hasilnya, lalu koreksi bagian yang terlewat dengan kuas.</p>
<form id="form"><div class="drop"><strong>Pilih satu atau beberapa gambar</strong><input id="files" type="file" accept="image/*" multiple required><label><input id="folder" type="checkbox"> Pilih semua gambar dari folder</label><div class="hint">Format: PNG, JPG, WEBP, BMP, TIFF. File diproses di server aplikasi.</div></div>
<div class="row"><div class="field"><label for="resolution">Resolusi hasil</label><select id="resolution"><option value="fhd">Full HD · 1920 × 1080</option><option value="2k">2K QHD · 2560 × 1440</option><option value="4k">4K UHD · 3840 × 2160</option></select></div><div class="field"><label for="orientation">Orientasi</label><select id="orientation"><option value="landscape">Landscape · 16:9</option><option value="portrait">Portrait · 9:16</option></select></div><div class="field"><label for="position">Posisi objek</label><select id="position"><option value="center">Tengah</option><option value="top">Atas</option><option value="bottom">Bawah</option></select></div></div>
<button id="run" type="submit">Hapus Background & Tampilkan Preview</button></form><div class="status" id="status" role="status"></div><div class="small">File diproses di server aplikasi. Di Windows hasil tersimpan di D:\BackgroundToolkit\hasil; di website, ZIP akan diunduh ke perangkat Anda.</div></section>
<section id="editor" class="card hidden"><h2>Preview & koreksi background</h2><div class="row-preview"><div class="field"><label for="imageSelect">Gambar yang ditinjau</label><select id="imageSelect"></select></div><div class="field"><label>Mode kuas</label><div class="preview-tools"><button id="erase" class="active" type="button">Hapus sisa</button><button id="restore" class="secondary" type="button">Pulihkan subjek</button><button id="resetMarks" class="secondary" type="button">Reset gambar ini</button></div></div></div>
<div class="preview-tools"><label for="brush">Ukuran kuas</label><input id="brush" type="range" min="6" max="120" value="32"><span id="brushValue">32 px</span></div><div id="preview" class="preview-stage"></div><div class="hint">Pola kotak-kotak menunjukkan area transparan. “Hapus sisa” menghapus background yang tertinggal; “Pulihkan subjek” mengecat kembali bagian gambar asli yang ikut terhapus.</div><div class="preview-tools"><button id="save" type="button">Simpan PNG & Kanvas Transparan</button></div></section></main>
<script>
const fileInput=document.getElementById('files'),folder=document.getElementById('folder'),status=document.getElementById('status'),editor=document.getElementById('editor'),preview=document.getElementById('preview');let items=[],mode='erase';
folder.addEventListener('change',()=>{if(folder.checked){fileInput.setAttribute('webkitdirectory','');fileInput.removeAttribute('multiple')}else{fileInput.removeAttribute('webkitdirectory');fileInput.setAttribute('multiple','')}});
function loadImage(src){return new Promise((resolve,reject)=>{const im=new Image();im.onload=()=>resolve(im);im.onerror=reject;im.src=src})}
function current(){return items[Number(document.getElementById('imageSelect').value)]}
function showCurrent(){const item=current();if(!item)return;preview.replaceChildren(item.canvas);item.canvas.style.width='auto';item.canvas.style.height='auto'}
document.getElementById('imageSelect').addEventListener('change',showCurrent);
document.getElementById('erase').addEventListener('click',()=>{mode='erase';document.getElementById('erase').classList.add('active');document.getElementById('restore').classList.remove('active');document.getElementById('erase').classList.remove('secondary');document.getElementById('restore').classList.add('secondary')});
document.getElementById('restore').addEventListener('click',()=>{mode='restore';document.getElementById('restore').classList.add('active');document.getElementById('erase').classList.remove('active');document.getElementById('restore').classList.remove('secondary');document.getElementById('erase').classList.add('secondary')});
document.getElementById('brush').addEventListener('input',e=>document.getElementById('brushValue').textContent=e.target.value+' px');
function enableBrush(item){const canvas=item.canvas,ctx=canvas.getContext('2d');let drawing=false,last=null;const coords=e=>{const r=canvas.getBoundingClientRect();return{x:(e.clientX-r.left)*canvas.width/r.width,y:(e.clientY-r.top)*canvas.height/r.height}};const stamp=(x,y,r)=>{ctx.save();ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.clip();ctx.drawImage(item.original,0,0);ctx.restore()};canvas.addEventListener('pointerdown',e=>{drawing=true;canvas.setPointerCapture(e.pointerId);last=coords(e);const scale=canvas.width/canvas.getBoundingClientRect().width,r=Number(document.getElementById('brush').value)*scale/2;if(mode==='restore')stamp(last.x,last.y,r);else{ctx.save();ctx.globalCompositeOperation='destination-out';ctx.beginPath();ctx.arc(last.x,last.y,r,0,Math.PI*2);ctx.fill();ctx.restore()}});canvas.addEventListener('pointermove',e=>{if(!drawing)return;const p=coords(e),scale=canvas.width/canvas.getBoundingClientRect().width,r=Number(document.getElementById('brush').value)*scale/2;if(mode==='restore'){const d=Math.hypot(p.x-last.x,p.y-last.y),steps=Math.max(1,Math.ceil(d/Math.max(1,r/2)));for(let i=1;i<=steps;i++){const t=i/steps;stamp(last.x+(p.x-last.x)*t,last.y+(p.y-last.y)*t,r)}}else{ctx.save();ctx.globalCompositeOperation='destination-out';ctx.lineCap='round';ctx.lineJoin='round';ctx.lineWidth=r*2;ctx.beginPath();ctx.moveTo(last.x,last.y);ctx.lineTo(p.x,p.y);ctx.stroke();ctx.restore()}last=p});const end=()=>{drawing=false;last=null};canvas.addEventListener('pointerup',end);canvas.addEventListener('pointercancel',end)}
document.getElementById('resetMarks').addEventListener('click',()=>{const item=current();if(!item)return;const ctx=item.canvas.getContext('2d');ctx.clearRect(0,0,item.canvas.width,item.canvas.height);ctx.drawImage(item.initial,0,0)});
document.getElementById('form').addEventListener('submit',async e=>{e.preventDefault();const files=[...fileInput.files];if(!files.length)return;const form=new FormData();for(const f of files)form.append('images',f,f.webkitRelativePath||f.name);const btn=document.getElementById('run');btn.disabled=true;status.textContent='Menghapus background dari '+files.length+' gambar…';try{const res=await fetch('/remove',{method:'POST',body:form}),data=await res.json();if(!res.ok)throw new Error(data.error||'Pemrosesan gagal');items=[];for(const entry of data.items){const initial=await loadImage('data:image/png;base64,'+entry.cutout),original=await loadImage('data:image/png;base64,'+entry.original),canvas=document.createElement('canvas');canvas.width=initial.naturalWidth;canvas.height=initial.naturalHeight;canvas.getContext('2d').drawImage(initial,0,0);const item={name:entry.name,initial,original,canvas};enableBrush(item);items.push(item)}const select=document.getElementById('imageSelect');select.replaceChildren(...items.map((it,i)=>{const o=document.createElement('option');o.value=i;o.textContent=it.name;return o}));editor.classList.remove('hidden');showCurrent();status.textContent='Preview siap. Periksa hasil, koreksi bila perlu, lalu simpan hasilnya.';editor.scrollIntoView({behavior:'smooth',block:'start'})}catch(err){status.textContent='Gagal: '+err.message}finally{btn.disabled=false}});
document.getElementById('save').addEventListener('click',async()=>{if(!items.length)return;const btn=document.getElementById('save'),form=new FormData();btn.disabled=true;status.textContent='Menyiapkan PNG transparan…';try{for(const item of items){const blob=await new Promise(resolve=>item.canvas.toBlob(resolve,'image/png'));form.append('images',blob,item.name.replace(/\.[^.]+$/,'')+'.png')}form.append('resolution',document.getElementById('resolution').value);form.append('orientation',document.getElementById('orientation').value);form.append('position',document.getElementById('position').value);const res=await fetch('/export',{method:'POST',body:form});if(!res.ok){const data=await res.json();throw new Error(data.error||'Penyimpanan gagal')}if(res.headers.get('Content-Type')?.includes('application/zip')){const blob=await res.blob(),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='hasil-background-'+document.getElementById('resolution').value+'.zip';a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);status.textContent='Selesai! ZIP sudah diunduh ke perangkat Anda.'}else{const data=await res.json();status.textContent='Selesai! PNG dan hasil kanvas tersimpan di '+data.output}}catch(err){status.textContent='Gagal: '+err.message}finally{btn.disabled=false}});
</script></body></html>'''


def decode_form(content_type: str, body: bytes) -> tuple[dict[str, str], list[tuple[str, bytes]]]:
    raw = b"Content-Type: " + content_type.encode("ascii") + b"\r\nMIME-Version: 1.0\r\n\r\n" + body
    message = BytesParser(policy=policy.default).parsebytes(raw)
    fields: dict[str, str] = {}
    uploads: list[tuple[str, bytes]] = []
    if not message.is_multipart():
        raise ValueError("Form gambar tidak terbaca.")
    for part in message.iter_parts():
        name = part.get_param("name", header="content-disposition")
        filename = part.get_filename()
        payload = part.get_payload(decode=True) or b""
        if filename is not None and name == "images":
            safe = PurePosixPath(filename.replace("\\", "/")).name
            if safe:
                uploads.append((safe, payload))
        elif name:
            fields[name] = payload.decode("utf-8", errors="replace")
    return fields, uploads


def png_bytes(image: Image.Image) -> bytes:
    stream = io.BytesIO()
    image.save(stream, format="PNG")
    return stream.getvalue()


def make_asset_canvas(cutout: Image.Image, resolution: str, orientation: str, position: str) -> bytes:
    cutout = cutout.convert("RGBA")
    sizes = {"fhd": (1920, 1080), "2k": (2560, 1440), "4k": (3840, 2160)}
    size = sizes.get(resolution, sizes["fhd"])
    if orientation == "portrait":
        size = (size[1], size[0])
    ratio = min(size[0] / cutout.width, size[1] / cutout.height, 1.0)
    if ratio < 1:
        cutout = cutout.resize((max(1, round(cutout.width * ratio)), max(1, round(cutout.height * ratio))), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", size, (0, 0, 0, 0))
    x = (canvas.width - cutout.width) // 2
    y = 0 if position == "top" else canvas.height - cutout.height if position == "bottom" else (canvas.height - cutout.height) // 2
    canvas.alpha_composite(cutout, (x, y))
    return png_bytes(canvas)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        print("[local-app] " + format % args)

    def send_json(self, status: int, value: dict[str, str]) -> None:
        body = json.dumps(value, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        route = urlparse(self.path).path
        if route == "/healthz":
            body = b"ok"
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if route != "/":
            self.send_error(404)
            return
        body = PAGE.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:
        global _session
        route = urlparse(self.path).path
        if route not in ("/remove", "/export"):
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > MAX_UPLOAD:
                limit_mb = MAX_UPLOAD // (1024 * 1024)
                raise ValueError(f"Ukuran unggahan kosong atau melebihi batas {limit_mb} MB.")
            fields, uploads = decode_form(self.headers.get("Content-Type", ""), self.rfile.read(length))
            uploads = [(name, data) for name, data in uploads if data]
            if not uploads:
                raise ValueError("Pilih setidaknya satu gambar.")
            resolution = fields.get("resolution", "fhd")
            if resolution not in ("fhd", "2k", "4k"):
                resolution = "fhd"
            orientation = "portrait" if fields.get("orientation") == "portrait" else "landscape"
            position = fields.get("position", "center")
            if position not in ("center", "top", "bottom"):
                position = "center"
            if route == "/remove":
                with SESSION_LOCK:
                    if _session is None:
                        _session = new_session(MODEL_NAME)
                    session = _session
                items = []
                for index, (name, data) in enumerate(uploads, start=1):
                    with Image.open(io.BytesIO(data)) as source:
                        source = ImageOps.exif_transpose(source).convert("RGBA")
                    with INFERENCE_LOCK:
                        cutout = remove(source, session=session).convert("RGBA")
                    items.append({
                        "name": name,
                        "original": base64.b64encode(png_bytes(source)).decode("ascii"),
                        "cutout": base64.b64encode(png_bytes(cutout)).decode("ascii"),
                    })
                    print(f"[local-app] preview {index}/{len(uploads)}" if IS_RENDER else f"[local-app] preview {index}/{len(uploads)}: {name}")
                self.send_json(200, {"items": items})
                return

            run_id = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            run_dir = None if IS_RENDER else OUTPUT_DIR / run_id
            if run_dir is not None:
                run_dir.mkdir(parents=True, exist_ok=True)
            archive = io.BytesIO()
            with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zf:
                for index, (name, data) in enumerate(uploads, start=1):
                    stem = name.rsplit(".", 1)[0] if "." in name else name
                    stem = stem or f"gambar_{index}"
                    if len(uploads) > 1:
                        stem = f"{index:03d}_{stem}"
                    with Image.open(io.BytesIO(data)) as image:
                        cutout = image.convert("RGBA")
                    no_bg = png_bytes(cutout)
                    asset_png = make_asset_canvas(cutout, resolution, orientation, position)
                    asset_label = {"fhd": "fullhd", "2k": "2k", "4k": "4k"}[resolution]
                    zf.writestr(f"{stem}_no_bg.png", no_bg)
                    zf.writestr(f"{stem}_{asset_label}.png", asset_png)
                    if run_dir is not None:
                        (run_dir / f"{stem}_no_bg.png").write_bytes(no_bg)
                        (run_dir / f"{stem}_{asset_label}.png").write_bytes(asset_png)
                    print(f"[local-app] export {index}/{len(uploads)}" if IS_RENDER else f"[local-app] tersimpan {index}/{len(uploads)}: {name}")
            if IS_RENDER:
                body = archive.getvalue()
                self.send_response(200)
                self.send_header("Content-Type", "application/zip")
                self.send_header("Content-Disposition", f'attachment; filename="hasil-background-{resolution}-{run_id}.zip"')
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            zip_path = run_dir / f"hasil-background-{resolution}.zip"
            zip_path.write_bytes(archive.getvalue())
            self.send_json(200, {"message": "Selesai", "output": str(run_dir)})
        except Exception as exc:
            self.send_json(400, {"error": str(exc)})


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    url = f"http://{HOST}:{PORT}"
    print(f"Background & Full HD Toolkit berjalan di {url}")
    print("Tutup jendela ini untuk menghentikan aplikasi.")
    if not IS_RENDER:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()



