"""『손으로 배우는 인공지능』 웹판 만들기.
원본: book/ (절마다 글 파일 하나). 결과: site/ (HTML).
사용: python3 tools/build_book.py  [--out 다른폴더] [--pdf 내부 확인용]
표시 규칙은 book/고치는법.md."""
import sys, os, re, json, html, hashlib
sys.path.insert(0, os.path.dirname(__file__))
from alts import ALT
from paper_figs import PAPER
import tablew

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.environ.get('BOOK_OUT') or os.path.join(ROOT, 'site')   # 결과 폴더(그림·assets도 여기 있음)
IMGMAP = json.load(open(os.path.join(OUT, 'img', '_map.json')))
LAB_URL = 'https://mlfundamentals.github.io/making-ai/'
PARENT_URL = 'https://www.yes24.com/product/goods/125580588'  # 선행 권장 도서 판매 페이지 (2026-12-23 저자 지정)
SERIES = '『인공지능 구조 원리 교과서』 실습편'
TITLE = '손으로 배우는 인공지능'
# 독자 현황: GoatCounter 사이트 코드(https://<코드>.goatcounter.com 의 <코드>). 비워 두면 세지 않고 현황 페이지도 만들지 않는다.
GC_CODE = 'making-ai'
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@600;700;900'
         '&amp;family=Noto+Sans+KR:wght@400;500;700&amp;family=JetBrains+Mono:wght@400;500;700&amp;display=swap">')
BOOK = os.path.join(ROOT, 'book')
SITE_URL = LAB_URL + 'book/'                 # 웹판 맨 위 주소(검색 등록·공유 미리보기용)
OG_IMAGE = SITE_URL + 'assets/og-cover.png'  # 공유 미리보기 그림(1200×630)
# 검색 사이트 소유 확인 태그(웹판 첫 화면에만 넣는다). 실습자료실 첫 화면(index.html)에도 같은 태그가 있다.
VERIFY = ['<meta name="google-site-verification" content="S--gsLiOr4o20PF5I8ikcvqB8LtTFwwp4iLG1aEQD8o">']

# ── 검색 설명 ────────────────────────────────────────────────
# book/설명.md : 쪽마다 검색 결과·공유 미리보기에 나오는 설명. '쪽: 설명' 한 줄씩.
def read_desc():
    d, f = {}, os.path.join(BOOK, '설명.md')
    if not os.path.exists(f): return d
    for l in open(f, encoding='utf-8').read().split('\n'):
        t = l.strip()
        if not t or t.startswith('#') or ':' not in t: continue
        k, v = t.split(':', 1); d[k.strip()] = v.strip()
    return d
DESC = read_desc()
SITEMAP = []                                 # 검색에 싣는 쪽(shell이 채움)
def page_url(path):
    """결과 폴더 안 경로 → 공개 주소. index.html은 떼어 폴더 주소로 쓴다(GoatCounter와 같게)."""
    return SITE_URL + re.sub(r'(^|/)index\.html$', r'\1', path)

# ── 책 구성 읽기 ─────────────────────────────────────────────
# book/책.md : 부와 장 순서, book/chN/장.md : 장 제목·여는 글·절 차례, book/chN/<절>.md : 절 본문
def read_book():
    parts, order = [], []
    for l in open(os.path.join(BOOK, '책.md'), encoding='utf-8').read().split('\n'):
        t = l.strip()
        if not t or t.startswith('#'): continue
        m = re.fullmatch(r'\[(.+?) - (.+)\]', t)
        if m: parts.append(dict(name=m.group(1), desc=m.group(2), items=[])); continue
        if re.fullmatch(r'ch\d+', t): parts[-1]['items'].append(('ch', t)); order.append(t)
        else: parts[-1]['items'].append(('extra', t))
    return parts, order

def read_chapter(cid, part):
    L = open(os.path.join(BOOK, cid, '장.md'), encoding='utf-8').read().split('\n')
    m = re.fullmatch(r'# ([IVX]+)\. (.+)', L[0])
    ch = dict(roman=m.group(1), title=m.group(2), part=part, lead=[], toc=[])
    mode = None
    for l in L[1:]:
        if l.startswith('@실습폴더:'): ch['nbdir'] = l.split(':', 1)[1].strip(); continue
        if l.strip() == '@여는글': mode = 'lead'; continue
        if l.strip() == '@차례': mode = 'toc'; continue
        if mode == 'lead': ch['lead'].append(l)
        elif mode == 'toc' and l.strip():
            g = re.fullmatch(r'\[(\S+)\. (.+)\]', l.strip())
            ch['toc'].append(('group', g.group(1), g.group(2)) if g else ('page', l.strip()))
    while ch['lead'] and not ch['lead'][-1].strip(): ch['lead'].pop()
    return ch

BOOKPARTS, ORDER = read_book()
PARTNAME, PARTDESC, CHAPTERS = {}, {}, {}
for _n, _P in enumerate(BOOKPARTS, 1):
    PARTNAME[_n], PARTDESC[_n] = _P['name'], _P['desc']
    for _k, _c in _P['items']:
        if _k == 'ch': CHAPTERS[_c] = read_chapter(_c, _n)
def partname(): return PARTNAME[CH['part']]
def partlink(n):
    """위치 표시 줄의 부 이름: 목차의 그 부 자리로 간다."""
    return f'<a href="../front/toc.html#part{n}">{PARTNAME[n]}</a>'
def nbdir(): return CH.get('nbdir', '실습코드')
CH = None; CID = None
def use(cid):
    global CH, CID
    CID = cid; CH = CHAPTERS[cid]
def chname(): return f"{CH['roman']}. {CH['title']}"
def pdfname(cid=None): return f"part{CHAPTERS[cid or CID]['part']}-{cid or CID}.pdf"

e = lambda s: html.escape(s, quote=False)
ea = lambda s: html.escape(s, quote=True)

ICON = {
 'stop': '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M7 11V6a1.5 1.5 0 0 1 3 0v5M10 10V4.5a1.5 1.5 0 0 1 3 0V10M13 10V5.5a1.5 1.5 0 0 1 3 0V12M16 9a1.5 1.5 0 0 1 3 0v5a7 7 0 0 1-7 7h-1a6 6 0 0 1-5-3l-2.5-4.5a1.5 1.5 0 0 1 2.5-1.6L7 14"/></svg>',
 'bulb': '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2.1h5c0-.9.4-1.6 1-2.1A6 6 0 0 0 12 3z"/></svg>',
 'smile': '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M8.5 14.5a4.5 4.5 0 0 0 7 0M9 9.5h.01M15 9.5h.01"/></svg>',
 'deep': '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="10.5" cy="10.5" r="6"/><path d="M15 15l5.5 5.5"/></svg>',
 'think': '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .8-1 1.5v.7M12 17h.01"/></svg>',
 'notice': '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 11v2a1 1 0 0 0 1 1h3l6 4V6L7 10H4a1 1 0 0 0-1 1zM17 9a4 4 0 0 1 0 6M19.5 6.5a8 8 0 0 1 0 11"/></svg>',
}

def comment_split(line):
    q = None
    for i, ch in enumerate(line):
        if q:
            if ch == q: q = None
        elif ch in '"\'': q = ch
        elif ch == '#': return line[:i], line[i:]
    return line, ''

# 굵게: 글 파일에서 ⟦ ⟧로 감싼 부분 (코드·예시·표 칸)
BOPEN, BCLOSE = '⟦', '⟧'
def unmark(l):
    """'a⟦b⟧c' → ('abc', [F, T, F]), 굵게 표시가 있었는지"""
    out, fl, on = [], [], False
    for ch in l:
        if ch == BOPEN: on = True; continue
        if ch == BCLOSE: on = False; continue
        out.append(ch); fl.append(on)
    return ''.join(out), fl, (BOPEN in l or BCLOSE in l)
# 색 표시: ⟦파랑:글⟧처럼 이름을 붙이면 굵게 대신 원고의 글자색·바탕색을 넣는다. 겹쳐 쓸 수 있다.
MARKS = {'파랑': 'blue', '초록': 'green', '갈색': 'brown', '빨강': 'red', '분홍': 'pink', '남색': 'navy', '보라': 'purple',
         '형광': 'hl', '창': 'win', '빨간창': 'rwin', '라벨': 'lab', '내림': 'down'}
def marks(t):
    """이스케이프된 글의 ⟦이름:글⟧ → <span class="mk-…">, ⟦글⟧ → <b>"""
    pat = re.compile(r'⟦(' + '|'.join(MARKS) + r'):([^⟦⟧]*)⟧')
    keep = re.compile(r'⟦(?!(?:' + '|'.join(MARKS) + r'):)([^⟦⟧]*)⟧')
    while True:
        n = pat.sub(lambda m: f'<span class="mk-{MARKS[m[1]]}">{m[2]}</span>', keep.sub(r'<b>\1</b>', t))
        if n == t: return t
        t = n
def inl(t):
    """글자 이스케이프 + 굵게·색 표시"""
    return marks(e(t))

def code_html(lines, numbered, nums=None):
    out = []
    for j, raw in enumerate(lines):
        l, fl, em = unmark(raw)
        a, c = comment_split(l)
        n = nums[j] if nums else (j + 1 if numbered else None)
        if numbered and n is None:
            out.append('<span class="l gap" data-n="" aria-label="중략">⋯</span>'); continue
        dn = f' data-n="{n:02d}"' if numbered else ''
        if em:
            fa, fc = fl[:len(a)], fl[len(a):]
            out.append(f'<span class="l em"{dn}>' + _bhtml(a, fa) + (f'<span class="c">{_bhtml(c, fc)}</span>' if c else '') + '</span>')
            continue
        out.append(f'<span class="l"{dn}>' + e(a) + (f'<span class="c">{e(c)}</span>' if c else '') + '</span>')
    cls = 'code num' if numbered else 'code'
    return (f'<div class="{cls}"><div class="hd"><span>코드</span><button type="button" class="copy">복사</button></div>'
            f'<pre><code>' + ''.join(out) + '</code></pre></div>')

def _bhtml(t, fl):
    out, cur, on = '', '', False
    for ch, f in zip(t, fl):
        if f != on:
            out += (f'<b>{e(cur)}</b>' if on else e(cur)); cur, on = '', f
        cur += ch
    return out + (f'<b>{e(cur)}</b>' if on else e(cur))

XLSX_SRC = os.path.join(ROOT, 'book', 'ch2', 'II-2-6 모델 적용하기.xlsx')
def xlsx_fig(kind, cap, title=None):
    import openpyxl
    ws = openpyxl.load_workbook(XLSX_SRC).active
    v = lambda c: (ws[c].value or '').strip()
    fc = f'<figcaption>{e(cap)}</figcaption>' if cap else ''
    ft = f'<p class="figtitle">{e(title)}</p>' if title else ''
    if kind == 'table':
        rows = [[v(f'{c}{r}') for c in 'CDEF'] for r in range(5, 9)]
        t = '<div class="tw"><table class="cmp"><thead><tr>' + ''.join(f'<th scope="col">{e(x)}</th>' for x in rows[0]) + '</tr></thead><tbody>'
        for r in rows[1:]:
            t += f'<tr><th scope="row">{e(r[0])}</th>' + ''.join(f'<td>{e(x)}</td>' for x in r[1:]) + '</tr>'
        return f'<figure class="fig xl">{ft}{t}</tbody></table></div>{fc}</figure>'
    # 원고 그림(107쪽)과 같은 배치: 절차는 가운데 '학습 완료된 예측 모델' 칸 위에 서고,
    # 세로 화살표는 그 칸의 한가운데로 내려온다. 입력·결과 칸의 글자색도 원고를 따른다.
    ar = '<i aria-hidden="true">→</i>'
    steps = ''.join(f'<li><b>{e(v(f"I{r}"))}</b><span>{e(v(f"J{r}"))}</span></li>' for r in range(15, 27, 2))
    inp = '<br>'.join(e(x.strip()) for x in v('F29').split('\n'))
    res = re.sub(r'([\d.]+)$', r'<em>\1</em>', e(v('L29')))
    io = (f'<div class="io"><div class="in"><b>{e(v("F28"))}</b><span>{inp}</span></div>{ar}'
          f'<div class="m"><b>{e(v("I29"))}</b></div>{ar}'
          f'<div class="res"><b>{e(v("L28"))}</b><span>{res}</span></div></div>')
    return f'<figure class="fig xl proc">{ft}<ol class="steps">{steps}</ol><p class="down" aria-hidden="true">↓</p>{io}{fc}</figure>'

def linkify(t):
    t = e(t)
    return re.sub(r'(https?://[^\s,)]+)', lambda m: f'<a href="{ea(m.group(1))}">{m.group(1)}</a>', t)

def img_tag(f, lazy=True, cls=''):
    if f not in IMGMAP or f not in ALT:
        raise SystemExit(f'그림 {f!r}: site/img/_map.json(tools/add_figs.py)과 tools/alts.py(대체 글)에 먼저 넣어야 함')
    m = IMGMAP[f]
    cl = ' '.join(x for x in (cls, 'paper' if f in PAPER else '') if x)
    return (f'<img' + (f' class="{cl}"' if cl else '') + f' src="../img/{m["file"]}" width="{m["w"]}" height="{m["h"]}" alt="{ea(ALT[f])}"'
            + (f' style="width:{m["w"]}px"' if m.get('css') else (f' style="width:{m["dw"]}px"' if m.get('dw') and m['dw'] < 735 else ''))
            + (' loading="lazy"' if lazy else '') + ' decoding="async">')

BUILT = {}
def lab(p): return e(p.title) if p.no == 'end' else f'{e(p.no)}. {e(p.title)}'
class Page:
    def __init__(self, no, title, group):
        self.no, self.title, self.group = no, title, group
        self.parts, self.anchors = [], []

# ── 글 파일 읽기 ─────────────────────────────────────────────
# 표시 규칙은 book/고치는법.md 참고
ICONS = {'✋': 'stop', '💡': 'bulb', '😊': 'smile', '📢': 'notice', '🔍': 'deep', '🧐': 'think'}

def _fields(s):
    """'a.png | 설명: x | 출처: y' → ('a.png', {'설명': 'x', '출처': 'y'})"""
    ps = s.split(' | ')
    d = {}
    for x in ps[1:]:
        k, v = x.split(': ', 1) if ': ' in x else (x.rstrip(':'), '')
        d[k.strip()] = v
    return ps[0].strip(), d

def _cells(row):
    row = row.strip()
    assert row.startswith('|') and row.endswith('|'), row
    cs = re.split(r'(?<!\\)\|', row[1:-1])
    return [c.strip().replace('\\|', '|').replace('<br>', '\n') for c in cs]

ALIGN = {'가운데': 'c', '왼쪽': 'l', '오른쪽': 'r'}
def _align(t, where):
    ws = t.split()
    for w in ws:
        if w not in ALIGN: raise SystemExit(f'{where}: 정렬은 가운데/왼쪽/오른쪽 중에서: {t!r}')
    return [ALIGN[w] for w in ws]

def parse_blocks(L, where='?'):
    blocks, i = [], 0
    while i < len(L):
        l = L[i]
        if not l.strip(): i += 1; continue
        if l.startswith('```'):
            info = l[3:].strip(); j = i + 1
            while L[j] != '```': j += 1
            body = L[i+1:j]; i = j + 1
            kind, opt = _fields(info)
            if kind == '코드':
                if '번호없음' in opt:
                    blocks.append(('code0', body))
                else:
                    nums, code = [], []
                    for x in body:
                        if x.strip() in ('...', '…'): nums.append(None); code.append(''); continue
                        m = re.match(r'^(\d{2,3})(?: (.*))?$', x)
                        assert m, f'{where}: 코드 줄 앞에 번호가 없음: {x!r}'
                        nums.append(int(m.group(1))); code.append(m.group(2) or '')
                    blocks.append(('code', code, nums))
            elif kind == '실행결과':
                blocks.append(('result', body))
            elif kind == '예시':
                blocks.append(('sample', opt.get('제목'), body, int(opt['앞줄']) if '앞줄' in opt else None, '줄바꿈' in opt))
            else: raise SystemExit(f'{where}: 모르는 코드 상자 {info}')
            continue
        if l.startswith('==== '):
            head = l[5:].strip(); j = i + 1; fence = False
            while fence or L[j] != '====':
                if L[j].startswith('```'): fence = not fence
                j += 1
            icon = ICONS[head[:1]]; label = head[1:].strip()
            blocks.append(('call', icon, label, parse_blocks(L[i+1:j], where)))
            i = j + 1; continue
        if l.startswith(':::'):
            head = l[3:].strip(); j = i + 1
            while L[j] != ':::': j += 1
            body = L[i+1:j]; i = j + 1
            kind = head.split(' ')[0]; var = head[len(kind):].strip()
            if kind == '표':
                cap = note = None; rows = []; al = dict(col=None, row={})
                for x in body:
                    if x.startswith('제목: '): cap = x[4:]
                    elif x.startswith('주: '): note = x[3:]
                    elif x.startswith('정렬: '): al['col'] = _align(x[4:], where)
                    elif x.strip():
                        m = re.match(r'^(.*\|)\s*\{([^}]*)\}\s*$', x)
                        if m: al['row'][len(rows)] = _align(m.group(2), where); x = m.group(1)
                        rows.append(_cells(x))
                blocks.append(('table', var, cap, rows, note, al))
            elif kind == '표나란히':     # 작은 표 여럿을 옆으로 나란히(좁은 화면에서는 아래로)
                cap, col, tabs = None, None, []
                for x in body:
                    if x.startswith('제목: '): cap = x[4:]
                    elif x.startswith('정렬: '): col = _align(x[4:], where)
                    elif x.startswith('아래: '): tabs.append((x[4:], []))
                    elif x.strip(): tabs[-1][1].append(_cells(x))
                blocks.append(('tables', cap, tabs, col))
            elif kind == '그림상자':
                d = dict(title=None, img=None, cap=[], src=[])
                for x in body:
                    k, v = x.split(': ', 1)
                    if k == '제목': d['title'] = v
                    elif k == '그림': d['img'] = None if v == '준비 중' else v
                    elif k == '설명': d['cap'].append(v)
                    elif k == '출처': d['src'].append(v)
                blocks.append(('figbox', d))
            elif kind == '그림묶음':
                title = body[0].split(': ', 1)[1]
                items = [tuple(x.split(' | ')) for x in body[1:] if x.strip()]
                blocks.append(('figgrid', title, items))
            elif kind == '상자':
                blocks.append(('box', var, body))
            elif kind == 'AI대화':
                blocks.append(('aibox', body))
            elif kind == '목록':
                blocks.append(('list', [x for x in body if x.strip()]))
            else: raise SystemExit(f'{where}: 모르는 상자 {head}')
            continue
        if l.startswith('### '): blocks.append(('h4', l[4:])); i += 1; continue
        if l.startswith('## '): blocks.append(('h3', l[3:])); i += 1; continue
        if l.startswith('@['):
            m = re.match(r'^@\[([^\]]+)\] ?(.*)$', l); blocks.append(('lab', m.group(1), m.group(2))); i += 1; continue
        if l.startswith('@그림 '):
            f, d = _fields(l[4:])
            blocks.append(('fig', None if f == '준비 중' else [x.strip() for x in f.split(', ')], d)); i += 1; continue
        if l.startswith('@엑셀 '):
            f, d = _fields(l[4:]); blocks.append(('xlsx', f, d.get('설명'), d.get('제목'))); i += 1; continue
        if l.startswith('@코드셀 '): blocks.append(('celllabel', l[5:])); i += 1; continue
        if l.startswith('@여는인용 '): blocks.append(('epi', l[6:])); i += 1; continue
        if l.startswith('@이어서 '): blocks.append(('p', l[5:], True)); i += 1; continue
        if l.startswith('@'): raise SystemExit(f'{where}: 모르는 표시 {l[:30]}')
        blocks.append(('p', l[1:] if l.startswith('\\') else l, False)); i += 1
    return blocks

def read_page(path):
    L = open(path, encoding='utf-8').read().split('\n')
    assert L[0].startswith('# '), path
    title, nb, k = L[0][2:], None, 1
    if len(L) > 1 and L[1].startswith('@실습파일:'): nb = L[1].split(':', 1)[1].strip(); k = 2
    return title, nb, parse_blocks(L[k:], os.path.relpath(path, ROOT))

# ── 그리기 ──────────────────────────────────────────────────
def p_html(t):
    t = e(t)
    t = re.sub(r'!\[\]\(([^)]+)\)', lambda m: img_tag(html.unescape(m.group(1)), lazy=False, cls='inl'), t)
    t = re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)', lambda m: f'<a href="{m.group(2)}">{m.group(1)}</a>', t)
    t = re.sub(r'_\{([^{}]+)\}', r'<sub>\1</sub>', t)   # 아래첨자: w_{A0}
    return t

CELLBG = {'노랑': 'y', '회색': 'g', '하늘': 'b1', '파랑': 'b2', '남색': 'b3', '연파랑': 'b0'}
def table_html(var, cap, rows, note, al=None):
    # '@칸 노랑 글' 칸은 바탕색을 넣는다
    def bg(m):
        a = m[2]
        a = a.replace('class="', f'class="bg-{CELLBG[m[3]]} ') if 'class="' in a else a + f' class="bg-{CELLBG[m[3]]}"'
        return f'<{m[1]}{a}>'
    # '첫열바탕': 원고에서 첫 열에도 머리 바탕색이 깔린 표
    rh = '첫열바탕' in (var or '')
    if rh: var = var.replace('첫열바탕', '').strip()
    t = re.sub(r'<(td|th)([^>]*)>@칸 (\S+) ', bg, _table_html(var, cap, rows, note, al))
    return t.replace('<table>', '<table class="rh">', 1) if rh else t

def _table_html(var, cap, rows, note, al=None):
    capt = f'<caption>{e(cap)}</caption>' if cap else ''
    br = lambda v, f=e: '<br>'.join(f(y) for y in v.split('\n'))
    al = al or dict(col=None, row={})
    def ac(r, c, dflt='l'):
        # 칸 정렬: 줄 끝 {…} > (머리줄이면 가운데) > 정렬: 줄. 쓸 정렬이 기본과 같으면 표시 안 함
        if r in al['row']: want = al['row'][r]
        elif r == 0 and not (var or '').startswith('격자') and al['col'] is not None: want = ['c']
        else: want = al['col']
        if not want: return ''
        a = want[c] if c < len(want) else want[-1] if len(want) == 1 else 'c'
        return '' if a == dflt else f' class="a{a}"'
    if var == '코드풀이':      # 코드 한 줄 아래에 풀이 한 칸(원고 응용편 67쪽)
        return ('<div class="tw"><table class="cx"><tbody>' + ''.join(
            f'<tr><th scope="row"><code>{inl(a)}</code></th></tr><tr><td>{br(b, inl)}</td></tr>' for a, b in rows) + '</tbody></table></div>')
    if var in ('격자', '격자 파란선'):     # 파란선: 원고가 일부러 굵은 파란 선으로 그린 맵
        t = f'<div class="tw"><table class="grid{" bl" if var != "격자" else ""}">' + capt + '<tbody>'
        t += ''.join('<tr>' + ''.join(f'<td{ac(ri, j, "c")}>{inl(c)}</td>' for j, c in enumerate(r)) + '</tr>' for ri, r in enumerate(rows))
        return t + '</tbody></table></div>'
    if var in ('행머리', '열머리'):
        t = '<div class="tw"><table>' + capt + '<thead><tr>' + ''.join(f'<th scope="col"{ac(0, j)}>{inl(c)}</th>' for j, c in enumerate(rows[0])) + '</tr></thead><tbody>'
        for ri, r in enumerate(rows[1:], 1):
            n = len(rows[0]) - len(r) + 1   # 칸이 모자란 줄은 마지막 칸을 끝까지 늘림
            cs = lambda j: f' colspan="{n}"' if n > 1 and j == len(r) - 1 else ''
            t += '<tr>' + ''.join((f'<th scope="row"{cs(j)}{ac(ri, j)}>{br(c, inl)}</th>' if j == 0 and var == '행머리' else f'<td{cs(j)}{ac(ri, j)}>{br(c, inl)}</td>') for j, c in enumerate(r)) + '</tr>'
        return t + '</tbody></table></div>'
    # 기본 표: 첫 줄이 머리, 칸 안 주소는 링크, ^^는 위 칸과 합침, @그림은 칸 안 그림
    span = {}
    for r, row in enumerate(rows):
        for c, v in enumerate(row):
            if v == '^^':
                k = r - 1
                while rows[k][c] == '^^': k -= 1
                span[(k, c)] = span.get((k, c), 1) + 1
    def cell(r, c, v, tag):
        rs = span.get((r, c), 1)
        inner = ('<span class="cellimg">' + img_tag(v[4:]) + '</span>') if v.startswith('@그림 ') else br(v, lambda y: marks(linkify(y)))
        return f'<{tag}' + (f' rowspan="{rs}"' if rs > 1 else '') + f'{ac(r, c)}>{inner}</{tag}>'
    t = '<div class="tw"><table' + (' class="nl"' if var == '선없음' else '') + '>' + capt + '<thead><tr>' + ''.join(cell(0, c, v, 'th') for c, v in enumerate(rows[0]) if v != '^^') + '</tr></thead><tbody>'
    for r, row in enumerate(rows[1:], 1):
        t += '<tr>' + ''.join(cell(r, c, v, 'td') for c, v in enumerate(row) if v != '^^') + '</tr>'
    return t + '</tbody></table>' + (f'<p class="tnote">{e(note)}</p>' if note else '') + '</div>'

SLOT = '<div class="slot" role="img" aria-label="그림 준비 중">그림 준비 중</div>'

def fig_html(files, d, state):
    cap, src = d.get('설명'), d.get('출처')
    fid = f' id="{d["아이디"]}"' if d.get('아이디') else ''
    fcl = ' class="al"' if d.get('정렬') == '왼쪽' else ''
    fc = (f'<figcaption{fcl}>' + (e(cap) if cap else '') + (f'<span class="srcline">{linkify(src)}</span>' if src else '') + '</figcaption>') if (cap or src) else ''
    ft = f'<p class="figtitle">{e(d["제목"])}</p>' if d.get('제목') else ''   # 제목: 그림 위 / 설명: 그림 아래
    if files is None:
        return f'<figure{fid} class="fig">{ft}{SLOT}{fc}</figure>'
    if '모양' in d:                       # 모양을 정해 둔 그림: 첫 그림 강조, 크기 자동 조절 없음
        cls = 'fig shot' if d['모양'] == '화면' else 'fig'
        style = f' style="max-width:{d["최대폭"]}px;margin-left:auto;margin-right:auto"' if d.get('최대폭') else ''
        state['first_fig'] = False
        return f'<figure{fid} class="{cls}"{style}>{ft}{"".join(img_tag(f) for f in files)}{fc}</figure>'
    shot = all(f.lower().endswith(('.bmp',)) or 'plot' in f or 'Logo' in f or 'Source' in f for f in files)
    opener = state['first_fig']; state['first_fig'] = False
    cls = ['fig'] + (['opener'] if opener else []) + (['shot'] if shot and 'plot' not in files[0] else []) + (['pair'] if len(files) > 1 else [])
    imgs = ''.join(img_tag(f, lazy=not opener) for f in files)
    if len(files) > 1 and d.get('사이'):     # 두 그림 사이의 글자(원고의 →)
        imgs = f'<div class="imgs mid">{img_tag(files[0])}<span class="btw">{e(d["사이"])}</span>{img_tag(files[1])}</div>'
    elif len(files) > 1: imgs = f'<div class="imgs">{imgs}</div>'
    style = ''
    if len(files) == 1:
        w = IMGMAP[files[0]]['w']
        if w < 740 or files[0].startswith('I-3 Source'): style = f' style="max-width:{min(w,740)}px;margin-left:auto;margin-right:auto"'
        if files[0] in ('I-1-2.png', 'I-6-3.png'): style = ' style="max-width:480px;margin-left:auto;margin-right:auto"'
        if files[0] == 'I-3 Source Folder.jpg': style = ' style="max-width:220px;margin-left:auto;margin-right:auto"'
    if d.get('최대폭'): style = f' style="max-width:{d["최대폭"]}px;margin-left:auto;margin-right:auto"'
    return f'<figure{fid} class="{" ".join(cls)}"{style}>{ft}{imgs}{fc}</figure>'

def render_blocks(blocks, page, state):
    out = []
    for b in blocks:
        k = b[0]
        if k == 'p':
            out.append(f'<p{" class=\"cont\"" if b[2] else ""}>{p_html(b[1])}</p>')
        elif k == 'h3':
            state['h'] += 1; aid = f'h{state["h"]}'
            page.anchors.append((aid, b[1]))
            out.append(f'<h3 class="sub" id="{aid}">{e(b[1])}</h3>')
        elif k == 'epi':
            state['h'] += 1
            mid = b[1].startswith('가운데 ')
            out.append(f'<p class="epi{" mid" if mid else ""}">{e(b[1][4:] if mid else b[1])}</p>')
        elif k == 'h4':
            out.append(f'<h4>{e(b[1])}</h4>')
        elif k == 'lab':
            state['lab'] += 1; aid = f'lab{state["lab"]}'
            page.anchors.append((aid, b[1]))
            out.append(f'<p class="lab" id="{aid}"><b>[{e(b[1])}]</b> {e(b[2])}</p>')
        elif k == 'list':
            out.append('<ol class="plain">' + ''.join(f'<li>{e(x)}</li>' for x in b[1]) + '</ol>')
        elif k == 'code':
            out.append(code_html(b[1], True, b[2]))
        elif k == 'code0':
            out.append(code_html(b[1], False))
        elif k == 'result':
            parts, buf = [], []
            for x in b[1]:
                if x.startswith('@그림 '):
                    if buf: parts.append('<pre>' + e('\n'.join(buf)) + '</pre>'); buf = []
                    parts.append(f'<p class="outimg">{img_tag(x[4:])}</p>')
                else: buf.append(x)
            if buf: parts.append('<pre>' + e('\n'.join(buf)) + '</pre>')
            out.append('<div class="out"><span class="k">실행 결과</span>' + ''.join(parts) + '</div>')
        elif k == 'table':
            out.append(table_html(*b[1:]))
        elif k == 'tables':
            figs = ''.join(f'<figure>{table_html("열머리", None, rows, None, dict(col=b[3], row={}))}<figcaption>{e(n)}</figcaption></figure>' for n, rows in b[2])
            out.append('<div class="twin">' + (f'<p class="figtitle">{e(b[1])}</p>' if b[1] else '') + f'<div class="cells">{figs}</div></div>')
        elif k == 'figbox':
            d = b[1]
            body = img_tag(d['img']) if d['img'] else SLOT
            fc = ('<figcaption>' + '<br>'.join(linkify(c) for c in d['cap']) + ''.join(f'<span class="srcline">{linkify(u)}</span>' for u in d['src']) + '</figcaption>') if (d['cap'] or d['src']) else ''
            out.append(f'<figure class="fig">' + (f'<p class="figtitle">{e(d["title"])}</p>' if d['title'] else '') + f'{body}{fc}</figure>')
        elif k == 'figgrid':
            cells = ''.join(f'<figure>{img_tag(f)}<figcaption>{e(n)}<br>({e(dd)})</figcaption></figure>' for f, n, dd in b[2])
            out.append(f'<div class="fig grid"><p class="figtitle">{e(b[1])}</p><div class="cells">{cells}</div></div>')
        elif k == 'sample':
            title, cl, keep = b[1], b[2], b[3]
            if keep and len(cl) > keep + 2:
                kk = keep + 1  # 머리 줄 + 앞 keep줄은 PDF에도 남김
                pre = ('<pre class="sample tall">' + inl('\n'.join(cl[:kk])) + '\n<span class="more">' + inl('\n'.join(cl[kk:-1])) + '\n</span>' + inl(cl[-1]) + '</pre>')
            else:
                # ⟦창:…⟧이 든 줄은 위에 파란 아래 화살표를 상자 가운데로 놓는다
                body = '\n'.join(('⟦내림:⟧' if '⟦창:' in x else '') + x for x in cl)
                body = inl(body).replace('\n<span class="mk-down"></span>', '<span class="mk-down"></span>')
                pre = f'<pre class="sample{" wrap" if len(b) > 4 and b[4] else ""}">' + body + '</pre>'
            out.append(f'<figure class="fig sbox"><p class="figtitle">{e(title)}</p>{pre}</figure>' if title else pre)
        elif k == 'celllabel':
            out.append(f'<p class="celllabel">{e(b[1])}</p>')
        elif k == 'box':
            st, lines = b[1], b[2]
            if st == '데이터':
                out.append('<div class="box data"><pre>' + e('\n'.join(lines)) + '</pre></div>')
            elif st == '링크':
                label, url = lines[0].split(': ', 1)      # 둘째 줄 '주소: …'가 있으면 그 주소로 연결
                href = next((x[4:] for x in lines[1:] if x.startswith('주소: ')), url)
                out.append(f'<div class="box link"><p><b>{e(label)}:</b> <a href="{ea(href)}">{e(url)}</a></p></div>')
            elif st == '흐름':
                out.append('<div class="box flow"><p>' + '<br>'.join(inl(x) for x in lines) + '</p></div>')
            else:
                paras, cur = [], []
                for x in lines + ['']:
                    if x.strip(): cur.append(x.strip())
                    elif cur: paras.append(cur); cur = []
                # '제목: …'은 상자 위 가운데. 점 줄만 모인 문단은 목록
                ft = ''
                if paras[0][0].startswith('제목: '):
                    ft = f'<p class="figtitle">{e(paras[0].pop(0)[4:])}</p>'
                    paras = [x for x in paras if x]
                para = lambda pp: ('<ul>' + ''.join(f'<li>{inl(x)}</li>' for x in pp) + '</ul>') if all(x.startswith('•') for x in pp) else '<p>' + '<br>'.join(inl(y) for y in pp) + '</p>'
                out.append(ft + f'<div class="box{" mid" if st == "가운데" else ""}">' + ''.join(para(pp) for pp in paras) + '</div>')
        elif k == 'aibox':
            rows = []
            for x in b[1]:
                if not x.strip(): continue
                if re.match(r'^\d\. ', x): rows.append(f'<p class="h">{e(x)}</p>')
                elif x.strip() == '•••': rows.append(f'<p class="gap" aria-label="중략">{e(x.strip())}</p>')
                else: rows.append(f'<p>{inl(x.strip())}</p>')
            out.append('<div class="ai">' + ''.join(rows) + '</div>')
        elif k == 'xlsx':
            out.append(xlsx_fig('table' if b[1] == '표' else 'flow', b[2], b[3]))
        elif k == 'fig':
            out.append(fig_html(b[1], b[2], state))
        elif k == 'call':
            inner = render_blocks(b[3], page, state)
            out.append(f'<aside class="call {b[1]}"><span class="tag">{ICON[b[1]]}{e(b[2])}</span>{inner}</aside>')
        else:
            raise SystemExit(f'unknown block {k}')
    return ''.join(out)

def build(cid):
    use(cid)
    pages, group = [], None
    for item in CH['toc']:
        if item[0] == 'group': group = (item[1], item[2]); continue
        no = item[1]
        title, nb, blocks = read_page(os.path.join(BOOK, cid, f'{no}.md'))
        if '-' not in no:
            group = (no, title)              # 4-1, 4-2…는 4의 묶음 안에 든다
            p = Page(no, title, None)
        else:
            p = Page(no, title, group if group and no.startswith(group[0] + '-') else None)
        p.notebook, p.blocks = nb, blocks
        pages.append(p)
    for p in pages:
        state = {'lab': 0, 'h': 0, 'first_fig': True}
        p.body = tablew.apply(render_blocks(p.blocks, p, state))
    chap = ('head', CH['roman'], CH['title']); lead = ('lead', CH['lead'])
    write_pages(chap, lead, pages)
    BUILT[cid] = (chap, lead, pages)
    return pages

def toc_html(pages, current):
    items, seen = [], set(q.no for q in pages if '-' not in q.no)
    for p in pages:
        if p.group and p.group[0] not in seen:
            seen.add(p.group[0])
            items.append(f'<li><span class="grp">{e(p.group[0])}. {e(p.group[1])}</span></li>')
        cur = ' aria-current="page"' if p is current else ''
        items.append(f'<li class="{"sub" if p.group else ""}"><a href="{p.no}.html"{cur}>{lab(p)}</a></li>')
    r = CH['roman']
    return (f'<div class="toc"><p class="ch">{e(chname())}</p><details id="tocd"><summary>{r}장 차례</summary></details>'
            f'<nav aria-label="{r}장 차례"><ol>' + ''.join(items) + '</ol></nav></div>')

def gc_tag():
    """GoatCounter 세는 코드. 주소 끝의 index.html은 떼어 같은 페이지가 두 번 잡히지 않게 한다."""
    if not GC_CODE: return ''
    return ('<script>window.goatcounter={path:function(){return location.pathname.replace(/index\\.html$/,\'\')}}</script>\n'
            f'<script data-goatcounter="https://{GC_CODE}.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>\n')

def shell(title, body, depth=1, desc='', count=True, head='', path='', index=True):
    up = '../' * depth
    key = '첫화면' if path == 'index.html' else path[:-5]
    desc = DESC.get(key) or desc
    meta = ''
    if path:
        url = page_url(path)
        if index: SITEMAP.append(url)
        meta = (f'<link rel="canonical" href="{ea(url)}">\n'
                f'<meta property="og:type" content="{"website" if path == "index.html" else "article"}">\n'
                f'<meta property="og:site_name" content="{ea(TITLE)}">\n'
                f'<meta property="og:locale" content="ko_KR">\n'
                f'<meta property="og:title" content="{ea(title)}">\n'
                f'<meta property="og:description" content="{ea(desc)}">\n'
                f'<meta property="og:url" content="{ea(url)}">\n'
                f'<meta property="og:image" content="{ea(OG_IMAGE)}">\n'
                f'<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n'
                f'<meta property="og:image:alt" content="{ea(SERIES)} 『{ea(TITLE)}』 표지">\n'
                f'<meta name="twitter:card" content="summary_large_image">\n')
        if path == 'index.html': meta += ''.join(v + '\n' for v in VERIFY)
    return f'''<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" type="image/svg+xml" href="{up}assets/favicon.svg">
<title>{e(title)}</title>
<meta name="description" content="{ea(desc)}">
<meta name="license" content="본문 CC BY-NC-ND 4.0, 코드 MIT">
{meta}{FONTS}
<link rel="stylesheet" href="{up}assets/book.css">
{head}</head>
<body>
<a class="skip" href="#main">본문으로 건너뛰기</a>
<header class="top"><div class="in"><a class="brand" href="{up}index.html"><svg class="logo" width="34" height="34" viewBox="0 0 100 100" aria-hidden="true"><rect x="8" y="64" width="84" height="28" rx="6" fill="#2F6E6A"/><rect x="21" y="36" width="58" height="25" rx="6" fill="#E9876F"/><rect x="35" y="8" width="30" height="25" rx="6" fill="#9DBFE6"/></svg><span>{TITLE}</span></a>
<nav aria-label="사이트"><a href="{up}front/toc.html">목차</a><a href="{LAB_URL}">실습자료</a></nav></div></header>
{body}
<footer class="foot"><div class="in"><span>본문 <a href="https://creativecommons.org/licenses/by-nc-nd/4.0/deed.ko" rel="license">CC BY-NC-ND 4.0</a> · 코드 MIT</span><span>© 송경빈</span><a href="{up}front/info.html">책 정보</a></div></footer>
<script src="{up}assets/book.js" defer></script>
{gc_tag() if count else ''}<script>(function(){{var d=document.getElementById('tocd');if(!d)return;var n=d.parentNode.querySelector('nav');var m=matchMedia('(max-width:860px)');function f(){{if(m.matches){{d.appendChild(n)}}else{{d.parentNode.appendChild(n)}}}}f();m.addEventListener('change',f)}})();</script>
</body>
</html>
'''

def write_pages(chap, lead, pages):
    os.makedirs(os.path.join(OUT, CID), exist_ok=True)
    r = CH['roman']; idx = ORDER.index(CID)
    nextch = ORDER[idx+1] if idx+1 < len(ORDER) else None
    for idx, p in enumerate(pages):
        prev = pages[idx-1] if idx > 0 else None
        nxt = pages[idx+1] if idx+1 < len(pages) else None
        crumb = f'{partlink(CH["part"])} › <a href="index.html">{e(chname())}</a>' + (f' › {e(p.group[0])}. {e(p.group[1])}' if p.group else '')
        files = ''
        if p.notebook:
            files = (f'<div class="files"><div class="t"><p class="k">이 절의 실습 파일</p><p class="n">{'<br>'.join(e(x) for x in p.notebook.split(', '))}</p>'
                     f'<p class="w">실습자료실 › {nbdir()}</p></div><a class="btn" href="{LAB_URL}">실습자료실 열기</a></div>')
        rail = ''
        if p.anchors:
            rail = '<aside class="rail" aria-label="이 절에서"><p>이 절에서</p>' + ''.join(f'<a href="#{a}">{e(t)}</a>' for a, t in p.anchors) + '</aside>'
        pn = '<nav class="pn" aria-label="앞뒤 절">'
        pn += f'<a href="{prev.no}.html">← {lab(prev)}</a>' if prev else f'<a href="index.html">← {r}장 첫 화면</a>'
        pn += (f'<a class="next" href="{nxt.no}.html">{lab(nxt)} →</a>' if nxt else
               ((f'<a class="next" href="../front/part2.html">2부를 열며 →</a>' if CHAPTERS[nextch]['part'] != CH['part'] else f'<a class="next" href="../{nextch}/index.html">{CHAPTERS[nextch]["roman"]}. {e(CHAPTERS[nextch]["title"])} →</a>') if nextch else '<a class="next" href="../front/toc.html">목차로 →</a>'))
        pn += '</nav>'
        body = (f'<div class="layout">{toc_html(pages, p)}<main id="main"><p class="crumb">{crumb}</p>'
                f'<h1 class="title">{lab(p)}</h1>{files}{p.body}{pn}</main>{rail}</div>')
        open(os.path.join(OUT, CID, f'{p.no}.html'), 'w').write(shell((p.title if p.no == 'end' else f'{r}-{p.no}. {p.title}') + f' · {TITLE}', body, 1, f'{TITLE} {r}장 ' + (p.title if p.no == 'end' else f'{p.no}. {p.title}'), path=f'{CID}/{p.no}.html'))
    # chapter index
    lis, seen = [], set()
    for p in pages:
        if p.group and p.group[0] not in seen:
            seen.add(p.group[0]); lis.append(f'<li><span><span class="no">{e(p.group[0])}</span><span class="grp">{e(p.group[1])}</span></span></li>')
        lis.append(f'<li class="{"sub" if p.group else ""}"><a href="{p.no}.html"><span class="no">{'' if p.no == 'end' else e(p.no)}</span><span>{e(p.title)}</span></a></li>')
    leadhtml = '<br>'.join(e(x.strip()) for x in lead[1])
    body = (f'<div class="layout">{toc_html(pages, None)}<main id="main"><p class="crumb">{partlink(CH["part"])}</p>'
            f'<h1 class="title">{e(chap[1])}. {e(chap[2])}</h1><p class="lead">{leadhtml}</p>'
            f'<ol class="seclist">{"".join(lis)}</ol>'
            f'<nav class="pn" aria-label="앞뒤"><a href="{'../front/intro.html' if CID == 'ch1' else ('../front/part2.html' if CID == 'ch5' else '../' + ORDER[ORDER.index(CID)-1] + '/index.html')}">← {'들어가기' if CID == 'ch1' else ('2부를 열며' if CID == 'ch5' else '앞 장')}</a><a class="next" href="{pages[0].no}.html">{e(pages[0].no)}. {e(pages[0].title)} →</a></nav></main></div>')
    open(os.path.join(OUT, CID, 'index.html'), 'w').write(shell(f'{chname()} · {TITLE}', body, 1, f'{TITLE} {r}장 {CH["title"]}', path=f'{CID}/index.html'))

QUOTE = ['이 책을 마치고 나면, 인공지능이 무엇을 할 수 있는지뿐 아니라', '무엇을 못하는지도 말할 수 있게 된다.', '그 둘을 함께 아는 것이 진짜 아는 것이다.']

def book_toc():
    """책 전체 목차: book/책.md의 부·장 순서와 각 장의 절 차례로 만든다."""
    parts = []
    for P in BOOKPARTS:
        cur = dict(name=P['name'], desc=P['desc'], items=[])
        for k, v in P['items']:
            if k == 'extra': cur['items'].append(dict(kind='extra', title=v)); continue
            c = CHAPTERS[v]; secs = []
            for item in c['toc']:
                if item[0] == 'group': secs.append((item[1], item[2]))
                elif item[1] != 'end':
                    secs.append((item[1], open(os.path.join(BOOK, v, f'{item[1]}.md'), encoding='utf-8').readline()[2:].rstrip('\n')))
            cur['items'].append(dict(kind='ch', no=c['roman'], title=c['title'], cid=v, secs=secs))
        parts.append(cur)
    return parts

FRONT = [('preface', '머리말', 'front-preface.txt'), ('about', '이 책은…', 'front-about.txt'), ('toc', '목차', None), ('intro', '들어가기', 'front-intro.txt')]
AUTHOR = ('author', '저자 소개', 'front-author.txt')
INFO = ('info', '책 정보', None)

def front_body(k, src=None):
    _, _, blocks = read_page(os.path.join(BOOK, 'front', f'{k}.md'))
    body = render_blocks(blocks, Page(k, '', None), {'lab': 0, 'h': 0, 'first_fig': True})
    return tablew.apply(body)

def toc_parts(pre):
    """책 전체 목차(원고의 '- 목 차 -')를 HTML로. pre는 사이트 맨 위까지의 상대 경로."""
    parts = ''
    for pn, P in enumerate(book_toc(), 1):
        lis = ''
        for it in P['items']:
            if it['kind'] == 'extra':
                if it['title'] == '들어가기':
                    lis += f'<li class="ex"><a href="{pre}front/intro.html">{e(it["title"])}</a></li>'
                elif it['title'] == '2부를 열며' and 'ch5' in ORDER:
                    lis += f'<li class="ex"><a href="{pre}front/part2.html">{e(it["title"])}</a></li>'
                else:
                    if it['title'] == '기초편을 마무리하며' and 'ch4' in ORDER:
                        lis += f'<li class="ex"><a href="{pre}ch4/end.html">{e(it["title"])}</a></li>'
                    else:
                        lis += f'<li class="ex"><span class="t">{e(it["title"])}</span><span class="soon">준비 중</span></li>'
                continue
            cid = it['cid'] if it['cid'] in ORDER else None
            head = (f'<a href="{pre}{cid}/index.html">{e(it["title"])}</a>' if cid else f'<span class="t">{e(it["title"])}</span><span class="soon">준비 중</span>')
            secs = ''.join(
                (f'<li class="{"sub2" if "-" in no else ""}"><a href="{pre}{cid}/{no}.html">{e(no)}. {e(t)}</a></li>' if cid and os.path.exists(os.path.join(OUT, cid, f'{no}.html'))
                 else f'<li class="{"sub2" if "-" in no else ""}">{e(no)}. {e(t)}</li>')
                for no, t in it['secs'])
            lis += f'<li class="chap"><div class="h"><span class="no">{e(it["no"])}</span>{head}</div><ol class="secs">{secs}</ol></li>'
        parts += f'<section><h2 id="part{pn}">{e(P["name"])}</h2><p class="d">{e(P["desc"])}</p><ol class="chs">{lis}</ol></section>'
    return f'<div class="parts">{parts}</div>'

def info_body():
    rows = [('제목', TITLE), ('시리즈', SERIES), ('지은이', '송경빈'), ('판', '웹판'), ('발간일', '2026.8.28'),
            ('선행 권장 도서', '『인공지능 구조 원리 교과서』 (보누스, 2024)')]
    pub = lambda v: e(v).replace(' (보누스, 2024)', ' <span class="pub">(보누스, 2024)</span>')
    pub2 = lambda v: pub(v).replace('『인공지능 구조 원리 교과서』', f'<a href="{PARENT_URL}" target="_blank" rel="noopener">『인공지능 구조 원리 교과서』</a>', 1) if v.startswith('『인공지능 구조 원리 교과서』 (') else pub(v)
    # 지은이 이름은 첫 화면처럼 저자 소개로 잇는다
    cell = lambda a, b: f'<a href="author.html">{e(b)}</a>' if a == '지은이' else pub2(b)
    t = '<div class="tw"><table class="info"><tbody>' + ''.join(f'<tr><th scope="row">{e(a)}</th><td>{cell(a, b)}</td></tr>' for a, b in rows)
    t += (f'<tr><th scope="row">이용 조건</th><td>본문은 <a href="https://creativecommons.org/licenses/by-nc-nd/4.0/deed.ko" rel="license">CC BY-NC-ND 4.0</a>, 실습 코드는 MIT 라이선스. 출처를 밝힌 그림과 서비스 로고는 해당 권리자의 저작물로, 이 라이선스에서 제외된다.</td></tr>'
          f'<tr><th scope="row">실습자료실</th><td><a href="{LAB_URL}">{e(LAB_URL)}</a></td></tr>'
          '<tr><th scope="row">저작권</th><td>© 송경빈</td></tr></tbody></table></div>')
    return t

def write_front():
    """책 머리(머리말, 이 책은…, 목차, 들어가기)와 저자 소개 페이지."""
    global CID, CH
    CID, CH = None, None
    os.makedirs(os.path.join(OUT, 'front'), exist_ok=True)
    navl = ''.join(f'<li><a href="{k}.html"{{cur_{k}}}>{e(t)}</a></li>' for k, t, _ in FRONT)
    pages = FRONT + [AUTHOR, INFO]
    for i, (k, t, src) in enumerate(pages):
        if k == 'toc': body = toc_parts('../')
        elif k == 'info': body = info_body()
        else: body = front_body(k, src)
        if k == 'author': body = '<p class="byline">송경빈</p>' + body
        nav = navl.format(**{f'cur_{x}': (' aria-current="page"' if x == k else '') for x, _, _ in FRONT})
        toc = f'<div class="toc"><details id="tocd"><summary>바로 가기</summary></details><nav aria-label="바로 가기"><ol>{nav}</ol></nav></div>'
        if k in ('author', 'info'):
            pn = '<nav class="pn" aria-label="앞뒤"><a href="../index.html">← 첫 화면</a><a class="next" href="preface.html">머리말 →</a></nav>'
        else:
            prev = FRONT[i-1] if i else None; nxt = FRONT[i+1] if i+1 < len(FRONT) else None
            pn = '<nav class="pn" aria-label="앞뒤">' + (f'<a href="{prev[0]}.html">← {e(prev[1])}</a>' if prev else '<a href="../index.html">← 첫 화면</a>')
            pn += (f'<a class="next" href="{nxt[0]}.html">{e(nxt[1])} →</a>' if nxt else '<a class="next" href="../ch1/index.html">I. 직접 만들기 위한 준비 →</a>') + '</nav>'
        crumb = f'<p class="crumb">{partlink(1)}</p>' if k == 'intro' else ''
        html_ = (f'<div class="layout">{toc}<main id="main"{" class=\"wide\"" if k == "toc" else ""}>{crumb}'
                 f'<h1 class="title">{e(t)}</h1>{body}{pn}</main></div>')
        open(os.path.join(OUT, 'front', f'{k}.html'), 'w').write(shell(f'{t} · {TITLE}', html_, 1, f'{TITLE} {t}', path=f'front/{k}.html'))

def write_part2():
    if 'ch5' not in ORDER: return
    body = front_body('part2', 'front-part2.txt')
    toc = ('<div class="toc"><p class="ch">제2부 응용편</p><details id="tocd"><summary>제2부 응용편</summary></details>'
           '<nav aria-label="제2부 응용편"><ol><li><a href="part2.html" aria-current="page">2부를 열며</a></li>'
           + ''.join(f'<li><a href="../{c}/index.html">{CHAPTERS[c]["roman"]}. {e(CHAPTERS[c]["title"])}</a></li>' for c in ORDER if CHAPTERS[c]['part'] == 2)
           + '</ol></nav></div>')
    pn = ('<nav class="pn" aria-label="앞뒤"><a href="../ch4/end.html">← 기초편을 마무리하며</a>'
          '<a class="next" href="../ch5/index.html">V. 강화학습 →</a></nav>')
    html_ = (f'<div class="layout">{toc}<main id="main"><p class="crumb">{partlink(2)}</p><p class="kicker">세상을 바꾸고 있는 기술 들여다보기</p>'
             f'<h1 class="title">2부를 열며</h1>{body}{pn}</main></div>')
    open(os.path.join(OUT, 'front', 'part2.html'), 'w').write(shell(f'2부를 열며 · {TITLE}', html_, 1, f'{TITLE} 제2부 응용편 2부를 열며', path='front/part2.html'))

def write_home():
    intro = front_body('intro', 'front-intro.txt').replace('src="../img/', 'src="img/')
    body = f'''<main id="main" class="home"><div class="hero">
<img class="cover-img" src="img/cover-part1.webp" width="900" height="1274" alt="표지: {ea(SERIES)} {ea(TITLE)}, 만들어본 만큼 판단할 수 있다, 제1부 기초편, 송경빈 지음">
<div><p class="series">{e(SERIES)}</p><h1>{e(TITLE)}</h1><p class="tag">만들어본 만큼 판단할 수 있다</p>
<p class="intro">{'<br>'.join(e(x) for x in QUOTE)}</p>
<div class="acts"><a class="btn" href="front/preface.html">처음부터 읽기</a><a class="btn ghost" href="ch1/3.html">실습 준비하기</a></div>
<p class="by"><a href="front/author.html">송경빈</a></p><p class="info"><a href="front/info.html">책 정보</a></p></div></div>
<p class="fm"><a href="front/preface.html">머리말</a><a href="front/about.html">이 책은…</a><a href="front/toc.html">목차</a></p>
<section class="intro-sec"><p class="kick">제1부 기초편</p><h2 class="sec2" id="intro">들어가기</h2>{intro}
<p class="go"><a href="ch1/index.html">I. 직접 만들기 위한 준비 →</a></p></section>
<h2 class="sec">실습자료</h2><div class="files"><div class="t"><p class="k">실습코드와 실습데이터</p><p class="n">실습자료실</p><p class="w">Colab에서 바로 여는 노트북과 데이터 파일</p></div><a class="btn" href="{LAB_URL}">실습자료실 열기</a></div>
<div class="pair-book"><p class="k">선행 권장 도서</p><p class="b"><a href="{PARENT_URL}" target="_blank" rel="noopener">『인공지능 구조 원리 교과서』</a> <span class="pub">(보누스, 2024)</span></p><p>이 책은 『인공지능 구조 원리 교과서』의 실습편이다. 두 책은 같은 순서로 구성되어 있다.</p><p class="also">『인공지능 구조 원리 교과서』의 실습과 정오표는 <a href="https://mlfundamentals.github.io/ai-structure/" target="_blank" rel="noopener">자료 안내 페이지</a>에 있다.</p></div>
</main>'''
    open(os.path.join(OUT, 'index.html'), 'w').write(shell(TITLE, body, 0, f'{SERIES} {TITLE}. 웹에서 무료로 읽는 인공지능 실습서', path='index.html'))

PIMG = os.path.join(ROOT, 'build', 'pimg')
def pimg_ext(stem):
    import re
    from PIL import Image
    if os.path.exists(os.path.join(OUT, 'img', stem + '.svg')):
        os.makedirs(PIMG, exist_ok=True); import shutil; shutil.copy(os.path.join(OUT, 'img', stem + '.svg'), os.path.join(PIMG, stem + '.svg')); return '.svg'
    photo = bool(re.fullmatch(r'(I|II|III|IV|V|VI|VII|VIII|IX)-\d(-\d)?(-\d)?|ENIAC|I-2-IBM-704|V-5_ANYmal', stem)) or stem in ('II-1-book-images', 'II-1-Data-Weather')
    ext = '.jpg' if photo else '.png'
    dst = os.path.join(PIMG, stem + ext)
    src = os.path.join(OUT, 'img', stem + '.webp')
    if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src):
        os.makedirs(PIMG, exist_ok=True)
        im = Image.open(os.path.join(OUT, 'img', stem + '.webp'))
        if im.width > 1400: im = im.resize((1400, round(im.height * 1400 / im.width)), Image.LANCZOS)
        if photo: im.convert('RGB').save(dst, 'JPEG', quality=82, optimize=True, progressive=True)
        else: im.save(dst, 'PNG', optimize=True)
    return ext

def write_pdf(chap, lead, pages):
    import re, weasyprint
    cov = open(os.path.join(ROOT, 'tools', 'cover-part1.html'), encoding='utf-8').read()
    cov = cov[cov.find('<div style="width: 600px'):cov.rfind('</body>')]
    cov = cov.replace('position: absolute; left: 40px; right: 40px; bottom: 44px;', 'margin-top: 50px;')
    cov = cov.replace(PARTNAME[1], partname()).replace(PARTDESC[1], PARTDESC[CH['part']])
    toc, seen = [], set()
    for p in pages:
        if p.group and p.group[0] not in seen:
            seen.add(p.group[0]); toc.append(f'<li class="grp">{e(p.group[0])}. {e(p.group[1])}</li>')
        toc.append(f'<li class="{"sub" if p.group else ""}"><a href="#sec-{p.no}">{lab(p)}</a></li>')
    secs = []
    for p in pages:
        body = re.sub(r' id="(h\d+)"', lambda m: f' id="{p.no}-{m.group(1)}"', p.body)
        body = re.sub(r'src="\.\./img/([^"]+)\.(?:webp|svg)"', lambda m: f'src="{PIMG}/{m.group(1)}{pimg_ext(m.group(1))}"', body)
        files = ''
        if p.notebook:
            files = (f'<div class="files"><div class="t"><p class="k">이 절의 실습 파일</p><p class="n">{'<br>'.join(e(x) for x in p.notebook.split(', '))}</p>'
                     f'<p class="w">실습자료실 › {nbdir()} · {LAB_URL}</p></div></div>')
        grp = f'{e(p.group[0])}. {e(p.group[1])}' if p.group else e(chname())
        secs.append(f'<section class="sec" id="sec-{p.no}"><p class="kicker">{grp}</p><h2>{lab(p)}</h2>{files}{body}</section>')
    leadhtml = '<br>'.join(e(x.strip()) for x in lead[1])
    html = f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>{e(TITLE)} · {e(chname())}</title>
<meta name="author" content="송경빈"><meta name="description" content="{ea(SERIES)} {ea(TITLE)} {partname()} {CH['roman']}장">
<meta name="keywords" content="본문 CC BY-NC-ND 4.0, 코드 MIT">
{FONTS}<link rel="stylesheet" href="assets/book.css"><link rel="stylesheet" href="assets/print.css"></head><body><main id="main">
<div class="coverpage">{cov}</div>
<div class="front colophon"><p class="t">{e(TITLE)}</p><p>{e(SERIES)} · {partname()}</p><p>{e(chname())} (웹판 시범본)</p><p>송경빈 지음</p>
<p style="margin-top:6mm">본문은 크리에이티브 커먼즈 저작자표시-비영리-변경금지 4.0 국제 라이선스(CC BY-NC-ND 4.0)를, 실습 코드는 MIT 라이선스를 따릅니다.</p>
<p>실습자료실 {LAB_URL}</p><p>© 송경빈</p></div>
<div class="front"><h2>차례</h2><ol class="ptoc">{"".join(toc)}</ol></div>
<div class="chopen"><p class="kicker">{partname()}</p><h1>{e(chap[1])}. {e(chap[2])}</h1><p class="lead">{leadhtml}</p></div>
{"".join(secs)}
</main></body></html>'''
    os.makedirs(os.path.join(ROOT, 'build'), exist_ok=True)
    src = os.path.join(ROOT, 'build', pdfname().replace('.pdf', '-print.html'))
    open(src, 'w', encoding='utf-8').write(html)
    os.makedirs(os.path.join(ROOT, 'build', 'pdf-internal'), exist_ok=True)
    weasyprint.HTML(string=html, base_url=OUT + '/').write_pdf(os.path.join(ROOT, 'build', 'pdf-internal', pdfname()), optimize_images=True)

# ── 독자 현황 페이지 (stats.html) ───────────────────────────────
# GoatCounter의 공개 카운터(설정 'Allow adding visitor counts on your website')에서
# 페이지별 방문자 수를 읽어 장별로 보여 준다. 메뉴에는 걸지 않고, 검색에도 안 잡히게 한다.
STATS_CSS = '''<style>
.stats h1{font-family:var(--serif);margin:0 0 6px}
.stats .lead{color:var(--sub);margin:0 0 24px}
.stats .big{display:flex;flex-wrap:wrap;gap:12px;margin:0 0 28px}
.stats .big div{background:var(--paper);border:1px solid var(--line);border-radius:var(--r);padding:12px 18px;min-width:150px}
.stats .big b{display:block;font-size:30px;font-family:var(--serif);line-height:1.3}
.stats .big span{color:var(--sub);font-size:14px}
.stats h2{font-family:var(--serif);font-size:20px;margin:30px 0 8px}
.stats .key{font-size:14px;color:var(--sub);margin:0 0 10px}
.stats .key i{display:inline-block;width:12px;height:12px;border-radius:2px;margin:0 4px 0 10px;vertical-align:-1px}
.stats details{background:var(--paper);border:1px solid var(--line);border-radius:var(--r);margin:0 0 8px;padding:10px 14px}
.stats summary{cursor:pointer;list-style:none}
.stats summary::-webkit-details-marker{display:none}
.stats .row{display:grid;grid-template-columns:minmax(0,1fr) 220px;gap:4px 14px;align-items:center}
.stats .nm{font-weight:500}
.stats .bars{display:grid;gap:3px}
.stats .bar{height:10px;border-radius:2px;background:#2F6E6A;min-width:2px}
.stats .bar.end{background:#E9876F}
.stats .bar.one{background:#9DBFE6}
.stats .num{font-size:14px;color:var(--sub);grid-column:1/-1}
.stats .secs{margin:10px 0 2px;padding:0;list-style:none;border-top:1px dashed var(--line)}
.stats .secs li{display:grid;grid-template-columns:minmax(0,1fr) 220px 60px;gap:10px;align-items:center;font-size:15px;padding:4px 0}
.stats .secs .n{text-align:right;color:var(--sub);font-variant-numeric:tabular-nums}
.stats .front li{grid-template-columns:minmax(0,1fr) 220px 60px}
.stats .note{font-size:14px;color:var(--sub);margin-top:28px}
.stats .err{color:var(--acc)}
@media(max-width:620px){.stats .row{grid-template-columns:1fr}.stats .secs li{grid-template-columns:minmax(0,1fr) 90px 50px}}
</style>'''

STATS_JS = r'''<script>
(function(){
var CODE=document.getElementById('stats').dataset.code;
var BASE=location.pathname.replace(/stats\.html$/,'');
var cache={};
function get(p){ // p: BASE 뒤의 경로. 'TOTAL'은 사이트 전체
  if(cache[p]) return cache[p];
  var path = p==='TOTAL' ? 'TOTAL' : BASE+p;
  cache[p]=fetch('https://'+CODE+'.goatcounter.com/counter/'+encodeURIComponent(path)+'.json')
    .then(function(r){ if(r.status===404) return 0; if(!r.ok) throw new Error(r.status);
      return r.json().then(function(j){ return parseInt(String(j.count).replace(/[^0-9]/g,''),10)||0; }); })
    // 아직 아무도 안 본 페이지는 GoatCounter가 CORS 머리글 없이 404를 돌려줘 브라우저가 요청을 막는다 → 0으로 본다.
    // 사이트 전체(TOTAL)가 막히면 설정이 꺼졌거나 차단된 것이니 안내를 띄운다.
    .catch(function(err){ if(p==='TOTAL') throw err; return 0; });
  return cache[p];
}
function fmt(n){ return n.toLocaleString('ko-KR'); }
function bar(el,n,max){ el.style.width=(max? Math.max(1,Math.round(n/max*100)):1)+'%'; }
var failed=false;
function fail(){ if(failed) return; failed=true;
  document.getElementById('msg').innerHTML='<span class="err">숫자를 불러오지 못했습니다. GoatCounter 설정에서 \u2018Allow adding visitor counts on your website\u2019가 켜져 있는지, 광고 차단기가 goatcounter.com을 막고 있지 않은지 확인해 주세요.</span>'; }
// 한꺼번에 너무 많이 묻지 않도록 네 개씩
var q=[],run=0;
function sched(p){ return new Promise(function(ok,no){ q.push([p,ok,no]); pump(); }); }
function pump(){ while(run<4&&q.length){ var t=q.shift(); run++; get(t[0]).then(t[1],t[2]).finally(function(){run--;pump();}); } }

sched('TOTAL').then(function(n){ document.getElementById('total').textContent=fmt(n); }, fail);
sched('').then(function(n){ document.getElementById('home').textContent=fmt(n); }, fail);

// 앞부분
var fr=[].slice.call(document.querySelectorAll('.front li'));
Promise.all(fr.map(function(li){ return sched(li.dataset.p); })).then(function(ns){
  var max=Math.max.apply(null,ns.concat([1]));
  fr.forEach(function(li,i){ li.querySelector('.n').textContent=fmt(ns[i]); bar(li.querySelector('.bar'),ns[i],max); });
}, fail);

// 장: 첫 절과 마지막 절
var chs=[].slice.call(document.querySelectorAll('details.ch'));
Promise.all(chs.map(function(d){ return Promise.all([sched(d.dataset.first),sched(d.dataset.last)]); })).then(function(rs){
  var max=1; rs.forEach(function(r){ max=Math.max(max,r[0],r[1]); });
  chs.forEach(function(d,i){ var a=rs[i][0], b=rs[i][1];
    bar(d.querySelector('.bar'),a,max); bar(d.querySelector('.bar.end'),b,max);
    d.querySelector('.num').textContent='첫 절 '+fmt(a)+'명 · 마지막 절 '+fmt(b)+'명'+(a? ' · 끝까지 '+Math.round(b/a*100)+'%':''); });
  window.STATS_MAX=max;
}, fail);

// 장을 펼치면 절별 숫자
chs.forEach(function(d){ d.addEventListener('toggle',function(){
  if(!d.open||d.dataset.done) return; d.dataset.done='1';
  var lis=[].slice.call(d.querySelectorAll('.secs li'));
  Promise.all(lis.map(function(li){ return sched(li.dataset.p); })).then(function(ns){
    var max=Math.max.apply(null,ns.concat([1]));
    lis.forEach(function(li,i){ li.querySelector('.n').textContent=fmt(ns[i]); bar(li.querySelector('.bar'),ns[i],max); });
  }, fail);
}); });
})();
</script>'''

def write_stats(pages_by_ch):
    if not GC_CODE: return
    front = [('', '첫 화면')] + [(f'front/{k}.html', t) for k, t, _ in FRONT] + [('front/part2.html', '2부를 열며'), ('front/info.html', '책 정보')]
    front_lis = ''.join(f'<li data-p="{ea(p)}"><span>{e(t)}</span><span class="bars"><span class="bar one"></span></span><span class="n">…</span></li>' for p, t in front[1:])
    chs = []
    for cid in ORDER:
        ps = pages_by_ch[cid]; C = CHAPTERS[cid]
        secs = ''.join(f'<li data-p="{cid}/{p.no}.html"><span>{"" if p.no == "end" else e(p.no) + ". "}{e(p.title)}</span><span class="bars"><span class="bar one"></span></span><span class="n">…</span></li>' for p in ps)
        chs.append(f'<details class="ch" data-first="{cid}/{ps[0].no}.html" data-last="{cid}/{ps[-1].no}.html"><summary><div class="row">'
                   f'<span class="nm">{C["roman"]}. {e(C["title"])}</span><span class="bars"><span class="bar"></span><span class="bar end"></span></span>'
                   f'<span class="num">…</span></div></summary><ul class="secs">{secs}</ul></details>')
    body = (f'<main id="main" class="stats" style="max-width:860px;margin:0 auto;padding:32px 24px 60px"><div id="stats" data-code="{ea(GC_CODE)}">'
            f'<h1>독자 현황</h1><p class="lead">이 웹북을 몇 명이 어디까지 읽었는지 보여 줍니다. 숫자는 GoatCounter가 세고, 최대 4시간마다 새로 반영됩니다.</p>'
            f'<p id="msg"></p>'
            f'<div class="big"><div><b id="total">…</b><span>웹북 전체 방문자</span></div><div><b id="home">…</b><span>첫 화면 방문자</span></div></div>'
            f'<h2>장별 읽기</h2><p class="key"><i style="background:#2F6E6A"></i>첫 절<i style="background:#E9876F"></i>마지막 절 · 장을 누르면 절별 숫자가 보입니다.</p>'
            + ''.join(chs) +
            f'<h2>앞부분</h2><ul class="secs front" style="border-top:0">{front_lis}</ul>'
            f'<p class="note">날짜별 추이, 어디서 들어왔는지, 나라와 기기는 <a href="https://{ea(GC_CODE)}.goatcounter.com/">GoatCounter 관리 화면</a>에서 볼 수 있습니다.</p>'
            f'</div></main>' + STATS_JS)
    open(os.path.join(OUT, 'stats.html'), 'w').write(
        shell(f'독자 현황 · {TITLE}', body, 0, f'{TITLE} 독자 현황', count=False, path='stats.html', index=False,
              head='<meta name="robots" content="noindex">\n' + STATS_CSS + '\n'))

def write_sitemap():
    """사이트 지도: 실습자료실 첫 화면과 웹판의 쪽들(독자 현황 제외). 결과 폴더 바로 위(저장소 맨 위)에 둔다.
    날짜(lastmod)는 넣지 않는다: 만들 때마다 바뀌면 필요 없는 커밋이 생긴다."""
    urls = [LAB_URL, SITE_URL] + [u for u in dict.fromkeys(SITEMAP) if u != SITE_URL]
    x = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    x += ''.join(f'  <url><loc>{e(u)}</loc></url>\n' for u in urls) + '</urlset>\n'
    open(os.path.join(os.path.dirname(os.path.abspath(OUT)), 'sitemap.xml'), 'w', encoding='utf-8').write(x)

if __name__ == '__main__':
    args = sys.argv[1:]
    if '--out' in args:                  # 시험용: 다른 폴더에 HTML만 만들기
        OUT = args[args.index('--out') + 1]; os.makedirs(OUT, exist_ok=True)
    want = [a for a in args if a in CHAPTERS] or ORDER
    STATS_PAGES = {}
    for cid in ORDER:
        ps = build(cid)
        STATS_PAGES[cid] = ps
        if cid in want and '-q' not in args:
            for p in ps: print(cid, p.no, p.title, p.group, len(p.body)//1024, 'KB', len(p.anchors))
    CID = None; CH = None
    write_front()
    write_part2()
    write_home()
    write_stats(STATS_PAGES)
    write_sitemap()
    if '--pdf' in args:                  # 내부 확인용 PDF (공개하지 않음)
        for cid in want:
            use(cid); write_pdf(*BUILT[cid])
