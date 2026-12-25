"""Muc Gop y: nguoi dung quay man hinh bang cong cu cua macOS, go chu, kem file so lieu neu dong y.
App chi gom vao mot thu muc tren may, khong tu gui di dau."""
import json
import platform
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import viec
from cap_nhat import SO
from viec import L

NOI_NHAN = ""  # dia chi nhan gop y, hien cong khai trong app. Rong thi app chi bao tu gui
THU_MUC = "Feedback"
DUOI_VIDEO = (".mov", ".mp4", ".m4v")
LOAI = {"kho": ("Something is hard to do", "Gặp khó khăn"), "them": ("I want a feature", "Muốn thêm tính năng")}


def mo_quay():
    """Thanh cong cu quay cua macOS (⇧⌘5). Quyen quay va micro la cua macOS, Twofold khong xin."""
    if sys.platform != "darwin" or subprocess.run(["open", "-b", "com.apple.screenshot.launcher"], capture_output=True).returncode:
        raise viec.Loi(L("Could not open the recorder. Press ⇧⌘5 to open it.", "Không mở được công cụ quay. Bấm ⇧⌘5 để mở."))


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
            "san_pham": [{"loai": s.loai, "so_trang": len(s.trang), "trang_tu_sua": sum(k["id"] == dt.TU for k, _, _ in s.trang), "anh_tu_cat": len(s.cat), "anh_den_trang": len(s.den)} for s in san_pham]}


def gom(goc, d, so):
    """Tao thu muc gop y: gop-y.txt, video, so-lieu.json. Tra ve thu muc."""
    from thu_vien import _chep
    chu, video = d["chu"].strip(), Path(d["video"]) if d["video"] else None
    if not (chu or video or so):
        raise viec.Loi(L("Type something or attach a recording first.", "Hãy gõ vài chữ hoặc gắn video trước."))
    if video and not d["man_hinh"]:
        raise viec.Loi(L("Tick the screen recording box to attach a video.", "Đánh dấu ô đồng ý quay màn hình để gắn video."))
    if video and (video.suffix.lower() not in DUOI_VIDEO or not video.is_file()):
        raise viec.Loi(L("Choose a .mov or .mp4 video.", "Chọn video .mov hoặc .mp4."))
    luc = datetime.now()
    p = Path(goc).expanduser() / THU_MUC / f"{luc:%Y-%m-%d_%H%M%S}"
    co = lambda v: "có" if v else "không"
    try:
        p.mkdir(parents=True)
        (p / "gop-y.txt").write_text("\n".join([
            f"Góp ý Twofold {SO}, macOS {platform.mac_ver()[0]}, {luc:%d/%m/%Y %H:%M}", f"Loại: {LOAI[d['loai']][1]}",
            f"Đồng ý dùng để nghiên cứu và cải thiện Twofold: màn hình {co(d['man_hinh'])}, giọng nói {co(d['giong'])}, số liệu {co(so)}", "", chu, ""]), encoding="utf-8")
        if so:
            (p / "so-lieu.json").write_text(json.dumps(so, ensure_ascii=False, indent=1), encoding="utf-8")
        if video:
            _chep(video, p / ("video" + video.suffix.lower()))
    except OSError as e:
        raise viec.Loi(L(f"Could not save the feedback: {e.strerror}", f"Không lưu được góp ý: {e.strerror}"))
    return p
