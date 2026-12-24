"""Cap nhat code cua tool tu file ghepanh.zip tren may, hoac tu trang phat hanh GitHub cua nguoi dung.
Chi chay khi nguoi dung bam. Ban moi nam rieng trong ~/.ghepanh/ban, ban cu giu nguyen de lui ve."""
import hashlib
import json
import os
import re
import shutil
import tempfile
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

import viec

DAY = Path(__file__).resolve().parent
BAN = viec.NHA / "ban"
F = viec.NHA / "tinh_trang.json"
GITHUB = "https://github.com"

thu_tu = lambda so: tuple(int(v) for v in so.split("."))


def _doc(f, mac_dinh):
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return mac_dinh


SO = _doc(DAY / "ban.json", {"so": "0"})["so"]


def _tinh_trang(**moi):
    t = {"hong": [], "thu": {}, "tot": [], **_doc(F, {}), **moi}
    if moi:
        F.write_text(json.dumps(t), encoding="utf-8")
    return t


def mo_duoc():
    """Giao dien da len: ban nay dung duoc."""
    t = _tinh_trang()
    if DAY.parent == BAN and SO not in t["tot"]:
        _tinh_trang(tot=t["tot"] + [SO], thu={})


def truoc():
    """Ban se ve khi bam quay lai. Rong neu dang chay ban cai kem."""
    if DAY.parent != BAN:
        return ""
    hong = _tinh_trang()["hong"]
    goc = _doc(Path(os.environ.get("GHEPANH_GOC", "")) / "ban.json", {"so": ""})["so"]
    ds = [s for s in (p.name for p in BAN.glob("[0-9]*")) if s not in hong and thu_tu(s) < thu_tu(SO)]
    return max(ds + [goc] * bool(goc), key=thu_tu, default="")


def lui():
    t = _tinh_trang()
    if not truoc():
        raise viec.Loi(viec.L("There is no earlier version to go back to.", "Không có phiên bản cũ hơn."))
    _tinh_trang(hong=t["hong"] + [SO])


def _kiem_ban(b):
    if not isinstance(b, dict) or not re.fullmatch(r"\d+(\.\d+){1,2}", str(b.get("so"))) or not isinstance(b.get("nen"), int) or not isinstance(b.get("tep"), dict):
        raise viec.Loi(viec.L("The update has no version information.", "Gói cập nhật thiếu thông tin phiên bản."))
    return b


def cai(f):
    """Kiem tung file trong goi theo ma da ghi san roi moi dat vao cho. Tra ve so ban vua cai."""
    tam = None
    try:
        with zipfile.ZipFile(f) as z:
            ten = min((n for n in z.namelist() if re.fullmatch(r"([^/]+/)?app/ban\.json", n)), key=len, default="")
            if not ten:
                raise viec.Loi(viec.L("This is not an update package. Choose ghepanh.zip.", "Đây không phải gói cập nhật. Chọn file ghepanh.zip."))
            b = _kiem_ban(json.loads(z.read(ten)))
            if thu_tu(b["so"]) <= thu_tu(SO):
                raise viec.Loi(viec.L(f"This package is version {b['so']}. You already have {SO}.", f"Gói này là phiên bản {b['so']}. Máy đang dùng {SO}."))
            if b["nen"] > int(os.environ.get("GHEPANH_NEN", 1)):
                raise viec.Loi(viec.L(f"Version {b['so']} needs a full install. Use the new .dmg.", f"Phiên bản {b['so']} cần cài lại đầy đủ bằng file .dmg mới."))
            BAN.mkdir(parents=True, exist_ok=True)
            tam = Path(tempfile.mkdtemp(prefix=".tam-", dir=BAN))
            for t, ma in b["tep"].items():
                dich = (tam / t).resolve()
                if tam.resolve() not in dich.parents:
                    raise viec.Loi(viec.L("The update contains an invalid path and was not installed.", "Gói cập nhật có đường dẫn không hợp lệ, chưa cài."))
                d = z.read(ten[:-len("ban.json")] + t)
                if hashlib.sha256(d).hexdigest() != ma:
                    raise viec.Loi(viec.L(f"The update is damaged ({t}). Download it again.", f"Gói cập nhật bị hỏng ({t}). Tải lại rồi thử lại."))
                dich.parent.mkdir(parents=True, exist_ok=True)
                dich.write_bytes(d)
            (tam / "ban.json").write_text(json.dumps(b), encoding="utf-8")
    except (zipfile.BadZipFile, KeyError, ValueError, OSError) as e:
        if tam:
            shutil.rmtree(tam, ignore_errors=True)
        raise viec.Loi(viec.L(f"Could not read the update: {e}", f"Không đọc được gói cập nhật: {e}"))
    except viec.Loi:
        if tam:
            shutil.rmtree(tam, ignore_errors=True)
        raise
    for p in BAN.glob("[0-9]*"):  # giu ban dang chay de lui ve
        if p != DAY:
            shutil.rmtree(p)
    tam.rename(BAN / b["so"])
    t = _tinh_trang()
    _tinh_trang(hong=[s for s in t["hong"] if s != b["so"]], tot=[s for s in t["tot"] if s != b["so"]], thu={})
    return b["so"]


# ---------- tu xa ----------
def _tai(repo, ten, f):
    if not repo:
        raise viec.Loi(viec.L("Enter the GitHub repository first.", "Nhập kho GitHub trước."))
    dia_chi = f"{GITHUB}/{repo}/releases/latest/download/{ten}"
    try:
        with urllib.request.urlopen(dia_chi, timeout=30) as r, open(f, "wb") as g:
            shutil.copyfileobj(r, g)
    except urllib.error.HTTPError as e:
        raise viec.Loi(viec.L(f"No release found at {repo}, or the repository is private.", f"Không có bản phát hành ở {repo}, hoặc kho đang để riêng tư.") if e.code == 404 else f"GitHub: HTTP {e.code}")
    except OSError as e:
        raise viec.Loi(viec.L("Download failed. Check your connection.", "Tải không thành công. Kiểm tra kết nối mạng.") + f" ({getattr(e, 'reason', e)})")


def xem_moi(repo):
    """So ban moi nhat tren GitHub, rong neu dang dung ban moi nhat."""
    with tempfile.TemporaryDirectory() as d:
        _tai(repo, "ban.json", f := Path(d) / "ban.json")
        b = _kiem_ban(_doc(f, None))
    return b["so"] if thu_tu(b["so"]) > thu_tu(SO) else ""


def cai_tu_xa(repo):
    with tempfile.TemporaryDirectory() as d:
        _tai(repo, "ghepanh.zip", f := Path(d) / "ghepanh.zip")
        return cai(f)
