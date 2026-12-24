"""Nho Gemini cham diem anh (tuy chon). Chi gui ban thu nho, khong kem EXIF."""
import base64
import json
import time
import urllib.error
import urllib.request
from io import BytesIO
from viec import L

from phan_tich import mo_anh

API = "https://generativelanguage.googleapis.com/v1beta/models"
CAU_HOI = """Đây là ảnh chụp tiệc (cưới, sinh nhật). Với từng ảnh, theo đúng thứ tự gửi, trả về: i (số ghi trước ảnh),
diem (1-10: cảm xúc, khoảnh khắc, bố cục, ánh sáng; dùng hết thang điểm), loi (true nếu mờ, hỏng, hoặc mặt chính bị che),
box_2d của chủ thể chính theo [ymin, xmin, ymax, xmax], thang 0-1000."""
SCHEMA = {"type": "ARRAY", "items": {"type": "OBJECT", "required": ["i", "diem", "loi", "box_2d"], "properties": {
    "i": {"type": "INTEGER"}, "diem": {"type": "INTEGER"}, "loi": {"type": "BOOLEAN"},
    "box_2d": {"type": "ARRAY", "items": {"type": "INTEGER"}}}}}


def _goi(key, model, lo):
    parts = [{"text": CAU_HOI}]
    for i, a in enumerate(lo):
        im = mo_anh(a["path"], (768, 768))
        im.thumbnail((768, 768))
        buf = BytesIO()
        im.save(buf, "JPEG", quality=85)
        parts += [{"text": f"Ảnh {i}:"}, {"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(buf.getvalue()).decode()}}]
    than = {"contents": [{"parts": parts}], "generationConfig": {"responseMimeType": "application/json", "responseSchema": SCHEMA}}
    yc = urllib.request.Request(f"{API}/{model}:generateContent", json.dumps(than).encode(),
                                {"Content-Type": "application/json", "x-goog-api-key": key})
    for lan in range(4):
        try:
            with urllib.request.urlopen(yc, timeout=120) as r:
                kq = json.load(r)
            return json.loads("".join(p.get("text", "") for p in kq["candidates"][0]["content"]["parts"]))
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 503) or lan == 3:
                raise RuntimeError(f"HTTP {e.code}: {e.read().decode(errors='replace')[:200]}")
            time.sleep(5 * 2 ** lan)


def cham(anh, key, model, f_cache, bao=lambda i, n: None):
    """Ghi ket qua vao a['ai'] va a['tam']. Tra ve chuoi loi neu dung giua chung."""
    try:
        cache = json.loads(f_cache.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}
    ma = lambda a: f"{a['path']}|{a['path'].stat().st_size}|{model}"
    can, loi = [a for a in anh if ma(a) not in cache], None
    for s in range(0, len(can), 8):
        lo = can[s:s + 8]
        try:
            for r in _goi(key, model, lo):
                if 0 <= r["i"] < len(lo) and len(r["box_2d"]) == 4:
                    cache[ma(lo[r["i"]])] = r
        except Exception as e:
            loi = L(f"Gemini stopped early. The remaining photos were rated on this Mac. ({type(e).__name__}: {e})", f"Gemini dừng giữa chừng. Các ảnh còn lại được chấm trên máy này. ({type(e).__name__}: {e})")
            break
        f_cache.write_text(json.dumps(cache), encoding="utf-8")
        bao(s + len(lo), len(can))
    for a in anh:
        r = cache.get(ma(a))
        if r:
            y0, x0, y1, x1 = r["box_2d"]
            a["ai"], a["tam"] = {"diem": r["diem"], "loi": r["loi"]}, ((x0 + x1) / 2000, (y0 + y1) / 2000)
    return loi
