"""Cua so cua Twofold: may chu nho chi nghe tren may nay, giao dien nam trong giao_dien.html."""
import copy
import json
import re
import secrets
import shutil
import subprocess
import sys
import threading
import traceback
import webbrowser
import zlib
from base64 import b64encode
from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import parse_qs, urlparse

from PIL import Image

import cap_nhat as cn
import chu
import chu_them
import gop_y
import hoa
import hoai_co
import lop
import luoi
import mau_rieng
import ngay_le
import tach
import thu_vien as tv
import viec
import vo
from viec import L

KHOA = secrets.token_urlsafe(24)  # trang web khac khong goi duoc vao day
TRANG = Path(__file__).resolve().parent / "giao_dien.html"
TAP = TRANG.parent / "huong_dan"  # huong dan lan dau mo app: giao dien va anh ve minh hoa
KHO_HINH = {"logo": ngay_le.DAY, "huong-dan": TAP, "kieu-chu": chu.DAY}


class Dung(Exception):
    """Nguoi dung bam Dung."""


BO_NHO = 300 * 2**20  # anh xem truoc giu trong bo nho toi da 300 MB, khong ghi ra dia
TOI_DA_ANH = 100  # moi trang, cho anh nguoi dung tu them. Chu xem chu_them.TOI_DA
SO_BUOC = 60  # hoan tac toi da bay nhieu buoc


class Phien:
    """Trang thai cua cua so. Moi luc chi chay mot viec."""

    def __init__(self):
        self.cd = viec.doc_cd()
        self.cua_so = None
        self.viec = {"ten": "", "i": 0, "n": 0, "dang": False, "loi": "", "kq": None}
        self.dung = False
        self.kq = None
        self.ban = {}  # {ten san pham: bo cuc cua no}, vi du Facebook va Album cung mot tiec
        self.sp = None  # san pham dang mo, la mot trong self.ban
        self.giong_cau = "trang-trong", False  # (giong, loi mien Bac) cua cau tu dat, nhu nut Goi y cau luc moi mo
        self.f = self.so = None  # duong dan va noi dung file save dang mo
        self.buoc, self.o_buoc = [], -1  # cac trang thai de hoan tac va vi tri dang dung
        self.khoa_luu = threading.Lock()
        self.da_len = False  # giao dien da hien
        self.mo_ngay = ""
        self.lan = 0  # tang moi khi nap bo anh khac, de trinh duyet tai lai anh
        self.dem, self.nang = OrderedDict(), 0  # anh xem truoc, chi nam trong bo nho
        self.nghen, self.khoa_dem = threading.Semaphore(4), threading.Lock()
        self.da_ghi = None  # trang thai da nam trong file save

    def bao(self, ten, i, n):
        if self.dung:
            raise Dung
        self.viec.update(ten=ten, i=i, n=n)

    def chay(self, ham):
        if self.viec["dang"]:
            raise viec.Loi(L("A task is already running. Wait or press Stop.", "Đang có tác vụ chạy. Đợi hoặc bấm Dừng."))
        self.dung = False
        self.viec = {"ten": L("Preparing", "Đang chuẩn bị"), "i": 0, "n": 0, "dang": True, "loi": "", "kq": None}

        def lam():
            v = self.viec
            try:
                v["kq"] = ham()
            except Dung:
                v["loi"] = L("Stopped.", "Đã dừng.")
            except viec.Loi as e:
                v["loi"] = str(e)
            except Exception as e:
                traceback.print_exc()
                v["loi"] = L("Unexpected error", "Lỗi không mong muốn") + f": {type(e).__name__}: {e}"
            v["dang"] = False

        threading.Thread(target=lam, daemon=True).start()

    # ---------- viec ----------
    def dau(self, _):
        cn.mo_duoc()
        self.da_len = True
        cd = {k: v for k, v in self.cd.items() if not k.startswith("ai_")}
        f = tv.tim(cd["thu_muc_anh"])
        return {"cd": cd, "hoa": [dict(d, ten=L(d["ten"], d["vi"])) for d in hoa.DS.values()], "hoai_co": [{"ma": m, "ten": L(*t), "nen": nen.split(" ")[-1], "o": [[x0, y0, x1 - x0, y1 - y0, x, q] for x0, y0, x1, y1, q, x, _ in o]} for m, (t, nen, o) in hoai_co.MAU.items()], "ai": self.ai(), "ts": viec.TS, "goi_y": viec.SO_BAI_GOI_Y, "chu": {"kieu": [(m, L(*v[0])) for m, v in chu.KIEU.items() if m not in chu.AN], "loai": {m: [(l, L(*v)) for l, v in chu.cac_loai(m).items()] for m in chu.KIEU}, "nen_ht": chu.NEN_HT, "font": chu_them.bo_font(), "toi_da": chu_them.TOI_DA, "hinh": {m: {l: chu.hinh_nho(m, l) for l in v} for m, v in chu.TAI_CHO.items()}, "lop": [(m, L(*v), m != "anh") for m, v in chu.LOAI_LOP.items()]}, "moi_bai": viec.SO_ANH_TB, "noi_nhan": gop_y.NOI_NHAN, "gop_y_anh": gop_y.SO_ANH, "ban": {"so": cn.SO, "truoc": cn.truoc()}, "save": str(f or ""), "mo_ngay": self.mo_ngay,
                "tiec": tv.goi_y_tiec(cd["thu_muc_anh"]) if cd["thu_muc_anh"] and Path(cd["thu_muc_anh"]).is_dir() else {"ten": "", "ngay": ""}}

    def ai(self):
        """Thong tin AI cho giao dien. Key khong bao gio gui ra."""
        import ai
        h = self.cd["ai_hang"]
        ten = {"vision": L("Apple Vision (built in)", "Apple Vision (có sẵn)"), "may": L("Local Server (localhost)", "Server trên máy (localhost)")}
        return {"hang": h, "vision": viec.muc_vision(), "cac": [(m, ten.get(m, v["ten"])) for m, v in ai.HANG.items()], "noi": ai.HANG[h]["noi"],
                "co_key": bool(self.cd["ai_key"].get(h)), "model": self.cd["ai_model"].get(h, ""), "dia_chi": self.cd["ai_dia_chi"], "san_sang": viec.ai_san_sang(self.cd)}

    def ai_noi(self, d):
        """Thu ket noi hang dang chon, lay danh sach model va chon san mot model hop."""
        import ai
        ds = ai.cac_model(self.cd)
        if not ds:
            raise viec.Loi(L("Connected, but no model that reads photos was found.", "Đã kết nối nhưng không thấy model nào đọc được ảnh."))
        viec.sua_cd(self.cd, "ai_model", ai.nen_chon(self.cd, ds))
        return dict(self.dau(d), cac_model=ds)

    def cai_dat(self, d):
        viec.sua_cd(self.cd, d["khoa"], d["gia_tri"])
        if d["khoa"] == "logo_le":
            logo_dock()
        return self.dau(d)

    def cap_nhat_tool(self, d):
        """viec: file (goi tren may), xem hoac tai (GitHub), lui (ve ban truoc)."""
        ham = {"file": lambda: cn.cai(d["file"]), "xem": cn.xem_moi, "tai": cn.cai_tu_xa, "lui": cn.lui}
        return {"so": ham[d["viec"]]()}

    def kho(self, d):
        k = viec.tim_kho(d["mang"], d["nen_tang"], d["kho"])
        if d["mang"] == "album":
            return {"dong": viec.thong_so_in(k, self.cd), "slide": 0}
        dong = [("File", f"JPEG {k['w']} x {k['h']} px, sRGB")]
        if k.get("tren"):
            dong.append((L("Safe Area", "Vùng an toàn"), L(f"{k['tren']} px top, {k['duoi']} px bottom", f"{k['tren']} px trên, {k['duoi']} px dưới")))
        return {"dong": dong, "slide": k["slide"]}

    def chon_thu_muc(self, d):
        """Mo bang chon cua macOS. khoa: thu_muc_anh, thu_muc_ra hoac icc."""
        khoa, cu = d["khoa"], self.cd[d["khoa"]]
        la_file = khoa == "icc"
        if self.cua_so:
            import webview
            kieu = webview.FileDialog.OPEN if la_file else webview.FileDialog.FOLDER
            kq = self.cua_so.create_file_dialog(kieu, directory="" if la_file else cu)
            p = kq[0] if kq else ""
        elif sys.platform == "darwin":
            lenh = 'POSIX path of (choose file with prompt "ICC Profile")' if la_file else 'POSIX path of (choose folder)'
            p = subprocess.run(["osascript", "-e", "activate", "-e", lenh], capture_output=True, text=True).stdout.strip()
        else:
            raise viec.Loi(L("No file dialog here. Paste the path instead.", "Không có hộp thoại chọn file. Hãy dán đường dẫn."))
        if p:
            viec.sua_cd(self.cd, khoa, str(p))
        return self.dau(d)

    def loc(self, d):
        thu_muc = self.cd["thu_muc_anh"]
        if not thu_muc or not Path(thu_muc).is_dir():
            raise viec.Loi(L("Choose a source folder first.", "Chọn thư mục nguồn trước."))
        if d["gemini"] and not viec.ai_san_sang(self.cd):
            raise viec.Loi(L("Set up AI rating in Preferences first.", "Thiết lập chấm điểm AI trong Tùy chọn trước."))

        def lam():
            cu = self.so if self.kq and self.kq["thu_muc"] == thu_muc else None  # loc lai tiec dang mo thi giu du an va cac anh da chuyen tab
            kq = viec.loc(thu_muc, int(d["so_anh"]), d["gemini"], self.cd, self.bao, tv.tab_da_chuyen(cu))
            if not cu:
                self.f, self.so = tv.tao(self.cd["thu_muc_ra"], thu_muc, d["ten"] or Path(thu_muc).name, d["ngay"])
            self.kq, self.ban, self.sp = kq, {}, None
            self.buoc, self.o_buoc = [], -1
            self.xoa_dem()
            return "loc"
        self.chay(lam)

    def anh(self, _):
        import canh
        import chon_anh as ca
        if not self.kq:
            raise viec.Loi(L("No photos imported.", "Chưa nhập ảnh."))
        q, co = self.kq, {a["ten"] for a in self.kq["dung"]}
        doan = [g for g, _, _ in ca.tom_tat_doan(q["anh"], q["dung"])]
        so = sorted({a["doan"] for a in q["anh"]})
        return {"lan": self.lan, "tab": [(ma, L(ten, canh.TEN_VI[ma])) for ma, ten in canh.TAB.items()], "goi_y": canh.goi_y(q["anh"]), "doan": doan, "ghi_chu": q["ghi_chu"], "bo_qua": q["bo_qua"],
                "anh": [{"ten": a["ten"], "tl": a["tl"], "doan": so.index(a["doan"]), "tab": a["tab"], "tang": a["tang"], "chon": a["ten"] in co, "nham": a["nham"] > 0,
                         "ly_do": ca.chu_ly_do(q["ly_do"].get(a["ten"], ""))} for a in q["anh"]]}

    def chuyen_tab(self, d):
        """Chuyen cac anh d["anh"] sang tab d["tab"], roi goi y lai theo lua chon moi."""
        import canh
        if self.viec["dang"] or not self.kq:
            raise viec.Loi(L("Please wait for the current task to finish.", "Vui lòng đợi tác vụ hiện tại hoàn tất."))
        if d["tab"] not in canh.TAB:
            raise viec.Loi(f"Unknown collection: {d['tab']}")
        for i in d["anh"]:
            self.kq["anh"][i].update(tab=d["tab"], tab_tay=True)
        return {"tab": [a["tab"] for a in self.kq["anh"]], "goi_y": canh.goi_y(self.kq["anh"])}

    def dan(self, d):
        """Dan trang cho san pham dang chon tren giao dien. San pham khac trong du an giu nguyen."""
        if not self.kq:
            raise viec.Loi(L("Import photos first.", "Nhập ảnh trước."))
        dung = [self.kq["anh"][i] for i in sorted(set(d["chon"]))]
        if not dung:
            raise viec.Loi(L("No photos selected.", "Chưa chọn ảnh nào."))
        kho = viec.tim_kho(d["mang"], d["nen_tang"], d["kho"])
        loai = d["loai"] = "album" if d["mang"] == "album" else d["loai"]  # d["loai"] vao file save, thieu no thi mo lai thanh trang don
        if loai == "carousel" and not kho["slide"]:
            raise viec.Loi(L(f"{kho['ten']} does not support carousels.", f"{kho['ten']} không hỗ trợ carousel."))
        ten = viec.ten_san_pham(loai, kho)
        # san pham da co thi giu bo cuc cua no; kho moi cung loai thi theo khung va anh cua san pham dang mo
        goc = None if d.get("tu_dau") else self.ban.get(ten) or (self.sp if self.sp and self.sp.loai == loai else None)
        if d.get("them") and self.ban and ten not in self.ban and not goc:
            dung = self.du_anh(dung, loai)

        def lam():
            self.bao(L("Building layout", "Đang dàn trang"), 0, 0)
            trang, ds = viec.xep(dung, loai, kho, d["sat_mep"], self.cd, *((goc.trang, goc.tab) if goc else ()))
            self.sp = self.ban[ten] = SimpleNamespace(ten=ten, nhan={k: d[k] for k in ("mang", "nen_tang", "kho", "loai", "sat_mep")}, trang=trang, ds=ds, dung=dung,
                                                      loai=loai, kho=kho, cd=dict(self.cd), tab={a["ten"]: a["tab"] for a in dung}, cat=dict(goc.cat) if goc else {}, den=dict(goc.den) if goc else {}, tach=set(goc.tach) if goc else set(), vo=goc and goc.vo, luoi=goc and goc.luoi)
            self.dat_lai_lop(goc.trang if goc else [])
            return "dan"
        self.chay(lam)

    def du_anh(self, dung, loai):
        """Them mot loai san pham moi: so anh vua voi loai do. Thieu thi lay tiep theo pheu, thua thi giu anh dep nhat."""
        import chon_anh as ca
        can = round(viec.SO_BAI_GOI_Y[loai] * viec.SO_ANH_TB[loai])
        if len(dung) >= can:
            return ca.chon(dung, can) or dung
        co = {a["ten"] for a in dung}
        them = sorted((a for a in self.kq["anh"] if a["tang"] and a["ten"] not in co), key=lambda a: (-a["tang"], a["thu_tu"]))[:can - len(dung)]
        co |= {a["ten"] for a in them}
        return [a for a in self.kq["anh"] if a["ten"] in co]

    def chon_sp(self, d):
        """Chuyen sang san pham khac cua du an."""
        if self.viec["dang"] or d["ten"] not in self.ban:
            raise viec.Loi(L("Please wait for the current task to finish.", "Vui lòng đợi tác vụ hiện tại hoàn tất."))
        self.sp = self.ban[d["ten"]]
        self.cap_nhat(self.sp)
        return dict(self.bo_cuc(d), nhan=self.sp.nhan)

    def cap_nhat(self, sp):
        """Anh vua doi tab, mau nen hay le vua doi luc dang mo san pham khac thi san pham nay theo cung. Bo cuc va cho dat anh giu nguyen."""
        tab = {a["ten"]: a["tab"] for a in sp.dung}
        if sp.tab != tab or sp.cd != self.cd:
            cu = sp.trang
            sp.trang, sp.ds = viec.xep(sp.dung, sp.loai, sp.kho, sp.nhan["sat_mep"], self.cd, sp.trang, sp.tab)
            self.dat_lai_lop(cu, sp)
            sp.cd, sp.tab = dict(self.cd), tab

    def bo_sp(self, d):
        if self.viec["dang"] or len(self.ban) < 2:
            raise viec.Loi(L("A project needs at least one output.", "Dự án cần ít nhất một sản phẩm."))
        self.ban.pop(d["ten"], None)
        if not any(sp is self.sp for sp in self.ban.values()):
            self.sp = next(iter(self.ban.values()))
            self.cap_nhat(self.sp)
        return dict(self.bo_cuc(d), nhan=self.sp.nhan)

    def ma_bo_cuc(self, k, nhom):
        """Ma theo noi dung: bo cuc khong doi thi trinh duyet dung lai anh xem truoc da tai."""
        return str(zlib.crc32(repr((self.lan, k["W"], k["H"], k.get("nen") or self.sp.cd["nen"], [(o["hop"], o["anh"], o["xoay"], o["bong"], o.get("mau"), o.get("dang"), o.get("rieng"), o.get("z"), o.get("an")) for o in k["o"]], [(a["ten"], self.sp.cat.get(a["ten"]), self.sp.den.get(a["ten"])) for a in nhom], k.get("chu"), k.get("them"), viec.NGU)).encode()))

    def bo_cuc(self, _):
        import dan_trang as dt
        if not self.sp:
            raise viec.Loi(L("No layout yet.", "Chưa dàn trang."))
        so = {a["ten"]: i for i, a in enumerate(self.kq["anh"])}

        def mot(k, nhom, tab):
            o = [{"anh": so[a["ten"]], **self.vung_cat(a, q), "x": q["hop"][0] / k["W"], "y": q["hop"][1] / k["H"], "w": (q["hop"][2] - q["hop"][0]) / k["W"],
                  "h": (q["hop"][3] - q["hop"][1]) / k["H"], "xoay": q["xoay"], "dang": q.get("dang", ""), "den": dt.den_o(a, q, self.sp.den), "tach": a["ten"] in self.sp.tach, "an": q.get("an", 0), "khoa": q.get("khoa", 0),
                  "vien": dt.vien_o(k, q), "kieu": {**dt.kieu_o(k, q), "den": dt.den_o(a, q, self.sp.den)}} for a, q in zip(nhom, k["o"])]
            for so_anh, i in enumerate(dt._thu_tu_doc(k), 1):  # so hien tren anh khi trang co cho can xem lai
                o[i]["so"] = so_anh
            return {"tu": k["id"] == dt.TU, "tl": k["W"] / k["H"], "khe": [k["khe"] / k["W"], k["khe"] / k["H"]], "trang": k["trang"], "tab": tab, "ma": self.ma_bo_cuc(k, nhom), "o": o, "can": dt.canh_bao(k, nhom, self.sp.loai, self.sp.cat), "nen": k.get("nen", ""), "phong": "" if k.get("chu") else (dt.phong_cua(k, nhom, self.sp.den) or {"id": ""})["id"], "chu": self.chu_trang(k), "lop": self.cac_lop(k), "dv": chu_them.don_vi(k) / k["W"]}

        return {"ten": self.sp.ten, "san_pham": [{"ten": t, "so": len(sp.trang)} for t, sp in self.ban.items()], "loai": self.sp.loai, "vo": L(*chu.LOAI_VO[self.sp.vo["k"]]) if self.sp.vo else "", "luoi": L(*luoi.KIEU[self.sp.luoi["k"]]) if self.sp.luoi else "", "phong": dt.PHONG, "hinh": {"ngoai": dt.hinh.NGOAI, "chi": dt.hinh.CHI, "phim": dt.hinh.PHIM, "cung": list(dt.hinh.CUNG), "deu": dt.hinh.VIEN_DEU}, "chon": sorted(so[a["ten"]] for a in self.sp.dung), "trang": [mot(*t) for t in self.sp.trang]}

    def chu_trang(self, k):
        """Phan chu cua trang de giao dien hien trong bang, None neu khong phai trang chu."""
        c = k.get("chu")
        if not c:
            return None
        het = len({a["ten"] for _, n, _ in self.sp.trang for a in n}) >= len(self.kq["anh"])  # het anh nen phong cach con o trong
        return {"kieu": c["k"], "loai": c["l"], "lop": bool(chu.lop(k)), "font": chu.cac_font(c["k"], c["l"]), "f": c.get("f") or chu.cac_font(c["k"], c["l"])[0], "trong": len(chu.con_mau(c)), "thieu": max(0, len(chu.o_anh(k, c["k"], c["l"])) - k["n"]) if het else 0, "truong": [{"ma": m, "nhan": L(*nhan), "mau": mau, "chu": c["d"].get(m, "")} for m, nhan, mau in chu.cac_truong(c["k"], c["l"]) if m not in c.get("bo", ())]}

    def cac_lop(self, k):
        """Cac lop cua trang tu tren xuong. dinh: dinh voi mau nen khong doi thu tu hay cho duoc. Chu doi duoc thi kem cho nam va cac muc chinh (t)."""
        import dan_trang as dt
        dinh, chong, c = dt.dinh_mau(k), bool(chu.lop(k)), k.get("chu") or {}
        them, tu_mau, kq = {t["id"]: t for t in k.get("them", ())}, chu_them.tu_mau(k, self.sp.cd["nen"]), []
        nhan = {m: L(*n) for m, n, _ in chu.cac_truong(c["k"], c["l"])} if c else {}
        for ma in reversed(dt.thu_tu(k)):
            if ma[0] == "a":
                o = k["o"][int(ma[1:])]
                kq.append({"id": ma, "an": o.get("an", 0), "khoa": o.get("khoa", 0), "dinh": int(ma[1:]) < dinh})
                continue
            t = them.get(ma) or tu_mau.get(ma[1:])
            q = {"id": ma, "an": int(ma[1:] in c.get("an", ())) if ma[0] == "m" else t.get("an", 0), "khoa": t.get("khoa", 0) if t else 0, "dinh": chong and ma[0] == "m", "ten": nhan.get(ma[1:], "")}
            q["s"] = t["s"] if t else c["d"].get(ma[1:], "")
            kq.append({**q, **chu_them.hinh_dang(k, t), "t": chu_them.day_du(t)} if t else q)
        return kq

    def lay_chu(self, k, ma):
        """Chu cua lop ma, ca khi no con la chu cua mau."""
        t = next((t for t in k.get("them", ()) if t["id"] == ma), None) if ma[0] == "t" else chu_them.tu_mau(k, self.sp.cd["nen"]).get(ma[1:])
        if not t:
            raise viec.Loi(L("This text belongs to the template and cannot be moved.", "Chữ này gắn liền với mẫu nên không dời được."))
        return t

    def xem_chu(self, d):
        """Xem thu lop chu d["id"] cua trang d["i"] voi cac muc d["d"], khong luu: cho nam va hinh nen trong suot."""
        import dan_trang as dt
        k = dt.thu_nho(self.sp.trang[d["i"]][0], 1600)
        t = {**self.lay_chu(k, d["id"]), **d["d"]}
        t = chu_them.sach({**t, "an": 0})
        b = BytesIO()
        chu_them.hinh_chu(k, t).save(b, "PNG", compress_level=1)
        return {**chu_them.hinh_dang(k, t), "g": t.get("g", 0), "anh": b64encode(b.getvalue()).decode()}

    def sua_lop(self, k, d):
        """Cac viec tren mot lop d["id"] cua trang k. Tra ve (trang moi, lop dang chon). Doi cho hay doi kieu chu cua mau thi chu do tach ra thanh chu tu them."""
        import dan_trang as dt
        v, ma = d["viec"], d.get("id", "")
        them, c = [dict(t) for t in k.get("them", ())], k.get("chu")
        if v == "lop-thu-tu":
            return dt.xep_lop(k, d["ds"]), ma
        if v in ("chu-them", "lop-nhan") and len(them) >= chu_them.TOI_DA:
            raise viec.Loi(L(f"A page holds up to {chu_them.TOI_DA} text layers.", f"Mỗi trang có tối đa {chu_them.TOI_DA} lớp chữ."))
        if v == "chu-them":
            t = chu_them.chu_moi(k, str(d.get("s", "")), d.get("x"), d.get("y"), d.get("kieu"))
            t["z"] = dt.tren_cung(k)
            return dict(k, them=them + [t]), t["id"]
        if ma not in dt.thu_tu(k):
            raise viec.Loi(L("This layer no longer exists.", "Lớp này không còn nữa."))
        if v in ("lop-an", "lop-khoa"):
            bat, muc = int(bool(d["bat"])), v[4:]
            if ma[0] == "a":
                if int(ma[1:]) < dt.dinh_mau(k):
                    raise viec.Loi(L("This photo is the base of the template.", "Ảnh này là nền của mẫu."))
                qs = dt.ta_o(k)
                qs[int(ma[1:])][{"an": "a", "khoa": "k"}[muc]] = bat
                return dt.khung_rieng(k, qs), ma
            if ma[0] == "m" and muc == "an":
                an = [m for m in c.get("an", ()) if m != ma[1:]] + [ma[1:]] * bat
                return dt.khung_rieng(k, dt.ta_o(k), dict(c, an=an)), ma
        if ma[0] == "m" and v == "lop-xoa":
            return dt.khung_rieng(k, dt.ta_o(k), dict(c, bo=[*c.get("bo", ()), ma[1:]])), ""
        t = dict(self.lay_chu(k, ma))
        if v == "lop-nhan":
            t.pop("goc", None)
            moi = chu_them.chu_moi(k)
            them.append({**t, "id": moi["id"], "z": dt.tren_cung(k), "x": round(t["x"] + .02, 5), "y": round(t["y"] + .02, 5)})
            return dict(k, them=them), moi["id"]
        if ma[0] == "m":  # tach khoi mau, dung cho va dung thu tu cu
            z = {m: i for i, m in enumerate(dt.thu_tu(k))}
            k = dt.xep_lop(k, dt.thu_tu(k))
            them, c = [dict(t) for t in k.get("them", ())], k["chu"]
            t.update(id=chu_them.chu_moi(k)["id"], z=z[ma])
            k = dt.khung_rieng(k, dt.ta_o(k), dict(c, bo=[*c.get("bo", ()), ma[1:]]))
            them.append(t)
            ma = t["id"]
        if v == "lop-xoa":
            return dict(k, them=[q for q in them if q["id"] != ma]), ""
        moi = {"khoa": bat} if v == "lop-khoa" else {"an": bat} if v == "lop-an" else {m: x for m, x in d["d"].items() if m not in ("id", "z", "goc")}
        moi = chu_them.sach({**t, **moi})
        if moi.get("uon", "") != t.get("uon", ""):
            moi = chu_them.vua_trang(k, moi)
        return dict(k, them=[moi if q["id"] == ma else q for q in them]), ma

    def vung_cat(self, a, o):
        """Phan nao cua anh dang hien trong o, de giao dien keo va phong truc tiep."""
        import dan_trang as dt
        tay = self.sp.cat.get(a["ten"])
        (x0, y0, x1, y1), (h0, k0, h1, k1) = o["anh"], o["hop"]
        return {"cat": dt.cat_anh(a, o, tay)[1], "phong": tay[2] if tay else 1, "tay": bool(tay),
                "trong": [(x0 - h0) / (h1 - h0), (y0 - k0) / (k1 - k0), (x1 - x0) / (h1 - h0), (y1 - y0) / (k1 - k0)]}

    def cat_tay(self, d):
        """Nguoi dung tu dat vung cat cua anh trong o d["tu"]. d["cat"] = [tam ngang, tam doc, do phong], hoac None de tool tu cat lai."""
        if self.viec["dang"] or not self.sp:
            raise viec.Loi(L("Please wait for the current task to finish.", "Vui lòng đợi tác vụ hiện tại hoàn tất."))
        t, o = d["tu"]
        ten = self.sp.trang[t][1][o]["ten"]
        if d["cat"]:
            self.sp.cat[ten] = [round(float(v), 4) for v in d["cat"]]
        else:
            self.sp.cat.pop(ten, None)
            if o == 0 and chu.lop(self.sp.trang[t][0]):
                self.dat_lop(self.sp.trang, t)
        return self.bo_cuc(d)

    def den(self, d):
        """Doi anh trong o d["tu"], hoac ca trang khi d["ca_trang"], sang den trang kieu d["kieu"]. Rong la ve mau."""
        self.sua_duoc()
        t, o = d["tu"]
        nhom = self.sp.trang[t][1]
        self.dat_cac_den([(a, d["kieu"]) for a in (nhom if d["ca_trang"] else [nhom[o]])])
        return self.bo_cuc(d)

    def dat_cac_den(self, viec_den):
        """Nhieu anh cung luc: anh nao khong tach duoc nguoi thi bo qua, chi bao loi khi khong anh nao lam duoc."""
        loi = []
        for a, kieu in viec_den:
            try:
                self.dat_den(a, kieu)
            except viec.Loi as e:
                loi.append(e)
        if loi and len(loi) == len(viec_den):
            raise loi[0]

    def kieu_cac_trang(self):
        """(ten cac anh, phong cach) cua tung trang, chup lai truoc khi doi anh de theo_kieu dung."""
        import dan_trang as dt
        return [([a["ten"] for a in n], None if k.get("chu") else dt.phong_cua(k, n, self.sp.den)) for k, n, _ in self.sp.trang]

    def theo_kieu(self, truoc):
        """Anh moi vao trang co phong cach thi den trang theo trang do. Anh roi trang ay thi tra lai mau. Anh nguoi dung tu dat den trang thi khong dung toi."""
        import dan_trang as dt
        tu = {t: q for ten, q in truoc if q and q["id"] != "tron" for t in ten}
        for (cu, q), (k, nhom, _) in zip(truoc, self.sp.trang):
            nay = [a["ten"] for a in nhom]
            if nay != cu and not k.get("chu"):
                for l, t in zip(dt.loai_o(k), nay):
                    if q and q["id"] != "tron":
                        self.sp.den[t] = q[l]["den"]
                    elif t not in cu and t in tu:
                        self.sp.den.pop(t, None)
        for t in set(tu) - {a["ten"] for _, n, _ in self.sp.trang for a in n}:
            self.sp.den.pop(t, None)

    def dat_den(self, a, kieu):
        import hinh
        if kieu == "nen":  # nguoi giu mau, nen den trang: can tach duoc nguoi
            self.tach_anh(a)
        if kieu in hinh.DEN or kieu == "nen":
            self.sp.den[a["ten"]] = kieu
        else:
            self.sp.den[a["ten"]] = ""  # chon mau ro rang, ke ca khi o co san den trang

    # ---------- tach nen ----------
    def tach_anh(self, a):
        """Tach nguoi trong anh a. Khong duoc thi bao ly do."""
        t = tach.tach(a)
        if not t:
            raise viec.Loi(L("No person or subject was found in this photo.", "Không thấy người hay chủ thể nào để tách trong ảnh này.") if tach.co_vision() else
                           L("Cutting out the background needs Apple Vision on macOS 13 or later.", "Tách nền cần Apple Vision trên macOS 13 trở lên."))
        self.sp.tach.add(a["ten"])
        return t

    def bat_tach(self, d):
        """Nut Tach nen cho anh trong o d["tu"]. Tat thi bo nen den trang, trang chong lop ve mau khong can tach."""
        self.sua_duoc()
        t, o = d["tu"]
        a = self.sp.trang[t][1][o]
        if d["bat"]:
            self.tach_anh(a)
        else:
            self.sp.tach.discard(a["ten"])
            if self.sp.den.get(a["ten"]) == "nen":
                self.sp.den.pop(a["ten"])
            if o == 0 and chu.lop(self.sp.trang[t][0]):
                return self.sua_trang({"viec": "lop", "i": t, "s": 0, "loai": "anh"})
        return self.bo_cuc(d)

    def dat_lop(self, trang, i, cat=None):
        """Dat anh dau tien cua trang chong lop i theo cho dung cua nguoi trong anh."""
        import dan_trang as dt
        k, nhom, tab = trang[i]
        t = tach.tach(nhom[0])
        if t:
            qs = dt.ta_o(k)
            hop, (self.sp.cat if cat is None else cat)[nhom[0]["ten"]] = lop.dat(k, nhom[0], t)
            qs[0] = {"h": hop, "v": [0] * 4, "x": 0, "b": 0}
            trang[i] = (dt.khung_rieng(k, qs), nhom, tab)

    def dat_lai_lop(self, cu, sp=None):
        """Doi kho hay le thi trang chong lop dat lai anh cho vua trang moi."""
        sp = sp or self.sp
        co = {n[0]["ten"]: (k["W"], k["H"], k["vung"]) for k, n, _ in cu if n}
        for i, (k, n, _) in enumerate(sp.trang):
            if n and chu.lop(k) and co.get(n[0]["ten"]) != (k["W"], k["H"], k["vung"]):
                self.dat_lop(sp.trang, i, sp.cat)

    def trang_lop(self, trang, i, s, loai):
        """Dua anh o s cua trang i vao mau chong lop loai. Trang chi co anh do, hoac dang la trang chong lop, thi doi ngay trang ay; khong thi anh ra trang moi ngay sau. Tra ve so trang."""
        import dan_trang as dt
        if loai not in chu.LOAI_LOP:
            raise viec.Loi(f"Unknown layer style: {loai}")
        k, nhom, tab = trang[i]
        a, cu = nhom[s], k.get("chu") or {"k": "", "l": "", "d": {}}
        if loai != "anh":
            if a["ten"] not in self.sp.tach:
                raise viec.Loi(L("Turn on Cut Out Background first.", "Bật Tách nền trước."))
            self.tach_anh(a)
        c = {"k": "lop", "l": loai, "d": dict(cu["d"]) if len(nhom) == 1 or cu["k"] == "lop" else {}}
        if c["d"] and "tu" in cu:
            c["tu"] = cu["tu"]
        if len(nhom) == 1 or cu["k"] == "lop":
            nhom = [a] + [b for b in nhom if b is not a]
        else:
            trang[i] = (*dt.doi_so(k, nhom, self.sp.ds, bot=s), tab)
            i, k, nhom = i + 1, min(self.sp.ds, key=lambda q: q["trang"]), [a]
            trang.insert(i, None)
        self.giu_da_tach(k, c)
        moi = dt.khung_chu(k, c)
        qs = dt.ta_o(moi)
        if len(nhom) > 1:  # anh khac tren trang giu cho cu
            qs = qs[:1] + dt.ta_o(k)[1:]
        elif len(qs) > 1 and len({b["ten"] for _, n, _ in self.sp.trang for b in n}) < len(self.kq["anh"]):  # album: trang ben kia lay anh chua dung
            nhom += self.con_trong(nhom, tab)[:len(qs) - 1]
        qs = qs[:len(nhom)]
        trang[i] = (dt.khung_rieng(moi, qs), nhom, tab)
        if loai == "anh":
            self.sp.cat.pop(a["ten"], None)
        else:
            self.dat_lop(trang, i)
        return i

    def sua_duoc(self):
        if self.viec["dang"] or not self.sp:
            raise viec.Loi(L("Please wait for the current task to finish.", "Vui lòng đợi tác vụ hiện tại hoàn tất."))

    def doi_khung(self, d):
        import dan_trang as dt
        self.sua_duoc()
        k, nhom, tab = self.sp.trang[d["i"]]
        if k.get("chu"):  # trang chu: mui ten doi phong cach. Phong cach dat ngay tren trang: doi mau
            if k["chu"]["k"] == "lop":  # chong lop: mui ten doi mau
                ds = [m for m in chu.LOAI_LOP if m == "anh" or nhom and nhom[0]["ten"] in self.sp.tach]
                return self.sua_trang({"viec": "lop", "i": d["i"], "s": 0, "loai": ds[(ds.index(k["chu"]["l"]) + (1 if d["toi"] else -1)) % len(ds)]}) if nhom else self.bo_cuc(d)
            if k["chu"]["k"] in chu.TAI_CHO:
                ds = list(chu.TAI_CHO[k["chu"]["k"]])
                return self.sua_trang({"viec": "chu", "i": d["i"], "loai": ds[(ds.index(k["chu"]["l"]) + (1 if d["toi"] else -1)) % len(ds)]})
            ds = [m for m in chu.KIEU if m not in chu.TAI_CHO and m not in chu.AN]
            return self.sua_trang({"viec": "chu", "i": d["i"], "kieu": ds[(ds.index(k["chu"]["k"]) + (1 if d["toi"] else -1)) % len(ds)]})
        moi, nhom = dt.khung_khac(dt.giu_nen(dt.mau_cua(k, self.sp.ds) or k, k), nhom, self.sp.ds, 1 if d["toi"] else -1)
        self.sp.trang[d["i"]] = (dt.giu_kieu(moi, k), nhom, tab)
        return self.bo_cuc(d)

    def mau(self, d):
        """Cac khung mau cung so anh cho trang d["i"], de giao dien ve hinh nho."""
        import dan_trang as dt
        k = self.sp.trang[d["i"]][0]
        hinh = lambda q: [[o["hop"][0] / q["W"], o["hop"][1] / q["H"], (o["hop"][2] - o["hop"][0]) / q["W"], (o["hop"][3] - o["hop"][1]) / q["H"], o["xoay"]] for o in q["o"]]
        tl, tu = k["W"] / k["H"], k["id"] == dt.TU and mau_rieng.tu_khung(k)
        toi = [q for q in mau_rieng.doc(self.noi_mau()) if q["trang"] == k["trang"] and len(q["o"]) == k["n"] and abs(q["tl"] / tl - 1) < .05]
        dang = dt.mau_cua(k, self.sp.ds) if not k.get("chu") else None
        return {"dang": dang["id"] if dang else k["id"], "goi_y": self.goi_y_kieu(d["i"]), "ds": [{"id": q["id"], "tl": q["W"] / q["H"], "o": hinh(q)} for q in dt.cac_mau(k, self.sp.ds)],
                "toi": [{"id": q["id"], "tl": tl, "dung": bool(tu) and mau_rieng.giong(tu, q), "o": [[o["h"][0], o["h"][1], o["h"][2] - o["h"][0], o["h"][3] - o["h"][1], o["x"], o.get("d", "")] for o in q["o"]]} for q in toi]}

    def noi_mau(self):
        """Noi giu mau rieng: canh du an dang mo (ghi vao day), roi noi luu dang chon, noi luu mac dinh va canh cac du an gan day."""
        ds = [*([self.f.parent.parent] if self.f else []), *(Path(p).expanduser() for p in (self.cd["thu_muc_ra"], viec.MAC_DINH["thu_muc_ra"])), *(Path(t["file"]).parent.parent for t in tv.danh_sach())]
        return list(dict.fromkeys(ds))

    def mau_toi(self, d):
        """d["viec"]: luu (khung cua trang d["i"]) hoac quen (mau d["id"])."""
        try:
            if d["viec"] == "quen":
                mau_rieng.quen(self.noi_mau(), d["id"])
            else:
                mau_rieng.nho(self.noi_mau(), self.sp.trang[d["i"]][0])
        except OSError as e:
            raise viec.Loi(L(f"Could not change My Layouts: {e}", f"Không ghi được vào Mẫu của tôi: {e}"))
        return self.mau(d)

    def con_trong(self, nhom, tab):
        """Anh chua dung, anh hop voi trang nay nhat dung truoc. Uu tien cung bo suu tap."""
        import canh
        co = {a["ten"] for _, n, _ in self.sp.trang for a in n}
        con = [a for a in self.kq["anh"] if a["ten"] not in co]
        if not con:
            raise viec.Loi(L("All photos are already placed.", "Mọi ảnh đều đã được dùng."))
        if nhom:
            return sorted(canh.xep_thay(nhom[0], con, nhom, tab), key=lambda a: (a["tab"] != tab, a["tang"] == 0))
        return sorted(con, key=lambda a: (a["tab"] != tab, -a["tang"], a["thu_tu"]))

    def sua_trang(self, d):
        """Sua bo cuc theo yeu cau d cua nguoi dung (xem doi_trang), tra ve bo cuc moi."""
        i, o_lop = self.doi_trang(d)
        return dict(self.bo_cuc(d), o_trang=i, o_lop=o_lop)

    def doi_trang(self, d):
        """Sua trang d["i"], tra ve (trang nen mo sau do, ma lop vua doi). d["viec"]: mau (dat khung mau d["khung"]), mau-toi (mau rieng d["id"]), them, bot (o d["s"]), chia (o d["s"], d["ngang"]),
        nen (nen rieng d["nen"] cua trang, rong la dung nen chung), dang (hinh dang d["dang"] cho o d["s"]), hinh (cac o co hinh dang moi d["o"]), vien (d["day"], d["pola"], d["mau"] cho d["cho"]: o, trang, het), tha (them khung d["h"] cho anh d["anh"]),
        kieu (kieu da chep d["kieu"] cho o d["s"] hoac ca trang khi d["cho"] la trang), phong (phong cach d["phong"] cho d["cho"]: trang, het),
        chu (trang chu, xem trang_chu), hoai-co (trang lam san d["loai"], xem hoai_co.py), lam-dep (moi trang mot kieu, xem kieu_moi_trang), lop (anh o d["s"] vao mau chong lop d["loai"]), chu-them, chu-sua, lop-xoa, lop-nhan, lop-an, lop-khoa, lop-thu-tu (xem sua_lop), them-trang, trang-trang, xoa-trang, doi-cho (d["toi"])."""
        import dan_trang as dt
        self.sua_duoc()
        sp, i, v = self.sp, d["i"], d["viec"]
        trang, truoc = list(sp.trang), self.kieu_cac_trang() if v in ("mau", "mau-toi", "them", "bot", "chia", "tha") else []
        k, nhom, tab = trang[i]
        chon_o, o_lop = d.get("s", 0), ""
        if v in ("them", "chia", "tha") and k["n"] >= TOI_DA_ANH:
            raise viec.Loi(L(f"A page holds up to {TOI_DA_ANH} photos.", f"Mỗi trang có tối đa {TOI_DA_ANH} ảnh."))
        if v == "mau":
            moi = next(q for q in sp.ds if q["id"] == d["khung"])
            trang[i] = (dt.giu_kieu(dt.giu_nen(moi, k), k), dt._dat_doc(dt.doc_anh(k, nhom), moi), tab)
        elif v == "mau-toi":
            q = next((q for q in mau_rieng.doc(self.noi_mau()) if q["id"] == d["id"]), None)
            if not q or len(q["o"]) != k["n"]:
                raise viec.Loi(L("This layout is no longer in My Layouts.", "Mẫu này không còn trong Mẫu của tôi."))
            moi = dt.khung_rieng(k, q["o"])
            trang[i] = (moi, dt._dat_doc(dt.doc_anh(k, nhom), moi), tab)
        elif v == "chu-them" or v == "chu-sua" or v.startswith("lop-"):
            k, o_lop = self.sua_lop(k, d)
            trang[i] = (k, nhom, tab)
        elif v == "them":
            con = self.con_trong(nhom, tab)
            a = next((a for a in con if "anh" in d and a is self.kq["anh"][d["anh"]]), con[0])
            goc = dt.giu_nen(not k.get("chu") and dt.mau_cua(k, sp.ds) or k, k)
            moi, nhom = dt.doi_so(goc, nhom, sp.ds, them=a)
            trang[i] = (dt.giu_kieu(moi, k) if goc["id"] != dt.TU else moi, nhom, tab)
        elif v == "chia":
            moi = self.con_trong(nhom, tab)[0]
            trang[i] = (dt.chia_o(k, chon_o, d["ngang"]), nhom[:chon_o + 1] + [moi] + nhom[chon_o + 1:], tab)
        elif v == "nen":
            if d["nen"] and not hoa.hop_le(d["nen"]):
                raise viec.Loi(f"Unknown background: {d['nen']}")
            trang[i] = (dict(k, nen=d["nen"]), nhom, tab)
        elif v == "dang":
            trang[i] = (dt.doi_dang(k, chon_o, d["dang"]), nhom, tab)
        elif v == "bot":
            if k["n"] < 2 and k["id"] == dt.TU:  # trang tu dan: con lai trang trang
                trang[i] = (dt.khung_rieng(k, []), [], tab)
            elif k["n"] < 2 and k.get("them"):
                trang[i] = (dt.khung_rieng(k, []), [], tab)
            elif k["n"] < 2:
                return self.doi_trang({"viec": "xoa-trang", "i": i})
            else:
                goc = dt.giu_nen(not k.get("chu") and dt.mau_cua(k, sp.ds) or k, k)
                moi, nhom = dt.doi_so(goc, nhom, sp.ds, bot=chon_o)
                trang[i] = (dt.giu_kieu(moi, k) if goc["id"] != dt.TU else moi, nhom, tab)
        elif v == "hinh":
            qs = dt.ta_o(k)
            for q, h in zip(qs, d["o"]):
                q["h"] = [cu if abs(cu - float(x)) < 1e-4 else round(min(1, max(0, float(x))), 5) for x, cu in zip(h, q["h"])]  # o nghieng duoc thoi ra ngoai trang
            trang[i] = (dt.khung_rieng(k, qs), nhom, tab)
        elif v == "vien":
            if not re.fullmatch(r"#[0-9a-fA-F]{6}", d["mau"]):
                raise viec.Loi(f"Unknown color: {d['mau']}")
            for j in range(len(trang)) if d["cho"] == "het" else [i]:
                q, n, t = trang[j]
                trang[j] = (dt.dat_vien(q, [chon_o] if d["cho"] == "o" else range(q["n"]), min(.08, max(0, float(d["day"]))), bool(d["pola"]), d["mau"]), n, t)
        elif v in ("kieu", "phong"):
            if v == "phong":
                q = next(q for q in dt.PHONG if q["id"] == d["phong"])
                chon = lambda k: {} if k.get("chu") else {s: q[loai] for s, loai in enumerate(dt.loai_o(k))}  # trang chu co nen va vien rieng
                if d["cho"] == "trang" and (k.get("chu") or not nhom):
                    trang[i] = (*self.bo_chu(k, nhom, tab), tab)
            else:
                chon = lambda k: dict.fromkeys([chon_o] if d["cho"] == "o" else range(k["n"]), d["kieu"])
            den = []
            for j in range(len(trang)) if d["cho"] == "het" else [i]:
                k, nhom, t = trang[j]
                kieu = chon(k)
                if kieu:
                    trang[j] = (dt.dat_kieu(k, kieu), nhom, t)
                den += [(nhom[s], m["den"]) for s, m in kieu.items()]
            self.dat_cac_den(den)
        elif v == "tha":
            a = self.kq["anh"][d["anh"]]
            if any(a is b for _, n, _ in trang for b in n):
                raise viec.Loi(L("This photo is already placed.", "Ảnh này đã được dùng."))
            h = [round(min(1, max(0, float(x))), 5) for x in d["h"]]
            trang[i] = (dt.khung_rieng(k, dt.ta_o(k) + [{"h": h, "v": [0] * 4, "x": 0, "b": 0}]), nhom + [a], tab)
            sp.cat.pop(a["ten"], None)
        elif v == "chu":
            trang[i] = (*self.trang_chu(k, nhom, tab, d), tab)
        elif v == "hoai-co":
            goc = dt.khung_nen(k, sp.ds)
            qs, den = hoai_co.cac_o(goc, d["loai"])
            moi, nhom = self.chon_anh_cho(dict(dt.giu_nen(dt.khung_rieng(goc, qs), k), nen=hoai_co.MAU[d["loai"]][1], **({"truoc": k["truoc"]} if k.get("truoc") else {})), nhom, tab, d.get("s"))
            trang[i] = (moi, nhom, tab)
            self.dat_cac_den(list(zip(nhom, den)))
        elif v == "lam-dep":
            for j, (loai, ma) in enumerate(self.kieu_moi_trang()):
                k, nhom, t = trang[j]
                if loai == "chu":
                    trang[j] = (*self.trang_chu(k, nhom, t, {"kieu": ma}), t)
                    self.dat_cau(trang, j)
                elif loai:
                    q = next(q for q in dt.PHONG if q["id"] == ma)
                    trang[j] = (dt.dat_kieu(k, {s: q[l] for s, l in enumerate(dt.loai_o(k))}), nhom, t)
                    self.dat_cac_den([(nhom[s], q[l]["den"]) for s, l in enumerate(dt.loai_o(k))])
        elif v == "lop":
            i = self.trang_lop(trang, i, chon_o, d["loai"])
        elif v == "trang-chu":
            nen = min(sp.ds, key=lambda q: q["trang"])
            trang.insert(i + 1, (*self.trang_chu(nen, [], tab, d), tab))
            i += 1
        elif v == "trang-trang":
            trang.insert(i + 1, (dt.khung_rieng({m: v for m, v in k.items() if m not in ("chu", "them", "truoc")}, []), [], tab))  # trang trang that: khong mang theo chu cua trang dang mo
            i += 1
        elif v == "them-trang":
            con = [a for a in self.con_trong([], tab) if a["tab"] == tab] or self.con_trong([], tab)
            ung = [q for q in sp.ds if q["trang"] == k["trang"] and q["n"] <= len(con)]
            n = min({q["n"] for q in ung}, key=lambda n: (abs(n - 3), n))
            anh = sorted(con[:n], key=lambda a: self.kq["anh"].index(a))
            trang.insert(i + 1, (*dt.khung_vua(k, anh, [q for q in ung if q["n"] == n]), tab))
            i += 1
        elif v == "xoa-trang":
            if len(trang) < 2:
                raise viec.Loi(L("A layout needs at least one page.", "Bố cục cần ít nhất một trang."))
            trang.pop(i)
            i = max(0, i - 1)
        elif v == "doi-cho":
            cung = [j for j, t in enumerate(trang) if t[2] == tab]
            j = cung.index(i) + (1 if d["toi"] else -1)
            if 0 <= j < len(cung):
                trang[i], trang[cung[j]] = trang[cung[j]], trang[i]
                i = cung[j]
        if v in ("lop", "trang-chu") or v == "chu" and ("kieu" in d or "loai" in d):
            self.dat_cau(trang, i)
        lop_cu, lop_moi = ({n[0]["ten"] for k, n, _ in ds if n and chu.lop(k)} for ds in (sp.trang, trang))
        for ten in lop_cu - lop_moi:  # ra khoi trang chong lop thi vung cat rieng cua no het nghia
            sp.cat.pop(ten, None)
        sp.trang = trang
        if len(truoc) == len(trang):
            self.theo_kieu(truoc)
        self.gom_anh()
        return i, o_lop

    def ban_sao(self):
        """Ban sao de thu mot thay doi ma khong dung vao bo cuc dang mo."""
        p = copy.copy(self)
        p.sp = copy.copy(self.sp)
        p.sp.trang, p.sp.cat, p.sp.den, p.sp.tach = list(self.sp.trang), dict(self.sp.cat), dict(self.sp.den), set(self.sp.tach)
        return p

    def hinh_thu(self, i, d):
        """Anh JPEG cua trang i neu lam viec d["d"] (nhu doi_trang, khong co thi trang nhu dang mo). d: m = ma trang luc giao dien xin, c = canh dai toi da, o = chi ve rieng khung do."""
        import dan_trang as dt
        k, nhom, _ = self.sp.trang[i]
        if d["m"] != self.ma_bo_cuc(k, nhom):
            raise KeyError(d["m"])
        p = self.ban_sao()
        if d.get("d"):
            i = p.doi_trang(dict(d["d"], i=i))[0]
        (k, nhom, _), canh = p.sp.trang[i], min(1600, int(d["c"]))
        vung = None
        if d.get("o") is not None:  # khung nam giua mot khoang trong nho, tren nen cua trang
            s = int(d["o"])
            k, nhom, h = dt.mot_o(k, s), [nhom[s]], k["o"][s]["hop"]
            ra = 1.16 * max(h[2] - h[0], h[3] - h[1])
            tam, canh = ((h[0] + h[2]) / 2, (h[1] + h[3]) / 2), canh * max(k["W"], k["H"]) / ra
            vung = [v / max(k["W"], k["H"]) for v in (tam[0] - ra / 2, tam[1] - ra / 2, tam[0] + ra / 2, tam[1] + ra / 2)]
        ma = ("thu", round(canh), bool(vung), p.ma_bo_cuc(k, nhom))
        with self.khoa_dem:
            du_lieu = self.dem.get(ma)
        if du_lieu:
            return du_lieu
        with self.nghen:
            nho = dt.thu_nho(k, canh)
            im = dt.ve(nho, nhom, p.sp.cd["nen"], p.sp.cat, p.sp.den, nhap=True)
        if vung:
            c = max(nho["W"], nho["H"])
            o = [round(v * c) for v in vung]
            nen = Image.new("RGB", (o[2] - o[0], o[3] - o[1]), im.getpixel((0, 0)))
            nen.paste(im, (-o[0], -o[1]))
            im = nen
        return self.cat_dem(ma, im)

    def trong_canh(self, trang, i):
        """Thoi diem trong ngay cuoi cua trang i, doc tu anh cua trang; trang khong anh thi theo trang ke cung tab."""
        import cau
        tab = trang[i][2]
        return cau.thoi_diem(next((trang[j][1] for j in (i, i - 1, i + 1) if 0 <= j < len(trang) and trang[j][2] == tab and trang[j][1]), []), tab)

    def dat_cau(self, trang, i):
        """Dat san mot cau hop boi canh vao trang chu i. Kho cau chi co tieng Viet nen giao dien tieng Anh thi khong tu dat."""
        import cau
        import dan_trang as dt
        k, nhom, tab = trang[i]
        if viec.NGU != "vi" or not k.get("chu"):
            return
        da_dung = {s for j, (q, _, _) in enumerate(trang) if j != i and q.get("chu") for s in (*q["chu"]["d"].values(), " ".join(q["chu"].get("tu", {}).values()))}
        trang[i] = (dt.khung_rieng(k, dt.ta_o(k), cau.tu_dat(k["chu"], *self.giong_cau, self.trong_canh(trang, i), da_dung, nhom[0]["ten"] if nhom else str(i))), nhom, tab)

    def bo_chu(self, k, nhom, tab):
        """Trang chu tro lai trang chi co hinh: dung khung va hinh luc truoc khi dat chu neu con nho, khong thi mau hop nhat cho so hinh. Chu da go duoc nho lai cho lan sau."""
        import dan_trang as dt
        nho, c, ten = k.get("truoc") or {}, k.get("chu"), [a["ten"] for a in nhom]
        them = {m: k[m] for m in ("them",) if k.get(m)}
        o_khac = {a["ten"] for _, n, _ in self.sp.trang if n is not nhom for a in n}
        ban = {a["ten"]: a for a in self.kq["anh"] if a["ten"] not in o_khac}
        goc, co = nho.get("khung") or (None, [])
        if goc and nho.get("co") == ten and all(t in ban for t in co):
            moi, nhom = {**goc, **them}, [ban[t] for t in co]
        else:
            nhom = nhom or self.con_trong([], tab)[:1]
            k = {m: v for m, v in k.items() if m not in ("nen", "chu")} if c and c["k"] in ("khung-chu", "hoa-tiet") else k
            moi, nhom = dt.khung_vua(k, nhom, self.sp.ds) or (dt.khung_rieng({m: v for m, v in k.items() if m != "chu"}, dt.ta_o(k)), nhom)
        moi = {m: v for m, v in moi.items() if m != "truoc"}
        if c:
            moi["truoc"] = {"co": [a["ten"] for a in nhom], "goc": [a["ten"] for a in nhom], "chu": {m: c[m] for m in ("d", "tu") if m in c}}
        return moi, nhom

    def kieu_moi_trang(self):
        """(loai, ma) kieu app tu chon cho tung trang: loai la phong, chu, hoac rong khi trang nen giu nguyen. Ca cuon theo mot kieu nen, vai trang mot nguoi doi sang den trang cho do deu."""
        import dan_trang as dt
        trang = self.sp.trang
        dang = [dt.phong_cua(k) for k, n, _ in trang if n and not k.get("chu")]
        nho = sum("nho" in dt.loai_o(k) for k, n, _ in trang if n and not k.get("chu"))
        rieng = [q["id"] for q in dang if q and q["id"] != "tron"]
        nen = max(set(rieng), key=rieng.count) if len(rieng) * 2 > len(dang) else "polaroid" if nho * 3 > len(dang) else "toi-gian"
        ra, dem = [], 0
        for j, (k, nhom, _) in enumerate(trang):
            mot = len(nhom) == 1 and dt.co_nguoi(nhom[0])
            if k.get("chu") or not nhom:
                ra.append(("", ""))
            elif j == 0 and mot and len(trang) > 1:  # trang mo dau: ten hai nguoi tren hinh. Trang nhieu hinh thi khong, vi mau chu se bo bot hinh
                ra.append(("chu", "thoi-trang" if nhom[0]["tl"] < 1 else "dien-anh"))
            elif mot and nhom[0]["tl"] < 1 and (dem := dem + 1) % 3 == 0:
                ra.append(("phong", "co-dien"))
            else:
                ra.append(("phong", nen))
        return ra

    def goi_y_kieu(self, i):
        """Ba kieu hop trang i nhat, theo so hinh, hinh ngang hay doc va co nguoi hay khong. Kieu dau tien cung la kieu nut Lam dep moi trang se dat."""
        import dan_trang as dt
        k, nhom, _ = self.sp.trang[i]
        n, ngang, nguoi = len(nhom), sum(a["tl"] > 1 for a in nhom) * 2 > len(nhom), any(dt.co_nguoi(a) for a in nhom)
        if not n:
            hop = [("chu", "thiep-cuoi"), ("chu", "bia-sach"), ("chu", "dien-anh")]
        elif n == 1:
            hop = [("chu", "dien-anh"), ("phong", "toi-gian"), ("phong", "polaroid")] if ngang else [("chu", "thoi-trang"), ("phong", "co-dien"), ("phong", "album-xua")] if nguoi else [("phong", "so-tay"), ("chu", "bia-sach"), ("phong", "polaroid")]
        elif "nho" in dt.loai_o(k):
            hop = [("phong", "polaroid"), ("phong", "so-tay"), ("phong", "co-dien")]
        else:
            hop = [("phong", "toi-gian"), ("phong", "so-tay" if n < 4 else "polaroid"), ("phong", "tap-chi" if nguoi else "album-xua")]
        dau = self.kieu_moi_trang()[i]
        return list(dict.fromkeys(([dau] if dau[0] else []) + hop))[:3]

    def trang_chu(self, k, nhom, tab, d):
        """Dat phong cach d["kieu"], loai trang d["loai"], chu d["chu"] = {truong: chu}, font d["font"] cho trang k. Cho nao khong gui thi giu nguyen.
        Doi kieu hoac loai thi dat lai cac o anh: dung lai anh cua trang, thieu thi lay anh chua dung, thua thi tra ve."""
        import dan_trang as dt
        nho = k.get("truoc") or {}
        khung = nho.get("khung") if k.get("chu") else ({m: v for m, v in k.items() if m != "truoc"}, [a["ten"] for a in nhom])  # de bo_chu tra trang ve nhu cu
        cu = k.get("chu") or {"k": "", "l": "", "d": {}, **nho.get("chu", {})}
        c = {"k": d.get("kieu", cu["k"]), "l": d.get("loai", cu["l"]), "d": dict(cu["d"]), **({"tu": cu["tu"]} if "tu" in cu else {})}
        if c["k"] == "trang-doi" and k["trang"] != 2:  # carousel: sang mot bo cuc hai slide
            rong = dt.khung_nen({"trang": 2}, self.sp.ds)
            if not rong:
                raise viec.Loi(L("This style needs two pages side by side.", "Phong cách này cần hai trang liền nhau."))
            k = dt.giu_nen(rong, k)
        muon = (k.get("truoc") or {}).get("l") if "loai" not in d else None  # lan truoc phai sang loai khac de co cho cho anh: gio ve lai loai cu
        if muon and "kieu" in d and c["k"] in chu.KIEU and muon in chu.cac_loai(c["k"]):
            c["l"] = muon
        if c["k"] in chu.KIEU and "loai" not in d and c["l"] not in chu.cac_loai(c["k"]):  # sang phong cach co loai trang khac: lay loai gan so anh dang co nhat, trang chu thi lay trang ten
            c["l"] = min(chu.TAI_CHO[c["k"]], key=lambda l: abs(len(chu.o_anh(k, c["k"], l)) - len(nhom))) if c["k"] in chu.TAI_CHO else "ten"
        if c["k"] in chu.KIEU and "loai" not in d and nhom and not chu.o_anh(k, c["k"], c["l"]) and (not c["d"].get(c["l"] + ".chinh") or c["l"] + ".chinh" in c.get("tu", {})):  # loai nay khong co cho cho anh, ma nguoi dung chua go chu vao: sang loai co anh
            muon, c["l"] = c["l"], next((l for l in ("ten", "chu", "chuong", "loi") if chu.o_anh(k, c["k"], l)), c["l"])
        if c["k"] not in chu.KIEU or c["l"] not in chu.cac_loai(c["k"]):
            raise viec.Loi(f"Unknown text page: {c['k']} {c['l']}")
        c["d"].update({m: str(s)[:1200] for m, s in d.get("chu", {}).items()})
        f = d.get("font", cu.get("f"))
        if f in chu.BO_FONT[c["k"]][1]:  # doi phong cach thi font cu khong con hop, ve mac dinh
            c["f"] = f
        if "kieu" not in d and c["l"] == cu["l"]:  # chi go chu; bam lai dung phong cach dang dung thi dat lai tu dau
            c.update({m: cu[m] for m in ("bo", "an", "z") if m in cu})
            return dt.khung_rieng(k, dt.ta_o(k), c), nhom
        if any(m.startswith("ten.") and m != "ten.chinh" and m not in c["d"] for m, _, _ in chu.cac_truong(c["k"], c["l"])):  # trang ten dau tien lay ngay cua du an, trang sau theo trang truoc
            truoc = next(({m: s for m, s in q["chu"]["d"].items() if m not in q["chu"].get("tu", {})} for q, _, _ in self.sp.trang if q.get("chu") and q["chu"]["d"].get("ten.chinh")), None)
            ngay = "" if not self.so["ngay"] else ".".join(self.so["ngay"].split("-")[::-1])
            c["d"] = {"ten.phu": ngay, "ten.so": ngay[:2], "ten.thang": ngay[3:5], **({"ten.dau": chu.dau(c["d"].get("ten.chinh") or (truoc or {}).get("ten.chinh", ""))} if c["l"] == "k10" else {}), **{m: s for m, s in (truoc or {}).items() if m.startswith("ten.")}, **c["d"]}
        self.giu_da_tach(k, c)
        rieng = {"khung-chu": chu.NEN_KC, "hoa-tiet": chu.NEN_HT}  # moi mau co nen rieng di kem, sau do doi nhu nen thuong
        if c["k"] in rieng or cu["k"] in rieng:
            k = dict(k, nen=rieng.get(c["k"], {}).get(c["l"], ""))
        moi, anh = self.chon_anh_cho(dt.khung_chu(k, c), nhom, tab, d.get("s"))
        if muon and muon != c["l"]:
            moi["truoc"]["l"] = muon
        if khung:
            moi["truoc"]["khung"] = khung
        return moi, anh

    def giu_da_tach(self, k, c):
        """Doi mau thi chu da xoa cua mau hien lai, tru truong da tach thanh lop rieng: khong de mot cau nam hai cho."""
        bo = [t["goc"] for t in k.get("them", ()) if t.get("goc")]
        if bo:
            c["bo"] = list(dict.fromkeys(bo))

    def chon_anh_cho(self, moi, nhom, tab, giu=None):
        """Xep anh vao khung moi thay cho trang dang co nhom. Anh cua trang luon duoc giu, anh so giu (dang chon) duoc xep truoc; thieu thi lay anh chua dung, het anh thi bo cac o cuoi.
        Khung moi it o hon thi anh du ve dai anh. moi["truoc"] nho anh goc cua trang, de doi tiep sang khung nhieu o thi cac anh ay tro lai."""
        import dan_trang as dt
        o_khac = {a["ten"] for _, n, _ in self.sp.trang if n is not nhom for a in n}
        ten, nho = [a["ten"] for a in nhom], moi.pop("truoc", None)
        goc = [a for t in nho["goc"] for a in self.kq["anh"] if a["ten"] == t and t not in o_khac] if nho and nho["co"] == ten else list(nhom)
        if giu is not None and 0 <= giu < len(nhom):
            goc = [nhom[giu]] + [a for a in goc if a is not nhom[giu]]
        cua = goc + [a for a in nhom if not any(a is b for b in goc)]
        dung = o_khac | {a["ten"] for a in cua}
        trong = [a for a in self.con_trong(cua, tab) if a["ten"] not in dung] if len(dung) < len(self.kq["anh"]) else []
        cac_o = moi["o"][:len(cua) + len(trong)]
        lon = max((o for o in cac_o if not o["nen"]), key=lambda o: o["dt"], default=None)
        cat = lambda a, i: dt.cat_anh(a, cac_o[i], self.sp.cat.get(a["ten"]))
        gia = lambda a, i: cat(a, i)[0] + max(dt.lech_co(a, cac_o[i]), .7 * (cac_o[i] is lon and not dt.co_nguoi(a))) + 9 * (cac_o[i]["nen"] and dt.co_nguoi(a))  # o lon nhat danh cho anh co nguoi, anh nen khong co mat nguoi
        cho, con_o = {}, list(range(len(cac_o)))
        for a in cua:  # anh cua trang chon o truoc. Chi anh dau tien moi duoc lam nen khi co mat nguoi
            ung = [i for i in con_o if not (cac_o[i]["nen"] and dt.co_nguoi(a))] or (con_o if not cho else [])
            if ung:
                i = min(ung, key=lambda i: gia(a, i) - .5 * (not cho and cac_o[i] is lon))
                cho[i] = a
                con_o.remove(i)
        con = trong[:max(24, len(con_o))]
        if any(cac_o[i]["nen"] for i in con_o) and all(dt.co_nguoi(a) for a in con):
            con += [a for a in trong[24:] if not dt.co_nguoi(a)][:6]
        con += [a for a in cua if not any(a is b for b in cho.values())]
        for i in con_o:  # o con trong: uu tien anh hop khung, khong bi chu de len mat
            a = min(con, key=lambda a: gia(a, i) + .03 * con.index(a))
            con.remove(a)
            cho[i] = a
        anh = [cho[i] for i in range(len(cac_o))]
        pham = lambda a, i: cat(a, i)[2]
        for i in range(len(anh)):  # mat bi cat: doi cho voi o khac tren trang, khong duoc thi thay bang anh chua dung. Anh cua trang thi khong thay
            if not pham(anh[i], i):
                continue
            j = min((j for j in range(len(anh)) if j == i or not cac_o[i]["nen"] and not cac_o[j]["nen"]), key=lambda j: pham(anh[j], i) + pham(anh[i], j) - pham(anh[i], i) - pham(anh[j], j) if j != i else 0)
            if pham(anh[j], i) + pham(anh[i], j) < pham(anh[i], i) + pham(anh[j], j):
                anh[i], anh[j] = anh[j], anh[i]
            elif not any(anh[i] is a for a in cua):
                m = next((m for m, a in enumerate(con) if not pham(a, i) and not any(a is b for b in cua)), None)
                if m is not None:
                    anh[i], con[m] = con[m], anh[i]
        if len(anh) < moi["n"]:  # het anh: bo cac o cuoi
            moi = dt.khung_rieng(moi, dt.ta_o(moi)[:len(anh)])
        return dict(moi, truoc={"co": [a["ten"] for a in anh], "goc": [a["ten"] for a in goc]}), anh

    def gom_anh(self):
        """Anh dang dung la nhung anh nam tren cac trang."""
        co = {a["ten"] for _, nhom, _ in self.sp.trang for a in nhom}
        self.sp.dung = [a for a in self.kq["anh"] if a["ten"] in co]
        self.sp.tab = {a["ten"]: a["tab"] for a in self.sp.dung}

    def doi_anh(self, d):
        """Dat anh so d["anh"] vao o d["tu"] = [bo cuc, o]. Anh do dang nam o o khac thi hai o doi cho cho nhau."""
        self.sua_duoc()
        (t, o), moi = d["tu"], self.kq["anh"][d["anh"]]
        cu = self.sp.trang[t][1][o]
        chong = [(i, o0) for i, (k, n, _) in enumerate(self.sp.trang) if n and chu.lop(k) for o0 in [cu if n[0] is moi else moi if n[0] is cu else None] if o0]
        for _, a in chong:  # trang chong lop: anh moi vao cung phai tach duoc
            self.tach_anh(a)
        if chong:
            for a in (cu, moi):
                self.sp.cat.pop(a["ten"], None)
        truoc = self.kieu_cac_trang()
        ten = {cu["ten"]: moi["ten"], moi["ten"]: cu["ten"]}  # trang chu nho hinh cu theo ten, nen doi theo
        nho = lambda n: {m: [ten.get(x, x) for x in v] if m in ("co", "goc") else (v[0], [ten.get(x, x) for x in v[1]]) if m == "khung" else v for m, v in n.items()}
        self.sp.trang = [(dict(k, truoc=nho(k["truoc"])) if k.get("truoc") else k, [cu if a is moi else a for a in nhom], tab) for k, nhom, tab in self.sp.trang]
        self.sp.trang[t][1][o] = moi
        for i, _ in chong:
            self.dat_lop(self.sp.trang, i)
        self.theo_kieu(truoc)
        self.gom_anh()
        return self.bo_cuc(d)

    def goi_y_thay(self, d):
        """So thu tu cac anh chua dung, anh hop voi bo cuc nhat dung truoc."""
        import canh
        _, nhom, tab = self.sp.trang[d["tu"][0]]
        if d["tu"][1] is None:  # chua chon khung nao
            return {"anh": [i for i, a in sorted(enumerate(self.kq["anh"]), key=lambda x: (x[1]["tab"] != tab, -x[1]["tang"], x[1]["thu_tu"])) if not any(a is b for b in self.sp.dung)]}
        co = {a["ten"] for a in self.sp.dung}
        so = {a["ten"]: i for i, a in enumerate(self.kq["anh"])}
        con = [a for a in self.kq["anh"] if a["ten"] not in co]
        return {"anh": [so[a["ten"]] for a in canh.xep_thay(nhom[d["tu"][1]], con, nhom, tab)]}

    def goi_y_cau(self, d):
        """Cac cau goi y cho trang chu d["i"], giong d["giong"], loi mien Bac neu d["bac"]."""
        import cau
        k, _, tab = self.sp.trang[d["i"]]
        self.giong_cau = d["giong"], d["bac"]  # cau tu dat sau nay theo giong nguoi dung vua chon
        an = chu.khong_ve(k["chu"]) if k.get("chu") else ()
        return {"cau": [x for x in cau.goi_y(k["chu"], *self.giong_cau, tab, self.trong_canh(self.sp.trang, d["i"])) if not an or not an & set(x["chu"])] if k.get("chu") else []}

    def xuat(self, d):
        """Xuat cac san pham duoc chon vao thu muc du an."""
        import canh
        cac = [self.ban[t] for t in d["san_pham"] if t in self.ban]
        if not cac:
            raise viec.Loi(L("Select at least one output.", "Chọn ít nhất một sản phẩm."))
        du_an = self.f.parent

        def lam():
            can = 0
            for sp in cac:
                self.cap_nhat(sp)
                tam = du_an / tv.XUAT / f".{sp.ten}"
                shutil.rmtree(tam, ignore_errors=True)
                try:
                    can += viec.xuat(self.kq, sp.dung, sp.trang, sp.loai, sp.kho, sp.cd, lambda _, i, n: self.bao(L(f"Exporting {sp.ten}", f"Đang xuất {sp.ten}"), i, n), tam, sp.cat, sp.den)
                    if sp.vo:
                        self.bao(L("Album Cover", "Bìa album"), 0, 0)
                        a = self.anh_vo(sp, sp.vo)
                        can += len(vo.xuat(sp.vo, sp.kho, sp.cd, a, tam / "cover", a and sp.den.get(a["ten"], "")))
                    if sp.luoi:
                        self.bao(L("Instagram Grid", "Grid Instagram"), 0, 0)
                        can += len(luoi.xuat(self.day_luoi(sp, sp.luoi), {a["ten"]: a for a in self.kq["anh"]}, sp.den, tam / "grid"))
                    tv.thay_ban_xuat(du_an, sp.ten, tam)
                finally:
                    shutil.rmtree(tam, ignore_errors=True)
                self.so["da_xuat"][sp.ten] = tv.bay_gio()
                mau_rieng.tu_nho(self.noi_mau(), sp.trang, sp.ds)
            if d["kem_anh"]:
                co = {a["ten"] for sp in self.ban.values() for a in sp.dung}
                tv.chep_anh_loc(du_an, [a for a in self.kq["anh"] if a["ten"] in co], self.kq["anh"], canh.TAB, self.bao)
            return {"ra": str(du_an), "can": can}
        self.chay(lam)

    # ---------- file save ----------
    def so_hieu(self):
        """{ten anh: so thu tu trong file save}. Anh moi thi them vao cuoi, so cu khong doi de lich su van dung."""
        vi_tri = {p: i for i, p in enumerate(self.so["anh"])}
        kq = {}
        for a in self.kq["anh"]:
            p = tv.duong(a, self.kq["thu_muc"])
            if p not in vi_tri:
                vi_tri[p] = len(self.so["anh"])
                self.so["anh"].append(p)
            kq[a["ten"]] = vi_tri[p]
        return kq

    def luu(self, d):
        """Luu trang thai hien tai. d["moc"]: ten ban can giu trong lich su; d["tu_dong"]: ban auto save hay ban nguoi dung tu luu."""
        if not self.kq or not self.f or self.viec["dang"]:
            return {}
        with self.khoa_luu:
            self.ghi_trang_thai(d)
            moc, tu_dong = d.get("moc"), d.get("tu_dong", True)
            if not moc and tv.den_gio_tu_luu(self.so):
                moc = L("Auto Save", "Tự động lưu")
            if moc and not tu_dong and self.sp:
                mau_rieng.tu_nho(self.noi_mau(), self.sp.trang, self.sp.ds)
            if moc:
                tv.them_moc(self.so, moc, tu_dong)
                self.so["bia"] = b64encode(self.bia(d["chon"])).decode()
            tv.ghi(self.f, self.so)
            self.da_ghi = self.so["hien_tai"]
        return self.the()

    def luu_khi_dong(self):
        """Giao dien cho 2 giay moi auto save. Thoat som hon thi ghi not o day."""
        if self.so and self.f and not self.viec["dang"] and self.so["hien_tai"] and self.so["hien_tai"] is not self.da_ghi:
            try:
                with self.khoa_luu:
                    tv.ghi(self.f, self.so)
            except viec.Loi:
                traceback.print_exc()

    def ghi_trang_thai(self, d):
        """Gom moi lua chon hien tai vao self.so["hien_tai"]."""
        import canh
        import dan_trang as dt
        so, anh = self.so_hieu(), self.kq["anh"]
        theo_tab = lambda tab: {t: [so[n] for n, x in tab.items() if x == t] for t in canh.TAB}
        self.so["thu_muc"] = self.kq["thu_muc"]
        self.so["ly_do"] = {so[t]: l for t, l in self.kq["ly_do"].items()}
        self.so["pheu"] = {so[a["ten"]]: [a["tang"], a["thu_tu"]] for a in anh}
        self.so["hien_tai"] = json.loads(json.dumps({
            "nhan": d["nhan"], "in": {k: self.cd[k] for k in tv.KHOA_IN}, "tab": theo_tab({a["ten"]: a["tab"] for a in anh}),
            "tay": [so[a["ten"]] for a in anh if a["tab_tay"]], "nghi": {so[a["ten"]]: a["nghi"] for a in anh if a["nghi"]},
            "chon": [so[anh[i]["ten"]] for i in sorted(d["chon"])], "cu": d["cu"], "buoc": d["buoc"], "dang_mo": self.sp.ten if self.sp else "",
            "san_pham": {t: dict(sp.nhan, tab=theo_tab(sp.tab), bo_cuc=[[k["id"], [so[a["ten"]] for a in nhom], tab] + ([dt.ta_o(k), k["trang"], *([k["chu"]] if k.get("chu") else [])] if k["id"] == dt.TU else []) for k, nhom, tab in sp.trang],
                                      cat={so[n]: c for n, c in sp.cat.items() if n in so}, den={so[n]: c for n, c in sp.den.items() if n in so}, tach=sorted(so[n] for n in sp.tach if n in so), nen=[k.get("nen", "") for k, _, _ in sp.trang], them=[k.get("them", []) for k, _, _ in sp.trang], vo=sp.vo and {**sp.vo, "anh": so.get(sp.vo["anh"])}, luoi=sp.luoi and {**sp.luoi, "o": [so.get(t) for t in sp.luoi["o"]]})
                         for t, sp in self.ban.items()}}))

    # ---------- hoan tac ----------
    def ghi_buoc(self, d):
        """Giao dien goi sau moi thao tac. Trang thai khac buoc truoc thi them mot buoc de ⌘Z lui ve."""
        if not self.kq or not self.f or self.viec["dang"]:
            return {}
        with self.khoa_luu:
            self.ghi_trang_thai(d)
            moi = json.dumps(self.so["hien_tai"])
        bo_buoc = lambda s: {k: v for k, v in json.loads(s).items() if k != "buoc"}
        if not self.buoc or bo_buoc(self.buoc[self.o_buoc]) != bo_buoc(moi):
            self.buoc = self.buoc[:self.o_buoc + 1][-SO_BUOC:] + [moi]
            self.o_buoc = len(self.buoc) - 1
        return {"lui": self.o_buoc, "toi": len(self.buoc) - 1 - self.o_buoc}

    def hoan_tac(self, d):
        """d["toi"] sai: lui mot buoc (⌘Z). Dung: lam lai (⇧⌘Z)."""
        i = self.o_buoc + (1 if d["toi"] else -1)
        if self.viec["dang"] or not 0 <= i < len(self.buoc):
            return {}
        self.o_buoc = i
        return dict(self.ap_dung(json.loads(self.buoc[i])), bao=[])

    def the(self):
        return {"ten": self.so["ten"], "ngay": self.so["ngay"], "luc": self.so["sua_luc"][11:16], "ten_tm": self.f.parent.name, "file": str(self.f), "du_an": str(self.f.parent),
                "da_xuat": self.so["da_xuat"], "so_ban": sum(not m["tu_dong"] for m in self.so["lich_su"])}

    def ranh(self):
        if self.viec["dang"]:
            raise viec.Loi(L("Please wait for the current task to finish.", "Vui lòng đợi tác vụ hiện tại hoàn tất."))

    def doi_ten(self, d):
        if self.viec["dang"] or not self.f:
            raise viec.Loi(L("Please wait for the current task to finish.", "Vui lòng đợi tác vụ hiện tại hoàn tất."))
        with self.khoa_luu:
            self.f = tv.doi_ten(self.f, self.so, d["ten"], d["ngay"])
            tv.ghi(self.f, self.so)
        return self.the()

    def bia(self, chon):
        """Anh bia: bo cuc dau tien, chua dan thi anh dau tien duoc chon."""
        from phan_tich import SRGB_ICC, mo_anh
        import dan_trang as dt
        if self.sp:
            im = dt.ve(dt.thu_nho(self.sp.trang[0][0], 480), self.sp.trang[0][1], self.sp.cd["nen"], self.sp.cat, self.sp.den)
        else:
            im = mo_anh(self.kq["anh"][chon[0] if chon else 0]["path"], (480, 480))
        im.thumbnail((480, 480))
        b = BytesIO()
        im.save(b, "JPEG", quality=78, icc_profile=SRGB_ICC)
        return b.getvalue()

    def ap_dung(self, t):
        """Dua mot trang thai da luu len man hinh. Tra ve cac dieu can bao cho nguoi dung."""
        so, anh = self.so_hieu(), self.kq["anh"]
        theo_so = {so[a["ten"]]: a for a in anh}
        o_tab = {i: tab for tab, ds in t["tab"].items() for i in ds}
        tay = set(t["tay"])
        for i, a in theo_so.items():
            if i in o_tab:
                a.update(tab=o_tab[i], tab_tay=i in tay, nghi=t["nghi"].get(str(i)))
        self.cd.update({k: v for k, v in t["in"].items() if k != "icc" or not v or Path(v).is_file()})
        viec.luu_cd(self.cd)
        self.kq["dung"] = [theo_so[i] for i in t["chon"] if i in theo_so]
        if self.so["pheu"]:
            for i, (tang, thu_tu) in self.so["pheu"].items():
                if int(i) in theo_so:
                    theo_so[int(i)].update(tang=tang, thu_tu=thu_tu)
            self.kq["ly_do"] = {theo_so[int(i)]["ten"]: l for i, l in self.so["ly_do"].items() if int(i) in theo_so}
        else:  # du an cua ban truoc: cham sao lai theo cach moi, trong dung tab nguoi dung da chia
            import chon_anh as ca
            self.kq["ly_do"] = ca.pheu(anh)
        ban = {ten: self.mo_san_pham(ten, s, theo_so) for ten, s in t["san_pham"].items()}
        self.ban = {ten: sp for ten, sp in ban.items() if sp}
        self.sp = self.ban.get(t["dang_mo"]) or next(iter(self.ban.values()), None)
        thieu = [self.so["anh"][i] for i in o_tab if i not in theo_so]
        them = len([i for i in theo_so if i not in o_tab])
        bao = []
        if thieu:
            bao.append(L(f"{len(thieu)} photos are missing: ", f"Thiếu {len(thieu)} ảnh: ") + ", ".join(thieu[:3]) + ("…" if len(thieu) > 3 else "") + L(". Their pages were adjusted.", ". Các trang liên quan đã được điều chỉnh."))
        if them:
            bao.append(L(f"{them} new photos in the source folder, not selected.", f"Có {them} ảnh mới trong thư mục nguồn, chưa được chọn."))
        return {"trang_thai": {k: t[k] for k in ("nhan", "cu", "buoc")}, "bo_cuc": bool(self.sp), "bao": bao, "the": self.the()}

    def mo_san_pham(self, ten, s, theo_so):
        """Dung lai bo cuc cua mot san pham. None neu khong con anh nao."""
        import dan_trang as dt
        if s["mang"] == "album":  # ban 1.0 ghi nham loai cua album la bai-dang
            s = dict(s, loai="album")
        kho = viec.tim_kho(s["mang"], s["nen_tang"], s["kho"])
        ds = dt.nap_khung(s["loai"], kho, dict(self.cd, sat_mep=s["sat_mep"]))
        ma, trang = {k["id"]: k for k in ds}, []
        trong = [""] * len(s["bo_cuc"])
        for (khung, cac_so, tab, *hinh), nen, them in zip(s["bo_cuc"], s.get("nen") or trong, s.get("them") or trong):
            k, nhom = ma.get(khung), [theo_so.get(i) for i in cac_so]
            if hinh:  # khung nguoi dung tu sua: hinh dang, so trang
                goc = dt.khung_nen({"trang": hinh[1]}, ds)  # khong co: album tung bi mo nham thanh trang don
                k = goc and dt.khung_rieng(goc, hinh[0], hinh[2] if len(hinh) > 2 else None)
            them = [chu_them.sach(t) for t in them or ()]
            if k:
                k = dt.giu_nen(k, {"nen": nen, "them": them})
            if k and k["n"] == len(nhom) and all(nhom):
                trang.append((k, nhom, tab))
                continue
            if k and k["n"] == len(nhom):
                vua = dt.con_lai(k, nhom, lambda a: True, ds)
            else:
                con = [a for a in nhom if a]
                vua = con and dt.khung_vua({"trang": ds[0]["trang"], "nen": nen, "them": them}, con, ds)
            if vua:
                trang.append((*vua, tab))
        if not trang:
            return None
        co = {a["ten"] for _, nhom, _ in trang for a in nhom}
        o_tab = {i: tab for tab, cac_so in s["tab"].items() for i in cac_so}
        return SimpleNamespace(ten=ten, nhan={k: s[k] for k in ("mang", "nen_tang", "kho", "loai", "sat_mep")}, trang=trang, ds=ds, loai=s["loai"], kho=kho, cd=dict(self.cd),
                               dung=[a for a in self.kq["anh"] if a["ten"] in co], tab={a["ten"]: o_tab.get(i, a["tab"]) for i, a in theo_so.items() if a["ten"] in co},
                               cat={theo_so[int(i)]["ten"]: c for i, c in s.get("cat", {}).items() if int(i) in theo_so},
                               den={theo_so[int(i)]["ten"]: c for i, c in s.get("den", {}).items() if int(i) in theo_so},
                               tach={theo_so[i]["ten"] for i in s.get("tach", []) if i in theo_so},
                               vo=s.get("vo") and vo.sach({**s["vo"], "anh": theo_so.get(s["vo"]["anh"], {}).get("ten")}),
                               luoi=s.get("luoi") and luoi.sach({**s["luoi"], "o": [theo_so.get(i, {}).get("ten") for i in s["luoi"]["o"]]}))

    def mo_du_an(self, d):
        """Mo file save: doc lai anh (nhanh, vi da nho ket qua phan tich) roi dua ve dung cho dang lam."""
        f = Path(d["file"])
        so = tv.doc(f)
        if not so["hien_tai"]:
            raise viec.Loi(L("This project is empty.", "Dự án này chưa có nội dung."))
        if d.get("thu_muc"):  # nguoi dung vua chi cho moi cua thu muc anh
            if not tv.co_anh(d["thu_muc"], so):
                raise viec.Loi(L("None of the project photos are in this folder.", "Thư mục này không chứa ảnh của dự án."))
            thu_muc = Path(d["thu_muc"])
        else:
            try:
                thu_muc = tv.thu_muc_anh(f, so)
            except tv.ThieuAnh as e:
                return {"thieu_anh": str(e)}
        self.mo_ngay = ""

        def lam():
            kq = viec.phan(thu_muc, self.bao, {})
            self.f, self.so, self.kq = f, so, kq
            self.xoa_dem()
            self.buoc, self.o_buoc = [], -1
            self.cd["thu_muc_anh"] = str(thu_muc)
            if so["ban_goc"] == 1:  # ban cu luu trong thu muc anh: tao thu muc du an moi, file cu de nguyen
                g = tv.goi_y_tiec(str(thu_muc))
                self.f, d2 = tv.tao(self.cd["thu_muc_ra"], thu_muc, g["ten"], g["ngay"])
                so.update(ten=d2["ten"], ngay=d2["ngay"])
            else:
                if f.parent.parent.name != tv.CU:  # mo mot ban sao luu: du an moi van nam o cho cu
                    self.cd["thu_muc_ra"] = str(f.parent.parent)
                if so["ban_goc"] < 3 or f.suffix != tv.DUOI:
                    self.f = tv.doi_thu_muc_cu(f, so)
            sao_luu, lanh = tv.sao_luu(self.f, so), so.get("album_lanh")
            return {**self.ap_dung(so["hien_tai"]), "sao_luu": sao_luu and str(sao_luu.parent.relative_to(self.f.parent)), "album_lanh": lanh}
        self.chay(lam)

    def chon_file(self, d):
        """Bang chon cua macOS: file save, goi cap nhat, anh gop y, hoac thu muc anh khi can chi lai cho."""
        thu_muc, goi, anh = d.get("thu_muc", False), d.get("goi", False), d.get("anh", False)
        if self.cua_so:
            import webview
            kq = self.cua_so.create_file_dialog(webview.FileDialog.FOLDER) if thu_muc else \
                self.cua_so.create_file_dialog(webview.FileDialog.OPEN, file_types=("Image (*.png;*.jpg;*.jpeg;*.heic)" if anh else "Twofold Update (*.zip)" if goi else "Twofold Project (*.tfp;*.ghp;*.ghepanh)",))
            return {"file": kq[0] if kq else ""}
        if sys.platform != "darwin":
            raise viec.Loi(L("No file dialog here.", "Không có hộp thoại chọn file."))
        lenh = 'POSIX path of (choose folder)' if thu_muc else 'POSIX path of (choose file)'
        return {"file": subprocess.run(["osascript", "-e", "activate", "-e", lenh], capture_output=True, text=True).stdout.strip().rstrip("/")}

    def gan_day(self, _):
        return {"ds": [dict(t, bia=tv.bia(t["file"])) for t in tv.danh_sach()]}

    def sua_danh_sach(self, d):
        """Sua mot du an ngay trong Recent Projects, khong mo no. viec: doi-ten, bo, rac."""
        self.ranh()
        f = Path(d["file"])
        if f == self.f:  # danh sach chi hien khi giao dien da dong du an, nen bo luon o day
            self.f = self.so = self.kq = self.sp = None
            self.ban = {}
        if d["viec"] == "bo":
            tv.bo_khoi_danh_sach(f)
        elif d["viec"] == "rac":
            tv.vao_thung_rac(f)
        else:
            so = tv.doc(f)
            if so["ban_goc"] < 3 or f.suffix != tv.DUOI:
                raise viec.Loi(L("Open this older project once before renaming it.", "Mở dự án cũ này một lần rồi mới đổi tên được."))
            tv.ghi(tv.doi_ten(f, so, d["ten"], so["ngay"]), so)
        return self.gan_day(d)

    def lich_su(self, _):
        if not self.so:
            raise viec.Loi(L("No project is open.", "Chưa mở dự án nào."))
        return dict(self.the(), ds=[{"luc": m["luc"], "viec": m["viec"], "tu_dong": m["tu_dong"], "tom_tat": tv.tom_tat(self.so, m["trang_thai"])}
                                    for m in self.so["lich_su"]][::-1])

    def quay_lai(self, d):
        """Dua du an ve mot ban cu. Ban dang lam da duoc giao dien luu truoc do, nen khong mat."""
        if self.viec["dang"] or not self.so:
            raise viec.Loi(L("Please wait for the current task to finish.", "Vui lòng đợi tác vụ hiện tại hoàn tất."))
        moc = next((m for m in self.so["lich_su"] if m["luc"] == d["luc"] and m["viec"] == d["viec"]), None)
        if not moc:
            raise viec.Loi(L("This version is no longer in the history.", "Phiên bản này không còn trong lịch sử."))
        return self.ap_dung(json.loads(json.dumps(moc["trang_thai"])))

    def mo_ket_qua(self, _):
        p = self.f.parent if self.f else Path(self.cd["thu_muc_ra"]).expanduser()
        if not p.is_dir():
            raise viec.Loi(L(f"Folder not found: {p}", f"Không tìm thấy thư mục: {p}"))
        if sys.platform == "darwin":
            subprocess.run(["open", str(p)])

    # ---------- gop y ----------
    def chup(self, d):
        """Anh kem gop y: file nguoi dung chon, hoac chup chinh cua so nay."""
        return {"anh": gop_y.nen(d["file"]) if d.get("file") else gop_y.chup(self.cua_so)}

    def ten_cap(self):
        """Ten hai nguoi: da go o trang chu nao thi lay o do, vi ten du an da bo dau."""
        return next((" ".join(t.split()) for sp in self.ban.values() for k, _, _ in sp.trang if k.get("chu") and (t := k["chu"]["d"].get("ten.chinh", "")).strip()), self.so["ten"])

    # ---------- bia album ----------
    def anh_vo(self, sp, v):
        """Anh tren bia: anh nguoi dung chon, khong thi app chon trong cac anh cua album."""
        if not vo.dang_anh(v["k"]):
            return None
        return next((a for a in self.kq["anh"] if a["ten"] == v["anh"]), None) or vo.chon_anh(v, sp.kho["w"] * 100, sp.kho["h"] * 100, sp.dung)

    def bia_album(self, d):
        """d["v"]: lua chon moi ("anh" la so thu tu anh), None la bo bia. Khong co "v" thi chi hoi."""
        import dan_trang as dt
        sp, anh = self.sp, self.kq["anh"]
        if "v" in d:
            sp.vo = d["v"] and vo.sach({**d["v"], "anh": None if d["v"]["anh"] is None else anh[d["v"]["anh"]]["ten"]})
        v = sp.vo or {**vo.MAC_DINH, "ten": self.ten_cap(), "ngay": ".".join(reversed(self.so["ngay"].split("-")))}
        so, a = {x["ten"]: i for i, x in enumerate(anh)}, self.anh_vo(sp, v)
        return {"co": bool(sp.vo), "v": {**v, "anh": so.get(v["anh"])}, "tl": sp.kho["w"] / sp.kho["h"], "tu": a and so[a["ten"]], "font": chu.cac_font("vo", v["k"]), "anh": sorted(so[x["ten"]] for x in sp.dung),
                "can": vo.canh_bao(v, dt.mm(sp.kho["w"] * 10), dt.mm(sp.kho["h"] * 10), dt.mm(v["gap"] if v["k"] == "b7" else sp.cd["bleed_mm"]), a),
                "loai": [{"k": k, "ten": L(*chu.LOAI_VO[k]), "mau": m["mau"], "kim": m["kim"], "anh": bool(vo.dang_anh(k)), "ngay": any(h.get("truong") == "ten.phu" for h in chu.KIEU["vo"][2][k])} for k, m in vo.VO.items()],
                "kim": [(k, L(*t)) for k, (t, _) in vo.KIM.items()]}

    def hinh_vo(self, canh, d):
        """Hinh bia de xem trong hop thoai. d nhu d["v"] cua bia_album."""
        sp, tam = self.sp, json.loads(d)
        v = vo.sach({**tam, "anh": None if tam["anh"] is None else self.kq["anh"][tam["anh"]]["ten"]})
        a, tl = self.anh_vo(sp, v), min(canh, 1600) / max(sp.kho["w"], sp.kho["h"])
        ra = BytesIO()
        with self.nghen:
            vo.ve(v, sp.kho["w"] * tl, sp.kho["h"] * tl, a, a and sp.den.get(a["ten"], "")).save(ra, "JPEG", quality=88)
        return ra.getvalue()

    # ---------- grid Instagram ----------
    def day_luoi(self, sp, v):
        """v voi moi o deu co anh. O trong thi app chon trong cac anh cua san pham."""
        import canh
        co = {a["ten"] for a in self.kq["anh"]}
        khoa = luoi.hang(sp.dung, canh.TAB)
        if v["k"] == "g3" and not any(v["chu"]):
            v = {**v, "chu": [self.ten_cap(), *(L(canh.TAB[t], canh.TEN_VI[t]) for t in khoa[1:])]}
        return luoi.day({**v, "o": [t if t in co else None for t in v["o"]]}, sp.dung, khoa)

    def doc_luoi(self, d):
        """Lua chon cua giao dien, anh ghi bang so thu tu."""
        return luoi.sach({**d, "o": [None if i is None else self.kq["anh"][i]["ten"] for i in d.get("o") or []]})

    def grid(self, d):
        """d["v"]: lua chon moi, None la bo grid. Khong co "v" thi chi hoi."""
        sp, anh = self.sp, self.kq["anh"]
        if "v" in d:
            sp.luoi = d["v"] and self.day_luoi(sp, self.doc_luoi(d["v"]))
        v = self.day_luoi(sp, sp.luoi or luoi.sach({}))
        so = {x["ten"]: i for i, x in enumerate(anh)}
        return {"co": bool(sp.luoi), "v": {**v, "o": [so.get(t) for t in v["o"]]}, "font": chu.cac_font("luoi", "sang"), "anh": sorted(so[x["ten"]] for x in sp.dung), "can": luoi.canh_bao(v, {a["ten"]: a for a in anh}), "loai": [(k, L(*t)) for k, t in luoi.KIEU.items()]}

    def hinh_grid(self, w, d):
        """Hinh chin bai de xem trong hop thoai, w: be ngang mot bai."""
        ra = BytesIO()
        with self.nghen:
            luoi.ghep(luoi.ve(self.day_luoi(self.sp, self.doc_luoi(json.loads(d))), {a["ten"]: a for a in self.kq["anh"]}, self.sp.den, min(w, 540))).save(ra, "JPEG", quality=88)
        return ra.getvalue()

    def so_lieu(self, d):
        """So lieu cua du an dang mo, de nguoi dung xem truoc khi dong y."""
        if not self.kq:
            raise viec.Loi(L("Open a project first.", "Mở một dự án trước."))
        return gop_y.so_lieu(self.kq, set(d["them"]), set(d["bo"]), self.ban.values())

    def gop_y(self, d):
        return {"thu_muc": str(gop_y.gom(self.cd["thu_muc_ra"], d, self.so_lieu(d) if d["so_lieu"] else None))}

    def mo_gop_y(self, d):
        p = Path(d["thu_muc"])
        if sys.platform == "darwin" and p.is_dir():
            subprocess.run(["open", str(p)])

    def dung_lai(self, _):
        self.dung = True

    def tien_do(self, _):
        return self.viec

    # ---------- hinh ----------
    def hinh(self, loai, i, v):
        """Anh nho (thu), anh phong to (to) hoac bo cuc xem truoc (xem), co nho dem."""
        from phan_tich import mo_anh
        import dan_trang as dt
        v, _, bo = v.partition("~")  # xem-bo: bo cuc khong co lop chu bo, lam nen luc keo chu do
        canh = {"thu": 360, "to": 1500}.get(loai)
        if canh:
            vat = self.kq["anh"][i]
            ma = (loai, str(vat["path"]))
        else:
            k, nhom, _ = self.sp.trang[i]
            ma = (loai + bo, self.ma_bo_cuc(k, nhom))
            if v != ma[1]:  # trinh duyet xin ban cu, bo cuc vua doi
                raise KeyError(v)
        du_lieu = self.dem.get(ma)
        if du_lieu is None:
            with self.nghen:
                if canh:
                    im = mo_anh(vat["path"], (canh, canh))
                    im.thumbnail((canh, canh))
                else:
                    if bo:
                        k = dict(k, them=[t for t in k["them"] if t["id"] != bo]) if bo[0] == "t" else dict(k, chu=dict(k["chu"], bo=[*k["chu"].get("bo", ()), bo[1:]]))
                    im = dt.ve(dt.thu_nho(k, 1600), nhom, self.sp.cd["nen"], self.sp.cat, self.sp.den, nhap=True)
            du_lieu = self.cat_dem(ma, im)
        return du_lieu

    def cat_dem(self, ma, im):
        """Nen anh xem truoc thanh JPEG va giu trong bo nho duoi ma do. Dong app la het."""
        from phan_tich import SRGB_ICC
        b = BytesIO()
        im.save(b, "JPEG", quality=86, icc_profile=SRGB_ICC)
        du_lieu = b.getvalue()
        with self.khoa_dem:  # nhieu anh duoc xin cung luc
            self.nang += len(du_lieu) - len(self.dem.pop(ma, b""))
            self.dem[ma] = du_lieu
            while self.nang > BO_NHO and len(self.dem) > 1:
                self.nang -= len(self.dem.popitem(last=False)[1])
        return du_lieu

    def xoa_dem(self):
        """Nap bo anh khac."""
        with self.khoa_dem:
            self.lan += 1
            self.dem.clear()
            self.nang = 0


P = Phien()
API = {"dau": P.dau, "bia-album": P.bia_album, "grid": P.grid, "cap-nhat": P.cap_nhat_tool, "cai-dat": P.cai_dat, "ai-noi": P.ai_noi, "kho": P.kho, "chon-thu-muc": P.chon_thu_muc, "loc": P.loc, "anh": P.anh, "dan": P.dan, "bo-cuc": P.bo_cuc,
       "doi-khung": P.doi_khung, "mau": P.mau, "mau-toi": P.mau_toi, "xem-chu": P.xem_chu, "sua-trang": P.sua_trang, "luu": P.luu, "mo-du-an": P.mo_du_an, "chon-file": P.chon_file, "gan-day": P.gan_day, "sua-danh-sach": P.sua_danh_sach, "doi-ten": P.doi_ten, "chon-sp": P.chon_sp, "bo-sp": P.bo_sp,
       "lich-su": P.lich_su, "quay-lai": P.quay_lai, "doi-anh": P.doi_anh, "cat-tay": P.cat_tay, "den": P.den, "tach": P.bat_tach, "ghi-buoc": P.ghi_buoc, "hoan-tac": P.hoan_tac, "goi-y-thay": P.goi_y_thay, "goi-y-cau": P.goi_y_cau, "chuyen-tab": P.chuyen_tab, "xuat": P.xuat, "mo-ket-qua": P.mo_ket_qua, "dung": P.dung_lai, "chup": P.chup, "so-lieu": P.so_lieu, "gop-y": P.gop_y, "mo-gop-y": P.mo_gop_y, "tien-do": P.tien_do}


class May(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def tra(self, ma, kieu, du_lieu, nho=False):
        self.send_response(ma)
        self.send_header("Content-Type", kieu)
        self.send_header("Content-Length", str(len(du_lieu)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(du_lieu)

    def dung_nha(self):
        """Chi nhan yeu cau tu chinh cua so nay."""
        return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

    def do_GET(self):
        u = urlparse(self.path)
        hoi = parse_qs(u.query)
        khoa, v = hoi.get("k", [""])[0], hoi.get("v", [""])[0]
        if not self.dung_nha() or not secrets.compare_digest(khoa, KHOA):
            return self.tra(403, "text/plain", b"")
        if u.path == "/":
            return self.tra(200, "text/html; charset=utf-8", TRANG.read_text(encoding="utf-8").replace("__HUONG_DAN__", (TAP / "huong_dan.html").read_text(encoding="utf-8")).replace("__KHOA__", KHOA).replace("__NGU__", viec.NGU).replace("__LOGO__", json.dumps(ngay_le.logo(P.cd["logo_le"]))).encode())
        try:
            _, loai, i = u.path.split("/")
            if loai in KHO_HINH:
                p = {p.name: p for duoi in ("webp", "ttf") for p in KHO_HINH[loai].glob(f"*.{duoi}")}[i]
                return self.tra(200, "font/ttf" if p.suffix == ".ttf" else "image/webp", p.read_bytes())
            if loai == "thu-kieu":
                return self.tra(200, "image/jpeg", P.hinh_thu(int(i), json.loads(v)), True)
            if loai == "nen" and hoa.hop_le(v):
                ra = BytesIO()
                hoa.hinh_nho(v).save(ra, "JPEG", quality=88)
                return self.tra(200, "image/jpeg", ra.getvalue(), True)
            if loai == "grid":
                return self.tra(200, "image/jpeg", P.hinh_grid(int(i), v), True)
            if loai == "vo":
                return self.tra(200, "image/jpeg", P.hinh_vo(int(i), v), True)
            self.tra(200, "image/jpeg", P.hinh({"thu": "thu", "to": "to", "xem": "xem"}[loai], int(i), v), True)
        except (ValueError, KeyError, IndexError, TypeError, OSError, AttributeError, viec.Loi):
            self.tra(404, "text/plain", b"")

    def do_POST(self):
        if not self.dung_nha() or not secrets.compare_digest(self.headers.get("X-Khoa", ""), KHOA):
            return self.tra(403, "text/plain", b"")
        ham = API.get(self.path[len("/api/"):])
        if not ham:
            return self.tra(404, "text/plain", b"")
        d = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        try:
            kq, ma = ham(d) or {}, 200
        except viec.Loi as e:
            kq, ma = {"loi": str(e)}, 400
        except Exception as e:
            traceback.print_exc()
            kq, ma = {"loi": L("Unexpected error", "Lỗi không mong muốn") + f": {type(e).__name__}: {e}"}, 500
        self.tra(ma, "application/json", json.dumps(kq, ensure_ascii=False).encode())


class MayChu(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, *a):
        """Cuon nhanh thi cua so huy tai anh giua chung: khong phai loi."""
        if not isinstance(sys.exc_info()[1], ConnectionError):
            super().handle_error(*a)


def logo_dock():
    """Doi bieu tuong tren Dock theo ngay le. Chi doi luc app dang chay, bieu tuong trong Finder giu nguyen."""
    if sys.platform != "darwin" or not P.cua_so:
        return
    try:
        from AppKit import NSApplication, NSImage
        from Foundation import NSData
        from PIL import Image
        from PyObjCTools import AppHelper
        b = BytesIO()
        Image.open(ngay_le.DAY / f"{ngay_le.logo(P.cd['logo_le'])['ma']}-dock.webp").save(b, "PNG")
        d = b.getvalue()
        AppHelper.callAfter(lambda: NSApplication.sharedApplication().setApplicationIconImage_(NSImage.alloc().initWithData_(NSData.dataWithBytes_length_(d, len(d)))))
    except Exception:  # khong doi duoc bieu tuong thi app van chay binh thuong
        traceback.print_exc()


def nhan_mo_file():
    """Bam dup file .tfp trong Finder thi mo ngay trong cua so nay."""
    try:
        import objc
        from webview.platforms.cocoa import BrowserView

        def application_openFile_(self, app, ten):
            P.mo_ngay = str(ten)  # app vua bat: giao dien tu lay khi len xong
            if P.da_len:  # dang chay: bao cho giao dien. Phai o luong khac vi evaluate_js doi luong chinh
                threading.Thread(target=lambda: P.cua_so.evaluate_js(f"moDuAn({json.dumps(str(ten))})"), daemon=True).start()
            return True
        objc.classAddMethods(BrowserView.AppDelegate, [objc.selector(application_openFile_, selector=b"application:openFile:", signature=b"Z@:@@")])
    except Exception:  # thieu tinh nang nay thi van mo duoc bang nut trong tool
        traceback.print_exc()


def mo(file_save=""):
    P.mo_ngay = str(file_save)
    may = MayChu(("127.0.0.1", 0), May)
    threading.Thread(target=may.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{may.server_port}/?k={KHOA}"
    try:
        import webview
        P.cua_so = webview.create_window("Twofold", url, width=1360, height=880, min_size=(1000, 640), background_color="#121214")  # cung mau man hinh khoi dong, khoi chop trang
        P.cua_so.events.closing += P.luu_khi_dong
        if sys.platform == "darwin":
            nhan_mo_file()
            logo_dock()
        webview.start()
    except Exception:  # khong mo duoc cua so rieng thi dung trinh duyet
        traceback.print_exc()
        P.cua_so = None
        webbrowser.open(url)
        print(L(f"Opening in your browser. If nothing appears, open this address in Safari:\n{url}\nKeep this window open. Press Control-C to quit.",
                f"Đang mở trong trình duyệt. Nếu không thấy, mở địa chỉ này trong Safari:\n{url}\nGiữ cửa sổ này mở. Bấm Control-C để thoát."))
        try:
            threading.Event().wait()
        except KeyboardInterrupt:
            pass
    P.dung = True  # dong cua so thi bo viec dang chay
