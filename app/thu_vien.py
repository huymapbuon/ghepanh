"""Du an: moi buoi tiec mot thu muc, trong do co file du an .tfp, anh da loc va cac ban xuat.

2026-12-12_Nhan-Thu/
    2026-12-12_Nhan-Thu.tfp, Selects/<bo suu tap>/, Export/<san pham>/, Previous/<gio>_<san pham>/, Previous/<gio>_before-update/<file du an cua ban app truoc>

File save la JSON, khong chua anh, chi ghi anh nao o dau:
{phan_mem, phien_ban, ten, ngay, thu_muc, thu_muc_canh,      thu muc anh goc: duong dan day du va duong dan tinh tu du an
 sua_luc, bia,                                                bia: anh nho base64 de nhan ra du an
 anh: [duong dan tinh tu thu muc anh],                        cho khac chi ghi so thu tu trong danh sach nay
 ly_do: {so: vi sao 0 sao}, pheu: {so: [so sao, thu tu trong tab]}, da_xuat: {san pham: gio},
 hien_tai: trang_thai, lich_su: [{luc, viec, tu_dong, trang_thai}]}
trang_thai: {nhan, in, tab: {tab: [so]}, tay: [so], nghi: {so: tab}, chon: [so], cu, buoc, dang_mo,
             san_pham: {ten: {mang, nen_tang, kho, loai, sat_mep, tab, bo_cuc: [[khung, [so], tab]], khung tu sua them hinh dang va so trang, trang chu them noi dung chu.py, cat: {so: [x, y, phong]}, den: {so: kieu den trang}, tach: [so]}}}
"""
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata
from datetime import datetime
from pathlib import Path

from PIL import Image

import viec
from viec import L, bo_dau, ten_file

DUOI, DUOI_CU = ".tfp", (".ghp", ".ghepanh")  # Twofold Project; hai duoi cu cua luc app con ten Ghep anh, mo ra se doi sang .tfp
PHIEN_BAN = 9  # doi dinh dang thi tang so nay va them mot buoc vao NANG, de file cu luon mo duoc
SO_TU_DONG = 20  # giu bay nhieu ban auto save gan nhat; ban nguoi dung tu luu thi giu mai
CACH_TU_DONG = 5 * 60
KHOA_IN = ("nen", "bleed_mm", "le_mm", "khe_mm", "gay_mm", "tung_trang", "icc", "max_slide")
F_GAN_DAY = viec.NHA / "gan_day.json"
LOC, XUAT, CU = "Selects", "Export", "Previous"

nfc = lambda s: unicodedata.normalize("NFC", str(s))  # macOS co the tra ten file co dau o dang tach roi
bay_gio = lambda: datetime.now().isoformat(timespec="seconds")


class Hong(viec.Loi):
    """File save hong."""


class ThieuAnh(viec.Loi):
    """Khong tim thay thu muc anh goc."""


def duong(a, thu_muc):
    return nfc(a["path"].relative_to(thu_muc).as_posix())


def sach_ten(s):
    """Ten du an hien tren man hinh: khong dau, mot dong."""
    return re.sub(r"\s+", " ", bo_dau(s)).strip(" .") or "Untitled"


def ten_du_an(ten, ngay):
    """Ten thu muc va file du an: 2026-12-12_Nhan-Thu"""
    return "_".join(x for x in (ngay, ten_file(ten)) if x)


# ---------- thu muc du an ----------
_goi_y = {}


def goi_y_tiec(thu_muc):
    """Doan ten va ngay tiec: ten lay tu ten thu muc anh, ngay lay tu gio chup."""
    if thu_muc not in _goi_y:
        goc, ngay, xem = Path(thu_muc), "", 0
        ten = re.sub(r"(?i)\b(photos?|ảnh|hình)\b|\b\d{4}[.\-_ ]\d{1,2}[.\-_ ]\d{1,2}\b|\b\d{1,2}[.\-_]\d{1,2}([.\-_]\d{2,4})?\b", " ", nfc(goc.name))
        for noi, _, files in os.walk(goc):
            for f in sorted(files):
                if f.lower().endswith((".jpg", ".jpeg")) and not ngay and xem < 20:
                    xem += 1
                    try:
                        with Image.open(Path(noi, f)) as im:
                            ngay = datetime.strptime(str(im.getexif().get_ifd(0x8769).get(36867)), "%Y:%m:%d %H:%M:%S").strftime("%Y-%m-%d")
                    except (OSError, ValueError):
                        pass
            if ngay or xem >= 20:
                break
        _goi_y[thu_muc] = {"ten": sach_ten(ten.strip(" -_,.")) if ten.strip(" -_,.") else sach_ten(goc.name), "ngay": ngay}
    return _goi_y[thu_muc]


def kiem_ngay(ngay):
    if ngay and not re.fullmatch(r"\d{4}-\d\d-\d\d", ngay):
        raise viec.Loi(L("Invalid date.", "Ngày không hợp lệ."))


def cho_du_an(goc, ten, ngay, cua_minh=None):
    """Thu muc du an, trung ten voi tiec khac thi them so."""
    kiem_ngay(ngay)
    dau = ten_du_an(ten, ngay)
    for i in range(1, 1000):
        p = Path(goc).expanduser() / (dau if i == 1 else f"{dau}_{i}")
        if not p.exists() or p == cua_minh or cua_minh and p.samefile(cua_minh):  # doi chu hoa thuong: macOS coi la cung thu muc
            return p


def tao(goc, thu_muc, ten, ngay):
    """Tao du an moi. Tra ve (file save, noi dung)."""
    p = cho_du_an(goc, ten, ngay)
    try:
        p.mkdir(parents=True)
    except OSError:
        raise viec.Loi(L(f"Could not create the project in {goc}. Check that the drive is connected, or choose another location.", f"Không tạo được dự án trong {goc}. Kiểm tra ổ đĩa hoặc chọn vị trí khác."))
    d = {"phan_mem": "ghepanh", "phien_ban": PHIEN_BAN, "ten": sach_ten(ten), "ngay": ngay, "thu_muc": str(thu_muc), "thu_muc_canh": "", "sua_luc": "", "bia": "",
         "anh": [], "ly_do": {}, "pheu": {}, "da_xuat": {}, "hien_tai": None, "lich_su": []}
    return p / (p.name + DUOI), d


def doi_ten(f, d, ten, ngay):
    """Doi ten thu muc du an va file save theo ten, ngay moi. Tra ve file save o cho moi."""
    cu = f.parent
    moi = cho_du_an(cu.parent, ten, ngay, cu)
    try:
        if moi != cu:
            cu.rename(moi)
        g = moi / (moi.name + DUOI)
        if g.name != f.name:
            (moi / f.name).rename(g)
    except OSError as e:
        raise viec.Loi(L(f"Could not rename the project: {e.strerror}", f"Không đổi được tên dự án: {e.strerror}"))
    d["ten"], d["ngay"] = sach_ten(ten), ngay
    _ghi_the([t for t in _doc_the() if t["file"] != str(f)])
    return g


# ---------- file save ----------
def _nang_1(d):
    """Ban 1: moi du an mot san pham (khoa dan), file save nam trong thu muc anh."""
    def trang_thai(t):
        dan = t.pop("dan", None)
        t.pop("ra", None)
        t["san_pham"], t["dang_mo"] = {}, ""
        if dan:
            t["dang_mo"] = viec.ten_san_pham(dan["loai"], viec.tim_kho(dan["mang"], dan["nen_tang"], dan["kho"]))
            t["san_pham"][t["dang_mo"]] = dan
        return t
    d["hien_tai"] = d["hien_tai"] and trang_thai(d["hien_tai"])
    d["lich_su"] = [dict(m, tu_dong=True, trang_thai=trang_thai(m["trang_thai"])) for m in d["lich_su"]]
    return dict(d, phien_ban=2, ngay="", thu_muc_canh="", da_xuat={}, pheu=d.get("pheu", {}))


def _nang_2(d):
    """Ban 2: ten du an va ten san pham con dau tieng Viet."""
    moi = lambda s: viec.ten_san_pham(s["loai"], viec.tim_kho(s["mang"], s["nen_tang"], s["kho"]))
    doi = {}
    for t in [d["hien_tai"]] * bool(d["hien_tai"]) + [m["trang_thai"] for m in d["lich_su"]]:
        doi |= {cu: moi(s) for cu, s in t["san_pham"].items()}
        t["san_pham"] = {doi[cu]: s for cu, s in t["san_pham"].items()}
        t["dang_mo"] = doi.get(t["dang_mo"], "")
    da_xuat = {doi.get(cu, bo_dau(cu)): luc for cu, luc in d["da_xuat"].items()}
    return dict(d, phien_ban=3, ten=sach_ten(d["ten"]), da_xuat=da_xuat, doi_sp=doi)  # doi_sp chi dung trong bo nho, xem doi_thu_muc_cu


def _bo_sao(d):
    """Ban 3 va 4 cham sao theo cach cu. Bo di, luc mo se cham lai."""
    return dict(d, phien_ban=d["phien_ban"] + 1, pheu={}, ly_do={})


NANG = {1: _nang_1, 2: _nang_2, 3: _bo_sao, 4: _bo_sao, 5: lambda d: dict(d, phien_ban=6), 6: lambda d: dict(d, phien_ban=7), 7: lambda d: dict(d, phien_ban=8), 8: lambda d: dict(d, phien_ban=9)}  # ban 6 them den trang va hinh dang khung, ban 7 them trang chu, ban 8 them tach nen, ban 9 them chu tu dat va thu tu lop


def doi_thu_muc_cu(f, d):
    """Du an tao boi ban truoc: doi thu muc va file ben trong sang ten khong dau. Cho nao dang bi app khac giu thi de nguyen."""
    goc, tab_vi = f.parent, {"Chụp backdrop": "Backdrop", "Làm lễ": "Ceremony", "Cuối tiệc": "Party"}

    def doi(cha, bang):
        for p in list(cha.iterdir()) if cha.is_dir() else []:
            moi = bang.get(nfc(p.name))
            if moi and not (cha / moi).exists():
                p.rename(cha / moi)
    try:
        doi(goc, {"Ảnh đã lọc": LOC, "Xuất file": XUAT, "Bản cũ": CU})
        doi(goc / LOC, tab_vi)
        doi(goc / XUAT, {nfc(cu): ten_file(moi) for cu, moi in d.pop("doi_sp", {}).items()})
        return doi_ten(f, d, d["ten"], d["ngay"])
    except (OSError, viec.Loi):
        return f


def _ghim_truoc_nang(d):
    """File cua ban app truoc: giu trang thai luc do trong lich su, khong bi ban auto save day ra. Ban 1.0 mo lai album
    thi bien trang doi thanh trang don roi luu de: ghim them moc gan nhat ma album con nguyen. Tra ve moc do, hoac None."""
    import dan_trang as dt
    doi = {k["id"] for k in json.loads(dt.F_KHUNG.read_text(encoding="utf-8"))["khung"] if k["loai"] == "album"}
    nguyen = lambda s: all(b[4] == 2 if b[0] == dt.TU else b[0] in doi for b in s["bo_cuc"])
    hong = {ten for ten, s in d["hien_tai"]["san_pham"].items() if s["mang"] == "album" and not nguyen(s)}
    lanh = next((m for m in reversed(d["lich_su"]) if hong and all(t in m["trang_thai"]["san_pham"] and nguyen(m["trang_thai"]["san_pham"][t]) for t in hong)), None)
    if lanh and lanh["tu_dong"]:
        lanh.update(tu_dong=False, viec=L("Album before the 1.0 error", "Album trước lỗi của bản 1.0"))
    them_moc(d, L("Before the app update", "Trước khi cập nhật app"), False)
    return lanh and {"luc": lanh["luc"], "viec": lanh["viec"]}


def sao_luu(f, d):
    """File cua ban app truoc: chep y nguyen vao Previous truoc khi ghi de lan dau. Ban sao co thu muc rieng nen mo len la mot du an
    rieng, ban app cu cung mo duoc. Tra ve file sao luu, None neu khong can."""
    if d.get("ban_goc", PHIEN_BAN) == PHIEN_BAN or not f.is_file():
        return None
    luc = datetime.fromtimestamp(f.stat().st_mtime)
    dich = f.parent / CU / f"{luc:%Y-%m-%d_%H%M%S}_before-update" / f.name
    if not dich.exists():
        tam = dich.with_name("." + f.name + ".tam")
        try:
            dich.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, tam)
            os.replace(tam, dich)
        except OSError as e:
            raise viec.Loi(L(f"Could not back up the project to {dich.parent}, so it was not changed: {e.strerror}", f"Không sao lưu được dự án vào {dich.parent}, nên chưa sửa gì vào dự án: {e.strerror}"))
    return dich


def doc(f):
    try:
        d = json.loads(Path(f).read_text(encoding="utf-8"))
        if d["phan_mem"] != "ghepanh" or not isinstance(d["anh"], list):
            raise ValueError
    except OSError:
        raise viec.Loi(L(f"Could not open {f}", f"Không mở được {f}"))
    except (ValueError, KeyError, TypeError):
        raise Hong(L(f"{Path(f).name} is not a Twofold project, or it is damaged.", f"{Path(f).name} không phải dự án của Twofold, hoặc đã hỏng."))
    if d["phien_ban"] > PHIEN_BAN:
        raise viec.Loi(L("This project was made with a newer version. Update the app to open it.", "Dự án này được tạo bằng phiên bản mới hơn. Cập nhật app rồi mở lại."))
    d["ban_goc"] = d["phien_ban"]  # chi dung trong bo nho, de biet file vua duoc nang cap
    while d["phien_ban"] < PHIEN_BAN:
        d = NANG[d["phien_ban"]](d)
    if d["ban_goc"] < PHIEN_BAN and d["hien_tai"]:
        d["album_lanh"] = _ghim_truoc_nang(d)  # chi dung trong bo nho
    return d


def ghi(f, d):
    """Ghi ra file tam roi thay the, de mat dien giua chung cung khong hong file cu."""
    sao_luu(f, d)
    d["sua_luc"] = bay_gio()
    d["thu_muc_canh"] = os.path.relpath(d["thu_muc"], f.parent)
    for k in ("ban_goc", "doi_sp", "album_lanh"):
        d.pop(k, None)
    tam = f.with_name("." + f.name + ".tam")
    try:
        tam.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        os.replace(tam, f)
    except OSError as e:
        raise viec.Loi(L(f"Could not save the project to {f.parent}: {e.strerror}", f"Không lưu được dự án vào {f.parent}: {e.strerror}"))
    the = {"file": str(f), "thu_muc": d["thu_muc"], "ten": d["ten"], "ngay": d["ngay"], "sua_luc": d["sua_luc"], "tom_tat": tom_tat(d)}
    _ghi_the([the] + [t for t in _doc_the() if t["file"] != str(f)])


def them_moc(d, ten, tu_dong=True):
    """Chep trang thai hien tai vao lich su. Ban tu dong khong ghi khi chua co gi doi."""
    if not d["hien_tai"]:
        return
    noi_dung = lambda t: {k: v for k, v in t.items() if k != "buoc"}
    if tu_dong and d["lich_su"] and noi_dung(d["lich_su"][-1]["trang_thai"]) == noi_dung(d["hien_tai"]):
        return
    d["lich_su"].append({"luc": bay_gio(), "viec": ten, "tu_dong": tu_dong, "trang_thai": json.loads(json.dumps(d["hien_tai"]))})
    bo = [m for m in d["lich_su"] if m["tu_dong"]][:-SO_TU_DONG]
    d["lich_su"] = [m for m in d["lich_su"] if not any(m is b for b in bo)]


def den_gio_tu_luu(d):
    """Da qua it nhat 5 phut tu moc gan nhat chua."""
    return not d["lich_su"] or (datetime.now() - datetime.fromisoformat(d["lich_su"][-1]["luc"])).total_seconds() >= CACH_TU_DONG


def thu_muc_anh(f, d):
    """Tim thu muc anh goc: cho da ghi, hoac cung vi tri so voi du an khi ca hai da doi sang o khac."""
    for goc in (Path(d["thu_muc"]), Path(os.path.normpath(Path(f).parent / d["thu_muc_canh"]))):
        if co_anh(goc, d):
            return goc
    raise ThieuAnh(L(f"Source photos for “{d['ten']}” are missing from {d['thu_muc']}.\nReconnect the drive, or locate the folder.", f"Không tìm thấy ảnh gốc của “{d['ten']}” ở {d['thu_muc']}.\nCắm lại ổ đĩa, hoặc chỉ vị trí mới của thư mục."))


def co_anh(goc, d):
    return any((Path(goc) / p).is_file() for p in d["anh"][:200])


def tab_da_chuyen(d):
    """{duong dan anh: tab} nguoi dung da tu chuyen."""
    t = d and d["hien_tai"]
    if not t:
        return {}
    o_tab = {i: tab for tab, ds in t["tab"].items() for i in ds}
    return {d["anh"][i]: o_tab[i] for i in t["tay"] if i in o_tab}


# ---------- du an gan day: giu san thong tin de khoi doc lai tung file ----------
def _doc_the():
    try:
        return [t for t in json.loads(F_GAN_DAY.read_text(encoding="utf-8")) if isinstance(t, dict)]
    except (OSError, ValueError):
        return []


def _ghi_the(ds):
    viec.NHA.mkdir(parents=True, exist_ok=True)
    F_GAN_DAY.write_text(json.dumps([{k: v for k, v in t.items() if k != "bia"} for t in ds[:40]], ensure_ascii=False), encoding="utf-8")


def tom_tat(d, t=None):
    t = t or d["hien_tai"]
    if not t:
        return ""
    sp = [f"{ten} ({len(s['bo_cuc'])})" for ten, s in t["san_pham"].items()]
    return L(f"{len(t['chon'])} photos", f"{len(t['chon'])} ảnh") + (", " + ", ".join(sp) if sp else "")


def danh_sach():
    """Du an khong con (o dia chua cam, da xoa) thi khong hien; cam lai se hien."""
    return [t for t in _doc_the() if Path(t["file"]).is_file()]


def bo_khoi_danh_sach(f):
    _ghi_the([t for t in _doc_the() if t["file"] != str(f)])


def vao_thung_rac(f):
    """Chuyen ca thu muc du an vao Thung rac cua macOS, lay lai duoc. Anh goc khong nam trong do."""
    p, d = Path(f).parent, doc(f)
    if Path(f).suffix != DUOI:  # du an ban cu co the nam ngay trong thu muc anh
        raise viec.Loi(L("Open this older project once before deleting it.", "Mở dự án cũ này một lần rồi mới xóa được."))
    if Path(d["thu_muc"]).resolve().is_relative_to(p.resolve()):
        raise viec.Loi(L("The source photos are inside this project folder. Move them out before deleting it.", "Ảnh gốc đang nằm trong thư mục dự án này. Hãy chuyển ảnh ra ngoài trước khi xóa."))
    try:
        from Foundation import NSURL, NSFileManager
        xong, _, loi = NSFileManager.defaultManager().trashItemAtURL_resultingItemURL_error_(NSURL.fileURLWithPath_(str(p)), None, None)
        if not xong:
            raise OSError(loi.localizedDescription() if loi else "")
    except ImportError:
        rac = Path.home() / ".Trash"
        rac.mkdir(exist_ok=True)
        p.rename(rac / f"{p.name}_{datetime.now():%H%M%S}")
    except OSError as e:
        raise viec.Loi(L(f"Could not move the project to the Trash. {e}", f"Không chuyển được dự án vào Thùng rác. {e}"))
    bo_khoi_danh_sach(f)


def bia(f):
    """Anh bia nam trong file du an; tool khong giu ban sao nao o cho khac."""
    try:
        return json.loads(Path(f).read_text(encoding="utf-8")).get("bia", "")
    except (OSError, ValueError):
        return ""


def tim(thu_muc):
    """File save cua du an gan nhat dung thu muc anh nay, hoac None."""
    f = next((Path(t["file"]) for t in danh_sach() if t["thu_muc"] == str(thu_muc)), None)
    if not f and thu_muc and Path(thu_muc).is_dir():  # ban cu luu thang trong thu muc anh
        f = next((p for p in sorted(Path(thu_muc).glob("*" + DUOI_CU[1])) if not p.name.startswith(".")), None)
    return f


# ---------- ghi ket qua vao du an ----------
def thay_ban_xuat(du_an, ten, tam):
    """Dua ban vua xuat (dang o thu muc tam) vao Xuat file. Ban truoc do chuyen sang Ban cu, khong xoa."""
    dich = du_an / XUAT / ten_file(ten)
    if dich.exists():
        cu = du_an / CU
        cu.mkdir(exist_ok=True)
        ten_cu, i = f"{datetime.fromtimestamp(dich.stat().st_mtime):%Y-%m-%d_%H%M%S}_{dich.name}", 2
        noi = cu / ten_cu
        while noi.exists():  # hai lan xuat trong cung mot giay
            noi, i = cu / f"{ten_cu}_{i}", i + 1
        dich.rename(noi)
    tam.rename(dich)
    return dich


def _chep(nguon, dich):
    """Tren macOS dung ban sao cua APFS: gan nhu khong ton them dung luong khi cung o dia."""
    if sys.platform == "darwin" and subprocess.run(["cp", "-cp", str(nguon), str(dich)], capture_output=True).returncode == 0:
        return
    shutil.copy2(nguon, dich)


def _giong(a, b):
    x, y = a.stat(), b.stat()
    return x.st_size == y.st_size and abs(x.st_mtime - y.st_mtime) < 2


def chep_anh_loc(du_an, dung, tat_ca, ten_tab, bao):
    """Chep cac anh dang dung vao Selects/<bo suu tap>. Ban chep khong con dung thi bo, tru khi nguoi dung da sua no."""
    ten = lambda a: nfc(a["ten"]).replace(os.sep, " - ")
    goc, nguon = du_an / LOC, {ten(a): a["path"] for a in tat_ca}
    can = {(ten_tab[a["tab"]], ten(a)) for a in dung}
    for tab in ten_tab.values():
        for f in list((goc / tab).iterdir()) if (goc / tab).is_dir() else []:
            n = nfc(f.name)
            if (tab, n) not in can and n in nguon and _giong(f, nguon[n]):
                f.unlink()
    for i, (tab, n) in enumerate(sorted(can), 1):
        dich = goc / tab / n
        if not dich.exists():
            dich.parent.mkdir(parents=True, exist_ok=True)
            _chep(nguon[n], dich)
        bao(L("Copying selects", "Đang chép ảnh đã chọn"), i, len(can))
