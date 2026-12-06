"""گزارش صبحگاهی یکجا: خروجی ۶ گزارش ساعت ۵ صبح را در یک آلبوم عکس + چند پیام متنی پشت‌سرهم می‌فرستد.

هر گزارش با DIGEST_DIR=<پوشه> اجرا می‌شود و پیام‌هایش (به‌جای ارسال) در <پوشه>/<نام>.jsonl ذخیره می‌شود.
اجرا: python3 market_summary/digest.py <پوشه>
"""
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import summary as S  # noqa: E402

ORDER = [('report', '🧭 بازار و نظر تحلیلگران'), ('gainers', '🚀 آمریکا: رشد قیمت بیش از ۱۰٪'),
         ('fund_growth', '📈 آمریکا: رشد سود بیش از ۱۰٪'), ('losers', '📉 آمریکا: افت قیمت بیش از ۱۰٪'),
         ('fund_decline', '📉 آمریکا: افت سود بیش از ۱۰٪'), ('jp_growth', '🇯🇵 ژاپن'),
         ('cn_growth', '🇨🇳 چین'), ('tw_growth', '🇹🇼 تایوان'), ('in_growth', '🇮🇳 هند'), ('polymarket', '🔮 پیش‌بینی پلی‌مارکت سهام')]
# گزارش دوم (حدود ۰۸:۴۰ تهران): هوش مصنوعی، احتمال رشد، فارکس، سرمایه‌گذاران بزرگ
ORDER2 = [('ai_report', '🤖 سهام هوش مصنوعی'), ('growth_report', '🚀 احتمال رشد تکنیکال و بنیادی'),
          ('scorecard_all', '📊 کارنامه‌ی هفتگی ایجنت‌ها'), ('cot', '💱 فارکس — موقعیت معامله‌گران بزرگ'), ('run', '🏦 سرمایه‌گذاران بزرگ (Dataroma)')]
SLOTS = {'morning': ('☀️ گزارش صبحگاهی', ORDER), 'morning2': ('🌤 گزارش میان‌صبح', ORDER2)}
FA = str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹')


def short_ai(text):
    """خلاصه‌ی گزارش هوش مصنوعی: عنوان، هشدار بازار (جمله‌ی اول)، فهرست فعلی و نام نامزدها."""
    out, sec = [], None
    for ln in text.split('\n'):
        s = ln.strip()
        if not s:
            continue
        if s.startswith('<b>🤖'):
            out.append(s)
        elif s.startswith('🌧'):
            out.append(re.split(r'(?<=[.؛])\s', s, maxsplit=1)[0])
        elif s.startswith('📋'):
            out.append(s)
        elif s.startswith('🔭'):
            sec = 'cand'
            out.append('🔭 <b>نامزدهای بعدی:</b> ')
        elif s.startswith(('🌐', '🔔')):
            sec = None
        elif s.startswith('•') and sec == 'cand':
            m = re.match(r'•\s*(<b>[^<]+</b>)', s)
            if m:
                out[-1] += ('' if out[-1].endswith(' ') else '، ') + m.group(1)
    return '\n'.join(out) if len(out) >= 2 else text


def visual(d):
    """گزارش میان‌صبح تصویری: یک کارت خلاصه، یک کارت جدا برای هر سهم، و یک پیام متنی کوتاه."""
    import datetime as dt
    import visual as V
    g = json.load(open(os.path.join(d, 'growth_visual.json'), encoding='utf-8'))
    cot = None
    if os.path.exists(os.path.join(d, 'cot_visual.json')):
        cot = json.load(open(os.path.join(d, 'cot_visual.json'), encoding='utf-8'))
    cover = V.cover(g, cot, os.path.join(d, 'cover.png'))
    today = dt.date.today().strftime('%Y/%m/%d').translate(FA)
    rows = [r for r in g['rows'] if r.get('card')]
    cap = (f'<b>🌤 گزارش میان‌صبح — {today}</b>\n'
           f'خلاصه‌ی روز در یک نگاه. نمودار و کارت هر سهم ({len(rows)} سهم) در عکس‌های بعدی، به همین ترتیب.').translate(FA)
    photos = [(cover, cap)] + [(os.path.join(d, r['card']), r['caption']) for r in rows]
    texts = []
    if os.path.exists(os.path.join(d, 'ai_report.jsonl')):
        for line in open(os.path.join(d, 'ai_report.jsonl'), encoding='utf-8'):
            body = json.loads(line)['data'].get('text') or ''
            if body.strip():
                texts.append(short_ai(body.strip()))
    if g.get('others'):
        texts.append('🚀 <b>سهم‌های دیگری که از هر دو صافی گذشتند:</b> ' + '، '.join(g['others']))
    for name, title in (('scorecard_all', '📊 کارنامه‌ی هفتگی ایجنت‌ها'), ('run', '🏦 سرمایه‌گذاران بزرگ (Dataroma)')):
        p = os.path.join(d, name + '.jsonl')
        if os.path.exists(p):
            texts.append(f'<b>{title}</b>')
            for line in open(p, encoding='utf-8'):
                r = json.loads(line)
                body = r['data'].get('text') or r['data'].get('caption') or ''
                if r.get('photo'):
                    photos.append((os.path.join(d, r['photo']), title))
                if body.strip():
                    texts.append(body.strip())
    texts.append('<i>📖 راهنمای کارت‌ها: «ارزش» = قیمت ÷ ارزش ذاتی تخمینی (زیر ۰٫۸ ارزان، بالای ۱٫۲ گران). '
                 '«کیفیت» = امتیاز کیفیت رشد از ۵. «ریسک» = فاصله‌ی قیمت تا حد ضرر (حداکثر ۸٪). '
                 'سهم‌ها هم از صافی نمودار و حجم گذشته‌اند و هم دست‌کم ۲ معیار مالی را دارند. صرفاً برای بررسی بیشتر؛ توصیه‌ی خرید نیست.</i>')
    tok = os.getenv('TELEGRAM_BOT_TOKEN', '')
    chats = [c.strip() for c in os.getenv('TELEGRAM_CHAT_ID', '').split(',') if c.strip() and c.strip() != 'none']
    lines = '\n\n'.join(texts).split('\n')
    print(cap, *[c for _, c in photos[1:]], '\n'.join(lines)[:3000], sep='\n---\n')
    ok = True
    for cid in chats:
        for png, c in photos:
            with open(png, 'rb') as f:
                ok &= S.tg_post(tok, cid, 'sendPhoto', data={'chat_id': cid, 'caption': c[:1024], 'parse_mode': 'HTML'},
                                files={'photo': f})
        for ch in S.chunks(lines, limit=3900):
            ok &= S.tg_post(tok, cid, 'sendMessage', data={'chat_id': cid, 'text': ch, 'parse_mode': 'HTML',
                                                           'disable_web_page_preview': 'true'})
    return 0 if ok else 2


def main(d, slot='morning'):
    import datetime as dt
    if slot == 'morning2' and os.getenv('DIGEST_STYLE', 'visual') == 'visual' \
            and os.path.exists(os.path.join(d, 'growth_visual.json')):
        try:
            return visual(d)
        except Exception as ex:
            import traceback
            traceback.print_exc()
            print('⚠️ گزارش تصویری نشد؛ نسخه‌ی متنی فرستاده می‌شود', ex, file=sys.stderr)
    title_main, order = SLOTS[slot]
    photos, texts, have, missing = [], [], [], []
    for name, title in order:
        p = os.path.join(d, name + '.jsonl')
        if not os.path.exists(p):
            missing.append(title)
            continue
        have.append(title)
        texts.append(f'━━━━━━━━━━\n<b>{title}</b>')
        for line in open(p, encoding='utf-8'):
            r = json.loads(line)
            body = r['data'].get('text') or r['data'].get('caption') or ''
            if r.get('photo'):
                photos.append((os.path.join(d, r['photo']), title))
            if body.strip():
                texts.append(body.strip())
    if not have:
        print('nothing to send')
        return 0 if slot != 'morning' else 1
    today = dt.date.today().strftime('%Y/%m/%d').translate(FA)
    head = [f'<b>{title_main} — {today}</b>',
            'در این گزارش: ' + '، '.join(t for t in have)]
    if missing and slot == 'morning':
        head.append('<i>⚠️ امروز نرسید: ' + '، '.join(missing) + '</i>')
    if photos:
        head.append(f'<i>🖼 {len(photos)} جدول در آلبوم بالا (به همان ترتیب).</i>'.translate(FA))
    tok = os.getenv('TELEGRAM_BOT_TOKEN', '')
    chats = [c.strip() for c in os.getenv('TELEGRAM_CHAT_ID', '').split(',') if c.strip() and c.strip() != 'none']
    lines = '\n'.join(head + [''] + texts).split('\n')
    ok = True
    print('\n'.join(lines)[:3000])
    for cid in chats:
        for i in range(0, len(photos), 10):
            part = photos[i:i + 10]
            files, media = {}, []
            for k, (png, title) in enumerate(part):
                files[f'p{k}'] = open(png, 'rb')
                media.append({'type': 'photo', 'media': f'attach://p{k}', 'caption': title})
            if len(part) == 1:
                ok &= S.tg_post(tok, cid, 'sendPhoto', data={'chat_id': cid, 'caption': part[0][1]},
                                files={'photo': files['p0']})
            else:
                ok &= S.tg_post(tok, cid, 'sendMediaGroup', data={'chat_id': cid, 'media': json.dumps(media, ensure_ascii=False)},
                                files=files)
            for f in files.values():
                f.close()
        for ch in S.chunks(lines, limit=3900):
            ok &= S.tg_post(tok, cid, 'sendMessage', data={'chat_id': cid, 'text': ch, 'parse_mode': 'HTML',
                                                           'disable_web_page_preview': 'true'})
    return 0 if ok else 2


if __name__ == '__main__':
    os.environ.pop('DIGEST_DIR', None)
    sys.exit(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'morning'))
