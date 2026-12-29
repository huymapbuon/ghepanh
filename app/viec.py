"""Cai dat, kiem tra dau vao va ba buoc lam viec: loc anh, xep khung, xuat file. Dung chung cho cua so va lenh."""
import importlib.util
import json
import os
import platform
import re
import shutil
import unicodedata
from datetime import datetime
from pathlib import Path

NHA = Path(os.environ.get("GHEPANH_HOME", Path.home() / ".twofold"))
F_CD = NHA / "caidat.json"
MAC_DINH = {
    "thu_muc_anh": "", "thu_muc_ra": str(Path.home() / "Pictures" / "Twofold"), "nen": "#FFFFFF", "max_slide": 10,
    "bleed_mm": 5, "le_mm": 15, "khe_mm": 4, "gay_mm": 20, "tung_trang": False, "icc": "",
    "ai_hang": "vision", "ai_key": {}, "ai_model": {}, "ai_dia_chi": "http://localhost:1234/v1", "ngon_ngu": "en", "logo_le": True, "da_tap": False,  # key va model luu rieng tung hang
}
TS = json.loads((Path(__file__).resolve().parent / "thong_so.json").read_text(encoding="utf-8"))
SO_ANH_TB = {"bai-dang": 4, "carousel": 1.5, "album": 3.5}  # so anh muon co moi bai / moi slide / moi trang doi
SO_BAI_GOI_Y = {"bai-dang": 8, "carousel": 10, "album": 15}  # so bai, so slide, so trang doi
GIOI_HAN = {"bleed_mm": (0, 20), "le_mm": (0, 50), "khe_mm": (0, 30), "gay_mm": (0, 50), "max_slide": (4, 35)}
APP = "Twofold" if os.environ.get("GHEPANH_APP") else "Terminal"  # chay tu .app hay tu lenh


class Loi(Exception):
    """Loi bao cho nguoi dung, khong phai loi code."""


NGU = "en"  # ngon ngu dang dung, dat trong doc_cd va sua_cd


def L(en, vi):
    """Cau hien cho nguoi dung theo ngon ngu dang chon."""
    return vi if NGU == "vi" else en


def bo_dau(s):
    """Nhân & Thư -> Nhan & Thu"""
    s = unicodedata.normalize("NFD", str(s).replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in s if not unicodedata.combining(c)).encode("ascii", "ignore").decode()


def ten_file(s):
    """Ten thu muc, ten file chi gom chu khong dau, so, gach: Nhân & Thư -> Nhan-Thu"""
    return re.sub(r"[^A-Za-z0-9.]+", "-", bo_dau(s)).strip("-.") or "Untitled"


# ---------- cai dat ----------
def doc_cd():
    global NGU
    try:
        cu = json.loads(F_CD.read_text(encoding="utf-8"))
        cd = {**MAC_DINH, **cu}
        if cu.get("gemini_key"):  # ban truoc chi co Gemini
            cd["ai_hang"] = cu.get("ai_hang", "gemini")
            cd["ai_key"] = {"gemini": cu["gemini_key"], **cd["ai_key"]}
            cd["ai_model"] = {"gemini": cu["gemini_model"], **cd["ai_model"]}
    except (OSError, ValueError):
        cd = dict(MAC_DINH)
    cd["ai_key"], cd["ai_model"] = dict(cd["ai_key"]), dict(cd["ai_model"])
    NGU = cd["ngon_ngu"]
    shutil.rmtree(NHA / "mo_dau", ignore_errors=True)  # ban truoc luu anh nho o day; tool khong giu anh nao trong thu muc rieng
    return cd


def luu_cd(cd):
    NHA.mkdir(parents=True, exist_ok=True)
    tam = F_CD.with_suffix(".tam")
    tam.touch(0o600)  # co chua API key
    tam.write_text(json.dumps({k: cd[k] for k in MAC_DINH}, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tam, F_CD)


def sua_cd(cd, khoa, gia_tri):
    """Kiem tra roi luu mot muc cai dat."""
    global NGU
    if khoa in GIOI_HAN:
        thap, cao = GIOI_HAN[khoa]
        if not str(gia_tri).strip().isdigit() or not thap <= int(gia_tri) <= cao:
            raise Loi(L(f"Enter a number between {thap} and {cao}.", f"Nhập số từ {thap} đến {cao}."))
        gia_tri = int(gia_tri)
    elif khoa == "nen":
        import hoa
        if not hoa.hop_le(gia_tri):
            raise Loi(L("Use the #RRGGBB format, e.g. #FAF7F2.", "Mã màu dạng #RRGGBB, ví dụ #FAF7F2."))
    elif khoa in ("tung_trang", "logo_le", "da_tap"):
        gia_tri = bool(gia_tri)
    elif khoa == "icc":
        kiem_icc(gia_tri)
    elif khoa in ("thu_muc_anh", "thu_muc_ra"):
        gia_tri = str(Path(gia_tri.strip()).expanduser()) if gia_tri.strip() else MAC_DINH[khoa]  # xoa trong o thi ve mac dinh, khong thanh "."
        if gia_tri and gia_tri != MAC_DINH[khoa] and not Path(gia_tri).is_dir():
            raise Loi(L(f"Folder not found: {gia_tri}", f"Không tìm thấy thư mục: {gia_tri}"))
    elif khoa == "ngon_ngu":
        gia_tri = NGU = "vi" if gia_tri == "vi" else "en"
    elif khoa in ("ai_key", "ai_model"):  # cua hang dang chon
        gia_tri = {**cd[khoa], cd["ai_hang"]: gia_tri.strip()}
    elif khoa == "ai_hang":
        import ai
        if gia_tri not in ai.HANG:
            raise Loi(f"Unknown AI: {gia_tri}")
    elif khoa == "ai_dia_chi":
        gia_tri = gia_tri.strip().rstrip("/")
        if not re.fullmatch(r"https?://(localhost|127\.0\.0\.1|\[::1\])(:\d+)?(/\S*)?", gia_tri):  # giao dien hua anh khong roi khoi may
            raise Loi(L("Enter an address on this Mac, like http://localhost:1234/v1.", "Nhập địa chỉ trên máy này, dạng http://localhost:1234/v1."))
    else:
        raise Loi(f"Unknown setting: {khoa}")
    cd[khoa] = gia_tri
    luu_cd(cd)


# ---------- kho ----------
def _hai_so(s):
    m = re.fullmatch(r"(\d+(?:\.\d+)?)x(\d+(?:\.\d+)?)", s.strip().lower().replace(" ", ""))
    return tuple(float(v) for v in m.groups()) if m else None


def la_kho_album(s):
    """Ngoai ti le 0.6-1.7 thi anh bi cat qua nhieu, thuong la do nhap nham kho mo ra."""
    v = _hai_so(s)
    if not v:
        return L("Enter width x height of ONE page in cm, e.g. 25x35.", "Nhập rộng x cao của MỘT trang theo cm, ví dụ 25x35.")
    w, h = v
    if w / h > 1.7:
        return L(f"Too wide for a single page. If {w:g}x{h:g} is the open spread, enter {w / 2:g}x{h:g}.", f"Quá rộng cho một trang. Nếu {w:g}x{h:g} là kích thước trang đôi thì nhập {w / 2:g}x{h:g}.")
    if w / h < 0.6:
        return L("Too narrow. The width must be at least 0.6 of the height.", "Quá hẹp. Chiều rộng phải từ 0.6 chiều cao trở lên.")
    return (15 <= w <= 50 and 15 <= h <= 50) or L("Each side must be 15 to 50 cm.", "Mỗi cạnh từ 15 đến 50 cm.")


def la_co_social(s):
    v = _hai_so(s)
    if not v or any(c != int(c) for c in v):
        return L("Enter width x height in pixels, e.g. 1080x1350.", "Nhập rộng x cao theo pixel, ví dụ 1080x1350.")
    if not all(320 <= c <= 4000 for c in v):
        return L("Each side must be 320 to 4000 pixels.", "Mỗi cạnh từ 320 đến 4000 pixel.")
    return 0.56 <= v[0] / v[1] <= 1.92 or L("The aspect ratio must be between 9:16 and 1.91:1.", "Tỉ lệ khung hình phải nằm giữa 9:16 và 1.91:1.")


def kho_album(s):
    w, h = _hai_so(s)
    return {"ten": f"{w:g}x{h:g} cm", "w": w, "h": h}


def kho_social(s):
    w, h = (int(v) for v in _hai_so(s))
    kho = {"ten": f"{w}x{h}", "w": w, "h": h, "slide": 20}
    if w / h < 0.6:  # toan man hinh: chua cho giao dien app
        kho.update(tren=round(h * 0.13), duoi=round(h * 0.13))
    return kho


def muc_vision():
    """Apple Vision tren may nay: 2 cham ca tham my va khuon mat, 1 chi khuon mat (macOS cu hon 15), 0 khong co."""
    if not importlib.util.find_spec("Vision"):
        return 0
    return 2 if int(platform.mac_ver()[0].split(".")[0] or 0) >= 15 else 1


def ai_san_sang(cd):
    """Du key va model de cham bang AI chua."""
    return bool((cd["ai_hang"] == "may" or cd["ai_key"].get(cd["ai_hang"])) and cd["ai_model"].get(cd["ai_hang"]))


def tim_kho(mang, nen_tang="", kho=""):
    """Tra ve kho da kiem tra. Dung nen tang hoac kich thuoc."""
    if mang == "social" and nen_tang:
        return next(k for k in TS["social"] if k["ma"] == nen_tang)
    loi = (la_kho_album if mang == "album" else la_co_social)(kho)
    if loi is not True:
        raise Loi(loi)
    return kho_album(kho) if mang == "album" else kho_social(kho)


def kiem_icc(duong_dan):
    if not duong_dan:
        return
    from PIL import ImageCms
    try:
        he = ImageCms.ImageCmsProfile(str(duong_dan)).profile.xcolor_space.strip()
    except (OSError, ImageCms.PyCMSError):
        raise Loi(L("Could not read this ICC profile.", "Không đọc được ICC profile này."))
    if he != "CMYK":
        raise Loi(L(f"This is a {he} profile. Use the CMYK profile supplied by your print lab.", f"Đây là profile {he}. Cần profile CMYK do xưởng in cung cấp."))


def thong_so_in(kho, cd):
    """Bang thong so file in cua mot kho album."""
    px = lambda cm, le=0: round((cm * 10 + le) / 25.4 * 300)
    w, h, bl = kho["w"], kho["h"], cd["bleed_mm"]
    if cd["tung_trang"]:
        file = L(f"single pages, {px(w, bl)} x {px(h, 2 * bl)} px, no bleed at the spine", f"trang rời, {px(w, bl)} x {px(h, 2 * bl)} px, không bleed ở gáy")
    else:
        file = L(f"spreads, {px(2 * w, 2 * bl)} x {px(h, 2 * bl)} px", f"trang đôi, {px(2 * w, 2 * bl)} x {px(h, 2 * bl)} px")
    return [(L("Page Size", "Kích thước trang"), L(f"{w:g} x {h:g} cm, spread {2 * w:g} x {h:g} cm", f"{w:g} x {h:g} cm, trang đôi {2 * w:g} x {h:g} cm")), ("File", f"JPEG, {file}"),
            (L("Resolution", "Độ phân giải"), "300 ppi"), (L("Color Space", "Không gian màu"), f"CMYK, {Path(cd['icc']).name}" if cd["icc"] else "sRGB"),
            (L("Bleed / Margin", "Bleed / Lề"), f"{bl} mm / {cd['le_mm']} mm"), (L("Fold Safe Area", "Vùng an toàn ở gáy"), f"{cd['gay_mm']} mm"),
            (L("Full-page photo", "Ảnh tràn trang"), L("long edge from ", "cạnh dài từ ") + f"{round(max(w, h) / 2.54 * 200)} px (200 ppi)")]


# ---------- ba buoc ----------
def phan(thu_muc, bao, tay):
    """Doc anh, chia theo gio, phan vao cac tab, cham diem. tay: {duong dan trong thu muc: tab} nguoi dung da tu chuyen."""
    import canh
    import chon_anh as ca
    import phan_tich as pt
    import thu_vien as tv

    try:
        next(Path(thu_muc).iterdir(), None)
    except PermissionError:
        raise Loi(L(f"macOS is blocking {APP} from this folder.\nOpen System Settings > Privacy & Security > Files and Folders, allow {APP}, then quit (⌘Q) and reopen it.",
                    f"macOS đang chặn {APP} mở thư mục này.\nVào Cài đặt hệ thống > Quyền riêng tư & Bảo mật > Tệp và thư mục, bật quyền cho {APP}, rồi thoát (⌘Q) và mở lại."))
    NHA.mkdir(parents=True, exist_ok=True)
    ghi_chu = []
    anh, bo_qua = pt.phan_tich(thu_muc, NHA / "cache_anh.json", lambda i, n: bao(L("Analyzing photos", "Đang phân tích ảnh"), i, n))
    if not anh:
        raise Loi(L("No supported photos in this folder.", "Không có ảnh nào dùng được trong thư mục này.") + (L(f" {len(bo_qua)} files skipped.", f" Đã bỏ qua {len(bo_qua)} file.") if bo_qua else ""))
    if not ca.chia_doan(anh):
        ghi_chu.append(L("Some photos have no capture time. The timeline follows file names.", "Có ảnh không có giờ chụp. Dòng thời gian được chia theo tên file."))
    trung = sum(os.sep in a["ten"] for a in anh)
    if trung:
        ghi_chu.append(L(f"{trung} photos share a file name in different subfolders. All were kept, labeled with their folder.", f"{trung} ảnh trùng tên ở các thư mục con. Tất cả được giữ lại, kèm tên thư mục."))
    bao(L("Sorting into collections", "Đang phân bộ sưu tập"), 0, 0)
    theo = {str(a["path"]): tay.get(tv.duong(a, thu_muc)) or canh.tab_tu_thu_muc(a["path"].relative_to(thu_muc).parent.parts) for a in anh}
    canh.phan_tab(anh, theo)
    ca.cham_diem(anh)
    return {"thu_muc": str(thu_muc), "anh": anh, "bo_qua": bo_qua, "ghi_chu": ghi_chu, "dung": anh, "ly_do": ca.pheu(anh)}


def loc(thu_muc, so_anh, dung_ai, cd, bao, tay={}):
    """Phan tich va chon anh. bao(viec, i, n) de hien tien do. so_anh = 0 la dung het."""
    import chon_anh as ca
    kq = phan(thu_muc, bao, tay)
    anh = kq["anh"]
    if dung_ai:
        import ai
        gui = [ca.dai_dien(c) for c in ca.gom_chum(anh)] if so_anh else anh
        loi = ai.cham(gui, cd, NHA / "cache_ai.json", lambda i, n: bao(L("Rating with AI", "Đang chấm điểm bằng AI"), i, n))
        if loi:
            kq["ghi_chu"].append(loi)
        ca.cham_diem(anh)
        kq["ly_do"] = ca.pheu(anh)
    if so_anh:
        kq["dung"] = ca.chon(anh, so_anh)
        if len(kq["dung"]) < so_anh:
            kq["ghi_chu"].append(L(f"{so_anh} photos requested, {len(kq['dung'])} have 1 star or more. The rest are duplicates or blurry; see 0 stars.", f"Cần {so_anh} ảnh, chỉ {len(kq['dung'])} ảnh từ 1 sao trở lên. Phần còn lại trùng hoặc mờ, xem ở mục 0 sao."))
    return kq


def xep(dung, loai, kho, sat_mep, cd, trang_cu=(), tab_cu=None):
    """Tra ve (cac bo cuc (khung, anh, tab), tat ca khung cua kho nay). Moi tab ghep rieng, khong tron anh giua hai tab.
    Co trang_cu thi giu cac bo cuc do: doi kho thi cung khung cung anh, chi cat lai; bot anh thi chi bo cuc chua no doi;
    anh moi them nam o bo cuc moi cuoi tab. tab_cu: {ten anh: tab} luc dan trang_cu."""
    import canh
    import dan_trang as dt
    ds = dt.nap_khung(loai, kho, dict(cd, sat_mep=sat_mep))
    theo_ma = {k["id"]: k for k in ds}
    giu = {a["ten"] for a in dung if tab_cu and tab_cu.get(a["ten"]) == a["tab"]}
    cu = []
    for k, nhom, tab in trang_cu:
        nen = dt.khung_nen(k, ds)
        if k["id"] == dt.TU:  # khung tu sua: giu hinh dang theo ti le trang
            k = dt.doi_co(k, nen) if nen else k
        if all(a["ten"] in giu for a in nhom) and (k["id"] in theo_ma or k["id"] == dt.TU and nen):
            cu.append((dt.giu_nen(theo_ma.get(k["id"], k), k), nhom, tab))
        elif vua := dt.con_lai(k, nhom, lambda a: a["ten"] in giu, ds):
            cu.append((*vua, tab))
    da_xep = {a["ten"] for _, nhom, _ in cu for a in nhom}
    trang = []
    for tab in canh.TAB:
        moi = [a for a in dung if a["tab"] == tab and a["ten"] not in da_xep]
        trang += [t for t in cu if t[2] == tab] + ([(k, nhom, tab) for k, nhom in dt.xep(moi, ds, loai)] if moi else [])
    return trang, ds


def ten_san_pham(loai, kho):
    """Ten mot san pham, cung la khoa cua no trong du an. Luon la tieng Anh khong dau."""
    if loai == "album":
        return f"Album {kho['ten']}"
    co = f"{kho['w']}x{kho['h']}"
    ten = "Social" if kho["ten"] == co else kho["ten"]
    return f"{ten} {co}" + (" Carousel" if loai == "carousel" else "")


def cho_xuat_le(cd, loai, kho):
    """Thu muc ket qua khi chay bang lenh, khong co du an."""
    return Path(cd["thu_muc_ra"]).expanduser() / f"{datetime.now():%Y-%m-%d_%H%M%S}_{ten_file(ten_san_pham(loai, kho))}"


def xuat(kq, dung, trang, loai, kho, cd, bao, ra, cat={}, den={}):
    """Ghi file vao thu muc ra (chua co). Tra ve so cho can xem lai."""
    import chon_anh as ca
    import dan_trang as dt
    try:
        ra.mkdir(parents=True)
    except OSError:
        raise Loi(L(f"Could not write to {ra.parent}. Check that the drive is connected, or choose another location.", f"Không ghi được vào {ra.parent}. Kiểm tra ổ đĩa hoặc chọn vị trí khác."))
    cd = dict(cd, max_slide=max(4, min(cd["max_slide"], kho.get("slide") or 4)))
    dong, can_xem = dt.xuat(trang, loai, ra, cd, lambda i, n: bao("Export", i, n), cat, den)
    co = {a["ten"] for a in dung}
    bo = [a["ten"] for a in kq["anh"] if a["ten"] not in co]
    dau = [f"{ten_san_pham(loai, kho)} | source: {kq['thu_muc']}"]
    if loai == "album":
        dau += [f"{a}: {b}" for a, b in thong_so_in(kho, cd)]
    dau += [f"{len(kq['anh'])} photos, {len(dung)} used, {len(trang)} pages", "", "Timeline:"]
    dau += [f"   {g}: {c}/{n}" for g, n, c in ca.tom_tat_doan(kq["anh"], dung)] + [""]
    cuoi = ["", f"Unused photos ({len(bo)}):"] + [f"   {a['ten']}: {ca.chu_ly_do(kq['ly_do'].get(a['ten'], '')) or 'not placed'}" for a in kq["anh"] if a["ten"] not in co]
    cuoi += ["", f"Skipped files ({len(kq['bo_qua'])}):"] + [f"   {t}: {l}" for t, l in kq["bo_qua"]]
    (ra / "report.txt").write_text("\n".join(dau + dong + cuoi) + "\n", encoding="utf-8")
    return can_xem
