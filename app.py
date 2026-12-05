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

FIXED_SIZES = {
    "1080x1350": (1080, 1350),
    "1024x1024": (1024, 1024),
}
VALID_ORIENTATIONS = ("landscape", "portrait", *FIXED_SIZES.keys())

PAGE = r'''<!doctype html>
<html lang="id"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Background & Full HD Toolkit</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f3f4f6;color:#182230;font:16px/1.5 "Segoe UI",Arial,sans-serif}.wrap{max-width:1580px;margin:24px auto;padding:0 22px}h1{font-size:26px;margin:0 0 4px}.subtitle{color:#637083;margin:0 0 18px}.workspace{display:grid;grid-template-columns:minmax(310px,390px) minmax(0,1fr);gap:24px;align-items:start}.sidebar{display:grid;gap:16px}.card{background:white;border:1px solid #e2e7ed;border-radius:18px;padding:18px;box-shadow:0 8px 30px #18304a0c}.drop{min-height:210px;border:1.5px dashed #bcc5d0;border-radius:14px;padding:22px 16px;background:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;transition:.15s}.drop.dragover{border-color:#6a35ff;background:#f8f5ff}.upload-button{display:inline-flex;align-items:center;gap:8px;border:1px solid #6b36ff;border-radius:24px;padding:8px 22px;color:#6332f5;cursor:pointer;font-weight:600}.upload-button:hover{background:#f4efff}.drop input[type=file]{position:absolute;width:1px;height:1px;opacity:0}.hint,.small{font-size:13px;color:#657387;margin:10px 0 0}.field{margin:0 0 14px}.field label{display:block;font-weight:600;font-size:14px;margin-bottom:6px}select{width:100%;padding:10px;border:1px solid #cbd5e1;border-radius:9px;background:white;font-size:15px;color:#182230}.settings-title{font-size:18px;margin:0 0 14px}.resolution-grid{display:grid;grid-template-columns:1fr;gap:12px}button{border:0;background:#6735f5;color:white;padding:12px 16px;border-radius:10px;font-weight:700;font-size:14px;cursor:pointer}button.secondary{background:#edf0f4;color:#1d344d}button.active{background:#5121da}button:disabled{opacity:.55;cursor:wait}.run-button{width:100%;margin-top:4px}.status{margin-top:12px;min-height:22px;color:#2457a6;font-size:14px}.preview-card{padding:18px;min-width:0}.preview-head{display:flex;justify-content:space-between;align-items:center;gap:14px;margin-bottom:12px}.preview-head h2{font-size:20px;margin:0}.preview-head select{max-width:320px}.preview-body{display:grid;grid-template-columns:minmax(0,1fr) 74px;gap:14px;align-items:stretch}.preview-stage{height:min(76vh,850px);min-height:470px;display:grid;place-items:center;overflow:hidden;border-radius:18px;padding:18px;background-color:#fff;background-image:linear-gradient(45deg,#e9edf1 25%,transparent 25%),linear-gradient(-45deg,#e9edf1 25%,transparent 25%),linear-gradient(45deg,transparent 75%,#e9edf1 75%),linear-gradient(-45deg,transparent 75%,#e9edf1 75%);background-size:24px 24px;background-position:0 0,0 12px,12px -12px,-12px 0}.preview-stage canvas,.preview-image{display:block;max-width:100%;max-height:100%;width:auto;height:auto;object-fit:contain;touch-action:none;cursor:crosshair}.empty-preview{color:#7b8794;text-align:center;max-width:300px}.thumbs{display:flex;flex-direction:column;gap:8px;max-height:min(76vh,850px);overflow:auto}.thumb{width:68px;height:68px;padding:4px;background:white;border:1px solid #d7dce3;border-radius:10px;overflow:hidden}.thumb.active{border:2px solid #6735f5}.thumb img{width:100%;height:100%;object-fit:contain}.brush-card{display:grid;gap:10px}.brush-actions{display:flex;gap:7px;flex-wrap:wrap}.brush-tools{display:flex;gap:8px;align-items:center;flex-wrap:wrap}.brush-tools input{max-width:160px}.quality-toggle{display:flex;align-items:center;gap:8px}.quality-toggle input{width:auto}.hidden{display:none}@media(max-width:900px){.workspace{grid-template-columns:1fr}.sidebar{grid-template-columns:1fr 1fr}.preview-stage{height:62vh;min-height:360px}.thumbs{max-height:62vh}}@media(max-width:600px){.wrap{padding:0 12px;margin:14px auto}.sidebar{grid-template-columns:1fr}.preview-body{grid-template-columns:minmax(0,1fr) 56px;gap:8px}.thumb{width:52px;height:52px}.preview-stage{padding:8px;min-height:300px}.preview-head{align-items:flex-start;flex-direction:column}.preview-head select{max-width:100%}}
</style></head><body><main class="wrap"><h1>Background & Full HD Toolkit</h1><p class="subtitle">Unggah gambar, lihat pratinjaunya, lalu hapus background dan koreksi bila perlu.</p>
<div class="workspace"><aside class="sidebar"><form id="form"><section class="card"><div id="drop" class="drop"><label class="upload-button" for="files"><span>＋</span> Upload Image</label><input id="files" type="file" accept="image/*" multiple><div class="hint">atau seret gambar ke sini</div><label class="small"><input id="folder" type="checkbox"> Pilih gambar dari folder</label><div id="fileInfo" class="hint">PNG, JPG, WEBP, BMP, TIFF</div></div></section>
<section class="card"><h2 class="settings-title">Pengaturan aset</h2><div class="field"><label for="resolution">Resolusi hasil</label><select id="resolution"><option value="fhd">Full HD · 1920 × 1080</option><option value="2k">2K QHD · 2560 × 1440</option><option value="4k">4K UHD · 3840 × 2160</option></select></div><div class="field"><label for="orientation">Orientasi</label><select id="orientation"><option value="landscape">Landscape · 16:9</option><option value="portrait">Portrait · 9:16</option><option value="1080x1350">Portrait · 1080 × 1350 px</option><option value="1024x1024">Square · 1024 × 1024 px</option></select></div><div class="field"><label for="position">Posisi objek</label><select id="position"><option value="center">Tengah</option><option value="top">Atas</option><option value="bottom">Bawah</option></select></div><button id="run" class="run-button" type="submit">Hapus Background</button><div class="status" id="status" role="status"></div><div class="small">Hasil kanvas transparan. Di Windows disimpan ke D:\BackgroundToolkit\hasil; di website ZIP diunduh ke perangkat.</div></section></form>
<section id="brushTools" class="card brush-card hidden"><h2 class="settings-title">Koreksi hasil</h2><div class="brush-actions"><button id="erase" class="active" type="button">Hapus sisa</button><button id="restore" class="secondary" type="button">Pulihkan subjek</button><button id="resetMarks" class="secondary" type="button">Reset</button></div><div class="brush-tools"><label for="brush">Ukuran kuas</label><input id="brush" type="range" min="6" max="120" value="32"><span id="brushValue">32 px</span></div><div class="field"><label>Upscale to</label><div class="brush-actions" id="upscaleChoices"><button type="button" data-scale="1" class="secondary">Original</button><button type="button" data-scale="2" class="active">2×</button><button type="button" data-scale="4" class="secondary">4×</button><button type="button" data-scale="8" class="secondary">8×</button></div></div><label class="small quality-toggle"><input id="enhanceQuality" type="checkbox"> Enhance quality (penajaman ringan)</label><button id="save" type="button">Simpan PNG & Kanvas</button></section></aside>
<section class="card preview-card"><div class="preview-head"><h2>Pratinjau gambar</h2><select id="imageSelect" disabled><option>Pilih gambar untuk melihat</option></select></div><div class="preview-body"><div id="preview" class="preview-stage"><div class="empty-preview">Pratinjau gambar akan muncul di sini setelah Anda memilih gambar.</div></div><div id="thumbs" class="thumbs"></div></div><div id="previewHelp" class="hint">Pilih gambar untuk menampilkan pratinjau.</div></section></div></main>
<script>
const fileInput=document.getElementById('files'),folder=document.getElementById('folder'),status=document.getElementById('status'),preview=document.getElementById('preview'),thumbs=document.getElementById('thumbs'),imageSelect=document.getElementById('imageSelect'),brushTools=document.getElementById('brushTools'),previewHelp=document.getElementById('previewHelp'),drop=document.getElementById('drop'),resolutionSelect=document.getElementById('resolution'),orientationSelect=document.getElementById('orientation');let selectedFiles=[],uploadUrls=[],items=[],currentIndex=0,mode='erase',upscale=2;
function syncResolutionState(){const fixed=orientationSelect.value==='1080x1350'||orientationSelect.value==='1024x1024';resolutionSelect.disabled=fixed}
orientationSelect.addEventListener('change',syncResolutionState);syncResolutionState();
folder.addEventListener('change',()=>{if(folder.checked){fileInput.setAttribute('webkitdirectory','');fileInput.removeAttribute('multiple')}else{fileInput.removeAttribute('webkitdirectory');fileInput.setAttribute('multiple','')}});
function loadImage(src){return new Promise((resolve,reject)=>{const im=new Image();im.onload=()=>resolve(im);im.onerror=reject;im.src=src})}
function refreshSelection(){uploadUrls.forEach(URL.revokeObjectURL);selectedFiles=[...fileInput.files];uploadUrls=selectedFiles.map(f=>URL.createObjectURL(f));items=[];currentIndex=0;brushTools.classList.add('hidden');if(!selectedFiles.length){imageSelect.disabled=true;imageSelect.replaceChildren(new Option('Pilih gambar untuk melihat',''));thumbs.replaceChildren();preview.replaceChildren(Object.assign(document.createElement('div'),{className:'empty-preview',textContent:'Pratinjau gambar akan muncul di sini setelah Anda memilih gambar.'}));previewHelp.textContent='Pilih gambar untuk menampilkan pratinjau.';document.getElementById('fileInfo').textContent='PNG, JPG, WEBP, BMP, TIFF';return}imageSelect.disabled=false;imageSelect.replaceChildren(...selectedFiles.map((f,i)=>new Option(f.name,String(i))));thumbs.replaceChildren(...selectedFiles.map((f,i)=>{const b=document.createElement('button');b.type='button';b.className='thumb'+(i===0?' active':'');b.title=f.name;const im=document.createElement('img');im.src=uploadUrls[i];im.alt=f.name;b.append(im);b.addEventListener('click',()=>selectImage(i));return b}));document.getElementById('fileInfo').textContent=selectedFiles.length+' gambar dipilih';status.textContent='';showCurrent()}
function selectImage(i){currentIndex=i;imageSelect.value=String(i);[...thumbs.children].forEach((b,n)=>b.classList.toggle('active',n===i));showCurrent()}
function showCurrent(){if(items.length&&items[currentIndex]){const item=items[currentIndex];preview.replaceChildren(item.canvas);previewHelp.textContent='Preview hasil hapus background. Gunakan kuas di panel kiri untuk koreksi.';return}if(selectedFiles[currentIndex]){const img=document.createElement('img');img.src=uploadUrls[currentIndex];img.alt=selectedFiles[currentIndex].name;img.className='preview-image';preview.replaceChildren(img);previewHelp.textContent='Pratinjau gambar asli · '+selectedFiles[currentIndex].name;return}preview.replaceChildren(Object.assign(document.createElement('div'),{className:'empty-preview',textContent:'Pratinjau gambar akan muncul di sini setelah Anda memilih gambar.'}))}
fileInput.addEventListener('change',refreshSelection);imageSelect.addEventListener('change',()=>selectImage(Number(imageSelect.value)));
drop.addEventListener('dragover',e=>{e.preventDefault();drop.classList.add('dragover')});drop.addEventListener('dragleave',()=>drop.classList.remove('dragover'));drop.addEventListener('drop',e=>{e.preventDefault();drop.classList.remove('dragover');const dt=new DataTransfer();[...e.dataTransfer.files].forEach(f=>dt.items.add(f));fileInput.files=dt.files;refreshSelection()});
document.getElementById('erase').addEventListener('click',()=>{mode='erase';document.getElementById('erase').classList.add('active');document.getElementById('restore').classList.remove('active');document.getElementById('erase').classList.remove('secondary');document.getElementById('restore').classList.add('secondary')});document.getElementById('restore').addEventListener('click',()=>{mode='restore';document.getElementById('restore').classList.add('active');document.getElementById('erase').classList.remove('active');document.getElementById('restore').classList.remove('secondary');document.getElementById('erase').classList.add('secondary')});document.getElementById('brush').addEventListener('input',e=>document.getElementById('brushValue').textContent=e.target.value+' px');
function enableBrush(item){const canvas=item.canvas,ctx=canvas.getContext('2d');let drawing=false,last=null;const coords=e=>{const r=canvas.getBoundingClientRect();return{x:(e.clientX-r.left)*canvas.width/r.width,y:(e.clientY-r.top)*canvas.height/r.height}};const stamp=(x,y,r)=>{ctx.save();ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.clip();ctx.drawImage(item.original,0,0);ctx.restore()};canvas.addEventListener('pointerdown',e=>{drawing=true;canvas.setPointerCapture(e.pointerId);last=coords(e);const scale=canvas.width/canvas.getBoundingClientRect().width,r=Number(document.getElementById('brush').value)*scale/2;if(mode==='restore')stamp(last.x,last.y,r);else{ctx.save();ctx.globalCompositeOperation='destination-out';ctx.beginPath();ctx.arc(last.x,last.y,r,0,Math.PI*2);ctx.fill();ctx.restore()}});canvas.addEventListener('pointermove',e=>{if(!drawing)return;const p=coords(e),scale=canvas.width/canvas.getBoundingClientRect().width,r=Number(document.getElementById('brush').value)*scale/2;if(mode==='restore'){const d=Math.hypot(p.x-last.x,p.y-last.y),steps=Math.max(1,Math.ceil(d/Math.max(1,r/2)));for(let i=1;i<=steps;i++){const t=i/steps;stamp(last.x+(p.x-last.x)*t,last.y+(p.y-last.y)*t,r)}}else{ctx.save();ctx.globalCompositeOperation='destination-out';ctx.lineCap='round';ctx.lineJoin='round';ctx.lineWidth=r*2;ctx.beginPath();ctx.moveTo(last.x,last.y);ctx.lineTo(p.x,p.y);ctx.stroke();ctx.restore()}last=p});const end=()=>{drawing=false;last=null};canvas.addEventListener('pointerup',end);canvas.addEventListener('pointercancel',end)}
document.getElementById('resetMarks').addEventListener('click',()=>{const item=items[currentIndex];if(!item)return;const ctx=item.canvas.getContext('2d');ctx.clearRect(0,0,item.canvas.width,item.canvas.height);ctx.drawImage(item.initial,0,0)});
document.querySelectorAll('#upscaleChoices [data-scale]').forEach(btn=>btn.addEventListener('click',()=>{upscale=Number(btn.dataset.scale);document.querySelectorAll('#upscaleChoices [data-scale]').forEach(b=>{const active=b===btn;b.classList.toggle('active',active);b.classList.toggle('secondary',!active)});status.textContent='Upscale '+upscale+'× dipilih.'}));
function enhancedCanvas(source,scale,enhance){const w=source.width*scale,h=source.height*scale,out=document.createElement('canvas');out.width=w;out.height=h;const ctx=out.getContext('2d',{alpha:true});ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality='high';ctx.drawImage(source,0,0,w,h);if(enhance){const src=ctx.getImageData(0,0,w,h),dst=ctx.createImageData(w,h),d=src.data,o=dst.data;for(let y=0;y<h;y++){for(let x=0;x<w;x++){const i=(y*w+x)*4;for(let c=0;c<3;c++){let sum=0;for(const [dx,dy,k] of [[0,0,5],[-1,0,-1],[1,0,-1],[0,-1,-1],[0,1,-1]]){const xx=x+dx,yy=y+dy;if(xx>=0&&xx<w&&yy>=0&&yy<h)sum+=d[(yy*w+xx)*4+c]*k}o[i+c]=Math.max(0,Math.min(255,d[i+c]+sum*0.22))}o[i+3]=d[i+3]}}ctx.putImageData(dst,0,0)}return out}

document.getElementById('form').addEventListener('submit',async e=>{e.preventDefault();if(!selectedFiles.length){status.textContent='Pilih gambar terlebih dahulu.';return}const form=new FormData();for(const f of selectedFiles)form.append('images',f,f.webkitRelativePath||f.name);const btn=document.getElementById('run');btn.disabled=true;status.textContent='Menghapus background dari '+selectedFiles.length+' gambar…';try{const res=await fetch('/remove',{method:'POST',body:form}),data=await res.json();if(!res.ok)throw new Error(data.error||'Pemrosesan gagal');items=[];for(const entry of data.items){const initial=await loadImage('data:image/png;base64,'+entry.cutout),original=await loadImage('data:image/png;base64,'+entry.original),canvas=document.createElement('canvas');canvas.width=initial.naturalWidth;canvas.height=initial.naturalHeight;canvas.getContext('2d').drawImage(initial,0,0);const item={name:entry.name,initial,original,canvas};enableBrush(item);items.push(item)}brushTools.classList.remove('hidden');imageSelect.replaceChildren(...items.map((it,i)=>new Option(it.name,String(i))));selectImage(0);status.textContent='Preview hasil hapus background siap. Koreksi bila perlu, lalu simpan.'}catch(err){status.textContent='Gagal: '+err.message}finally{btn.disabled=false}});
document.getElementById('save').addEventListener('click',async()=>{if(!items.length)return;const btn=document.getElementById('save'),form=new FormData();btn.disabled=true;status.textContent='Menyiapkan PNG transparan…';try{for(const item of items){const blob=await new Promise(resolve=>enhancedCanvas(item.canvas,upscale,document.getElementById('enhanceQuality').checked).toBlob(resolve,'image/png'));form.append('images',blob,item.name.replace(/\.[^.]+$/,'')+'.png')}form.append('resolution',document.getElementById('resolution').value);form.append('orientation',document.getElementById('orientation').value);form.append('position',document.getElementById('position').value);const res=await fetch('/export',{method:'POST',body:form});if(!res.ok){const data=await res.json();throw new Error(data.error||'Penyimpanan gagal')}if(res.headers.get('Content-Type')?.includes('application/zip')){const blob=await res.blob(),url=URL.createObjectURL(blob),a=document.createElement('a'),orient=orientationSelect.value,zipLabel=(orient==='1080x1350'||orient==='1024x1024')?orient:resolutionSelect.value;a.href=url;a.download='hasil-background-'+zipLabel+'.zip';a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);status.textContent='Selesai! ZIP sudah diunduh ke perangkat Anda.'}else{const data=await res.json();status.textContent='Selesai! PNG dan kanvas tersimpan di '+data.output}}catch(err){status.textContent='Gagal: '+err.message}finally{btn.disabled=false}});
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
    if orientation in FIXED_SIZES:
        size = FIXED_SIZES[orientation]
    else:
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
            raw_orientation = fields.get("orientation", "landscape")
            orientation = raw_orientation if raw_orientation in VALID_ORIENTATIONS else "landscape"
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
                    asset_label = orientation if orientation in FIXED_SIZES else {"fhd": "fullhd", "2k": "2k", "4k": "4k"}[resolution]
                    zf.writestr(f"{stem}_no_bg.png", no_bg)
                    zf.writestr(f"{stem}_{asset_label}.png", asset_png)
                    if run_dir is not None:
                        (run_dir / f"{stem}_no_bg.png").write_bytes(no_bg)
                        (run_dir / f"{stem}_{asset_label}.png").write_bytes(asset_png)
                    print(f"[local-app] export {index}/{len(uploads)}" if IS_RENDER else f"[local-app] tersimpan {index}/{len(uploads)}: {name}")
            zip_label = orientation if orientation in FIXED_SIZES else resolution
            if IS_RENDER:
                body = archive.getvalue()
                self.send_response(200)
                self.send_header("Content-Type", "application/zip")
                self.send_header("Content-Disposition", f'attachment; filename="hasil-background-{zip_label}-{run_id}.zip"')
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            zip_path = run_dir / f"hasil-background-{zip_label}.zip"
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



