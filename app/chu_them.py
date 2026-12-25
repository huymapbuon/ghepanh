"""Chu nguoi dung tu them, va chu cua mau da duoc doi cho hay doi kieu. Moi chu la mot lop, nam trong khung: k["them"] = [chu], thu tu truoc sau xem dan_trang.thu_tu.
Mot chu: id "t<so>", s = noi dung, x = tam ngang, y = mep tren (ti le trang, luc chua xoay), w = be rong khoi, co = co chu (phan tram be ngang mot trang), f = font, m = mau, z = thu tu; cac muc trong MAC chi ghi khi khac mac dinh."""
import math
import re
import unicodedata
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter

import chu
import hoa
from viec import L, Loi

TOI_DA = 100  # moi trang. Anh cung vay, xem cua_so.sua_trang
CO = (.8, 120)
LEN, XUONG = .95, .3  # phan chu nam tren va duoi chan dong, theo co chu
KHUON = ("tron", "vom", "tim", "vuong")  # chu chay quanh mot hinh kin
UON = ("", "cong", "song", *KHUON, "trong")  # trong: chu nam gon trong hinh tron
MAC = {"can": "c", "gian": 0, "lh": 1.25, "hoa": 0, "g": 0, "uon": "", "do": 40, "cao": 1, "lech": 0, "nguoc": 0, "mo": 1, "bong": "", "vien": "", "vd": .04, "toi": 0, "cot": 1, "an": 0, "khoa": 0, "mau": "", "goc": ""}
KHOANG = {"x": (-1, 2), "y": (-2, 2), "w": (1, 300), "co": CO, "gian": (-.2, 2), "lh": (.6, 4), "g": (-180, 180), "do": (-100, 100), "cao": (.3, 2.5), "lech": (0, 1), "mo": (.05, 1), "vd": (.005, .3)}
MAU_HEX = re.compile(r"#[0-9a-fA-F]{6}")


@lru_cache(1)
def cac_font():
    return {f.stem for f in chu.DAY.glob("*.ttf")}


def bo_font():
    """[(ma nhom, ten, cac font)]: moi phong cach trang chu la mot nhom de chon cho nhanh."""
    thu = ("thiep-cuoi", "thoi-trang", "bia-sach", "thuc-don", "dien-anh", "thuy-si", "ca-nhac", "bien-hieu", "bao-in", "tam-ve")
    them = {"thoi-trang": (chu.PFI,), "thuy-si": (chu.BV,), "bao-in": (chu.GRE,), "bien-hieu": (chu.LOB,)}
    return [(m, L(*chu.KIEU[m][0]), list(dict.fromkeys((*chu.BO_FONT[m][0], *chu.BO_FONT[m][1], *them.get(m, ()))))) for m in thu]


def day_du(t):
    return {**MAC, **t}


def sach(t):
    """Chu gui tu giao dien hay doc tu file: chi giu muc biet, dua so ve trong khoang."""
    t, kq = day_du(t), {}
    for m, v in t.items():
        if m in KHOANG:
            v = float(v)
            if not math.isfinite(v):
                raise Loi(f"Bad number: {m}")
            v = round(min(KHOANG[m][1], max(KHOANG[m][0], v)), 5)
        elif m in ("hoa", "nguoc", "toi", "an", "khoa"):
            v = int(bool(v))
        elif m == "s":
            v = unicodedata.normalize("NFC", str(v))[:1200]
        elif m == "m" and not MAU_HEX.fullmatch(str(v)) or m == "vien" and v and not MAU_HEX.fullmatch(str(v)) or m == "bong" and v not in ("", "mem", "khoi") and not MAU_HEX.fullmatch(str(v)):
            raise Loi(f"Unknown color: {v}")
        elif m == "f" and v not in cac_font():
            v = chu.COR
        elif m == "uon" and v not in UON or m == "can" and v not in "lcr":
            raise Loi(f"Unknown text option: {v}")
        elif m == "cot":
            v = 2 if v == 2 else 1
        elif m == "z":
            v = float(v)
        elif m not in ("id", "m", "f", "uon", "can", "vien", "bong", "mau", "goc"):
            continue
        if m not in MAC or v != MAC[m]:
            kq[m] = v
    return kq


def don_vi(k):
    """Be ngang mot trang, px. Trang thap hon 4:5 thi tinh theo be cao, nhu chu._don_vi."""
    bl, tren, duoi, _ = k["vung"]
    return min((k["W"] - 2 * bl) / k["trang"], .8 * (k["H"] - 2 * bl - tren - duoi))


# ---------- dat tung chu cai ----------
def _duong(uon, w, cao):
    """Duong khep kin rong w, theo chieu kim dong ho tu dinh giua: (cac diem, be cao)."""
    if uon == "tron":
        h = w * cao
        ds = [(w / 2 * math.sin(a), h / 2 - h / 2 * math.cos(a)) for a in (i * math.tau / 720 for i in range(720))]
    elif uon == "tim":
        ds = [(16 * math.sin(a) ** 3, -(13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a))) for a in (i * math.tau / 720 for i in range(720))]
        ds = [tuple(sum(ds[(i + j) % 720][c] for j in range(-48, 49, 4)) / 25 for c in (0, 1)) for i in range(720)]  # tron bot khe tren va mui duoi, de chu khong de len nhau
        tren, duoi = min(y for _, y in ds), max(y for _, y in ds)
        rong = 2 * max(x for x, _ in ds)
        h = w * cao * (duoi - tren) / rong
        ds = [(x * w / rong, (y - tren) / (duoi - tren) * h) for x, y in ds]
    else:
        h = w * cao * (1.3 if uon == "vom" else 1)
        r, g = (min(w / 2, h), 0) if uon == "vom" else (min(w, h) * .14,) * 2  # goc tren, goc duoi
        cung = lambda tx, ty, r, a0: [(tx + r * math.sin(math.radians(a)), ty - r * math.cos(math.radians(a))) for a in range(a0, a0 + 91, 2)]
        ds = [(0, 0), *cung(w / 2 - r, r, r, 0), *cung(w / 2 - g, h - g, g, 90), *cung(g - w / 2, h - g, g, 180), *cung(r - w / 2, r, r, 270)]
    return ds, h


def _tren_duong(ds):
    """Ham cho diem tren duong khep kin ds o do dai s, va chu vi."""
    dai = [0]
    for a, b in zip(ds, ds[1:] + ds[:1]):
        dai.append(dai[-1] + math.dist(a, b))
    vong = dai[-1]

    def diem(s):
        s, a, b = s % vong, 0, len(ds)
        while b - a > 1:
            m = (a + b) // 2
            a, b = (m, b) if dai[m] <= s else (a, m)
        p, q, t = ds[a], ds[(a + 1) % len(ds)], (s - dai[a]) / max(1e-9, dai[a + 1] - dai[a])
        return p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
    return diem, vong


def _tung_chu(font, s, gian):
    """[(chu cai, tam, be rong)] cua mot dong, va be rong ca dong. Giu kerning cua font."""
    kq, x = [], 0
    for i, c in enumerate(s):
        r = font.getlength(c)
        x = (font.getlength(s[:i + 1]) - r if not gian else x)
        kq.append((c, x + r / 2, r))
        x += r + gian
    return kq, max((x + r / 2 for _, x, r in kq), default=0)


def _trong_tron(s, f, co, lh, gian, D):
    """Xuong dong cho chu vua hinh tron duong kinh D. None neu khong vua."""
    tu, R = s.split(), D / 2
    for n in range(1, len(tu) + 1):
        dong, con = [], list(tu)
        for i in range(n):
            xa = abs(i - (n - 1) / 2) * lh * co + .5 * co
            rong = 2 * math.sqrt(R * R - xa * xa) if xa < R else 0
            nay = ""
            while con and chu._rong(f, f"{nay} {con[0]}".strip(), gian) <= rong:
                nay = f"{nay} {con.pop(0)}".strip()
            dong.append(nay)
        if not con:
            return dong
    return None


@lru_cache(1024)
def _bo_tri(s, ten, co, w, can, gian, lh, uon, do, cao, lech, nguoc, cot):
    """Moi so theo chu.MAU. Tra ve (rong, cao, co, [(manh chu, x, y, goc)]) tinh tu goc tren trai cua khoi. goc None: manh chu thang bat dau o x; khong thi x, y la tam chan chu cai."""
    f, g = chu._font(ten, co), gian * co
    if uon in ("cong", "song") and (do or uon == "song"):
        cac = [_tung_chu(f, d, g) for d in s.split("\n")]
        W, kq = max(1, max(r for _, r in cac)), []
        goc = max(.02, abs(do) / 100 * math.radians(340))
        R = W / goc
        for i, (dong, r) in enumerate(cac):
            xa = i * lh * co
            for c, x, _ in dong:
                x -= r / 2
                if uon == "song":
                    bien, b = do / 100 * 1.6 * co, math.tau / W
                    kq.append((c, x, xa - bien * math.sin(b * x), math.degrees(math.atan(bien * b * math.cos(b * x)))))
                else:
                    len_ = 1 if do > 0 else -1  # vom len, hay vong xuong
                    r2 = max(.4 * co, R - len_ * xa)
                    a = x / r2
                    kq.append((c, r2 * math.sin(a), len_ * (R - r2 * math.cos(a)), -len_ * math.degrees(a)))
        ria = [(x + u * math.cos(a) + v * math.sin(a), y - u * math.sin(a) + v * math.cos(a)) for (_, x, y, a), u, v in ((q, u, v) for q in ((c, x, y, math.radians(a)) for c, x, y, a in kq) for u in (-.3 * co, .3 * co) for v in (-LEN * co, XUONG * co))] or [(0, 0), (1, 1)]
        x0, y0 = min(p[0] for p in ria), min(p[1] for p in ria)
        x1 = max(-x0, max(p[0] for p in ria))
        return 2 * x1, max(p[1] for p in ria) - y0, co, [(c, x + x1, y - y0, a) for c, x, y, a in kq]
    if uon in KHUON:
        s = " ".join(s.split())
        ds, h = _duong(uon, w, cao)
        ds = [p for i, p in enumerate(ds) if p != ds[i - 1]]
        diem, vong = _tren_duong(ds)
        while True:
            f, g = chu._font(ten, co), gian * co
            dong, r = _tung_chu(f, s, g)
            if r <= .98 * vong or co <= CO[0] / 100 * chu.MAU:
                break
            co *= .96
        giua = lech * vong + (vong / 2 if nguoc else 0)
        kq = []
        for c, x, rc in dong:
            q = giua + (-1 if nguoc else 1) * (x - r / 2)
            nua = max(rc, .3 * co) / 2
            (ax, ay), (bx, by) = diem(q - nua), diem(q + nua)
            if nguoc:
                ax, ay, bx, by = bx, by, ax, ay
            a = math.atan2(by - ay, bx - ax)
            ha = .72 * co if nguoc else 0  # chu doc tu duoi van nam ngoai hinh
            kq.append((c, (ax + bx) / 2 - ha * math.sin(a), (ay + by) / 2 + ha * math.cos(a), -math.degrees(a)))
        le = LEN * co
        return w + 2 * le, h + 2 * le, co, [(c, x + w / 2 + le, y + le, a) for c, x, y, a in kq]
    if uon == "trong":
        while (dong := _trong_tron(s, chu._font(ten, co), co, lh, gian * co, w)) is None and co > CO[0] / 100 * chu.MAU:
            co *= .96
        dong = dong or [" ".join(s.split())]
        W, h, ho, hang, rong, dau, can = w, w, 0, len(dong), w, w / 2 - (len(dong) - 1) / 2 * lh * co + .33 * co, "c"
        f, g = chu._font(ten, co), gian * co
    else:
        ho = 5 / 100 * chu.MAU if cot > 1 else 0
        rong = round((w - ho * (cot - 1)) / cot, 1)
        dong = chu._dan(ten, s, rong, math.inf, co, lh, gian, cot, True)[1]
        hang = -(-len(dong) // cot)
        lon = max(chu._rong(f, d, g) for d in dong)  # mot tu dai hon khoi thi khoi noi ra
        rong = max(rong, lon)
        W, h, dau = rong * cot + ho * (cot - 1), (hang - 1) * lh * co + (LEN + XUONG) * co, LEN * co
    kq = []
    for i, d in enumerate(dong):
        r = chu._rong(f, d, g)
        x, y = (i // hang) * (rong + ho) + {"l": 0, "c": (rong - r) / 2, "r": rong - r}[can], dau + (i % hang) * lh * co
        for c in d if g else d.split(" "):
            kq.append((c, x, y, None))
            x += f.getlength(c) + (g or f.getlength(" "))
    return W, h, co, kq


def bo_tri(k, t):
    """(khoi [x0, y0, rong, cao] luc chua xoay, co chu, cac manh chu), px."""
    t, u = day_du(t), don_vi(k) / chu.MAU
    s = t["s"] if t["s"].strip() else t["mau"] or " "
    s = "\n".join(re.sub(r"[ \t]+", " ", d).strip() for d in (s.upper() if t["hoa"] else s).strip().split("\n"))
    w, h, co, ds = _bo_tri(s, t["f"], t["co"] / 100 * chu.MAU, t["w"] / 100 * chu.MAU, t["can"], t["gian"], t["lh"], t["uon"], t["do"], t["cao"], t["lech"], t["nguoc"], t["cot"])
    return [t["x"] * k["W"] - w * u / 2, t["y"] * k["H"], w * u, h * u], co * u, [(c, x * u, y * u, a) for c, x, y, a in ds]


def vua_trang(k, t):
    """Vua doi hinh uon: thu co chu va day khoi vao cho nam gon trong trang."""
    for _ in range(6):
        _, _, w, h = bo_tri(k, t)[0]
        ti = min(.92 * k["W"] / w, .92 * k["H"] / h)
        if ti >= 1:
            break
        t = dict(t, co=max(.5, t["co"] * ti * .98), w=t["w"] * min(1, max(ti, .5)))
    _, _, w, h = bo_tri(k, t)[0]
    nua = w / 2 / k["W"]
    return sach(dict(t, x=min(max(t["x"], nua + .02), 1 - nua - .02), y=max(.02, min(t["y"], 1 - h / k["H"] - .02))))


# ---------- ve ----------
def _mat(f, ds, dx, dy, co, w, h, net=0):
    """Mat na L w x h cua cac manh chu, doi di dx, dy."""
    mat = Image.new("L", (w, h))
    d = ImageDraw.Draw(mat)
    for c, x, y, a in ds:
        if a is None:
            d.text((x + dx, y + dy), c, font=f, fill=255, anchor="ls", stroke_width=net)
        elif c.strip():
            r = math.ceil(max(1.5 * co, f.getlength(c))) + net + 2
            x, y = x + dx, y + dy
            o = Image.new("L", (2 * r, 2 * r))
            ImageDraw.Draw(o).text((r - f.getlength(c) / 2, r), c, font=f, fill=255, anchor="ls", stroke_width=net)
            o = o.rotate(a, Image.Resampling.BICUBIC, translate=(x - math.floor(x), y - math.floor(y)))
            mat.paste(255, (math.floor(x) - r, math.floor(y) - r), o)
    return mat


def _cac_lop(t, f, ds, dx, dy, co, w, h):
    """[(mau, mat na)] tu duoi len: bong, vien, chu."""
    chinh = _mat(f, ds, dx, dy, co, w, h)
    kq = []
    if t["bong"] == "mem":
        lui = .05 * co
        kq.append(("#000000", _mat(f, ds, dx + lui * .6, dy + lui, co, w, h).filter(ImageFilter.GaussianBlur(.07 * co)).point(lambda v: v * 6 // 10)))
    elif t["bong"]:
        mau = t["bong"] if t["bong"] != "khoi" else "#%02x%02x%02x" % tuple(int(t["m"][i:i + 2], 16) * 35 // 100 for i in (1, 3, 5))
        khoi = Image.new("L", (w, h))
        for i in range(max(1, round(.06 * co)), 0, -1):
            khoi.paste(255, (i, i), chinh)
        kq.append((mau, khoi))
    if t["vien"]:
        kq.append((t["vien"], _mat(f, ds, dx, dy, co, w, h, max(1, round(t["vd"] * co)))))
    kq.append((t["m"], chinh))
    mo = t["mo"] * (1 if t["s"].strip() else .5)  # chu mau: mo di, khong xuat
    return kq if mo == 1 else [(m, l.point(lambda v: round(v * mo))) for m, l in kq]


def ve(to, k, t, nhap=False):
    """Ve chu t len trang. Chua go chu thi chi hien chu mau o ban xem truoc."""
    t = day_du(t)
    if t["an"] or not t["s"].strip() and not nhap:
        return
    (x0, y0, w, h), co, ds = bo_tri(k, t)
    f, p = chu._font(t["f"], co), math.ceil(.8 * co) + 2
    a, b = math.floor(x0) - p, math.floor(y0) - p
    W, H = math.ceil(w) + 2 * p + 1, math.ceil(h) + 2 * p + 1
    if W * H > 4 * to.width * to.height:  # co qua lon so voi trang: khong an het bo nho
        ti = math.sqrt(4 * to.width * to.height / (W * H))
        return _ve_to(to, k, t, ti)
    if t["toi"]:
        thang = [(x, x + f.getlength(c)) for c, x, _, g in ds if g is None and c]  # chi phu duoi cho co chu, khong phu ca khoi
        tu, den = (min(x for x, _ in thang), max(x for _, x in thang)) if thang else (0, w)
        g, tx, ty = math.radians(t["g"]), (tu + den) / 2 - w / 2, -.025 * co if thang else 0
        rong, cao = den - tu, h - .05 * co if thang else h
        rw, rh = abs(rong * math.cos(g)) + abs(cao * math.sin(g)), abs(rong * math.sin(g)) + abs(cao * math.cos(g))
        tx, ty = x0 + w / 2 + tx * math.cos(g) + ty * math.sin(g), y0 + h / 2 - tx * math.sin(g) + ty * math.cos(g)
        chu._lam_toi(to, [tx - rw / 2, ty - rh / 2, tx + rw / 2, ty + rh / 2], .05 * don_vi(k))
    for mau, mat in _cac_lop(t, f, ds, x0 - a, y0 - b, co, W, H):
        x, y = a, b
        if t["g"]:
            tam = (x0 + w / 2 - a, y0 + h / 2 - b)
            r = math.ceil(math.hypot(max(tam[0], W - tam[0]), max(tam[1], H - tam[1]))) + 1
            o = Image.new("L", (2 * r, 2 * r))
            o.paste(mat, (round(r - tam[0]), round(r - tam[1])))
            mat, x, y = o.rotate(t["g"], Image.Resampling.BICUBIC), a + round(tam[0]) - r, b + round(tam[1]) - r
        to.paste(mau, (x, y), mat)


def _ve_to(to, k, t, ti):
    """Khoi chu lon hon trang nhieu lan: ve lop chu o co nho roi phong len."""
    nho = Image.new("L", (max(1, round(to.width * ti)), max(1, round(to.height * ti))))
    k2 = dict(k, W=k["W"] * ti, H=k["H"] * ti, vung=(*(v * ti for v in k["vung"][:3]), k["vung"][3]))
    ve(nho, k2, {**t, "m": "#ffffff", "vien": "", "bong": "", "toi": 0})
    to.paste(t["m"], (0, 0), nho.resize(to.size, Image.Resampling.BICUBIC))


def hinh_chu(k, t):
    """Rieng chu t, nen trong suot, chua xoay, de giao dien keo. Hinh rong hon khoi chu mot vien day le(k, t)."""
    t = day_du(t)
    (_, _, w, h), co, ds = bo_tri(k, t)
    p = le(co)
    W, H = max(1, round(w)) + 2 * p, max(1, round(h)) + 2 * p
    if W * H > 3e7:
        ti = math.sqrt(3e7 / (W * H))
        return hinh_chu(dict(k, W=k["W"] * ti, H=k["H"] * ti, vung=(*(v * ti for v in k["vung"][:3]), k["vung"][3])), t)
    im = Image.new("RGBA", (W, H))
    for mau, mat in _cac_lop(t, chu._font(t["f"], co), ds, p, p, co, W, H):
        o = Image.new("RGBA", (W, H), mau)
        o.putalpha(mat)
        im.alpha_composite(o)
    return im


def le(co):
    return math.ceil(.8 * co)


def hinh_dang(k, t):
    """Cho cua chu tren trang de giao dien ve khung chon: ti le trang, goc xoay, le cua hinh_chu theo khoi."""
    (x, y, w, h), co, _ = bo_tri(k, t)
    p = le(co)
    return {"x": x / k["W"], "y": y / k["H"], "w": w / k["W"], "h": h / k["H"], "le": [p / w, p / h]}


# ---------- chu cua mau ----------
def doi_duoc(k):
    """{ma: h} cac truong chu cua mau tach ra thanh lop rieng duoc. Chu khoet anh, chu tren giay cua o anh va trang chong lop thi dinh voi mau."""
    c = k.get("chu")
    if not c or c["k"] == "lop":
        return {}
    theo = {}
    for h in chu.cac_hinh(c):
        if h["loai"] == "chu":
            theo.setdefault(chu._ma(c["k"], c["l"], h["truong"]), []).append(h)
    return {m: ds[0] for m, ds in theo.items() if len(ds) == 1 and ds[0]["o"] is None and not ds[0]["cat"]}


_mau_nen = {}


def _tren_nen(k, h, nen):
    """Trang nen hoa tiet tu doi mau chu theo nen: lay dung mau dang hien."""
    ma = repr((k["W"], k["H"], k.get("nen") or nen, k["chu"]["l"], h))
    if ma not in _mau_nen:
        if len(_mau_nen) > 400:
            _mau_nen.clear()
        to = hoa.nen_trang(k.get("nen") or nen, k["W"], k["H"], k["trang"])
        chu.ve_nen(to, k)
        _mau_nen[ma] = chu._tren_nen(to, k, h)
    return _mau_nen[ma]


def tu_mau(k, nen):
    """{ma: chu tu them trong y het} cho cac truong doi duoc cua trang k."""
    duoc, kq, u = doi_duoc(k), {}, don_vi(k)
    mau = {m: s for m, _, s in chu.cac_truong(k["chu"]["k"], k["chu"]["l"])} if duoc else {}
    chan = {}
    for h, _, _, y, co, _, _ in chu._dong_chu(k, True) if duoc else []:
        m = chu._ma(k["chu"]["k"], k["chu"]["l"], h["truong"])
        chan.setdefault(m, (y, co))
    for m, h in duoc.items():
        if m not in chan:
            continue
        (y, co), (x0, y0, x1, y1) = chan[m], chu._khoi(k, h)
        s, sac, vien = k["chu"]["d"].get(m, ""), h["mau"], ""
        if k["chu"]["k"] == "hoa-tiet" and not h["anh"]:
            sac, vien = _tren_nen(k, h, nen)
            vien = vien and "#%02x%02x%02x" % tuple(vien)
        t = {"s": s, "mau": mau[m], "goc": m, "x": (x0 + x1) / 2 / k["W"], "y": (y - LEN * co) / k["H"], "w": (x1 - x0) / u * 100, "co": co / u * 100, "f": h["font"], "m": sac, "can": h["can"], "gian": h["gian"], "lh": h["lh"],
             "hoa": h["hoa"], "bong": h["bong"], "toi": h["anh"], "cot": h["cot"], **({"vien": vien, "vd": .13} if vien else {})}
        if h["quay"]:  # xoay quanh tam khoi cua mau, khong phai tam khoi chu
            (_, ky, _, kh), _, _ = bo_tri(k, t)
            lech = ky + kh / 2 - (y0 + y1) / 2
            t.update(g=90, x=((x0 + x1) / 2 + lech) / k["W"], y=((y0 + y1) / 2 - kh / 2) / k["H"])
        kq[m] = sach(t)
    return kq


def chu_moi(k, s="", x=None, y=None, kieu=None):
    """Chu moi o giua trang dau, hoac o cho nguoi dung bam."""
    ma = 1 + max((int(t["id"][1:]) for t in k.get("them", ())), default=0)
    t = {"co": 7, "f": chu.COR, "m": chu.DEN_, "w": 60, **(kieu or {}), "id": f"t{ma}", "s": s, "mau": L("Your text", "Chữ của bạn"), "x": .5 / k["trang"] if x is None else x, "y": 0}
    t["y"] = (.5 if y is None else y) - hinh_dang(k, sach(t))["h"] / 2
    return sach(t)
