#!/usr/bin/env python3
"""جزوه‌هایی که امروز باید خلاصه شوند را چاپ می‌کند، هر کدام در یک خط.

قاعده:
- اگر barname.csv ردیف دارد: ردیف‌هایی که تاریخشان امروز یا قبل از امروز است (به وقت تهران، تاریخ شمسی)،
  PDFشان در jozve/ هست و هنوز خلاصه ندارند. قدیمی‌ترها اول، حداکثر ۳ تا در هر اجرا.
- اگر barname.csv ردیفی ندارد: اولین PDF بدون خلاصه، به ترتیب شماره‌ی جلسه (S<n>).

استفاده: python3 rahnama/emruz.py          (از ریشه‌ی مخزن)
         python3 rahnama/emruz.py --check  (فقط بررسی جدول و گزارش ایرادها)
"""
import csv
import datetime as dt
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAX_PER_RUN = 3
DIGITS = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')


def g2j(gy, gm, gd):
    """تبدیل تاریخ میلادی به شمسی."""
    g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    gy2 = gy + 1 if gm > 2 else gy
    days = 355666 + (365 * gy) + ((gy2 + 3) // 4) - ((gy2 + 99) // 100) + ((gy2 + 399) // 400) + gd + g_d_m[gm - 1]
    jy = -1595 + (33 * (days // 12053))
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    if days < 186:
        jm, jd = 1 + days // 31, 1 + days % 31
    else:
        jm, jd = 7 + (days - 186) // 30, 1 + (days - 186) % 30
    return jy, jm, jd


def today_jalali():
    tehran = dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=3, minutes=30)
    return g2j(tehran.year, tehran.month, tehran.day)


def parse_date(text):
    t = text.strip().translate(DIGITS)
    m = re.fullmatch(r'(\d{2,4})\s*[/\-.]\s*(\d{1,2})\s*[/\-.]\s*(\d{1,2})', t)
    if not m:
        return None
    y, mo, d = map(int, m.groups())
    if y < 100:
        y += 1400
    if not (1 <= mo <= 12 and 1 <= d <= 31):
        return None
    return (y, mo, d)


def pdf_name(text):
    n = text.strip().translate(DIGITS)
    if n and not n.lower().endswith('.pdf'):
        n += '.pdf'
    return n


def done(pdf):
    return os.path.exists(os.path.join(ROOT, 'kholase', os.path.splitext(pdf)[0] + '.html'))


def session_key(name):
    m = re.match(r'[sS](\d+)', name)
    return (0, int(m.group(1)), name) if m else (1, 0, name)


def read_plan():
    path = os.path.join(ROOT, 'barname.csv')
    rows, problems = [], []
    if not os.path.exists(path):
        return rows, problems
    with open(path, encoding='utf-8-sig', newline='') as f:
        for i, r in enumerate(csv.reader(f), 1):
            if i == 1 or not r or not any(c.strip() for c in r):
                continue
            date = parse_date(r[0]) if r else None
            name = pdf_name(r[1]) if len(r) > 1 else ''
            if not date or not name:
                problems.append(f'ردیف {i}: تاریخ یا اسم جزوه خوانا نیست: {",".join(r)}')
                continue
            rows.append((date, i, name))
    return rows, problems


def main():
    jozve = os.path.join(ROOT, 'jozve')
    pdfs = sorted((f for f in os.listdir(jozve) if f.lower().endswith('.pdf')), key=session_key) if os.path.isdir(jozve) else []
    rows, problems = read_plan()
    today = today_jalali()

    if '--check' in sys.argv:
        print('امروز: %d/%02d/%02d' % today)
        for date, i, name in sorted(rows):
            state = 'ساخته شده' if done(name) else ('PDF نیست' if name not in pdfs else ('موعدش رسیده' if date <= today else 'منتظر'))
            print('%d/%02d/%02d  %s  %s' % (*date, name, state))
        for p in problems:
            print(p)
        return

    if rows:
        due = [name for date, i, name in sorted(rows) if date <= today and name in pdfs and not done(name)]
        seen, out = set(), []
        for n in due:
            if n not in seen:
                seen.add(n)
                out.append(n)
        print('\n'.join(out[:MAX_PER_RUN]))
    else:
        nxt = next((p for p in pdfs if not done(p)), None)
        if nxt:
            print(nxt)


if __name__ == '__main__':
    main()
