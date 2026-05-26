import socket
import uuid
import webbrowser
from pathlib import Path

import uvicorn
from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.templating import Jinja2Templates

import db
from contextlib import asynccontextmanager

BASE_DIR = Path(__file__).parent
PHOTO_DIR = BASE_DIR / "uploads" / "photos"
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_PHOTO_SIZE = 10 * 1024 * 1024  # 10 MB


@asynccontextmanager
async def lifespan(app: FastAPI):
    PHOTO_DIR.mkdir(parents=True, exist_ok=True)
    db.init_db()
    yield


app = FastAPI(title="Baby Diary", lifespan=lifespan)
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


def save_photo(upload_file: UploadFile) -> str:
    ext = Path(upload_file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        filename = upload_file.filename or "unknown"
        raise ValueError(f"不支持的图片格式: {filename}，仅支持 JPG/PNG/WebP")
    filename = f"{uuid.uuid4().hex}{ext}"
    filepath = PHOTO_DIR / filename
    content = upload_file.file.read()
    if len(content) > MAX_PHOTO_SIZE:
        raise ValueError("照片不能超过 10MB")
    filepath.write_bytes(content)
    return filename


@app.get("/")
def index(request: Request):
    records = db.get_all_records()
    return templates.TemplateResponse(request, "index.html", {"records": records})


@app.get("/api/records")
def list_records():
    return db.get_all_records()


@app.post("/api/records")
def create_record(
    date: str = Form(...),
    text: str = Form(""),
    photo: UploadFile | None = File(None),
):
    photo_filename = ""
    if photo and photo.filename:
        try:
            photo_filename = save_photo(photo)
        except ValueError as e:
            return JSONResponse({"detail": str(e)}, status_code=400)

    record = db.create_record(date, text, photo_filename)
    return JSONResponse(record, status_code=201)


@app.put("/api/records/{record_id}")
def update_record(
    record_id: int,
    date: str | None = Form(None),
    text: str | None = Form(None),
    photo: UploadFile | None = File(None),
):
    existing_record = db.update_record(record_id)
    if existing_record is None:
        return JSONResponse({"detail": "记录不存在"}, status_code=404)

    photo_filename = None
    if photo and photo.filename:
        try:
            photo_filename = save_photo(photo)
            old_photo = existing_record.get("photo_filename", "")
            if old_photo:
                old_path = PHOTO_DIR / old_photo
                if old_path.exists():
                    old_path.unlink()
        except ValueError as e:
            return JSONResponse({"detail": str(e)}, status_code=400)

    updated = db.update_record(record_id, date=date, text=text, photo_filename=photo_filename)
    return updated


@app.delete("/api/records/{record_id}")
def delete_record(record_id: int):
    deleted_photo = db.delete_record(record_id)
    if deleted_photo is None:
        return JSONResponse({"detail": "记录不存在"}, status_code=404)
    if deleted_photo:
        photo_path = PHOTO_DIR / deleted_photo
        if photo_path.exists():
            photo_path.unlink()
    return {"ok": True}


@app.get("/photos/{filename}")
def get_photo(filename: str):
    safe_name = Path(filename).name
    if safe_name != filename:
        return JSONResponse({"detail": "非法的文件名"}, status_code=400)
    filepath = PHOTO_DIR / safe_name
    if not filepath.exists():
        return JSONResponse({"detail": "照片不存在"}, status_code=404)
    return FileResponse(filepath)


def get_lan_ip() -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.254.254.254", 1))
        ip = s.getsockname()[0]
    except OSError:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip


if __name__ == "__main__":
    HOST = "0.0.0.0"
    PORT = 5000
    lan_ip = get_lan_ip()

    print("=" * 44)
    print("      Baby Diary Server")
    print("=" * 44)
    print(f"  Local:   http://localhost:{PORT}")
    print(f"  Network: http://{lan_ip}:{PORT}")
    print("=" * 44)
    print("  Family: open Network URL on phone")
    print("  (same WiFi, allow firewall prompt)")
    print("  Press Ctrl+C to stop")
    print("=" * 44)

    webbrowser.open(f"http://localhost:{PORT}")
    uvicorn.run(app, host=HOST, port=PORT, log_level="info")
