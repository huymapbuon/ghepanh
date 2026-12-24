"""Hieu noi dung anh bang mo hinh nho chay tren may (TinyCLIP): chia anh vao cac tab, goi y, do hai anh co cung boi canh khong."""
import base64
import re
import unicodedata
from pathlib import Path

import numpy as np
import onnxruntime as ort
from PIL import Image

TAB = {"decor": "Decor", "backdrop": "Backdrop", "lam-le": "Ceremony", "cuoi-tiec": "Party"}  # ten tieng Anh khong dau, dung ca cho ten thu muc
TEN_VI = {"decor": "Trang trí", "backdrop": "Backdrop", "lam-le": "Lễ cưới", "cuoi-tiec": "Tiệc"}
MA = list(TAB)
F_MODEL = Path(__file__).resolve().parent / "models"
THIEN_LE, DOI, SANG_CUOI = .7, 1, 3  # san khau toi nao mo hinh cung thien ve le, tru bot; doi tab hoac sang cuoi tiec phai co bang chung hon cac muc nay
GIONG = 0.85  # do tren anh tiec that: cung canh thuong tu 0.8 tro len, khac canh 0.5-0.7
_may = None


def nap():
    """Nap mo hinh mot lan, truoc khi chay nhieu luong."""
    global _may
    if _may is None:
        cd = ort.SessionOptions()
        cd.intra_op_num_threads, cd.log_severity_level = 1, 3
        _may = ort.InferenceSession(str(F_MODEL / "canh.onnx"), cd, providers=["CPUExecutionProvider"])
    return _may


def vec(im):
    """512 so mo ta noi dung anh. Ep vuong thay vi cat giua, de giu ca khung canh hai ben."""
    x = np.asarray(im.resize((224, 224), Image.Resampling.BICUBIC), np.float32) / 255
    x = (x - np.float32([.48145466, .4578275, .40821073])) / np.float32([.26862954, .26130258, .27577711])
    f = nap().run(None, {"x": x.transpose(2, 0, 1)[None]})[0][0]
    return base64.b64encode(np.round(f / np.abs(f).max() * 127).astype(np.int8).tobytes()).decode()


def giai_vec(s):
    f = np.frombuffer(base64.b64decode(s), np.int8).astype(np.float32)
    return f / np.linalg.norm(f)


def tab_tu_thu_muc(cac_ten):
    """Nguoi dung da tu chia vao thu muc con Decor, Backdrop, Lam le, Cuoi tiec thi theo do. Chi nhan ten khop han, tranh nham ten rieng."""
    for ten in cac_ten:
        s = unicodedata.normalize("NFD", ten.lower())
        s = re.sub(r"[^a-z]+", " ", "".join(c for c in s if not unicodedata.combining(c))).strip()
        for ma, mau in (("decor", "decor|trang tri"), ("backdrop", "(chup )?backdrop"), ("lam-le", "(luc )?lam le"), ("cuoi-tiec", "cuoi tiec")):
            if re.fullmatch(mau, s):
                return ma
    return None


def phan_tab(anh, tay):
    """Gan a['tab'] cho moi anh. tay: {duong dan: tab} nguoi dung da tu chon. anh phai theo thu tu chup."""
    mau = np.load(F_MODEL / "tab.npy")  # cot dau la so tab, con lai la cau tieng Anh mo ta tab do, tinh san thanh vector
    V = np.stack([a["v"] for a in anh])
    S = 50 * np.stack([np.sort(V @ mau[mau[:, 0] == t, 1:].T, 1)[:, -2:].mean(1) for t in range(len(MA))], 1)  # hai cau khop nhat
    S[:, MA.index("lam-le")] -= THIEN_LE
    lp = S - np.log(np.exp(S - S.max(1, keepdims=True)).sum(1, keepdims=True)) - S.max(1, keepdims=True)
    chuoi = [0]  # anh chup lien nhau, cung canh thi vao mot chuoi va di chung mot tab
    for i in range(1, len(anh)):
        a, b = anh[i - 1]["gio"], anh[i]["gio"]
        lien = V[i] @ V[i - 1] > .8 and (not (a and b) or b - a < 180)
        chuoi.append(chuoi[-1] + (not lien))
    chuoi = np.array(chuoi)
    muot = np.stack([lp[chuoi == c].mean(0) for c in range(chuoi[-1] + 1)])[chuoi]
    tay_so = [MA.index(tay[str(a["path"])]) if tay.get(str(a["path"])) in TAB else None for a in anh]
    # di doc theo thu tu chup, tim chuoi backdrop / le / cuoi tiec hop nhat: it doi qua lai, da sang cuoi tiec thi khong quay lai
    khop = np.maximum(muot[:, 1:] - muot[:, 1:].max(1, keepdims=True), -1.5)
    khop[muot.argmax(1) == 0] = 0  # do trang tri chup luc nao cung duoc
    for i, t in enumerate(tay_so):
        if t is not None:
            khop[i] = 0 if t == 0 else np.where(np.arange(3) == t - 1, 0, -20)
    doi, diem, lui = np.array([[0, -DOI, -SANG_CUOI], [-DOI, 0, -SANG_CUOI], [-99, -99, 0]]), np.array([0, 0, -SANG_CUOI]), []
    for k in khop:
        M = diem[:, None] + doi
        lui.append(M.argmax(0))
        diem = M.max(0) + k
    chang = [int(diem.argmax())]
    for m in lui[:0:-1]:
        chang.append(int(m[chang[-1]]))
    chang.reverse()
    for i, a in enumerate(anh):
        q, hang = np.exp(muot[i]), np.argsort(-muot[i])
        t = 0 if hang[0] == 0 else chang[i] + 1
        nghi = next(int(h) for h in hang if h != t)
        a["tab"], a["tab_tay"], a["canh"] = MA[t], tay_so[i] is not None, int(chuoi[i])
        a["nghi"] = MA[nghi] if q[nghi] > .8 * q[t] else None  # noi dung nghieng ve tab khac, hoac hai tab ngang ngua
        if a["tab_tay"]:
            a["tab"], a["nghi"] = MA[tay_so[i]], None


def goi_y(anh):
    """[(tab goi y, co phai vi giong anh nguoi dung da tu chuyen)] hoac None cho tung anh."""
    mau = [a for a in anh if a["tab_tay"]]
    M = np.stack([a["v"] for a in mau]) if mau else None
    kq = []
    for a in anh:
        g = (a["nghi"], False) if a["nghi"] and a["nghi"] != a["tab"] else None
        if mau and not a["tab_tay"]:
            s = M @ a["v"]
            j = int(s.argmax())
            if s[j] >= GIONG:
                g = (mau[j]["tab"], True) if mau[j]["tab"] != a["tab"] else None
        kq.append(g)
    return kq


def lech_canh(nhom):
    """0 la cung khong gian, cung luc. Cang lon cang khong nen nam chung mot bo cuc."""
    n = len(nhom)
    if n == 1:
        return .3  # chi de anh dung mot minh khi khong hop voi anh nao
    V = np.stack([a["v"] for a in nhom])
    giong = (float((V @ V.T).sum()) - n) / (n * (n - 1))
    gio = [a["gio"] for a in nhom]
    cach = max(gio) - min(gio) if all(gio) and nhom[0]["tab"] != "decor" else 0  # do trang tri thi chup luc nao cung duoc
    return .9 * min(1, max(0, (GIONG - giong) / .3)) + .5 * min(1, cach / 1200)


def lech_tong(nhom):
    """0 la cung tong mau. Tinh khi chenh sang toi hoac am lanh thay ro, va khi tron anh den trang voi anh mau."""
    mau = [a for a in nhom if not a["den_trang"]]
    rong = lambda ds: max(ds) - min(ds) if ds else 0
    return (.5 * min(1, max(0, rong([a["sang"] for a in nhom]) - 20) / 40) + .3 * min(1, max(0, rong([a["am"] for a in mau]) - 6) / 15)
            + .6 * (0 < len(mau) < len(nhom)))


def xep_thay(o, con_lai, bo_cuc, tab):
    """Xep cac anh chua dung theo do hop de thay anh o trong bo cuc: cung canh, cung tab, cung chieu, dep, nhieu sao."""
    ban = [a["v"] for a in bo_cuc if a is not o] or [o["v"]]
    tam = np.mean(ban, 0)
    diem = lambda a: 2 * float(a["v"] @ tam) + .3 * (a["tab"] == tab) + .1 * ((a["tl"] > 1) == (o["tl"] > 1)) + .08 * a["diem"] + .018 * a["tang"]
    return sorted(con_lai, key=lambda a: -diem(a))
