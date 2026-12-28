#!/usr/bin/env python3
"""یادآور مرور با فاصله: هر روز خلاصه‌هایی را که موعد مرورشان رسیده با بات تلگرام دوباره می‌فرستد.

موعد مرور از روزی حساب می‌شود که خلاصه اولین بار در kholase/ قرار گرفته (از تاریخچه‌ی git):
۱، ۳، ۷ و ۲۱ روز بعد.

استفاده:
  python3 rahnama/morur.py            ارسال مرور امروز (به TOKEN و CHAT_ID در محیط نیاز دارد)
  python3 rahnama/morur.py --dry      فقط نشان می‌دهد امروز چه چیزی فرستاده می‌شود
  MORUR_DATE=2026-12-29               برای امتحان، «امروز» را عوض می‌کند (تاریخ میلادی)
"""
import datetime as dt
import glob
import json
import os
import subprocess
import sys
import urllib.request
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from emruz import ROOT, g2j  # noqa: E402

OFFSETS = [1, 3, 7, 21]
TEHRAN = dt.timezone(dt.timedelta(hours=3, minutes=30))
MONTHS = ['فروردین', 'اردیبهشت', 'خرداد', 'تیر', 'مرداد', 'شهریور', 'مهر', 'آبان', 'آذر', 'دی', 'بهمن', 'اسفند']
WEEKDAYS = ['دوشنبه', 'سه‌شنبه', 'چهارشنبه', 'پنجشنبه', 'جمعه', 'شنبه', 'یکشنبه']
FA = str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹')


def fa(x):
    return str(x).translate(FA)


def today():
    forced = os.environ.get('MORUR_DATE', '').strip()
    if forced:
        return dt.date.fromisoformat(forced)
    return dt.datetime.now(TEHRAN).date()


def added_on(path):
    out = subprocess.run(['git', 'log', '--diff-filter=A', '--format=%cI', '--', path],
                         cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    if not out:
        return None
    return dt.datetime.fromisoformat(out[-1]).astimezone(TEHRAN).date()


def due(day):
    items = []
    for path in sorted(glob.glob(os.path.join(ROOT, 'kholase', '*.html'))):
        rel = os.path.relpath(path, ROOT)
        start = added_on(rel)
        if start is None:
            continue
        gap = (day - start).days
        if gap in OFFSETS:
            items.append((gap, rel))
    return sorted(items, reverse=True)


def message(day, items):
    jy, jm, jd = g2j(day.year, day.month, day.day)
    lines = [f'🔁 مرور امروز، {WEEKDAYS[day.weekday()]} {fa(jd)} {MONTHS[jm - 1]}', '']
    for gap, rel in items:
        name = os.path.splitext(os.path.basename(rel))[0]
        when = 'دیروز' if gap == 1 else f'{fa(gap)} روز پیش'
        lines.append(f'• {name}: {when} خوندی (مرور {fa(OFFSETS.index(gap) + 1)} از {fa(len(OFFSETS))})')
    lines += ['', 'اول فلش‌کارت‌ها رو بزن و اونایی که بلد نبودی رو علامت بزن. بعد تله‌ها رو یه نگاه بنداز و خودآزمایی آخر صفحه رو حل کن.']
    return '\n'.join(lines)


def post(token, method, fields, files=()):
    boundary = uuid.uuid4().hex
    body = bytearray()
    for k, v in fields.items():
        body += f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n'.encode() + str(v).encode() + b'\r\n'
    for k, path in files:
        name = os.path.basename(path)
        with open(path, 'rb') as f:
            data = f.read()
        body += (f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"; filename="{name}"\r\n'
                 'Content-Type: text/html\r\n\r\n').encode() + data + b'\r\n'
    body += f'--{boundary}--\r\n'.encode()
    req = urllib.request.Request(f'https://api.telegram.org/bot{token}/{method}', data=bytes(body),
                                 headers={'Content-Type': f'multipart/form-data; boundary={boundary}'})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            res = json.load(r)
    except urllib.error.HTTPError as e:
        res = json.loads(e.read() or b'{}')
    if not res.get('ok'):
        raise SystemExit(f'ارسال {method} نشد: {res.get("description", res)}')


def main():
    day = today()
    items = due(day)
    if not items:
        print('امروز مروری نیست.')
        return
    text = message(day, items)
    print(text)
    print('فایل‌ها:', ', '.join(rel for _, rel in items))
    if '--dry' in sys.argv:
        return

    token = ''.join(os.environ.get('TOKEN', '').split())
    chat = ''.join(os.environ.get('CHAT_ID', '').split())
    if not token or not chat:
        raise SystemExit('TELEGRAM_BOT_TOKEN یا TELEGRAM_CHAT_ID توی Secrets ریپو تنظیم نشده.')

    post(token, 'sendMessage', {'chat_id': chat, 'text': text})
    paths = [os.path.join(ROOT, rel) for _, rel in items]
    if len(paths) == 1:
        post(token, 'sendDocument', {'chat_id': chat}, [('document', paths[0])])
    else:
        for i in range(0, len(paths), 10):
            chunk = paths[i:i + 10]
            if len(chunk) == 1:
                post(token, 'sendDocument', {'chat_id': chat}, [('document', chunk[0])])
                continue
            media = [{'type': 'document', 'media': f'attach://f{j}'} for j in range(len(chunk))]
            post(token, 'sendMediaGroup', {'chat_id': chat, 'media': json.dumps(media)},
                 [(f'f{j}', p) for j, p in enumerate(chunk)])
    print(f'فرستاده شد: {len(paths)} خلاصه برای مرور')


if __name__ == '__main__':
    main()
