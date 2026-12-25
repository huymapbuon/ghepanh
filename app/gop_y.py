"""Muc Gop y: nguoi dung viet mo ta, chup cua so Twofold hoac gan anh, kem file so lieu neu dong y.
App chi gom vao mot thu muc tren may, khong tu gui di dau."""
import json
import platform
import threading
from base64 import b64decode, b64encode
from datetime import datetime
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps

import viec
from cap_nhat import SO
from viec import L

NOI_NHAN = "leonike1802@gmail.com"  # noi nhan gop y, hien cong khai trong app
THU_MUC = "Feedback"
SO_ANH = 5  # anh trong mot gop y
LOAI = {"kho": ("Something is hard to do", "Gặp khó khăn"), "them": ("I want a feature", "Muốn thêm tính năng")}


def nen(f):
    """Anh JPEG gon de gui email, ma base64. Ve lai nen khong con thong tin chup trong file."""
    import phan_tich  # mo duoc ca HEIC
    try:
        with Image.open(f) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
    except (OSError, ValueError):
        raise viec.Loi(L("Could not read this image. Choose a PNG or JPEG.", "Không đọc được ảnh này. Chọn ảnh PNG hoặc JPEG."))
    im.thumbnail((2800, 2800))
    b = BytesIO()
    im.save(b, "JPEG", quality=85)
    return b64encode(b.getvalue()).decode()


def chup(cua_so):
    """Chup noi dung cua so Twofold. Day la anh app tu ve, nen khong can quyen quay man hinh va khong dinh app khac."""
    kq, xong = [], threading.Event()

    def nhan(anh, _):
        kq.append(bytes(anh.TIFFRepresentation()) if anh else b"")
        xong.set()
    try:
        from PyObjCTools import AppHelper
        from webview.platforms.cocoa import BrowserView
        w = BrowserView.instances[cua_so.uid].webview
        AppHelper.callAfter(lambda: w.takeSnapshotWithConfiguration_completionHandler_(None, nhan))
        xong.wait(10)
    except (ImportError, AttributeError, KeyError):  # dang mo trong trinh duyet
        pass
    if not kq or not kq[0]:
        raise viec.Loi(L("Could not capture the window. Press ⇧⌘4 to take a screenshot, then click Attach Image.", "Không chụp được cửa sổ. Bấm ⇧⌘4 để chụp màn hình, rồi bấm Gắn ảnh."))
    return nen(BytesIO(kq[0]))


def so_lieu(kq, them, bo, san_pham):
    """So do cua app va viec nguoi dung tu them, tu bo. Khong co anh, ten file, ten du an, gio chup, vi tri mat, vector noi dung."""
    import chon_anh as ca
    import dan_trang as dt
    tron = lambda v: v if v is None else round(float(v), 3)
    chum = {a["ten"]: i for i, c in enumerate(ca.gom_chum(kq["anh"])) for a in c}
    return {"twofold": SO, "macos": platform.mac_ver()[0], "apple_vision": viec.muc_vision(),
            "anh": [{"chum": chum[a["ten"]], "sao": a["tang"], "diem": tron(a["diem"]), "net": tron(a["net"]), "tham_my": tron(a["dep"]), "chat_luong_mat": tron(a["cl_mat"]),
                     "diem_ai": a["ai"]["diem"] if a["ai"] else None, "so_mat": len(a["mat"]), "nham_mat": tron(a["nham"]), "sang": tron(a["sang"]), "am": tron(a["am"]), "den_trang": bool(a["den_trang"]),
                     "nguoi_dung": "them" if a["ten"] in them else "bo" if a["ten"] in bo else ""} for a in kq["anh"]],
            "san_pham": [{"loai": s.loai, "so_trang": len(s.trang), "trang_tu_sua": sum(k["id"] == dt.TU for k, _, _ in s.trang), "anh_tu_cat": len(s.cat), "anh_den_trang": sum(map(bool, s.den.values()))} for s in san_pham]}


def gom(goc, d, so):
    """Tao thu muc gop y: gop-y.txt, anh-1.jpg..., so-lieu.json. Tra ve thu muc."""
    chu = d["chu"].strip()
    if not chu:
        raise viec.Loi(L("Describe the problem or the feature first.", "Hãy viết mô tả trước."))
    luc = datetime.now()
    p = Path(goc).expanduser() / THU_MUC / f"{luc:%Y-%m-%d_%H%M%S}"
    try:
        p.mkdir(parents=True)
        (p / "gop-y.txt").write_text("\n".join([
            f"Góp ý Twofold {SO}, macOS {platform.mac_ver()[0]}, {luc:%d/%m/%Y %H:%M}", f"Loại: {LOAI[d['loai']][1]}",
            f"Đồng ý kèm số liệu để nghiên cứu và cải thiện Twofold: {'có' if so else 'không'}", "", chu, ""]), encoding="utf-8")
        for i, a in enumerate(d["anh"][:SO_ANH], 1):
            (p / f"anh-{i}.jpg").write_bytes(b64decode(a))
        if so:
            (p / "so-lieu.json").write_text(json.dumps(so, ensure_ascii=False, indent=1), encoding="utf-8")
    except OSError as e:
        raise viec.Loi(L(f"Could not save the feedback: {e.strerror}", f"Không lưu được góp ý: {e.strerror}"))
    return p
