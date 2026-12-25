"""Trang chong lop: nen anh, chu, roi nguoi da tach nam tren chu. Mau nam o chu.KIEU["lop"], mat na o tach.py."""
import cv2
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

import chu
import tach


def _trang(k):
    return [round(v) for v in chu._giay(k)[1]]


# ---------- cho dat anh ----------
def dat(k, a, t):
    """Dat anh a de dinh dau nguoi dung cho cua mau va chan anh cham day trang. Tra ve (o theo ti le trang, vung cat [tam ngang, tam doc, do phong])."""
    n, h = _trang(k), chu.lop(k)
    W, H, day = n[2] - n[0], n[3] - n[1], h["hinh"] == "day"
    w, cao, (x0, y0, x1, _) = a["w"], a["h"], t.hop
    trai, phai = x0 < .015, x1 > .985  # nguoi bi mep anh cat: mep do phai trung mep trang, khong duoc lo giua trang
    s = (1 - h["dau"]) * H / (cao * max(.05, 1 - y0))
    if not day:
        s = min(s, .92 * W / ((x1 - x0) * w))
    if day or trai and phai:
        s = max(s, W / w)
    x = W / 2 - (x0 + x1) / 2 * w * s
    if day or trai:
        x = min(x, 0)
    if day or phai:
        x = max(x, W - w * s)
    y = max(h["dau"] * H - y0 * cao * s, H - cao * s)  # phai phong lon hon thi cat bot chan, khong cat dau
    o = (max(0, x), max(0, y), min(W, x + w * s), H)  # phan anh nam trong trang
    cw, ch = (o[2] - o[0]) / (w * s), (o[3] - o[1]) / (cao * s)
    cat = [((o[0] + o[2]) / 2 - x) / (w * s), ((o[1] + o[3]) / 2 - y) / (cao * s), min(1 / cw, 1 / ch)]
    return [round(v, 5) for v in ((n[0] + o[0]) / k["W"], (n[1] + o[1]) / k["H"], (n[0] + o[2]) / k["W"], (n[1] + o[3]) / k["H"])], [round(v, 4) for v in cat]


# ---------- noi nen ----------
def _noi_trai(p, them, day):
    """Keo dai mep trai cua p them bay nhieu px: gian dai mep day px roi them lai hat, hoa vao anh that."""
    h, dai = p.shape[0], them + day
    mep = p[:, :day].astype(np.float32)
    mo = cv2.GaussianBlur(mep, (0, 0), max(1, h / 250))
    t = 4 if min(h, dai) > 400 else 1  # phan gian dai rat min, tinh o co nho
    ra = cv2.resize(cv2.resize(mo, (max(2, dai // t), h // t), interpolation=cv2.INTER_AREA if t > 1 else cv2.INTER_LINEAR), (dai, h), interpolation=cv2.INTER_CUBIC)
    lech = min(12., float((mep - cv2.GaussianBlur(mep, (0, 0), 2)).std()))
    hat = cv2.GaussianBlur(np.random.default_rng(3).normal(0, 1, (h, dai)).astype(np.float32), (0, 0), 1.1)
    ra += (hat / hat.std() * lech * .65)[..., None]
    v = np.linspace(0, 1, day, dtype=np.float32)[None, :, None]
    ra[:, them:] = ra[:, them:] * (1 - v) + mep * v
    return np.concatenate([ra.clip(0, 255).astype(np.uint8), p[:, day:]], 1)


def noi_nen(im, hop, W, H, nguoi):
    """Anh im dat o hop tren trang W x H, cho trong quanh anh lap bang nen keo dai. nguoi: khung bao nguoi trong im, px, de khong keo dai phai nguoi."""
    p = np.asarray(im)
    ho = [hop[0], hop[1], W - hop[2], H - hop[3]]
    cach = [nguoi[0], nguoi[1], im.width - nguoi[2], im.height - nguoi[3]]
    for i, quay in ((0, 0), (2, 2), (1, 1), (3, 3)):  # hai ben truoc, roi tren va duoi
        if ho[i] > 0:
            q = np.rot90(p, quay)
            day = int(max(2, min(.08 * W, .8 * cach[i], q.shape[1])))
            p = np.rot90(_noi_trai(np.ascontiguousarray(q), ho[i], day), -quay)
    return Image.fromarray(np.ascontiguousarray(p))


# ---------- chu ----------
def _chu(k, n, truoc, nhap, net=0):
    """[(khoi, lop L cua khoi chu, co trang)]. Chu mau thi mo mot nua. net > 0: chi ve duong vien."""
    theo = {}
    for d in chu._dong_chu(k, nhap):
        if d[0].get("truoc", False) == truoc:
            theo.setdefault(d[0]["truong"], []).append(d)
    kq = []
    for ds in theo.values():
        h, l = ds[0][0], Image.new("L", (n[2] - n[0], n[3] - n[1]))
        d = ImageDraw.Draw(l)
        for vien in ([net, 0] if net else [0]):
            for _, manh, _, y, co, _, _ in ds:
                for c, x in manh:
                    d.text((x - n[0], y - n[1]), c, font=chu._font(h["font"], co), fill=0 if net and not vien else 255, anchor="ls", stroke_width=vien)
        b = l.getbbox()
        if b and h.get("keo"):  # keo cao cho day o chu
            _, y0, _, y1 = (round(v) for v in chu._hop(k, h["x"], h["y"], h["w"], h["h"]))
            cao = min(y1 - y0, round(2.6 * (b[3] - b[1])))
            moi = Image.new("L", l.size)
            moi.paste(l.crop(b).resize((b[2] - b[0], cao), Image.Resampling.LANCZOS), (b[0], y0 - n[1]))
            l = moi
        if ds[0][5]:
            l = l.point(lambda v: v // 2)
        kq.append((h, l))
    return kq


# ---------- ve ----------
SANG = 150


def _sang(nen, khoi):
    """Do sang trung binh cua nen ngay duoi chu."""
    can = sum((np.asarray(l.resize((64, 64)), np.float32) for _, l in khoi), np.zeros((64, 64), np.float32)) + .01
    return float(np.average(np.asarray(nen.convert("L").resize((64, 64))), weights=can))


def _hinh(ma, hop, W, H):
    x0, y0, x1, y1 = (round(v / 100 * c) for v, c in zip(hop, (W, H, W, H)))
    m = Image.new("L", (W, H))
    if ma == "hop":
        ImageDraw.Draw(m).rectangle((x0, y0, x1 - 1, y1 - 1), fill=255)
    elif ma == "mo":  # mo rong thi ve o 1/4 cho nhanh
        m = Image.new("L", (W // 4 + 1, H // 4 + 1))
        ImageDraw.Draw(m).rounded_rectangle((x0 / 4, y0 / 4, x1 / 4, y1 / 4), W / 16, fill=255)
        m = m.filter(ImageFilter.GaussianBlur(.032 * W / 4)).resize((W, H), Image.Resampling.BICUBIC)
    return m


def ve(to, k, im, nguoi, nhap):
    """Ve trang chong lop len to. im: anh da cat vua o dau tien. nguoi: nguoi da tach (RGBA) cung co voi im, None neu may nay khong tach duoc."""
    n, h = _trang(k), chu.lop(k)
    W, H = n[2] - n[0], n[3] - n[1]
    o = k["o"][0]["anh"]
    hop = (o[0] - n[0], o[1] - n[1], o[2] - n[0], o[3] - n[1])
    ma = h["hinh"] if nguoi else "day"  # khong tach duoc: giu nguyen anh, chu nam tren anh
    trang = Image.new("RGB", (W, H), chu.KIEU["lop"][1])
    sau = _chu(k, n, False, nhap)
    mat, sang = None, 0
    if ma:
        bao = nguoi.getchannel("A").point(lambda v: 255 * (v > 127)).getbbox() if nguoi else None
        nen = noi_nen(im, hop, W, H, bao or (0, 0, im.width, im.height)) if tuple(hop) != (0, 0, W, H) else im.copy()
        nen = nen.crop((-min(0, hop[0]), -min(0, hop[1]), -min(0, hop[0]) + W, -min(0, hop[1]) + H)) if nen.size != (W, H) else nen
        sang = _sang(nen, sau) if h["hinh"] else 0
        if sang < SANG:
            for q, l in sau:
                if q["mau"] == chu.KEM_AM and l.getbbox():
                    chu._lam_toi(nen, l.getbbox(), .05 * W)
        if ma == "day":
            trang = nen
        else:
            mat = _hinh(ma, h["hop"], W, H)
            trang.paste(nen, (0, 0), mat)
    lop_nguoi = Image.new("L", (W, H))
    if nguoi:
        lop_nguoi.paste(nguoi.getchannel("A"), hop[:2])
    for q, l in sau:
        mau = q["mau"]
        if q.get("tan"):  # chan chu tan dan vao nen, khong doi mau
            y = np.arange(H) / H
            l = ImageChops.multiply(l, Image.fromarray((255 * np.clip((q["tan"][1] - y) / (q["tan"][1] - q["tan"][0]), 0, 1)).astype(np.uint8)[:, None].repeat(W, 1)))
            if sang < 95:  # nen toi thi chu do chim mat
                mau = chu.KEM_AM
        elif mau == chu.KEM_AM and sang >= SANG:  # nen sang thi chu do gach de hon la phu toi nen
            mau = chu.DO_GACH
        if mat and h["hinh"] == "hop" and mau == chu.DO_GACH and sang < SANG:  # ngoai khung do, trong khung kem, doi mau dung mep khung
            trang.paste(chu.KEM_AM, (0, 0), ImageChops.multiply(l, mat))
            l = ImageChops.multiply(l, ImageChops.invert(mat))
        trang.paste(mau, (0, 0), l)
    if nguoi:
        trang.paste(nguoi.convert("RGB"), hop[:2], nguoi.getchannel("A"))
        for q, l in _chu(k, n, False, nhap, max(1, round(.004 * W))):  # phan chu bi che hien lai bang net vien
            if q.get("vien"):
                trang.paste(q["vien"], (0, 0), ImageChops.multiply(l, lop_nguoi))
    for q, l in _chu(k, n, True, nhap):
        if l.getbbox():
            chu._lam_toi(trang, l.getbbox(), .05 * W)
        trang.paste(q["mau"], (0, 0), l)
    to.paste(trang, n[:2])


# ---------- kiem tra ----------
_che = {}


def bi_che(k, a, c):
    """c: vung cat. Cac chu cai bi nguoi che gan het, de nhac nguoi dung. Chi tinh khi mat na da co san trong bo nho."""
    h, t = chu.lop(k), tach.tach(a, chi_nho=True)
    if not t or k["chu"]["l"] == "cao":  # mau nay co y de nguoi che giua chu
        return []
    ma = repr((str(a["path"]), c, k["chu"], k["W"], k["H"], k["o"][0]["hop"]))
    if ma not in _che:
        if len(_che) > 200:
            _che.clear()
        o, s = k["o"][0]["anh"], 600 / k["W"]
        A = Image.new("L", (600, round(k["H"] * s)))
        A.paste(t.cat(c, (max(1, round((o[2] - o[0]) * s)), max(1, round((o[3] - o[1]) * s))))[0], (round(o[0] * s), round(o[1] * s)))
        A, kq = np.asarray(A) / 255, []
        for q, manh, _, y, co, la_mau, _ in chu._dong_chu(k, False):
            if q.get("truoc") or q.get("vien"):
                continue
            f = chu._font(q["font"], co * s)
            for tu, x in manh:
                for i, chu_cai in enumerate(tu):
                    l = Image.new("L", A.shape[::-1])
                    ImageDraw.Draw(l).text((x * s + f.getlength(tu[:i]), y * s), chu_cai, font=f, fill=255, anchor="ls")
                    l = np.asarray(l) / 255
                    if l.sum() and (l * A).sum() / l.sum() > .7:
                        kq.append(chu_cai)
        _che[ma] = kq
    return _che[ma]
