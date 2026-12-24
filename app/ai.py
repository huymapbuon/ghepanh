"""Nho AI cham diem anh (tuy chon): Gemini, Claude, cac hang dung chuan OpenAI, hoac AI chay tren may. Chi gui ban thu nho, khong kem EXIF."""
import base64
import json
import re
import time
import urllib.error
import urllib.request
from io import BytesIO

from phan_tich import mo_anh
from viec import L, Loi

# kieu: cach noi chuyen voi may chu. hop: model nen chon san, lay tu danh sach cua chinh hang do de khong bao gio tro toi model da bi go
HANG = {
    "vision": {"ten": "Apple Vision", "noi": "", "kieu": "", "dia_chi": "", "hop": ""},  # mac dinh: co san trong macOS, khong hoi AI nao
    "gemini": {"ten": "Gemini", "noi": "Google", "kieu": "gemini", "dia_chi": "https://generativelanguage.googleapis.com/v1beta", "hop": r"flash-lite"},
    "openai": {"ten": "ChatGPT", "noi": "OpenAI", "kieu": "openai", "dia_chi": "https://api.openai.com/v1", "hop": r"^gpt-[\d.]+-(luna|mini)$"},
    "claude": {"ten": "Claude", "noi": "Anthropic", "kieu": "claude", "dia_chi": "https://api.anthropic.com/v1", "hop": r"haiku"},
    "grok": {"ten": "Grok", "noi": "xAI", "kieu": "openai", "dia_chi": "https://api.x.ai/v1", "hop": r"^grok-\d"},
    "openrouter": {"ten": "OpenRouter", "noi": "OpenRouter", "kieu": "openai", "dia_chi": "https://openrouter.ai/api/v1", "hop": r"gemini.*flash-lite"},
    "may": {"ten": "AI", "noi": "", "kieu": "openai", "dia_chi": "", "hop": r"vl|vision|gemma|llava"},
}
BO = re.compile(r"embed|audio|realtime|tts|transcri|whisper|image|imagine|video|moderation|dall|sora|search|codex|live|robotics|aqa|veo|computer", re.I)  # khong phai model doc anh roi tra loi bang chu
CAU_HOI = """These are photos from an event (wedding, birthday). Rate each photo as a professional photo editor would.
Reply with a JSON array only, one object per photo, in the order given:
"i": the number shown before the photo
"diem": 1 to 10 for emotion, moment, composition and light. Use the whole scale
"loi": true if the photo is blurry, broken, or the main face is covered"""
HOP = """
"box_2d": the main subject as [ymin, xmin, ymax, xmax], 0 to 1000"""


def _hoi(cd, duong, than=None, cho=120):
    """Gui mot yeu cau toi hang dang chon."""
    ma = cd["ai_hang"]
    h, key = HANG[ma], cd["ai_key"].get(ma, "")
    dau = {"Content-Type": "application/json"}
    if h["kieu"] == "gemini":
        dau["x-goog-api-key"] = key
    elif h["kieu"] == "claude":
        dau |= {"x-api-key": key, "anthropic-version": "2023-06-01"}
    elif key:
        dau["Authorization"] = f"Bearer {key}"
    dia_chi = (h["dia_chi"] or cd["ai_dia_chi"]).rstrip("/") + duong
    for lan in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(dia_chi, json.dumps(than).encode() if than else None, dau), timeout=cho) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if than and e.code in (429, 500, 502, 503, 529) and lan < 3:
                time.sleep(5 * 2 ** lan)
                continue
            if e.code in (401, 403):
                raise Loi(L(f"{h['ten']} did not accept this key.", f"{h['ten']} không nhận key này."))
            chu = re.sub(r"\s+", " ", e.read().decode(errors="replace"))[:160]
            raise Loi(f"{h['ten']}: HTTP {e.code} {chu}")
        except (OSError, ValueError) as e:
            if ma == "may":
                raise Loi(L("Could not reach the AI on this Mac. Open LM Studio or Ollama, start its local server, then try again.", "Chưa kết nối được AI trên máy. Mở LM Studio hoặc Ollama, bật local server rồi thử lại."))
            raise Loi(L(f"Could not reach {h['ten']}. Check your connection.", f"Không kết nối được {h['ten']}. Kiểm tra mạng.") + f" ({getattr(e, 'reason', e)})")


def cac_model(cd):
    """Cac model doc duoc anh cua hang dang chon, model moi dung truoc."""
    if HANG[cd["ai_hang"]]["kieu"] == "gemini":
        ds = [m["name"].removeprefix("models/") for m in _hoi(cd, "/models?pageSize=1000", cho=20).get("models", []) if "generateContent" in m.get("supportedGenerationMethods", [])][::-1]
    else:
        ds = _hoi(cd, "/models" + ("?limit=1000" if cd["ai_hang"] == "claude" else ""), cho=20).get("data") or []
        ds = [m["id"] for m in sorted(ds, key=lambda m: -(m.get("created") or 0)) if "image" in (m.get("architecture") or {}).get("input_modalities", ["image"])]
    return [m for m in ds if cd["ai_hang"] == "may" or not BO.search(m)]


def nen_chon(cd, ds):
    """Model da chon neu con, khong thi model gon nhe hop cho viec cham anh."""
    cu = cd["ai_model"].get(cd["ai_hang"], "")
    return cu if cu in ds or not ds else next((m for m in ds if re.search(HANG[cd["ai_hang"]]["hop"], m, re.I)), ds[0])


def doc_tra_loi(chu):
    """Lay mang JSON trong cau tra loi, ke ca khi model viet them chu xung quanh."""
    chu = re.sub(r"<think>.*?</think>", "", chu, flags=re.S)
    for mo, dong in ("[]", "{}"):
        i, j = chu.find(mo), chu.rfind(dong)
        if 0 <= i < j:
            try:
                kq = json.loads(chu[i:j + 1])
            except ValueError:
                continue
            return [r for r in (kq if isinstance(kq, list) else [kq]) if isinstance(r, dict)]
    raise Loi(L("The model did not reply in the expected format. Try another model.", "Model trả lời sai định dạng. Thử model khác."))


def _cham_lo(cd, lo):
    kieu, model = HANG[cd["ai_hang"]]["kieu"], cd["ai_model"][cd["ai_hang"]]
    chu = {"gemini": lambda t: {"text": t}}.get(kieu, lambda t: {"type": "text", "text": t})
    hinh = {"gemini": lambda b: {"inline_data": {"mime_type": "image/jpeg", "data": b}},
            "claude": lambda b: {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": b}},
            "openai": lambda b: {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + b}}}[kieu]
    phan = [chu(CAU_HOI + HOP * (kieu == "gemini"))]  # cac hang khac khoanh vung khong dang tin, nen khong hoi
    for i, a in enumerate(lo):
        im = mo_anh(a["path"], (768, 768))
        im.thumbnail((768, 768))
        buf = BytesIO()
        im.save(buf, "JPEG", quality=85)
        phan += [chu(f"Photo {i}:"), hinh(base64.b64encode(buf.getvalue()).decode())]
    if kieu == "gemini":
        kq = _hoi(cd, f"/models/{model}:generateContent", {"contents": [{"parts": phan}], "generationConfig": {"responseMimeType": "application/json"}})
        tra = "".join(p.get("text", "") for p in kq["candidates"][0]["content"]["parts"])
    elif kieu == "claude":
        kq = _hoi(cd, "/messages", {"model": model, "max_tokens": 4096, "messages": [{"role": "user", "content": phan}]})
        tra = "".join(p.get("text", "") for p in kq["content"])
    else:
        kq = _hoi(cd, "/chat/completions", {"model": model, "messages": [{"role": "user", "content": phan}]}, 600 if cd["ai_hang"] == "may" else 120)
        tra = kq["choices"][0]["message"]["content"] or ""
    return doc_tra_loi(tra)


def cham(anh, cd, f_cache, bao=lambda i, n: None):
    """Ghi ket qua vao a['ai'] va a['tam']. Tra ve chuoi loi neu dung giua chung."""
    hang, moi_lo = cd["ai_hang"], 1 if cd["ai_hang"] == "may" else 8  # model nho tren may de lan khi xem nhieu anh mot luc
    try:
        cache = json.loads(f_cache.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}
    ma = lambda a: f"{a['path']}|{a['path'].stat().st_size}|{hang}|{cd['ai_model'][hang]}"
    can, loi = [a for a in anh if ma(a) not in cache], None
    for s in range(0, len(can), moi_lo):
        lo = can[s:s + moi_lo]
        try:
            for thu, r in enumerate(_cham_lo(cd, lo)):
                i = 0 if len(lo) == 1 else r.get("i", thu)
                if isinstance(i, int) and 0 <= i < len(lo) and isinstance(r.get("diem"), (int, float)):
                    hop = r.get("box_2d")
                    cache[ma(lo[i])] = {"diem": min(10, max(1, r["diem"])), "loi": r.get("loi") is True, "hop": hop if isinstance(hop, list) and len(hop) == 4 else None}
        except (Loi, KeyError, IndexError, TypeError) as e:
            loi = L("AI rating stopped early. The remaining photos were rated on this Mac.", "Chấm bằng AI dừng giữa chừng. Các ảnh còn lại được chấm trên máy này.") + " " + (str(e) if isinstance(e, Loi) else type(e).__name__)
            break
        f_cache.write_text(json.dumps(cache), encoding="utf-8")  # chi co diem so, khong co anh
        bao(s + len(lo), len(can))
    for a in anh:
        r = cache.get(ma(a))
        if r:
            a["ai"] = {"diem": r["diem"], "loi": r["loi"]}
            if r["hop"]:
                y0, x0, y1, x1 = r["hop"]
                a["tam"] = ((x0 + x1) / 2000, (y0 + y1) / 2000)
    return loi
