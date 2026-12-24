"""Hom nay la dip le nao o Viet Nam, de doi logo. Ngay am tinh theo gio Viet Nam (kinh tuyen 105), khong can mang."""
import json
from datetime import date, timedelta
from math import floor, pi, sin
from pathlib import Path

DAY = Path(__file__).resolve().parent / "logo"
THUONG = "thuong"
# ma: (duoc nghi theo luat, am lich, ngay, thang, hien truoc may ngay, hien sau may ngay)
LE = {
    "tet-duong": (True, False, 1, 1, 1, 0), "tet": (True, True, 1, 1, 0, 6), "gio-to": (True, True, 10, 3, 1, 0), "30-4": (True, False, 30, 4, 1, 0),
    "1-5": (True, False, 1, 5, 1, 0), "27-7": (True, False, 27, 7, 1, 0), "2-9": (True, False, 2, 9, 1, 0), "24-11": (True, False, 24, 11, 1, 0),
    "ram-gieng": (False, True, 15, 1, 1, 0), "8-3": (False, False, 8, 3, 1, 0), "phat-dan": (False, True, 15, 4, 1, 0), "1-6": (False, False, 1, 6, 1, 0),
    "doan-ngo": (False, True, 5, 5, 1, 0), "vu-lan": (False, True, 15, 7, 1, 0), "trung-thu": (False, True, 15, 8, 3, 0), "20-10": (False, False, 20, 10, 1, 0),
    "20-11": (False, False, 20, 11, 1, 0), "noel": (False, False, 25, 12, 3, 0),
}


# ---------- am lich, theo thuat toan cua Ho Ngoc Duc. Ngay la so ngay Julius ----------
def _soc(k):
    """Ngay co trang non thu k tinh tu 1/1/1900."""
    t, r = k / 1236.85, pi / 180
    m = (359.2242 + 29.10535608 * k - .0000333 * t**2 - .00000347 * t**3) * r
    n = (306.0253 + 385.81691806 * k + .0107306 * t**2 + .00001236 * t**3) * r
    f = (21.2964 + 390.67050646 * k - .0016528 * t**2 - .00000239 * t**3) * r
    c = ((.1734 - .000393 * t) * sin(m) + .0021 * sin(2 * m) - .4068 * sin(n) + .0161 * sin(2 * n) - .0004 * sin(3 * n) + .0104 * sin(2 * f) - .0051 * sin(m + n)
         - .0074 * sin(m - n) + .0004 * sin(2 * f + m) - .0004 * sin(2 * f - m) - .0006 * sin(2 * f + n) + .001 * sin(2 * f - n) + .0005 * sin(2 * n + m))
    j = 2415020.75933 + 29.53058868 * k + .0001178 * t**2 - .000000155 * t**3 + .00033 * sin((166.56 + 132.87 * t - .009173 * t**2) * r)
    return floor(j + c - (-.000278 + .000265 * t + .000262 * t**2) + .5 + 7 / 24)


def _trung_khi(j):
    """Mat troi o cung thu may (0-11) luc dau ngay j."""
    t = (j - 2451545.5 - 7 / 24) / 36525
    r = pi / 180
    m = (357.5291 + 35999.0503 * t - .0001559 * t**2 - .00000048 * t**3) * r
    v = 280.46645 + 36000.76983 * t + .0003032 * t**2 + (1.9146 - .004817 * t - .000014 * t**2) * sin(m) + (.019993 - .000101 * t) * sin(2 * m) + .00029 * sin(3 * m)
    return floor(v % 360 / 30)


def _thang_11(nam):
    """So thu tu k cua thang 11 am, thang chua Dong chi."""
    k = floor((date(nam, 12, 31).toordinal() + 1721425 - 2415021) / 29.530588853)
    return k - 1 if _trung_khi(_soc(k)) >= 9 else k


def am_lich(d):
    """(ngay, thang, co phai thang nhuan)"""
    j = d.toordinal() + 1721425
    k = floor((j - 2415021.076998695) / 29.530588853) + 1
    while _soc(k) > j:
        k -= 1
    a = _thang_11(d.year)
    if k < a:
        a = _thang_11(d.year - 1)
    b = _thang_11(d.year + (a == _thang_11(d.year)))
    lech, nhuan = k - a, False
    if b - a == 13:  # nam nhuan: thang dau tien khong co trung khi
        i = next(i for i in range(1, 14) if _trung_khi(_soc(a + i)) == _trung_khi(_soc(a + i + 1)))
        nhuan = lech == i
        lech -= lech >= i
    return j - _soc(k) + 1, (lech + 10) % 12 + 1, nhuan


# ---------- chon logo ----------
def dip(d):
    """Ma dip le cua ngay d. Trung nhau thi ngay nghi theo luat truoc, roi toi dip gan ngay d nhat."""
    if (am := am_lich(d))[1] == 12 and am[0] >= 23:
        return "tet"
    ung = []
    for thu_tu, (ma, (luat, la_am, ngay, thang, truoc, sau)) in enumerate(LE.items()):
        for lech in range(-sau, truoc + 1):
            x = d + timedelta(lech)
            if (am_lich(x) if la_am else (x.day, x.month, False)) == (ngay, thang, False):
                ung.append((not luat, abs(lech), thu_tu, ma))
    return min(ung)[3] if ung else THUONG


def logo(bat, d=None):
    """Ma va thong so hieu ung cua logo hom nay. bat: nguoi dung co cho doi theo ngay le khong."""
    ma = dip(d or date.today()) if bat else THUONG
    return {"ma": ma, **json.loads((DAY / "logo.json").read_text(encoding="utf-8"))[ma]}
