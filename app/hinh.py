"""Den trang va hinh dang khung (o bau duc, tem, giay xe, anh cai goc). Chi ve len ban ghep, anh goc khong doi."""
import random
from functools import lru_cache

import numpy as np
from PIL import Image, ImageChops, ImageDraw

# trong so R G B, duong cong (vao, ra), do hat, lech mau vung sang (R, G, B)
DEN = {"mem": ((.42, .42, .16), ((0, 11), (64, 69), (128, 143), (204, 217), (255, 247)), 3, (0, 0, 0)),
       "dam": ((.30, .55, .15), ((0, 0), (51, 28), (128, 135), (191, 219), (255, 255)), 9, (0, 0, 0)),
       "am": ((.42, .42, .16), ((0, 11), (64, 69), (128, 143), (204, 217), (255, 247)), 5, (3, -1, -13))}
LE = {"bau": .012, "tem": .07, "xe": .035, "goc": .06}  # le giua mep khung va anh, theo canh ngan
NGOAI = {"goc": .03}  # phan trong suot ngoai giay, noi goc cai thoi ra
CO_BONG = ("tem", "xe", "goc")  # the giay trang, khong co bong thi chim vao nen trang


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


def the_anh(im, dang, w, h, cho, hat, mau=""):
    """The RGBA w x h co anh im dat o cho = (x, y), cat theo hinh dang. hat: so rieng cua khung, de hai mep xe canh nhau khong giong nhau.
    mau: mau giay (vien) nguoi dung chon, rong la giay trang nga va mep khoet cua o bau duc."""
    canh, the = min(w, h), Image.new("RGB", (w, h), mau or "#fffdf8")
    phan = lambda d, s, ds: d.polygon([(x * s, y * s) for x, y in ds], fill=255)
    if dang == "bau":
        ngoai = _mat_na(w, h, lambda d, s: d.ellipse((0, 0, w * s - 1, h * s - 1), fill=255))
        trong = _mat_na(*im.size, lambda d, s: d.ellipse((0, 0, im.width * s - 1, im.height * s - 1), fill=255))
        if not mau:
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


def lot_bau(hop, f):
    """Khuon mat f = (x0, y0, x1, y1) co loi ra ngoai o bau duc khong."""
    cx, cy, rx, ry = (hop[0] + hop[2]) / 2, (hop[1] + hop[3]) / 2, (hop[2] - hop[0]) / 2, (hop[3] - hop[1]) / 2
    mx, my = (f[0] + f[2]) / 2, (f[1] + f[3]) / 2
    return any(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 > 1 for x, y in ((mx, f[1]), (mx, f[3]), (f[0], my), (f[2], my)))
