"""Den trang va hinh dang khung (o bau duc, tem, giay xe, anh cai goc, vom, phim...). Chi ve len ban ghep, anh goc khong doi."""
import math
import random
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageFont

# trong so R G B, duong cong (vao, ra), do hat, lech mau vung sang (R, G, B)
DEN = {"mem": ((.42, .42, .16), ((0, 11), (64, 69), (128, 143), (204, 217), (255, 247)), 3, (0, 0, 0)),
       "dam": ((.30, .55, .15), ((0, 0), (51, 28), (128, 135), (191, 219), (255, 255)), 9, (0, 0, 0)),
       "am": ((.42, .42, .16), ((0, 11), (64, 69), (128, 143), (204, 217), (255, 247)), 5, (3, -1, -13))}
# le giua mep khung va anh, theo canh ngan
LE = {"bau": .012, "tem": .07, "xe": .035, "goc": .06, "bo": 0, "tron": .035, "rang": .06, "phim120": .125, "khoet": .024, "phap": .11,
      "chi": .051, "vom": .047, "lom": .046, "meday": .052, "phim": 0, "phimd": 0}
# phan le co dinh, khong tinh vao do day vien: giay trong suot quanh goc cai, mep den cua phim, khoang ho giua chi va anh
NGOAI = {"goc": .03, "phim120": .035, "chi": .045, "vom": .042, "lom": .041, "meday": .042}
CO_BONG = ("tem", "xe", "goc", "rang", "phim120")  # the giay trang, khong co bong thi chim vao nen trang
CHI = ("chi", "vom", "lom", "meday")  # khung chi co duong chi quanh anh, khong co giay: do day vien la do day chi
PHIM = ("phim", "phimd")  # phim 35 mm chay ngang, chay doc
VIEN_DEU = ("bau", "tron", "khoet", "phap", *CHI)  # khong lam canh duoi day kieu Polaroid duoc
VANG = "#b08d4c"
MAU = {"vom": VANG, "lom": "#c9a765", "meday": VANG, "phap": "#cfd8cf", "khoet": "#f1eee6"}  # mau vien khi nguoi dung chua chon, cac hinh khac la trang


# ---------- den trang ----------
@lru_cache(4)
def _hat(co):
    """O nhieu 1024 px, moi hat rong co px."""
    n = np.random.default_rng(1).normal(128, 40, (1024, 1024)).clip(0, 255).astype(np.uint8)
    canh = max(64, round(1024 * co))
    return Image.fromarray(n).resize((canh, canh), Image.Resampling.BICUBIC if co > 1 else Image.Resampling.BOX)


def den_trang(im, kieu, co_hat):
    """co_hat: be rong mot hat theo px, de ban xem truoc va ban in co hat to nhu nhau."""
    trong_so, cong, hat, lech = DEN[kieu]
    xam = im.convert("L", (*trong_so, 0)).point([round(v) for v in np.interp(range(256), *zip(*cong))])
    o = _hat(round(max(.25, co_hat), 2)).point([round(128 + (v - 128) * hat / 40) for v in range(256)])
    nhieu = Image.new("L", im.size)
    for y in range(0, im.height, o.height):
        for x in range(0, im.width, o.width):
            nhieu.paste(o, (x, y))
    xam = Image.composite(ImageChops.add(xam, nhieu, 1, -128), xam, xam.point([round(90 + 660 * (v / 255 * (1 - v / 255))) for v in range(256)]))  # vung xam nhieu hat hon den va trang
    return Image.merge("RGB", [xam.point([min(255, max(0, round(v + d * v / 255))) for v in range(256)]) if d else xam for d in lech])


# ---------- hinh dang khung ----------
def _mat_na(w, h, ve):
    """Ve o co lon roi thu nho cho min mep. Khung in da du min thi ve thang."""
    s = 3 if max(w, h) < 2000 else 1
    m = Image.new("L", (w * s, h * s), 0)
    ve(ImageDraw.Draw(m), s)
    return m.reduce(s) if s > 1 else m


def _mep_xe(w, h, sau, hat):
    """Duong xe quanh hinh w x h, an vao toi da sau px. Cung hat thi cung duong xe o moi co."""
    r, canh, d = random.Random(hat), min(w, h), .5
    diem = []
    for (x0, y0), (dx, dy), (nx, ny) in (((0, 0), (w, 0), (0, 1)), ((w, 0), (0, h), (-1, 0)), ((w, h), (-w, 0), (0, -1)), ((0, h), (0, -h), (1, 0))):
        n = max(8, round(110 * (abs(dx) + abs(dy)) / canh))
        for i in range(2, n - 1):  # chua hai dau, khong thi goc co gai nhon
            d = min(1, max(0, d + r.uniform(-.28, .28)))
            diem.append((x0 + dx * i / n + nx * d * sau, y0 + dy * i / n + ny * d * sau))
    return diem


def _goc(w, h):
    c = round(.16 * min(w, h))
    return [[(0, 0), (c, 0), (0, c)], [(w, 0), (w - c, 0), (w, c)], [(0, h), (c, h), (0, h - c)], [(w, h), (w - c, h), (w, h - c)]]


def _cung(x, y, rx, ry, tu, den):
    """Cung tron tam (x, y) tu goc tu den goc den, do."""
    n = max(2, abs(den - tu))
    return [(x + rx * math.cos(math.radians(tu + (den - tu) * i / n)), y + ry * math.sin(math.radians(tu + (den - tu) * i / n))) for i in range(n + 1)]


def _duong(dang, x0, y0, x1, y1, r=0, lui=0):
    """Duong bao cua hinh trong hop. r: ban kinh goc bo hay goc lom. lui: hop da thu vao bao nhieu so voi tam cung lom."""
    if dang in ("bau", "tron", "meday"):
        return _cung((x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2, 0, 360)
    if dang == "vom":
        rx, ry = (x1 - x0) / 2, min((x1 - x0) / 2, (y1 - y0) * .6)
        return _cung(x0 + rx, y0 + ry, rx, ry, 180, 360) + [(x1, y1), (x0, y1)]
    if dang == "lom":
        a, b, c, d, r = x0 - lui, y0 - lui, x1 + lui, y1 + lui, r + lui
        g = round(math.degrees(math.asin(lui / r)))
        return _cung(a, b, r, r, 90 - g, g) + _cung(c, b, r, r, 180 - g, 90 + g) + _cung(c, d, r, r, 270 - g, 180 + g) + _cung(a, d, r, r, 360 - g, 270 + g)
    if r > 0 and dang != "chi":
        return _cung(x0 + r, y0 + r, r, r, 180, 270) + _cung(x1 - r, y0 + r, r, r, 270, 360) + _cung(x1 - r, y1 - r, r, r, 0, 90) + _cung(x0 + r, y1 - r, r, r, 90, 180)
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def _khung_chi(im, dang, w, h, cho, mau):
    """Anh va mot duong chi chay song song quanh anh, giua hai cai la khoang trong suot. Me day co them mot chi manh ben ngoai."""
    canh, da = min(w, h), lambda d, s, ds, f: d.polygon([(x * s, y * s) for x, y in ds], fill=f)
    day, r = max(1, cho[0] - round(NGOAI[dang] * canh)), .1 * canh
    vong = [(0, max(1, day / 3)), (cho[0] - .022 * canh - day, day)] if dang == "meday" else [(0, day)]

    def chi(d, s):
        for le, t in vong:
            da(d, s, _duong(dang, le, le, w - le, h - le, r), 255)
            da(d, s, _duong(dang, le + t, le + t, w - le - t, h - le - t, r, t), 0)
    the = Image.new("RGBA", (w, h), mau or MAU.get(dang, "#ffffff"))
    the.putalpha(_mat_na(w, h, chi))
    anh = Image.new("RGBA", (w, h))
    anh.paste(im, cho)
    trong = Image.new("L", (w, h))
    trong.paste(_mat_na(*im.size, lambda d, s: da(d, s, _duong(dang, 0, 0, *im.size, .092 * canh), 255)), cho)
    anh.putalpha(trong)
    return Image.alpha_composite(the, anh)


def _khung_phim(im, dang, w, h, cho, hat):
    """Mot khung phim 35 mm. Lo phim chia deu theo be dai nen cac khung sat nhau noi thanh mot dai."""
    if dang == "phimd":
        return _khung_phim(im.transpose(Image.Transpose.ROTATE_90), "phim", h, w, (cho[1], cho[0]), hat).transpose(Image.Transpose.ROTATE_270)
    the, n = Image.new("RGB", (w, h), "#14100d"), max(2, round(w / h * 7.4))
    the.paste(im, cho)
    chu = ImageFont.truetype(str(Path(__file__).parent / "kieu_chu" / "HankenGrotesk500.ttf"), max(1, round(.036 * h)))
    ImageDraw.Draw(the).text((w / 2, .158 * h), f"{hat + 1}A" if hat % 2 else str(hat + 1), "#d9853b", chu, "mm")

    def lo(d, s):
        d.rectangle((0, 0, w * s, h * s), fill=255)
        rong, cao = .057 * h, .08 * h
        for i in range(n):
            x = (i + .5) * w / n
            for y in (.09 * h, .91 * h):
                d.rounded_rectangle(((x - rong / 2) * s, (y - cao / 2) * s, (x + rong / 2) * s, (y + cao / 2) * s), .015 * h * s, fill=0)
    the.putalpha(_mat_na(w, h, lo))
    return the


def _pha(mau, k):
    """Mau dam di k phan (am thi sang len)."""
    return tuple(round(v * (1 - k) if k > 0 else v - (255 - v) * k) for v in ImageColor.getrgb(mau))


def _mep_rang(w, h, hat):
    """Mep cat luon song cua anh thap nien 50."""
    r, canh, diem = random.Random(hat), min(w, h), []
    for dai, cho in ((w, lambda t, u: (t, u)), (h, lambda t, u: (w - u, t)), (w, lambda t, u: (w - t, h - u)), (h, lambda t, u: (u, h - t))):
        n = max(6, round(dai / canh * 13))
        for i in range(n):
            sau = canh * r.uniform(.007, .012)
            diem += [cho((i + j / 6) * dai / n, sau * math.sin(j / 6 * math.pi)) for j in range(6)]
    return diem


def the_anh(im, dang, w, h, cho, hat, mau=""):
    """The RGBA w x h co anh im dat o cho = (x, y), cat theo hinh dang. hat: so rieng cua khung, de hai mep xe canh nhau khong giong nhau.
    mau: mau giay (vien) nguoi dung chon, rong la giay trang nga va mep khoet cua o bau duc."""
    if dang in CHI:
        return _khung_chi(im, dang, w, h, cho, mau)
    if dang in PHIM:
        return _khung_phim(im, dang, w, h, cho, hat)
    canh, the = min(w, h), Image.new("RGB", (w, h), mau or MAU.get(dang, "#fffdf8"))
    phan = lambda d, s, ds: d.polygon([(x * s, y * s) for x, y in ds], fill=255)
    if dang in ("bau", "tron"):
        ngoai = _mat_na(w, h, lambda d, s: d.ellipse((0, 0, w * s - 1, h * s - 1), fill=255))
        trong = _mat_na(*im.size, lambda d, s: d.ellipse((0, 0, im.width * s - 1, im.height * s - 1), fill=255))
        if dang == "bau" and not mau:
            the = Image.merge("RGB", [Image.linear_gradient("L").rotate(45).resize((w, h)).point([176 + v * 70 // 255 for v in range(256)])] * 3)  # mep bia khoet: toi o tren, sang o duoi
    elif dang == "tem":
        nx, ny = (max(4, round(v / canh * 13)) for v in (w, h))

        def ve(d, s):
            d.rectangle((0, 0, w * s, h * s), fill=255)
            r = .31 * canh / 13
            for x, y in [((i + .5) * w / nx, y) for i in range(nx) for y in (0, h)] + [(x, (i + .5) * h / ny) for i in range(ny) for x in (0, w)]:
                d.ellipse(((x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s), fill=0)
        ngoai, trong = _mat_na(w, h, ve), None
    elif dang == "xe":
        ngoai = _mat_na(w, h, lambda d, s: phan(d, s, _mep_xe(w, h, .018 * canh, hat)))
        trong = _mat_na(*im.size, lambda d, s: phan(d, s, _mep_xe(*im.size, .022 * canh, hat + 1000)))
    elif dang == "bo":
        r = .06 * canh
        ngoai = _mat_na(w, h, lambda d, s: phan(d, s, _duong(dang, 0, 0, w, h, r)))
        trong = _mat_na(*im.size, lambda d, s: phan(d, s, _duong(dang, 0, 0, *im.size, max(.015 * canh, r - cho[0]))))
    elif dang == "rang":
        ngoai, trong = _mat_na(w, h, lambda d, s: phan(d, s, _mep_rang(w, h, hat))), None
    elif dang == "phim120":
        ngoai, den = Image.new("L", (w, h), 255), round(NGOAI[dang] * canh)
        rong, cao = im.width + 2 * den, im.height + 2 * den
        the.paste("#0d0c0b", (cho[0] - den, cho[1] - den), _mat_na(rong, cao, lambda d, s: phan(d, s, _mep_xe(rong, cao, .012 * canh, hat))))
        trong = _mat_na(*im.size, lambda d, s: phan(d, s, _duong(dang, 0, 0, *im.size, .02 * canh)))
    elif dang == "khoet":  # mep vat cua giay bo day: toi o tren va trai, sang o duoi va phai
        ngoai, trong = Image.new("L", (w, h), 255), None
        x, y, goc = *cho, the.getpixel((0, 0))
        for d4, k in ((((0, 0), (w, 0), (w - x, y), (x, y)), .17), (((w, 0), (w, h), (w - x, h - y), (w - x, y)), -.35), (((0, h), (w, h), (w - x, h - y), (x, h - y)), -.6), (((0, 0), (x, y), (x, h - y), (0, h)), .1)):
            ImageDraw.Draw(the).polygon(d4, fill=_pha("#%02x%02x%02x" % goc, k))
    elif dang == "phap":  # tu ngoai vao: chi manh, chi dam, dai mau giua hai chi, nep vang sat anh
        ngoai, trong, ve = Image.new("L", (w, h), 255), None, ImageDraw.Draw(the)
        for le, mau_o in ((0, "muc"), (.02, "giay"), (.118, "muc"), (.161, "giay"), (.27, "muc"), (.285, "dai"), (.735, "muc"), (.75, "giay"), (.925, VANG)):
            x = round(le * cho[0]) if le else 0
            ve.rectangle((x, x, w - 1 - x, h - 1 - x), fill={"muc": "#6f6a5e", "giay": "#fbf8f0", "dai": mau or MAU[dang]}.get(mau_o, mau_o))
    else:
        le = round(NGOAI["goc"] * canh)
        ngoai = _mat_na(w, h, lambda d, s: [d.rectangle((le * s, le * s, (w - le) * s - 1, (h - le) * s - 1), fill=255), *(phan(d, s, g) for g in _goc(w, h))])
        trong = None
    the.paste(im, cho, trong)
    if dang == "goc":
        for g in _goc(w, h):
            ImageDraw.Draw(the).polygon(g, fill="#4a4540")
    the.putalpha(ngoai)
    return the


def lot(dang, hop, f):
    """Khuon mat f = (x0, y0, x1, y1) co loi ra ngoai phan anh hien trong o bau duc hay o vom khong."""
    if dang not in ("bau", "tron", "meday", "vom"):
        return False
    cx, cy, rx, ry = (hop[0] + hop[2]) / 2, (hop[1] + hop[3]) / 2, (hop[2] - hop[0]) / 2, (hop[3] - hop[1]) / 2
    if dang == "vom":
        ry = min(rx, 1.2 * ry)
        cy = hop[1] + ry
    mx, my = (f[0] + f[2]) / 2, (f[1] + f[3]) / 2
    return any(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 > 1 for x, y in ((mx, f[1]), (mx, f[3]), (f[0], my), (f[2], my)) if dang != "vom" or y < cy)
