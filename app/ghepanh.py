"""ghepanh: ghep anh tiec cho social va album in. Khong tham so thi mo cua so."""
import argparse
import sys
from pathlib import Path

import viec
from viec import L


def thanh_chu(ten, i, n):
    print(f"\r{ten} {i}/{n}", end="\n" if i == n else "", flush=True)


def main():
    cd = viec.doc_cd()  # doc truoc de biet ngon ngu
    nen_tang = {k["ma"]: k for k in viec.TS["social"]}
    p = argparse.ArgumentParser(prog="ghepanh", description=L("Lay out event photos. Run 'ghepanh' alone to open the window.", "Ghép ảnh tiệc. Gõ 'ghepanh' không kèm gì để mở cửa sổ."))
    p.add_argument("mang", nargs="?", choices=["social", "album"], help=L("leave empty to open the window", "bỏ trống để mở cửa sổ"))
    p.add_argument("thu_muc", nargs="?", help=L("photo folder", "thư mục ảnh"))
    p.add_argument("--nen-tang", choices=list(nen_tang), help=L("social: preset (default instagram)", "social: chọn preset (mặc định instagram)"))
    p.add_argument("--kho", help=L("social: width x height in px, e.g. 1080x1350; album: ONE page in cm, e.g. 25x35", "social: rộng x cao theo px, vd 1080x1350; album: MỘT trang theo cm, vd 25x35"))
    p.add_argument("--carousel", action="store_true", help=L("social: seamless carousel", "social: carousel liền mạch"))
    p.add_argument("--so-anh", type=int, default=0, metavar="N", help=L("keep only the N best photos (default: all)", "chỉ lấy N ảnh tốt nhất (mặc định: dùng hết)"))
    p.add_argument("--sat-mep", action="store_true", help=L("full bleed, no margins", "tràn viền, không lề"))
    p.add_argument("--gemini", action="store_true", help=L("rate with Gemini (needs a key in Preferences)", "chấm điểm bằng Gemini (cần key trong Tùy chọn)"))
    p.add_argument("--luu-vao", metavar="THU_MUC", help=L("output folder for this run (default: the one set in the window)", "nơi lưu cho lần chạy này (mặc định: nơi đã chọn trong cửa sổ)"))
    if len(sys.argv) == 2 and sys.argv[1].endswith((".ghp", ".ghepanh")):  # mo thang mot file save
        import cua_so
        return cua_so.mo(Path(sys.argv[1]).expanduser().resolve())
    a = p.parse_args()
    if not a.mang:
        import cua_so
        return cua_so.mo()
    if not a.thu_muc or not Path(a.thu_muc).expanduser().is_dir():
        p.error(L("a photo folder is required, e.g. ghepanh album ~/Pictures/EventA", "cần thư mục ảnh, ví dụ: ghepanh album ~/Pictures/TiecA"))
    album = a.mang == "album"
    if album and (a.carousel or a.nen_tang):
        p.error(L("--carousel and --nen-tang are for social only", "--carousel và --nen-tang chỉ dùng cho social"))
    if a.so_anh < 0:
        p.error(L("--so-anh must be 0 or more", "--so-anh phải từ 0 trở lên"))
    if a.gemini and not cd["gemini_key"]:
        p.error(L("no Gemini key, add one in Preferences", "chưa có Gemini key, thêm trong Tùy chọn"))
    if a.luu_vao:
        cd["thu_muc_ra"] = a.luu_vao
    try:
        kho = viec.tim_kho(a.mang, "" if a.kho else a.nen_tang or "instagram", a.kho or "25x35")
        if a.carousel and not kho["slide"]:
            p.error(L(f"{kho['ten']} does not support carousels", f"{kho['ten']} không hỗ trợ carousel"))
        loai = "album" if album else "carousel" if a.carousel else "bai-dang"
        kq = viec.loc(Path(a.thu_muc).expanduser(), a.so_anh, a.gemini, cd, thanh_chu)
        trang, _ = viec.xep(kq["dung"], loai, kho, a.sat_mep, cd)
        ra = viec.cho_xuat_le(cd, loai, kho)
        can_xem = viec.xuat(kq, kq["dung"], trang, loai, kho, cd, thanh_chu, ra)
    except viec.Loi as e:
        sys.exit(str(e))
    print(*kq["ghi_chu"], L(f"{len(kq['dung'])}/{len(kq['anh'])} photos on {len(trang)} pages. {can_xem} items need attention.", f"Dùng {len(kq['dung'])}/{len(kq['anh'])} ảnh, {len(trang)} trang. {can_xem} chỗ cần kiểm tra."), L("Saved to ", "Lưu tại ") + str(ra), sep="\n")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(L("\nStopped.", "\nĐã dừng."))
