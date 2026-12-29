"""Chon khung cho tung nhom anh, tim vi tri cat giu mat nguoi, roi xuat file."""
import json
import math
import threading
from collections import Counter, OrderedDict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageCms, ImageFilter, ImageOps

import chu
import chu_them
import hinh
import hoa
import lop
import tach
from canh import TAB, lech_canh, lech_tong
from viec import SO_ANH_TB, L, Loi
from phan_tich import SRGB, SRGB_ICC, mo_anh

DPI = 300
F_KHUNG = Path(__file__).resolve().parent / "khung/khung.json"


def mm(v):
    return round(v / 25.4 * DPI)


def nap_khung(loai, kho, cd):
    """Doi khung.json thanh toa do pixel. kho: album {w, h} mot trang theo cm; social {w, h, tren, duoi, phai} theo px."""
    if loai == "album":
        pw, ph = mm(kho["w"] * 10), mm(kho["h"] * 10)
        bl, le, khe, nep = mm(cd["bleed_mm"]), mm(cd["le_mm"]), mm(cd["khe_mm"]), mm(cd["gay_mm"])
    else:
        pw, ph = kho["w"], kho["h"]
        bl, le, khe, nep = 0, round(0.03 * pw), round(0.01 * pw), round(0.02 * pw)
    if cd["sat_mep"]:
        le = 0
    tren, duoi, phai_app = kho.get("tren", 0), kho.get("duoi", 0), kho.get("phai", 0)
    cao = ph - tren - duoi
    ds = []
    for k in json.loads(F_KHUNG.read_text(encoding="utf-8"))["khung"]:
        if k["loai"].replace("_", "-") != loai:
            continue
        n, luoi = k["trang"], k["kieu"] == "luoi"
        W, H = pw * n + 2 * bl, ph + 2 * bl
        qua_gay = any(o["o"][0] < 1 < o["o"][0] + o["o"][2] for o in k["o"])
        if loai == "album" and cd["tung_trang"] and qua_gay:  # in tung trang roi thi khong de anh vat qua gay
            continue
        cac_o = []
        for o in k["o"]:
            x, y, w, h = o["o"]
            x2, y2 = x + w, y + h
            trai, dinh, phai, day = x < .001, y < .001, x2 > n - .001, y2 > .999
            if o.get("tran") or k.get("tran") or (cd["sat_mep"] and luoi):  # tran het phan bleed
                nua = khe / 2 if luoi else 0
                hop = [0 if trai else bl + x * pw + nua, 0 if dinh else bl + y * ph + nua,
                       W if phai else bl + x2 * pw - nua, H if day else bl + y2 * ph - nua]
            elif luoi:
                gay = lambda v: loai == "album" and not qua_gay and abs(v - 1) < .001
                hop = [bl + x * pw + (le if trai or gay(x) else khe / 2), bl + tren + y * cao + (le if dinh else khe / 2),
                       bl + x2 * pw - (le if phai or gay(x2) else khe / 2), bl + tren + y2 * cao - (le if day else khe / 2)]
            else:
                hop = [bl + x * pw, bl + tren + y * cao, bl + x2 * pw, bl + tren + y2 * cao]
            hop = [round(v) for v in hop]
            v, c = round(o.get("vien", 0) * pw), round(o.get("chan", 0) * pw)
            a = [hop[0] + v, hop[1] + v, hop[2] - v, hop[3] - max(v, c)]
            cac_o.append({"hop": hop, "anh": a, "vien": v, "xoay": o.get("xoay", 0), "bong": o.get("bong", 0),
                          "tl": (a[2] - a[0]) / (a[3] - a[1]), "dt": (a[2] - a[0]) * (a[3] - a[1])})
        mep = [(bl + i * pw - nep, 0, bl + i * pw + nep, H) for i in range(1, n)]
        if phai_app:  # cot nut bam cua app
            mep += [((i + 1) * pw - phai_app, 0, (i + 1) * pw, H) for i in range(n)]
        _tranh(cac_o, mep, W, W * H / n)
        ds.append({"id": k["id"], "ten": k["ten"], "goc": k["ten"].split(" (lật")[0], "n": k["so_anh"], "trang": n,
                   "W": W, "H": H, "o": cac_o, "mep": mep, "khe": khe, "vung": (bl, tren, duoi, loai == "album"), "bong": any(o["bong"] for o in cac_o)})
    return ds


def _theo(o, q):
    """hop cua o q nhin theo truc cua o o. Hai o nghieng cung goc thi xoay ve ngang roi moi so, khong thi giu nguyen."""
    if not o.get("xoay") or o["xoay"] != q["xoay"]:
        return q["hop"]
    a, b, g = o["hop"], q["hop"], math.radians(o["xoay"])
    x, y = (b[0] + b[2] - a[0] - a[2]) / 2, (b[1] + b[3] - a[1] - a[3]) / 2
    x, y = x * math.cos(g) - y * math.sin(g) + (a[0] + a[2]) / 2, x * math.sin(g) + y * math.cos(g) + (a[1] + a[3]) / 2
    w, h = (b[2] - b[0]) / 2, (b[3] - b[1]) / 2
    return [x - w, y - h, x + w, y + h]


def _thoi(o, trang):
    """Phan o nghieng thoi ra ngoai trang, theo truc cua o: cac manh nho cua luoi 10 x 10."""
    a, g = o["hop"], math.radians(o["xoay"])
    tx, ty, w, h = (a[0] + a[2]) / 2, (a[1] + a[3]) / 2, (a[2] - a[0]) / 10, (a[3] - a[1]) / 10
    kq = []
    for i in range(10):
        for j in range(10):
            goc = [(a[0] + (i + u) * w - tx, a[1] + (j + v) * h - ty) for u in (0, 1) for v in (0, 1)]
            goc = [(tx + x * math.cos(g) + y * math.sin(g), ty - x * math.sin(g) + y * math.cos(g)) for x, y in goc]
            if not all(trang[0] <= x <= trang[2] and trang[1] <= y <= trang[3] for x, y in goc):
                kq.append([a[0] + i * w, a[1] + j * h, a[0] + (i + 1) * w, a[1] + (j + 1) * h])
    return kq


def _tranh(cac_o, mep, W, trang=math.inf):
    """Mat khong duoc roi vao gay, mep slide hoac duoi anh khac. vao: huong nhin vao trong trang, 0 la o nam giua.
    nen: o lam nen, co anh khac nam tron ben tren. co: dien tich o so voi mot trang (trang la dien tich mot trang)."""
    for i, o in enumerate(cac_o):
        o["tranh"] = mep + [_theo(o, q) for q in cac_o[i + 1:]]
        lech = (o["hop"][0] + o["hop"][2]) / 2 / W - .5
        o["vao"] = 0 if abs(lech) < .08 else -1 if lech > 0 else 1
        h = o["hop"]
        o["co"] = o["dt"] / trang
        o["nen"] = any(h[0] <= q["hop"][0] and h[1] <= q["hop"][1] and q["hop"][2] <= h[2] and q["hop"][3] <= h[3] for q in cac_o[i + 1:])


def giu_nen(k, cu):
    """Khung k thay cho khung cu tren cung mot trang: nen rieng va chu nguoi dung tu them di theo."""
    return {**k, **{m: cu[m] for m in ("nen", "them") if cu.get(m)}}


# ---------- lop: anh, chu cua mau va chu tu them nam truoc sau tren mot trang ----------
def dinh_mau(k):
    """So anh dau tien nam co dinh duoi cung: anh cua trang chong lop, hoac anh nen nam duoi to giay cua mau."""
    c = k.get("chu")
    if not c or not k["o"]:
        return 0
    if chu.lop(k):
        return 1
    return max((i for i, o in enumerate(k["o"], 1) if o.get("lot")), default=0) if any(h.get("tren") for h in chu.KIEU[c["k"]][2][c["l"]]) else 0


def thu_tu(k):
    """Cac lop tu duoi len: "a<so o>" la anh, "m<truong>" la chu cua mau, "t<so>" la chu tu them. Lop chua duoc sap tay thi anh duoi cung theo so o, roi chu cua mau."""
    dinh, co_z, ds = dinh_mau(k), any("z" in o for o in k["o"]), []
    cuoi = max((o["z"] for o in k["o"] if "z" in o), default=0)
    for i, o in enumerate(k["o"]):
        ds.append(((0, 0) if i < dinh else (1, o.get("z", cuoi if co_z else i - 1000)), f"a{i}"))
    c = k.get("chu")
    if c:
        bo, z, lop = c.get("bo", ()), c.get("z", {}), chu.lop(k)
        ds += [((0, 1) if lop else (1, z.get(m, 1000 + i)), f"m{m}") for i, (m, _, _) in enumerate(chu.cac_truong(c["k"], c["l"])) if m not in bo]
    ds += [((1, t["z"]), t["id"]) for t in k.get("them", ())]
    return [m for _, m in sorted(ds, key=lambda x: x[0])]


def xep_lop(k, ds):
    """Dat thu tu lop theo ds, tu duoi len. Lop dinh voi mau thi o yen duoi cung."""
    cu = thu_tu(k)
    if sorted(ds) != sorted(cu):
        raise Loi(L("The layers have changed. Try again.", "Các lớp vừa thay đổi. Hãy thử lại."))
    z = {m: i for i, m in enumerate(ds)}
    qs = [dict(q, z=z[f"a{i}"]) for i, q in enumerate(ta_o(k))]
    c = k.get("chu")
    return dict(khung_rieng(k, qs, c and dict(c, z={m[1:]: i for m, i in z.items() if m[0] == "m"})), **({"them": [dict(t, z=z[t["id"]]) for t in k["them"]]} if k.get("them") else {}))


def tren_cung(k):
    """So thu tu cho mot lop moi nam tren moi lop."""
    c = k.get("chu")
    return 1 + max([-1, *(o["z"] for o in k["o"] if "z" in o), *(t["z"] for t in k.get("them", ())), *((c.get("z", {}).get(m, 1000 + i) for i, (m, _, _) in enumerate(chu.cac_truong(c["k"], c["l"]))) if c else ())])


# ---------- khung nguoi dung tu sua ----------
TU = "custom"  # ma cua khung nguoi dung tu sua. Hinh dang luu bang ti le, xem ta_o


def _ngoai(h, dang):
    """Phan le co dinh cua hinh dang, px. Khong tinh vao do day vien."""
    return hinh.NGOAI.get(dang, 0) * min(h[2] - h[0], h[3] - h[1])


def _le_phim(h, dang):
    """Le cua khung phim: hai mep co lo phim rong hon, hai dau chi co vach giua hai khung."""
    dai, ngang = (h[3] - h[1], h[2] - h[0]) if dang == "phimd" else (h[2] - h[0], h[3] - h[1])
    dau, lo = min(round(.022 * ngang), dai // 6), round(.185 * ngang)
    return [lo, dau, lo, dau] if dang == "phimd" else [dau, lo, dau, lo]


def ta_o(k):
    """Hinh dang cac o theo ti le trang: h = hop, v = vien trai tren phai duoi, x = goc xoay, b = do bong, m = mau vien neu khac trang,
    d = hinh dang (hinh.LE), r = 1 khi vien cua hinh dang do nguoi dung tu dat, n = anh nen nam duoi giay (chu.A, lot), e = kieu den trang san co cua o, z = thu tu lop, a = dang an, k = dang khoa."""
    W, H = k["W"], k["H"]
    return [{"h": [round(o["hop"][0] / W, 5), round(o["hop"][1] / H, 5), round(o["hop"][2] / W, 5), round(o["hop"][3] / H, 5)],
             "v": [round((abs(o["anh"][i] - o["hop"][i]) - (_ngoai(o["hop"], o["dang"]) if o.get("rieng") else 0)) / W, 5) for i in range(4)], "x": o["xoay"], "b": o["bong"], **({"m": o["mau"]} if o.get("mau") else {}), **({"d": o["dang"]} if o.get("dang") else {}), **({"r": 1} if o.get("rieng") else {}), **({"n": o["lot"]} if o.get("lot") else {}), **({"e": o["den"]} if o.get("den") else {}), **{a: o[b] for a, b in (("z", "z"), ("a", "an"), ("k", "khoa")) if b in o}} for o in k["o"]]


def khung_rieng(goc, qs, trang_chu=None):
    """Khung tu hinh dang qs, tren trang cung co voi khung goc. Chu cua khung goc (hoac trang_chu) di theo, xem chu.py."""
    W, H, cac_o = goc["W"], goc["H"], []
    for q in qs:
        h = [round(q["h"][0] * W), round(q["h"][1] * H), round(q["h"][2] * W), round(q["h"][3] * H)]
        d = q.get("d", "")
        v = _le_phim(h, d) if d in hinh.PHIM else [round(x * min(h[2] - h[0], h[3] - h[1])) for x in hinh.CUNG[d]] if d in hinh.CUNG else [round(hinh.LE[d] * min(h[2] - h[0], h[3] - h[1]))] * 4 if d and not q.get("r") else [round(x * W + _ngoai(h, d)) for x in q["v"]]
        a = [h[0] + v[0], h[1] + v[1], h[2] - v[2], h[3] - v[3]]
        if a[2] - a[0] < 8 or a[3] - a[1] < 8:
            raise Loi(L("The frame is too small.", "Khung quá nhỏ."))
        cac_o.append({"hop": h, "anh": a, "vien": min(v) if any(v) else 0, "xoay": q["x"], "bong": q["b"], "mau": q.get("m", ""), "dang": d, "rieng": q.get("r", 0), "lot": q.get("n", 0), "den": q.get("e", ""), "tl": (a[2] - a[0]) / (a[3] - a[1]), "dt": (a[2] - a[0]) * (a[3] - a[1]), **{b: q[a_] for a_, b in (("z", "z"), ("a", "an"), ("k", "khoa")) if a_ in q}})
    k = {**{c: goc[c] for c in ("trang", "W", "H", "mep", "khe", "vung")}, "id": TU, "ten": TU, "goc": TU, "n": len(cac_o), "o": cac_o, "bong": any(o["bong"] for o in cac_o), **{m: goc[m] for m in ("nen", "them", "truoc") if goc.get(m)}}
    if trang_chu or goc.get("chu"):
        k["chu"] = trang_chu or goc["chu"]
    lop = [cac_o[int(m[1:])] for m in thu_tu(k) if m[0] == "a"]
    _tranh([o for o in lop if o.get("an")] + [o for o in lop if not o.get("an")], goc["mep"], W, W * H / goc["trang"])  # anh dang an khong che ai
    if k.get("chu"):
        cho, giay = chu.vung_chu(k), chu.vung_giay(k)
        for o in cac_o:
            o["nen"] = o["nen"] or o["lot"] in (1, 2, 3)
            o["tranh"] = o["tranh"] + cho + (giay if o["lot"] else []) + (_thoi(o, chu.mep_giay(k)) if o["xoay"] else [])
    return k


def khung_chu(nen, trang_chu):
    """Trang chu moi tren trang cung co voi khung nen."""
    return khung_rieng(nen, chu.o_anh(nen, trang_chu["k"], trang_chu["l"]), trang_chu)


def doi_co(k, nen):
    """Khung tu sua k tren co trang moi (doi kho, le, bleed). Trang chu con du o thi dat lai tu dau, vi vung an toan cung doi."""
    if k.get("chu") and (k["W"], k["H"], k["vung"]) != (nen["W"], nen["H"], nen["vung"]):
        moi = khung_chu(nen, k["chu"])
        if moi["n"] == k["n"]:
            return giu_nen(moi, k)
    return giu_nen(khung_rieng(nen, ta_o(k), k.get("chu")), k)


def khung_nen(k, ds):
    """Mot khung bat ky cung so trang trong bo khung ds: lay co trang, gay, khe cua kho dang dung."""
    return next((q for q in ds if q["trang"] == k["trang"]), None)


def chia_o(k, s, ngang):
    """Chia o s lam hai, o moi nam ngay sau. ngang: hai o canh nhau; khong thi tren duoi."""
    qs = ta_o(k)
    dang = k["o"][s].get("dang", "")
    noi = dang in hinh.PHIM and (dang != "phimd") == ngang  # hai khung phim noi nhau thi lien mot dai
    h, khe = qs[s]["h"], 0 if noi else k["khe"] / (k["W"] if ngang else k["H"])
    i = 0 if ngang else 1
    giua = (h[i] + h[i + 2]) / 2
    a, b = list(h), list(h)
    a[i + 2], b[i] = giua - khe / 2, giua + khe / 2
    qs[s:s + 1] = [dict(qs[s], h=a), dict(qs[s], h=b, **({"d": "phim"} if dang == "phimdo" else {}))]
    return khung_rieng(k, qs)


def dat_vien(k, cac_s, day, pola, mau):
    """Dat vien cho cac o cac_s. day: ti le be ngang mot trang, 0 la khong vien. pola: canh duoi day gap ba. O nho thi vien tu mong lai de con cho cho anh."""
    qs = ta_o(k)
    for s in (s for s in cac_s if k["o"][s].get("dang") not in hinh.PHIM):
        x0, y0, x1, y1 = k["o"][s]["hop"]
        dang, canh = k["o"][s].get("dang", ""), min(x1 - x0, y1 - y0)
        v = round(min(day * k["W"] / k["trang"], .2 * canh)) / k["W"]
        qs[s] = {**qs[s], "v": [v, v, v, 3 * v if pola and dang not in hinh.VIEN_DEU else v], "m": "" if mau.lower() == "#ffffff" else mau, "r": int(bool(dang))}
    return khung_rieng(k, qs)


def vien_o(k, o):
    """Vien cua o de hien trong bang: [do day theo be ngang mot trang, Polaroid, mau]."""
    if o.get("dang") in hinh.PHIM:
        return [0, False, "#ffffff"]
    ngoai = _ngoai(o["hop"], o.get("dang", ""))
    v, day = max(0, o["vien"] - ngoai), 0 if o.get("dang") in hinh.CUNG else o["hop"][3] - o["anh"][3] - ngoai
    return [v / k["W"] * k["trang"], day > 1.5 * v + 1, o.get("mau") or not o.get("rieng") and hinh.MAU.get(o.get("dang")) or "#ffffff"]


def kieu_o(k, o):
    """Kieu cua o de chep sang o khac: vien la None khi dung le giay san co cua hinh dang."""
    dang = o.get("dang", "")
    return {"dang": dang, "vien": None if dang and not o.get("rieng") else vien_o(k, o), "bong": o["bong"]}


def _hinh_moi(k, s, q, dang, bong):
    """O q doi sang hinh dang moi, vien mac dinh. Hinh co ti le rieng (tron, instax...) thi thu cho vua ti le do. Chi mong mau trang chi thay duoc tren anh khac, nam tren nen giay thi dung mau vang."""
    h = q["h"]
    if dang in hinh.TI_LE:
        x0, y0, x1, y1 = k["o"][s]["hop"]
        rong = min(x1 - x0, (y1 - y0) * hinh.TI_LE[dang])
        a, b = rong / 2 / k["W"], rong / hinh.TI_LE[dang] / 2 / k["H"]
        x, y = (h[0] + h[2]) / 2, (h[1] + h[3]) / 2
        h = [round(v, 5) for v in (x - a, y - b, x + a, y + b)]
    return {"h": h, "x": q["x"], "v": [0] * 4, "b": bong, "d": dang, **({"m": hinh.VANG} if dang == "chi" and loai_o(k)[s] == "chinh" else {}), **{c: q[c] for c in "nezak" if c in q}}


def dat_kieu(k, kieu):
    """Dat kieu (nhu kieu_o) cho cac o: kieu = {so o: kieu}. Vi tri va goc xoay giu nguyen."""
    qs = ta_o(k)
    for s, m in kieu.items():
        qs[s] = _hinh_moi(k, s, qs[s], m["dang"], m["bong"])
    k = khung_rieng(k, qs)
    for s, m in kieu.items():
        if m["vien"]:
            k = dat_vien(k, [s], *m["vien"])
    return k


# Phong cach cho ca du an. Vien trang nao cung co bong, khong thi chim vao nen trang. chinh: anh nen va anh xep canh nhau; nho: anh nam de len anh khac hoac dat nghieng. den: kieu den trang cua tung loai
_KHONG = {"dang": "", "vien": [0, False, "#ffffff"], "bong": 0, "den": ""}
PHONG = [{"id": m, "ten": en, "vi": vi, "chinh": {**_KHONG, **chinh}, "nho": {**_KHONG, **nho}} for m, en, vi, chinh, nho in (
    ("tron", "Plain", "Để trơn", {}, {}),
    ("toi-gian", "Clean", "Tối giản", {"vien": [.01, False, "#ffffff"], "bong": 1}, {"vien": [.01, False, "#ffffff"], "bong": 1}),
    ("tap-chi", "Magazine", "Tạp chí", {"den": "dam"}, {"vien": [.006, False, "#ffffff"], "den": "dam"}),
    ("co-dien", "Classic", "Cổ điển", {"den": "mem"}, {"dang": "bau", "vien": [.01, False, "#ffffff"], "den": "mem"}),
    ("album-xua", "Old Album", "Album xưa", {"dang": "goc", "vien": None, "bong": 1, "den": "am"}, {"dang": "goc", "vien": None, "bong": 1, "den": "am"}),
    ("polaroid", "Polaroid", "Polaroid", {"vien": [.018, True, "#ffffff"], "bong": 1}, {"vien": [.018, True, "#ffffff"], "bong": 1}),
    ("so-tay", "Scrapbook", "Sổ tay", {"dang": "xe", "vien": None, "bong": 1}, {"dang": "xe", "vien": None, "bong": 1}))]


def loai_o(k):
    """Tung o la "nho" (de len o ve truoc, hoac dat nghieng) hay "chinh"."""
    hop, lop = [o["hop"] for o in k["o"]], [int(m[1:]) for m in thu_tu(k) if m[0] == "a"]
    dt = lambda h: (h[2] - h[0]) * (h[3] - h[1])
    return ["nho" if o["xoay"] or any(_giao(h, hop[j]) > .03 * dt(h) for j in lop[:lop.index(i)]) else "chinh" for i, (o, h) in enumerate(zip(k["o"], hop))]


def phong_cua(k, nhom=None, den=None):
    """Phong cach ma moi khung cua trang dang theo, None neu trang da duoc chinh rieng. Khong co nhom thi bo qua den trang."""
    gan = lambda a, b: (a is None) == (b is None) and (a is None or abs(a[0] - b[0]) < .002 and (a[0] < .002 or bool(a[1]) == bool(b[1]) and a[2].lower() == b[2].lower()))
    kieu = [(l, kieu_o(k, o), den_o(a, o, den) if a else None) for l, o, a in zip(loai_o(k), k["o"], nhom or [None] * k["n"])]
    return next((q for q in PHONG if kieu and all(m["dang"] == q[l]["dang"] and m["bong"] == q[l]["bong"] and d in (None, q[l]["den"]) and gan(m["vien"], q[l]["vien"]) for l, m, d in kieu)), None)


def mau_cua(k, ds):
    """Mau bo cuc ma cac khung cua trang con nam dung cho, ke ca khi da doi vien hay hinh khung. None neu nguoi dung da keo khung."""
    ti = lambda q: [[o["hop"][i] / (q["H"] if i % 2 else q["W"]) for i in range(4)] + [o["xoay"] / 90] for o in q["o"]]
    if k["id"] != TU:
        return next((q for q in ds if q["id"] == k["id"]), None)
    nay = ti(k)
    return next((q for q in ds if q["n"] == k["n"] and q["trang"] == k["trang"] and k["n"] and all(abs(a - b) < .002 for x, y in zip(nay, ti(q)) for a, b in zip(x, y))), None)


def giu_kieu(moi, cu):
    """Doi bo cuc thi khung moi mang theo vien, hinh khung, bong cua khung cu: anh chinh theo anh chinh, anh nho theo anh nho. Khung cu de tron thi mau moi giu ve rieng cua no."""
    if cu.get("chu") or not cu["o"] or not moi["o"]:
        return moi
    bo, theo, kieu = phong_cua(cu), {}, {}
    for l, o in zip(loai_o(cu), cu["o"]):
        theo.setdefault(l, kieu_o(cu, o))
    for s, l in enumerate(loai_o(moi)):
        m = bo[l] if bo else theo.get(l) or theo.get("chinh" if l == "nho" else "nho")
        if m["dang"] or m["vien"][0] > .002:
            kieu[s] = m
    return dat_kieu(moi, kieu) if kieu else moi


def mot_o(k, s):
    """Trang chi con khung s, de ve rieng khung do."""
    q = {m: v for m, v in ta_o(k)[s].items() if m not in "za"}
    return khung_rieng({m: v for m, v in k.items() if m not in ("chu", "them", "truoc")}, [q])


def doi_dang(k, s, dang):
    """Doi hinh dang o s: rong la chu nhat."""
    qs = ta_o(k)
    qs[s] = _hinh_moi(k, s, qs[s], dang, int(dang in hinh.CO_BONG))
    return khung_rieng(k, qs)


def bo_o(k, s):
    """Bo o s, cac o ke ben gian ra lap cho trong. Khong co canh nao khop thi de trong cho do."""
    qs = ta_o(k)
    h = qs.pop(s)["h"]
    if not qs:
        return None
    sai = .004
    for i in (0, 1):  # 0: lap theo chieu ngang, 1: chieu doc
        j, tl = 1 - i, 1.0
        gan = 2.2 * k["khe"] / (k["W"] if i == 0 else k["H"]) + sai
        for ke, mep in ((i + 2, i), (i, i + 2)):  # o ben trai (tren) gian sang phai (xuong), roi nguoc lai
            kem = [q for q in qs if not q["x"] and abs(q["h"][ke] - h[mep]) <= gan and q["h"][j] >= h[j] - sai and q["h"][j + 2] <= h[j + 2] + sai]
            if not kem:
                continue
            kem.sort(key=lambda q: q["h"][j])
            lien = all(b["h"][j] - a["h"][j + 2] <= 2.2 * k["khe"] / min(k["W"], k["H"]) + sai for a, b in zip(kem, kem[1:]))
            if lien and abs(kem[0]["h"][j] - h[j]) <= sai and abs(kem[-1]["h"][j + 2] - h[j + 2]) <= sai * tl:
                for q in kem:
                    q["h"][ke] = h[ke]
                return khung_rieng(k, qs)
    return khung_rieng(k, qs)


def doi_so(k, nhom, ds, them=None, bot=None):
    """Them mot anh hoac bo o so bot. Khung mau thi lay mau hop nhat cho so anh moi, giu thu tu doc; khung tu sua, hoac khong co mau, thi chia hoac bo o."""
    if them is not None:
        vua = (k["id"] != TU or not nhom) and khung_vua(k, doc_anh(k, nhom) + [them], ds)
        if vua and vua[0]["trang"] == k["trang"]:
            return vua
        s = max(range(k["n"]), key=lambda i: k["o"][i]["dt"])
        h = k["o"][s]["hop"]
        return chia_o(k, s, h[2] - h[0] > h[3] - h[1]), nhom[:s + 1] + [them] + nhom[s + 1:]
    theo = [a for a in doc_anh(k, nhom) if a is not nhom[bot]]
    vua = k["id"] != TU and khung_vua(k, theo, ds)
    if vua and vua[0]["trang"] == k["trang"]:
        return vua
    return bo_o(k, bot), nhom[:bot] + nhom[bot + 1:]


def con_lai(k, nhom, giu, ds):
    """Bo cuc sau khi mot so anh khong con dung. giu(anh) -> bool. None neu khong con anh nao."""
    con = [a for a in doc_anh(k, nhom) if a and giu(a)]
    if not con:
        return (khung_rieng(k, []), []) if k.get("chu") or k.get("them") else None
    if k["id"] == TU:
        for i in reversed(range(len(nhom))):
            if not (nhom[i] and giu(nhom[i])):
                k, nhom = bo_o(k, i), nhom[:i] + nhom[i + 1:]
        return k, nhom
    return khung_vua(k, con, ds)


def cac_mau(k, ds):
    """Cac khung mau cung so anh, cung so trang voi khung k; khung lat ra giong het nhau chi giu mot."""
    hinh = lambda q: tuple((*q["o"][i]["hop"], q["o"][i]["xoay"]) for i in _thu_tu_doc(q))
    return list({hinh(q): q for q in reversed(ds) if q["n"] == k["n"] and q["trang"] == k["trang"]}.values())[::-1]


def _giao(a, b):
    return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))


PHONG_TOI_DA = 4  # nguoi dung phong anh trong khung toi da bay nhieu lan


def cat_anh(a, o, tay=None):
    """Tra ve (chi phi, hop cat 0-1, so mat bi pham, he so phong to). tay = (tam ngang, tam doc, do phong) neu nguoi dung tu chinh vung cat."""
    tl = a["tl"] / o["tl"]
    cw, ch = min(1, 1 / tl), min(1, tl)
    if tay:
        z = min(PHONG_TOI_DA, max(1, tay[2]))
        cw, ch = cw / z, ch / z
    mat = [m["hop"] for m in a["mat"]] + a.get("dau", [])
    nang = [(m[2] - m[0]) * (m[3] - m[1]) for m in mat]
    if mat:
        tx = sum(n * (m[0] + m[2]) / 2 for n, m in zip(nang, mat)) / sum(nang)
        ty = sum(n * (m[1] + m[3]) / 2 for n, m in zip(nang, mat)) / sum(nang)
    else:
        tx, ty = a["tam"] or (0.5, 0.5)
    x0, y0, x1, y1 = o["anh"]
    tot = None
    for t in ([i / 20 for i in range(21)] if mat and not tay else [None]):
        if tay:
            cx, cy = min(max(tay[0] - cw / 2, 0), 1 - cw), min(max(tay[1] - ch / 2, 0), 1 - ch)
        elif t is None:
            cx, cy = min(max(tx - cw / 2, 0), 1 - cw), min(max(ty - ch * .45, 0), 1 - ch)
        else:
            cx, cy = t * (1 - cw), t * (1 - ch)
        phat, pham = 0.3 * (abs(cx + cw / 2 - tx) + abs(cy + ch * .42 - ty)), 0
        hut = 0
        for m, n in zip(mat, nang):
            dx, dy = (m[2] - m[0]) * .12, (m[3] - m[1]) * .2
            f = (max(0, m[0] - dx), max(0, m[1] - dy), min(1, m[2] + dx), min(1, m[3] + dy))
            px = (x0 + (f[0] - cx) / cw * (x1 - x0), y0 + (f[1] - cy) / ch * (y1 - y0),
                  x0 + (f[2] - cx) / cw * (x1 - x0), y0 + (f[3] - cy) / ch * (y1 - y0))
            if _giao(f, (cx, cy, cx + cw, cy + ch)) < (f[2] - f[0]) * (f[3] - f[1]) * .97 or any(_giao(px, q) > 0 for q in o["tranh"]) or hinh.lot(o.get("dang"), o["anh"], px):
                pham += n > .4 * max(nang)
                hut += 1.5 * n
            # khoang tho: nua be ngang mat o hai ben va nua chieu cao phia tren, tru khi anh goc von da sat
            rx, ry = (m[2] - m[0]) * .5, (m[3] - m[1]) * .5
            thieu = max(0, cx - max(0, m[0] - rx), min(1, m[2] + rx) - cx - cw) / rx + max(0, cy - max(0, m[1] - ry)) / ry
            hut += .8 * n * min(1, thieu)
        phat += hut / (sum(nang) or 1)
        if tot is None or phat < tot[0]:
            tot = (phat, (cx, cy, cx + cw, cy + ch), pham)
    mat_di = 1 - min(tl, 1 / tl)
    phong = (x1 - x0) / (a["w"] * cw)
    return tot[0] + mat_di + 2 * max(0, mat_di - .25) + .3 * max(0, min(phong, 3) - 1), tot[1], tot[2], phong


QUAY = .1  # mui lech tu 10% be ngang mat tro len moi coi la quay sang ben


def nhin_ra(a, o):
    """1 neu nguoi trong anh quay mat ra mep ngoai cua trang. Mat to tinh nhieu hon, hai nguoi nhin nhau thi bu tru."""
    nang = [(m["hop"][2] - m["hop"][0]) * (m["hop"][3] - m["hop"][1]) for m in a["mat"]]
    huong = sum(n * m["huong"] for n, m in zip(nang, a["mat"])) / (sum(nang) or 1)
    return int(abs(huong) >= QUAY and huong * o["vao"] < 0)


LON, RAT_LON = .5, 1.2  # dien tich o so voi mot trang
BOI_CANH = .2  # mat to nhat khong qua 20% chieu cao anh thi con thay boi canh xung quanh


def co_nguoi(a):
    """Co mat, hoac co nguoi quay lung hay cui mat. Anh khong co nguoi la anh decor."""
    return bool(a["mat"] or a.get("dau"))


def lech_co(a, o):
    """Khung rat lon hop voi anh co nguoi va thay boi canh. Anh decor hop voi khung nho, hoac lam nen."""
    if o["nen"]:
        return 0
    if not co_nguoi(a):
        return .4 * (o["co"] >= LON)
    return .3 * (o["co"] >= RAT_LON and max((m["hop"][3] - m["hop"][1] for m in a["mat"]), default=0) > BOI_CANH)


def gan(nhom, khung):
    """Ghep anh voi o cung dang (ngang, vuong, doc); cung dang thi anh diem cao vao o lon, uu tien anh co nguoi."""
    bac = lambda tl: round(math.log(tl) * 4)
    a = sorted(nhom, key=lambda a: (bac(a["tl"]), a["diem"] + (.5 if a["mat"] else 0)))
    o = sorted(khung["o"], key=lambda o: (bac(o["tl"]), o["dt"]))
    dang = [bac(x["tl"]) for x in a]
    for d in set(dang):  # cac anh cung dang chia nhau mot cum o: o lon nhat trong cum danh cho anh dung cuoi
        i = dang.index(d)
        j = i + dang.count(d)
        o[i:j] = sorted(o[i:j], key=lambda o: o["dt"])
        for x in range(i, j):  # hai o cung dang, gan bang nhau thi doi cho neu nho vay nguoi trong anh nhin vao trang
            for y in range(x + 1, j):
                if (bac(o[x]["tl"]) == bac(o[y]["tl"]) and o[x]["dt"] > .85 * o[y]["dt"]
                        and nhin_ra(a[x], o[y]) + nhin_ra(a[y], o[x]) < nhin_ra(a[x], o[x]) + nhin_ra(a[y], o[y])):
                    o[x], o[y] = o[y], o[x]
    for i, q in enumerate(o):  # anh nam duoi anh khac nen la anh decor: doi sang anh khong co mat nguoi, dang gan voi o nhat
        decor = [j for j, x in enumerate(a) if not co_nguoi(x) and not o[j].get("nen")]
        if q.get("nen") and co_nguoi(a[i]) and decor:
            j = min(decor, key=lambda j: abs(math.log(a[j]["tl"] / q["tl"])))
            a[i], a[j] = a[j], a[i]
    lech = lambda x, q: abs(math.log(x["tl"] / q["tl"]))
    for i in sorted(range(len(o)), key=lambda i: -o[i]["dt"]):  # khung lon truoc: doi voi anh hop hon, mien la hai o khong bi cat them nhieu
        doi = [j for j in range(len(o)) if not o[i]["nen"] and not o[j]["nen"] and o[j]["dt"] < o[i]["dt"]
               and lech_co(a[j], o[i]) + lech_co(a[i], o[j]) < lech_co(a[i], o[i]) + lech_co(a[j], o[j])
               and max(lech(a[j], o[i]) - lech(a[i], o[i]), lech(a[i], o[j]) - lech(a[j], o[j])) < .3]
        if doi:
            j = min(doi, key=lambda j: (lech_co(a[j], o[i]), lech(a[j], o[i])))
            if cat_anh(a[j], o[i])[2] + cat_anh(a[i], o[j])[2] <= cat_anh(a[i], o[i])[2] + cat_anh(a[j], o[j])[2]:  # khong doi neu vi vay ma cat vao mat
                a[i], a[j] = a[j], a[i]
    return list(zip(a, o))


def dat(nhom, k):
    """Tu xep nhom anh vao khung. Tra ve anh theo dung thu tu cac o; tu day nguoi dung doi cho tung o."""
    cap = {id(o): a for a, o in gan(nhom, k)}
    return [cap[id(o)] for o in k["o"]]


def rai_ngang(anh):
    """Trong tung luc chup lien nhau (nghi khong qua 5 phut), rai deu anh ngang giua anh doc de bai dang co ca hai."""
    kq, luc = [], []
    for a in anh:
        if not luc or a["doan"] != luc[-1][-1]["doan"] or (a["gio"] and luc[-1][-1]["gio"] and a["gio"] - luc[-1][-1]["gio"] > 300):
            luc.append([])
        luc[-1].append(a)
    for v in luc:
        vi_tri = lambda n: [(i + .5) / n for i in range(n)]
        ngang, doc = [a for a in v if a["tl"] > 1.15], [a for a in v if a["tl"] <= 1.15]
        moc = list(zip(vi_tri(len(ngang)) + vi_tri(len(doc)), ngang + doc))
        kq += [a for _, a in sorted(moc, key=lambda m: m[0])]
    return kq


TU_XEP = 9  # khung nhieu anh hon chi dung khi nguoi dung tu chon, vi tu xep thi anh nho va an het anh cua trang khac


def xep(anh, ds, loai):
    """Quy hoach dong: chia chuoi anh thanh tung bo cuc, giu thu tu chup, tong chi phi nho nhat."""
    if loai == "bai-dang":
        anh = rai_ngang(anh)
    theo_n, nho = {}, {}
    for k in ds:
        theo_n.setdefault(k["n"], []).append(k)
    tot = [(0, [])] + [None] * len(anh)
    for i in range(1, len(anh) + 1):
        for n, khungs in theo_n.items():
            if n > min(i, TU_XEP) or tot[i - n] is None:
                continue
            truoc, duong = tot[i - n]
            truoc += lech_canh(anh[i - n:i]) + lech_tong(anh[i - n:i])  # tranh ghep anh khac khong gian, khac luc, khac tong mau
            nguoi = any(co_nguoi(a) for a in anh[i - n:i])
            dem, gan_day = Counter(k["goc"] for k, _ in duong), [k["goc"] for k, _ in duong[-4:]]
            for k in khungs:
                muc = SO_ANH_TB[loai] * (k["trang"] if loai == "carousel" else 1)
                c = truoc + .12 * (n - muc) ** 2 / muc + (.25 if k["bong"] else 0) + .06 * dem[k["goc"]] + (.8 if k["goc"] in gan_day else 0)
                for a, o in gan(anh[i - n:i], k):
                    if tot[i] and c >= tot[i][0]:
                        break
                    ma = (a["ten"], id(o))
                    if ma not in nho:
                        nho[ma] = cat_anh(a, o)[0] + .35 * nhin_ra(a, o) + (.5 if o["nen"] and co_nguoi(a) else 0) + lech_co(a, o)
                    c += nho[ma] + (.4 if o["nen"] and not nguoi else 0)  # nen decor chi hop khi co nguoi ben tren
                if tot[i] is None or c < tot[i][0]:
                    tot[i] = (c, duong + [(k, (i - n, i))])
    return [(k, dat(anh[s:e], k)) for k, (s, e) in tot[-1][1]]


def _thu_tu_doc(k):
    """So thu tu cac o theo cach mat doc: tung trang, tu tren xuong, tu trai qua."""
    w = k["W"] / k["trang"]
    con = sorted(range(k["n"]), key=lambda i: (int(sum(k["o"][i]["hop"][::2]) / 2 // w), k["o"][i]["hop"][1]))
    hang = []
    for i in con:
        o = k["o"][i]["hop"]
        t = int((o[0] + o[2]) / 2 // w)
        if not hang or t != hang[-1][0] or o[1] > hang[-1][1] + .1 * k["H"]:
            hang.append((t, o[1], []))
        hang[-1][2].append(i)
    return [i for _, _, h in hang for i in sorted(h, key=lambda i: k["o"][i]["hop"][0])]


def doc_anh(k, nhom):
    """Anh cua bo cuc theo thu tu doc. Doi khung thi thu tu nay giu nguyen."""
    return [nhom[i] for i in _thu_tu_doc(k)]


def _dat_doc(theo, k):
    """Anh thu nhat vao o thu nhat, va cu the. Chi cat lai cho vua, khong xao cho."""
    nhom = [None] * k["n"]
    for a, i in zip(theo, _thu_tu_doc(k)):
        nhom[i] = a
    return nhom


def _hop(theo, k):
    return sum(cat_anh(a, o)[0] for a, o in zip(_dat_doc(theo, k), k["o"]))


def khung_khac(k, nhom, ds, buoc=1):
    """Khung mau ke tiep (buoc = 1) hoac truoc do (-1) cho dung nhom anh nay, giu thu tu anh. Khung hop voi thu tu do nhat dung truoc."""
    theo = doc_anh(k, nhom)
    xep_hang = sorted(cac_mau(k, ds), key=lambda q: _hop(theo, q))
    if not xep_hang:
        return k, nhom
    hinh = lambda q: [o["hop"] for o in q["o"]]
    vi_tri = next((i for i, q in enumerate(xep_hang) if q["id"] == k["id"] or hinh(q) == hinh(k)), -1 if buoc > 0 else 0)
    moi = xep_hang[(vi_tri + buoc) % len(xep_hang)]
    return giu_nen(moi, k), _dat_doc(theo, moi)


def khung_vua(k, theo, ds):
    """Khung hop nhat cho so anh con lai (da bot anh, hoac khung cu khong dung duoc nua). None neu khong co khung nao."""
    ung = [q for q in ds if q["n"] == len(theo)]
    ung = [q for q in ung if q["trang"] == k["trang"]] or ung
    if not ung:
        return None
    moi = min(ung, key=lambda q: _hop(theo, q))
    return giu_nen(moi, k), _dat_doc(theo, moi)


def thu_nho(k, canh):
    """Ban nho cua khung de xem truoc cho nhanh."""
    t = min(1, canh / max(k["W"], k["H"]))
    nho = lambda hop: [round(v * t) for v in hop]
    o = [dict(o, hop=nho(o["hop"]), anh=nho(o["anh"]), tranh=[nho(q) for q in o["tranh"]], vien=max(1, round(o["vien"] * t)) if o["vien"] else 0) for o in k["o"]]
    return dict(k, W=round(k["W"] * t), H=round(k["H"] * t), o=o, vung=(*(v * t for v in k["vung"][:3]), k["vung"][3]))


def canh_bao(k, nhom, loai, cat={}):
    """Nhung cho nen xem lai cua mot bo cuc: [(o thu may, ly do)]. cat: {ten anh: vung cat nguoi dung tu chinh}."""
    kq = []
    if nhom and chu.lop(k):
        if tach.tach(nhom[0], chi_nho=True) is None:
            kq.append((0, L("the background could not be cut out on this Mac", "không tách nền được trên máy này")))
        elif che := lop.bi_che(k, nhom[0], cat_anh(nhom[0], k["o"][0], cat.get(nhom[0]["ten"]))[1]):
            kq.append((0, L(f"hidden behind the person: {' '.join(che)}", f"chữ bị người che gần hết: {' '.join(che)}")))
    mat = {"album": L("a face is cropped, covered or too close to the fold", "khuôn mặt bị cắt, bị che hoặc sát đường gấp"),
           "carousel": L("a face is cropped, covered or too close to a slide edge", "khuôn mặt bị cắt, bị che hoặc sát mép slide")}.get(loai, L("a face is cropped or covered", "khuôn mặt bị cắt hoặc bị che"))
    for i, (a, o) in enumerate(zip(nhom, k["o"])):
        if o.get("an"):
            continue
        _, _, pham, phong = cat_anh(a, o, cat.get(a["ten"]))
        if pham:
            kq.append((i, mat))
        if loai == "album" and phong > 1.5:
            kq.append((i, L(f"a little small, may print blurry ({DPI / phong:.0f} ppi)", f"hình hơi nhỏ, in ra có thể bị mờ ({DPI / phong:.0f} ppi)")))
        elif loai != "album" and phong > 1.2:
            kq.append((i, L(f"a little small, may look blurry ({phong:.1f}x)", f"hình hơi nhỏ, có thể bị mờ (phóng {phong:.1f} lần)")))
    return kq


def den_o(a, o, den):
    """Kieu den trang cua anh a trong o: nguoi dung chon ("" la mau), khong thi theo o."""
    return den.get(a["ten"], o.get("den", ""))


_nho, _khoa_nho = OrderedDict(), threading.Lock()  # anh da mo o co nho, giu lai de ve hinh xem thu cho nhanh. Chi trong bo nho


def _mo_nho(path, can):
    if max(can) > 900:
        return mo_anh(path, can)
    ma = path, path.stat().st_mtime_ns
    with _khoa_nho:
        im = _nho.pop(ma, None)
    if im is None:
        im = mo_anh(path, (900, 900))
        im.thumbnail((1200, 1200))
    with _khoa_nho:
        _nho[ma] = im
        while len(_nho) > 32:
            _nho.popitem(last=False)
    return im


def _nap_o(viec, chong=False):
    """chong: tra them nguoi da tach (RGBA) cho trang chong lop."""
    a, o, tay, den, hat, nhap = (*viec, False)[:6]  # bia va grid khong co nhap
    c = cat_anh(a, o, tay)[1]
    x0, y0, x1, y1 = o["anh"]
    im = (_mo_nho if nhap else mo_anh)(a["path"], (round((x1 - x0) / (c[2] - c[0])), round((y1 - y0) / (c[3] - c[1]))))
    w, h = im.size
    im = im.resize((x1 - x0, y1 - y0), Image.Resampling.LANCZOS, box=(c[0] * w, c[1] * h, c[2] * w, c[3] * h))
    t = tach.tach(a) if chong or den == "nen" else None
    nguoi = t and tach.nguoi(im, t, c)
    if den == "nen":  # nguoi giu mau, nen den trang. Khong tach duoc thi de nguyen mau
        im = Image.composite(im, hinh.den_trang(im, "mem", hat), t.cat(c, im.size)[0]) if t else im
    elif den:
        im = hinh.den_trang(im, den, hat)
        if nguoi:
            mau = hinh.den_trang(nguoi.convert("RGB"), den, hat)
            mau.putalpha(nguoi.getchannel("A"))
            nguoi = mau
    if o.get("lot") == 2:
        im = im.filter(ImageFilter.GaussianBlur(im.width / 130)).point(lambda v: v // 2)
    elif o.get("lot") == 3:
        im = im.point(lambda v: v * 3 // 5)
    return (im, nguoi) if chong else im


def ve(khung, nhom, nen, cat={}, den={}, nhap=False):
    """nen: nen chung cua du an, trang co khung["nen"] thi dung nen rieng (cung cach ghi, xem hoa.py). den: {ten anh: kieu den trang}, xem hinh.DEN. nhap: ban xem truoc, hien chu mau o truong chua go."""
    to = hoa.nen_trang(khung.get("nen") or nen, khung["W"], khung["H"], khung["trang"])
    goc = None
    if khung.get("chu"):
        chu.ve_nen(to, khung)
        goc = to.copy() if khung["chu"]["l"] == "k6" else None  # trang chua co anh, de khoet chu
    viec = [(a, o, cat.get(a["ten"]), den_o(a, o, den), khung["H"] / 1350, nhap) for a, o in zip(nhom, khung["o"])]
    chong = bool(nhom and chu.lop(khung))
    if chong:  # anh dau tien nam trong cac lop chu, anh khac ve nhu thuong
        im, nguoi = _nap_o(viec[0], True)
        lop.ve(to, khung, im, nguoi, nhap)
    lot = max((i for i, o in enumerate(khung["o"][:len(nhom)], 1) if o.get("lot")), default=0)  # giay nam ngay tren anh nen cuoi cung
    lop_ve = [m for m in thu_tu(khung) if not (m[0] == "a" and (int(m[1:]) >= len(nhom) or khung["o"][int(m[1:])].get("an") or chong and m == "a0"))]
    cac_anh, them = [int(m[1:]) for m in lop_ve if m[0] == "a"], {t["id"]: t for t in khung.get("them", ())}
    cho_lot, chua, cho_chu = {i for i in cac_anh if i < lot}, bool(khung.get("chu")), set()

    def giay():  # to giay cua mau nam ngay tren cac anh nen
        nonlocal chua
        if chua and not cho_lot:
            chua = False
            chu.ve_nen(to, khung, True, goc, nhap)

    def chu_mau():  # cac truong lien nhau ve chung mot luot
        if cho_chu:
            chu.ve_chu(to, khung, nhap, set(cho_chu))
            cho_chu.clear()
    with ThreadPoolExecutor(4) as p:
        im_anh = p.map(_nap_o, [viec[i] for i in cac_anh])
        for m in lop_ve:
            giay()
            if m[0] == "m":
                if not chong:
                    cho_chu.add(m[1:])
                continue
            chu_mau()
            if m[0] == "t":
                chu_them.ve(to, khung, them[m], nhap)
                continue
            i = int(m[1:])
            _dan_anh(to, khung, khung["o"][i], next(im_anh), i)
            cho_lot.discard(i)
        giay()
        chu_mau()
    if khung.get("chu") and not chong:
        chu._ve_so(to, khung)
    return to


def _dan_anh(to, khung, o, im, i):
    """Dan anh im da cat vua o len trang, kem vien, hinh khung, goc xoay va bong."""
    x0, y0, x1, y1 = o["hop"]
    if not (o["vien"] or o["xoay"] or o["bong"] or o.get("dang")):
        to.paste(im, (x0, y0))
        return
    cho = (o["anh"][0] - x0, o["anh"][1] - y0)
    if o.get("dang"):
        the = hinh.the_anh(im, o["dang"], x1 - x0, y1 - y0, cho, i, o.get("mau") or ("#ffffff" if o.get("rieng") else ""))
    else:
        the = Image.new("RGBA", (x1 - x0, y1 - y0), o.get("mau") or "white")
        the.paste(im, cho)
    if o["xoay"]:
        the = ImageOps.expand(the, 2)  # vien trong suot de canh nghieng khong bi rang cua
    the = the.rotate(o["xoay"], Image.Resampling.BICUBIC, expand=True)
    px, py = (x0 + x1 - the.width) // 2, (y0 + y1 - the.height) // 2
    if o["bong"]:
        r = max(4, khung["H"] // 110)
        mo = Image.new("L", (the.width + 6 * r, the.height + 6 * r), 0)
        mo.paste(the.getchannel("A").point(lambda v: v * 80 // 255), (3 * r, 3 * r))
        to.paste((40, 35, 30), (px - 3 * r, py - 3 * r + r // 2), mo.filter(ImageFilter.GaussianBlur(r)))
    to.paste(the, (px, py), the)


def _luu(im, path, dpi, icc=""):
    """Mac dinh sRGB. Co icc thi doi sang CMYK theo dung profile cua xuong in."""
    nhung = SRGB_ICC
    if icc:
        dich = ImageCms.ImageCmsProfile(icc)
        im = ImageCms.profileToProfile(im, SRGB, dich, renderingIntent=ImageCms.Intent.RELATIVE_COLORIMETRIC, outputMode="CMYK",
                                       flags=ImageCms.Flags.BLACKPOINTCOMPENSATION)
        nhung = dich.tobytes()
    im.save(path, "JPEG", quality=95, subsampling=0, icc_profile=nhung, dpi=(dpi, dpi))


def xuat(trang, loai, ra, cd, bao=lambda i, n: None, cat={}, den={}):
    """Ghi file vao thu muc ra. Tra ve (cac dong bao cao, so cho can kiem tra)."""
    dong, can_xem, bai, slide = [], 0, 1, 0
    for i, (k, nhom, tab) in enumerate(trang, 1):
        im, ma = ve(k, nhom, cd["nen"], cat, den), TAB[tab].lower()
        if loai == "carousel":
            if slide and (slide + k["trang"] > cd["max_slide"] or tab != trang[i - 2][2]):  # moi tab mot carousel rieng
                bai, slide = bai + 1, 0
            tm = ra / f"carousel_{bai:02}_{ma}"
            tm.mkdir(exist_ok=True)
            w = k["W"] // k["trang"]
            for s in range(k["trang"]):
                _luu(im.crop((s * w, 0, (s + 1) * w, k["H"])), tm / f"slide_{slide + s + 1:02}.jpg", 72)
            ten = f"carousel_{bai:02}_{ma} slide {slide + 1}-{slide + k['trang']}"
            slide += k["trang"]
        elif loai == "album":
            if cd["tung_trang"]:
                ten, nua = f"page_{2 * i - 1:03}, page_{2 * i:03}", im.width // 2
                _luu(im.crop((0, 0, nua, im.height)), ra / f"page_{2 * i - 1:03}.jpg", DPI, cd["icc"])
                _luu(im.crop((nua, 0, im.width, im.height)), ra / f"page_{2 * i:03}.jpg", DPI, cd["icc"])
            else:
                ten = f"spread_{i:02}.jpg"
                _luu(im, ra / ten, DPI, cd["icc"])
        else:
            ten = f"post_{i:02}_{ma}.jpg"
            _luu(im, ra / ten, 72)
        dong.append(f"{ten} | {TAB[tab]} | {L(*(chu.LOAI_LOP[k['chu']['l']] if k['chu']['k'] == 'lop' else chu.KIEU[k['chu']['k']][0])) if k.get('chu') else k['id']}: " + ", ".join(a["ten"] for a in nhom))
        loi = [f"{nhom[i]['ten']}: {ly_do}" for i, ly_do in canh_bao(k, nhom, loai, cat)]
        if k.get("chu"):
            loi += [L(f"{t} is empty and was left out", f"{t} còn trống nên không in ra") for t in chu.con_mau(k["chu"])]
        loi += [L("an empty text layer was left out", "một lớp chữ còn trống nên không in ra") for t in k.get("them", ()) if not t.get("an") and not t.get("s", "").strip()]
        if an := sum(bool(o.get("an")) for o in k["o"]) + sum(bool(t.get("an")) for t in k.get("them", ())) + len(k.get("chu", {}).get("an", ())):
            loi.append(L(f"{an} hidden layer(s) were left out", f"{an} lớp đang ẩn nên không in ra"))
        dong += [f"   CHECK: {l}" for l in loi]
        can_xem += len(loi)
        bao(i, len(trang))
    return dong, can_xem
