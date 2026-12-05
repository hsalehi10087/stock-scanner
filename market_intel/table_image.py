"""جدول تصویری مشترک گزارش‌های ژاپن، چین، تایوان و هند (همان قالب جدول آمریکا: نماد، نام شرکت، رشد قیمت، رشد سود، کیفیت).

همه‌ی سرستون‌ها و نام شرکت‌ها انگلیسی‌اند تا به فونت/شکل‌دهی فارسی نیاز نباشد. متن فارسی (عنوان و راهنما) در کپشن و پیام تلگرام می‌آید.
"""
import os
import re
import sys
import tempfile

CJK = re.compile(r'[　-〿぀-ヿ㐀-䶿一-鿿＀-￯가-힯]')


def clean_name(name, limit=30):
    s = CJK.sub('', str(name or '')).strip(' -,/()')
    for cut in (' - ', ' Common', ' Class', ' Ordinary', ' Co., Ltd.', ' Co.,Ltd.'):
        s = s.split(cut)[0]
    return s[:limit]


def en_name(sym):
    """نام انگلیسی شرکت از Yahoo، بدون حرف چینی/ژاپنی؛ اگر نبود رشته‌ی خالی."""
    try:
        import yfinance as yf
        info = yf.Ticker(sym).get_info()
        return clean_name(info.get('shortName') or info.get('longName') or '')
    except Exception:
        return ''


def render(rows, path, title, chg_label):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    cells = []
    for r in rows:
        cells.append([r['ticker'], clean_name(r.get('name')) or '-', f"+{float(r['price_chg']):.1f}%",
                      f"+{float(r['ni_growth']):.0f}%", f"{r['qs']}/5" if r.get('qs') is not None else '-'])
    heads = ['TICKER', 'COMPANY', chg_label, 'NET PROFIT', 'QUALITY']
    fig, ax = plt.subplots(figsize=(11, 0.45 * (len(cells) + 2) + 0.6))
    ax.axis('off')
    ax.set_title(title, fontsize=13, fontweight='bold', pad=10)
    t = ax.table(cellText=cells, colLabels=heads, loc='center', cellLoc='center')
    t.auto_set_font_size(False)
    t.set_fontsize(11)
    t.scale(1, 1.5)
    widths = {0: 0.15, 1: 0.40, 2: 0.17, 3: 0.14, 4: 0.14}
    for (i, j), cell in t.get_celld().items():
        cell.set_width(widths[j])
        cell.set_edgecolor('#9ca3af')
        txt = cell.get_text()
        txt.set_fontweight('bold')
        if i == 0:
            cell.set_facecolor('#1f2937')
            txt.set_color('white')
        else:
            cell.set_facecolor('#f3f4f6' if i % 2 else 'white')
            if j in (2, 3):
                txt.set_color('#15803d')
    fig.savefig(path, dpi=160, bbox_inches='tight', facecolor='white')
    plt.close(fig)


def send(S, Q, token, chat_ids, rows, head_lines, title, chg_label, empty_text, limit=30):
    """rows خالی → همان پیام متنی قبلی؛ وگرنه عکس جدول + پیام متنی راهنمای کیفیت."""
    ok = True
    if not rows:
        for cid in chat_ids:
            ok &= S.tg_post(token, cid, 'sendMessage', data={'chat_id': cid, 'parse_mode': 'HTML',
                                                            'text': '\n'.join(head_lines + ['', empty_text])})
        return ok
    png = os.path.join(tempfile.mkdtemp(), 'table.png')
    render(rows[:limit], png, title, chg_label)
    more = f'\nبقیه در فایل تاریخچه‌ی ریپو ثبت شده است.' if len(rows) > limit else ''
    for cid in chat_ids:
        with open(png, 'rb') as f:
            ok &= S.tg_post(token, cid, 'sendPhoto', data={'chat_id': cid, 'caption': '\n'.join(head_lines) + more,
                                                          'parse_mode': 'HTML'}, files={'photo': f})
        ok &= S.tg_post(token, cid, 'sendMessage', data={'chat_id': cid, 'parse_mode': 'HTML',
                                                        'text': '\n'.join([Q.best_line(rows), Q.LEGEND])})
    return ok
