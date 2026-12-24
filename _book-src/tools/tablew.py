"""표 열 너비: 각 칸 글 길이를 보고 표 높이(줄 수 합)가 가장 작아지도록 열 너비를 정한다.
결과는 <colgroup>의 % 너비로 넣는다. (table.grid, table.info는 건드리지 않음)"""
import re, html
from functools import lru_cache
from PIL import ImageFont

FONT = ImageFont.truetype('/usr/share/fonts/truetype/nanum/NanumBarunGothic.ttf', 15)
W = 740          # 본문 폭(px)
PAD = 26         # 칸 좌우 여백 + 테두리
STEP = 6
IMGCELL = 168    # 칸 안 그림이 들어갈 폭

@lru_cache(maxsize=None)
def tw(s, bold=False):
    return FONT.getlength(s) * (1.06 if bold else 1.0)

def cell_lines(text):
    t = re.sub(r'<br\s*/?>', '\n', text)
    t = html.unescape(re.sub(r'<[^>]+>', '', t))
    return [l.strip() for l in t.split('\n')]

def nlines(lines, width, bold):
    n = 0
    for l in lines:
        if not l: n += 1; continue
        cur = 0; k = 1; sp = tw(' ')
        for w in l.split():
            ww = tw(w, bold)
            if ww > width:                      # 긴 낱말은 쪼개짐
                if cur: k += 1
                k += int(ww // width); cur = ww % width
                continue
            if cur == 0: cur = ww
            elif cur + sp + ww <= width: cur += sp + ww
            else: k += 1; cur = ww
        n += k
    return n

def parse(table):
    rows = []
    occupied = {}
    for ri, tr in enumerate(re.findall(r'<tr>(.*?)</tr>', table, re.S)):
        row = []; ci = 0
        for m in re.finditer(r'<(th|td)([^>]*)>(.*?)</\1>', tr, re.S):
            while (ri, ci) in occupied: ci += 1
            attrs = m.group(2)
            rs = int((re.search(r'rowspan="(\d+)"', attrs) or [0, 1])[1])
            cs = int((re.search(r'colspan="(\d+)"', attrs) or [0, 1])[1])
            row.append(dict(c=ci, cs=cs, rs=rs, lines=cell_lines(m.group(3)), bold=m.group(1) == 'th' or '<b>' in m.group(3), img=IMGCELL if 'class="cellimg"' in m.group(3) else 0))
            for r in range(ri, ri + rs):
                for c in range(ci, ci + cs): occupied[(r, c)] = 1
            ci += cs
        rows.append(row)
    return rows

def height(rows, widths):
    tot = 0
    for row in rows:
        h = 1
        for cell in row:
            if cell['cs'] > 1: continue
            w = widths[cell['c']] - PAD
            h = max(h, nlines(cell['lines'], max(w, 10), cell['bold']) / cell['rs'])
        tot += h
    return tot

def solve(rows):
    nc = max((c['c'] + c['cs'] for r in rows for c in r), default=0)
    if nc < 2: return None
    longest = [0] * nc; total = [0] * nc; maxline = [0] * nc
    for r in rows:
        for c in r:
            if c['cs'] > 1: continue
            longest[c['c']] = max(longest[c['c']], c['img']); maxline[c['c']] = max(maxline[c['c']], c['img'])
            for l in c['lines']:
                for w in l.split(): longest[c['c']] = max(longest[c['c']], tw(w, c['bold']))
                maxline[c['c']] = max(maxline[c['c']], tw(l, c['bold']))
                total[c['c']] += tw(l, c['bold'])
    mins = [min(max(lg, 36), 190) + PAD for lg in longest]
    maxs = [ml + PAD + 2 for ml in maxline]
    widths = [min(a, b) for a, b in zip(mins, maxs)]
    if sum(widths) >= W:
        s = sum(widths); return [w / s for w in widths]
    left = W - sum(widths)
    cur = height(rows, widths)
    while left >= STEP:
        best = None
        for i in range(nc):
            if widths[i] >= maxs[i]: continue
            widths[i] += STEP; h = height(rows, widths); widths[i] -= STEP
            gain = cur - h
            if best is None or gain > best[0] + 1e-9 or (abs(gain - best[0]) < 1e-9 and total[i] > total[best[1]]): best = (gain, i)
        if best is None: break
        if best[0] <= 0:
            # 더 줄일 줄이 없으면 남은 폭은 글이 긴 칸부터 늘린다 (한 번에 한 걸음씩)
            # 단, 한 걸음으로 줄이 줄지 않아도 몇 걸음 더 가면 줄 수 있으니 조금 앞을 내다본다
            look = None
            for i in range(nc):
                for k in range(2, 12):
                    if widths[i] + STEP * k > maxs[i] or STEP * k > left: break
                    widths[i] += STEP * k; h = height(rows, widths); widths[i] -= STEP * k
                    if h < cur - 1e-9:
                        g = (cur - h) / k
                        if look is None or g > look[0]: look = (g, i, k)
                        break
            if look:
                widths[look[1]] += STEP * look[2]; left -= STEP * look[2]; cur = height(rows, widths); continue
            break
        widths[best[1]] += STEP; left -= STEP; cur = height(rows, widths)
    if left > 0:                                 # 남는 폭은 지금 너비 비율대로 나눔
        s = sum(widths); widths = [w + left * w / s for w in widths]
    s = sum(widths)
    return [w / s for w in widths]

# ── 낱말이 칸 안에서 쪼개지는 표만 다시 잰다 ──
# 화면에서 표가 가장 좁아지는 폭(NARROW)과 웹 글꼴(나눔보다 조금 넓음)로 확인해서,
# 낱말이 끊기는 열이 있으면 모든 열이 가장 긴 낱말보다 넓게 되도록 새로 나눈다.
# 그래도 모자라면 칸 여백과 글자를 조금 줄인 촘촘한 표(class="dn")로 만든다.
NARROW = 654      # 본문 안 표
NARROW_BOX = 604  # 상자(잠깐만요, 심화학습 등) 안 표
WEBF = 1.08
def pieces(l):
    # 밑줄·붙임표·빗금 뒤, 여는 괄호 앞에서는 줄이 바뀌어도 된다
    return [p for w in l.split() if '://' not in w for p in re.split(r'(?<=[_\-/])|(?=\()', w) if p]

def need(rows, nc):
    n = [0] * nc
    for r in rows:
        for c in r:
            if c['cs'] > 1: continue
            for l in c['lines']:
                for w in pieces(l): n[c['c']] = max(n[c['c']], tw(w, c['bold']) * WEBF)
    return n

def refit(rows, fr, W=NARROW):
    nc = len(fr); n = need(rows, nc)
    if all(w <= f * W - PAD + 3 for w, f in zip(n, fr)): return fr, False   # 3px는 글꼴 폭 어림의 오차
    for dense, scale, pad in ((False, 1.0, PAD), (True, 14 / 15, 13)):
        mins = [w * scale + pad + 1 for w in n]
        if sum(mins) <= W: break
    s = sum(mins)
    if s >= W: return [m / s for m in mins], True
    # 모자란 열만 필요한 만큼 넓히고, 그만큼은 여유 있는 열에서 비율대로 덜어 온다
    w = [f * W for f in fr]
    short = sum(max(0, m - x) for m, x in zip(mins, w)); room = sum(max(0, x - m) for m, x in zip(mins, w))
    w = [m if x < m else x - (x - m) * short / room for m, x in zip(mins, w)]
    s = sum(w); return [x / s for x in w], dense

def apply(body):
    def in_box(pos):
        a = body.rfind('<aside', 0, pos); return a >= 0 and '</aside>' not in body[a:pos]
    def fix(m):
        t = m.group(0); open_tag = m.group(1)
        if 'class="grid"' in open_tag or 'class="info"' in open_tag or '<colgroup' in t: return t
        rows = parse(t)
        fr = solve(rows)
        if not fr: return t
        old = fr; fr, dense = refit(rows, fr, NARROW_BOX if in_box(m.start()) else NARROW)
        cols = '<colgroup>' + ''.join(f'<col style="width:{f*100:.1f}%">' for f in fr) + '</colgroup>'
        nc = len(fr)
        tag = open_tag.replace('<table', f'<table data-cw="{nc}"', 1)
        if dense: tag = tag.replace('<table', '<table class="dn"', 1) if 'class="' not in tag else tag.replace('class="', 'class="dn ', 1)
        rest = t[len(open_tag):]
        if fr is not old: rest = re.sub(r'(?<=\w)_(?=\w)(?![^<]*>)', '_<wbr>', rest)
        cap = re.match(r'(<caption>.*?</caption>)', rest, re.S)
        if cap: return tag + cap.group(1) + cols + rest[cap.end():]
        return tag + cols + rest
    return re.sub(r'(<table[^>]*>).*?</table>', fix, body, flags=re.S)
