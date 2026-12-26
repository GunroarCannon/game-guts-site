#!/usr/bin/env python3
"""Build the Game Guts website from the book chapters.

Each chapter file becomes one page. Pictures taken from other people's work (the
inspiration wall, reference shots from other games and films) are left out, because
the site is public. Interactive pieces are added by site.js.
"""
import os, re, sys, json, glob, shutil, html
sys.path.insert(0, '/home/claude/work/scripts')
os.environ.pop('GG_CAST', None)
import build

BOOK = build.BOOK
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/game-guts-site/'
SITE_SRC = '/home/claude/work/site/'

CAST_ONE = dict(build.CAST)
CAST_SGP = {'key': 'sgpc_kirin', 'tip': 'sgpc_beakrunner', 'try': 'sgpc_beakrunner', 'gotcha': 'sgpc_drake', 'story': 'sgpc_rider',
            'joke': 'sgpc_rider', 'numbers': 'sgpc_spiketop', 'truth': 'sgpc_red_dragon'}
VOLUMES = [
    {'key': 'one', 'dir': 'ch', 'title': 'Volume One', 'full': 'Game Guts, Volume One', 'cast': CAST_ONE,
     'cover': 'img/cover/game_guts_cover.jpg',
     'blurb': 'How a herd of racing beasts, a chicken, ten fairy-tale brawlers and a dungeon full of grudges were built: loops, feel, AI, procgen, looks and speed.'},
    {'key': 'sgp', 'dir': 'ch_sgp', 'title': 'Volume Stampede GP', 'full': 'Game Guts, Volume Stampede GP', 'cast': CAST_SGP,
     'cover': 'img/cover/game_guts_sgp_cover.jpg',
     'blurb': 'How a monster racer was built: the race, generated tracks, beasts that look heavy, rivals, perks and a browser build that stays smooth.'},
    {'key': 'dc', 'dir': 'ch_designers', 'title': 'Designer\u2019s Cut', 'full': 'Game Guts, Volume One: Designer\u2019s Cut', 'cast': CAST_ONE,
     'cover': 'img/cover/game_guts_designers_cover.jpg',
     'blurb': 'Volume One without the code: the same four games in the same order, and why they feel the way they do to play.'},
]

# Pictures that are not Gunroar's own work stay out of the public site.
def banned(src):
    if src.startswith('img/insp/'):
        return True
    if src.startswith('img/ref/') and not src.startswith('img/ref/oub_ours_'):
        return True
    return False

def strip_banned(h):
    h = re.sub(r'<figure\b[^>]*>.*?</figure>', lambda m: '' if any(banned(s) for s in re.findall(r'src="([^"]+)"', m.group(0))) else m.group(0), h, flags=re.S)
    h = re.sub(r'<div class="refrow">.*?</div>\s*(<p class="small center"[^>]*>.*?</p>)?', '', h, flags=re.S)
    h = re.sub(r'<img\b[^>]*src="([^"]+)"[^>]*>', lambda m: '' if banned(m.group(1)) else m.group(0), h)
    h = re.sub(r'<div class="row">\s*</div>', '', h)
    return h

def cut_wall(src):
    """Drop the wall-of-inspirations chapter, which is all other people's pictures."""
    i = src.find('id="ch-insp"')
    if i < 0:
        return src
    s = src.rfind('<section', 0, i)
    e = src.find('</section>', i)
    return src[:s] + src[e + len('</section>'):]

def cut_print_only(src):
    src = re.sub(r'<div class="cover2">.*?</div>', '', src, flags=re.S)
    i = src.find('<div class="titlepage">')
    if i >= 0:
        e = src.find('<section', i)
        src = src[:i] + src[e:]
    return src.replace('<!--TOC-->', '')

def strip_tags(t):
    return html.unescape(re.sub(r'<[^>]+>', '', t)).strip()

def collect_lesson_tags(src):
    out = {}
    for m in re.finditer(r'<lesson ([^>]*)>', src):
        a = dict(re.findall(r'(\w+)="([^"]*)"', m.group(1)))
        out[a['id']] = [t for t in a.get('tags', '').split(',') if t]
    return out

TOGGLE_MIN = 3
def togglers(h):
    """A row of three or more screenshots becomes one picture with buttons to switch between them."""
    def conv(m):
        figs = re.findall(r'<figure\b[^>]*>.*?</figure>', m.group(0), flags=re.S)
        if len(figs) < TOGGLE_MIN:
            return m.group(0)
        tabs, panes = [], []
        for k, f in enumerate(figs):
            cap = re.search(r'<figcaption>(.*?)</figcaption>', f, flags=re.S)
            label = strip_tags(cap.group(1)) if cap else f'view {k + 1}'
            tabs.append(f'<button type="button" class="tg-b{" on" if k == 0 else ""}" data-i="{k}">{html.escape(label)}</button>')
            panes.append(f'<div class="tg-p{" on" if k == 0 else ""}">{f}</div>')
        return f'<div class="toggler"><div class="tg-tabs">{"".join(tabs)}</div>{"".join(panes)}</div>'
    return re.sub(r'<div class="row">(?:\s*<figure\b[^>]*>.*?</figure>\s*)+</div>', conv, h, flags=re.S)

def page_name(f):
    n = os.path.basename(f)[:-5]
    return re.sub(r'^\d+[a-z]?_', '', n)

used_imgs = set()
TAGNAMES = build.TAGNAMES

def nav_html(vol, pages, current):
    items = []
    for p in pages:
        cls = ' class="on"' if p['name'] == current else ''
        num = f'<span class="n">{p["num"]}</span>' if p['num'] else ''
        if p['part']:
            items.append(f'<li class="part">{html.escape(p["part"])}</li>')
        items.append(f'<li{cls}><a href="{vol["key"]}-{p["name"]}.html">{num}{html.escape(p["title"])}</a></li>')
    return '<ul class="nav">' + ''.join(items) + '</ul>'

def shell(title, body, vol=None, nav='', prevnext=''):
    vols = ''.join(f'<a class="vol{" on" if vol and vol["key"] == v["key"] else ""}" href="{v["key"]}-index.html">{v["title"]}</a>' for v in VOLUMES)
    side = f'<aside class="side"><div class="sidehead">{vol["full"]}</div>{nav}<div class="tools"><a href="{vol["key"]}-lessons.html">Lesson finder</a><a href="playground.html">Playground</a></div></aside>' if vol else ''
    return f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<link rel="stylesheet" href="book.css"><link rel="stylesheet" href="site.css">
</head><body class="{'withside' if vol else 'noside'}">
<header class="top"><button class="menu" type="button" aria-label="Chapters">☰</button><a class="brand" href="index.html">GAME GUTS</a><nav class="vols">{vols}<a class="vol" href="playground.html">Playground</a></nav></header>
<div class="wrap">{side}<main class="main">{body}{prevnext}</main></div>
<footer class="foot">Game Guts is Gunroar's game design field guide. The games and their design are Gunroar's. <a href="credits.html">Credits</a></footer>
<script src="site.js"></script>
</body></html>'''

def build_volume(vol):
    build.CAST = vol['cast']
    build.insights.clear()
    build.lesson_ids.clear()
    files = sorted(glob.glob(BOOK + vol['dir'] + '/*.html'))
    pages, tagmap = [], {}
    part = None
    for f in files:
        src = open(f, encoding='utf-8').read()
        src = cut_print_only(cut_wall(src))
        tagmap.update(collect_lesson_tags(src))
        h = build.expand(src)
        h = strip_banned(h)
        h = togglers(h)
        name = page_name(f)
        pm = re.search(r'<div class="partpage".*?<h1 id="[^"]+">(.*?)</h1>', h, flags=re.S)
        cm = re.search(r'<div class="chap-head[^"]*" id="[^"]+"><span class="num">(.*?)</span>.*?<h1>(.*?)</h1>', h, flags=re.S)
        fm = re.search(r'<h1 class="fm" id="[^"]+">(.*?)</h1>', h)
        title = strip_tags(cm.group(2)) if cm else (strip_tags(fm.group(1)) if fm else name)
        num = strip_tags(cm.group(1)) if cm else ''
        if num == '★':
            num = '★'
        pages.append({'name': name, 'html': h, 'title': title, 'num': num,
                      'part': strip_tags(pm.group(1)) if pm else None,
                      'ids': set(re.findall(r'id="([^"]+)"', h))})
    # where each id lives, for links between pages
    where = {}
    for p in pages:
        for i in p['ids']:
            where.setdefault(i, p['name'])
    lessons = [{'id': lid, 'title': t, 'diff': d, 'pay': py, 'tags': tagmap.get(lid, []), 'page': where.get(lid)} for lid, t, d, py in build.lesson_ids]
    ins = [(iid, t, s) for iid, t, s in build.insights]
    for p in pages:
        h = p['html']
        h = h.replace('<!--INSIGHTS-->', '<ol class="notebook">' + ''.join(
            f'<li><a href="#{i}">{t}</a> <span class="nsrc">{s}</span></li>' for i, t, s in ins) + '</ol>')
        h = h.replace('<!--MATRIX-->', f'<p><a class="bigbtn" href="{vol["key"]}-lessons.html">Open the lesson finder</a> to sort and filter every lesson by how hard it is, how much it pays and where it applies.</p>')
        if 'id="l-levels-mst"' in h or 'mst_dungeon.png' in h:
            h = re.sub(r'(<figure\b[^>]*>(?:(?!</figure>).)*mst_dungeon\.png.*?</figure>)', r'\1<div class="dungeon-widget"></div>', h, count=1, flags=re.S)
        def relink(m):
            t = m.group(1)
            pg = where.get(t)
            if pg is None:
                return 'href="#"'
            return f'href="{vol["key"]}-{pg}.html#{t}"' if pg != p['name'] else f'href="#{t}"'
        h = re.sub(r'href="#([^"]+)"', relink, h)
        p['html'] = h
    out_pages = []
    for k, p in enumerate(pages):
        prev_ = pages[k - 1] if k > 0 else None
        next_ = pages[k + 1] if k + 1 < len(pages) else None
        pn = '<nav class="prevnext">' + (f'<a class="prev" href="{vol["key"]}-{prev_["name"]}.html">← {html.escape(prev_["title"])}</a>' if prev_ else '<span></span>') + \
             (f'<a class="next" href="{vol["key"]}-{next_["name"]}.html">{html.escape(next_["title"])} →</a>' if next_ else '<span></span>') + '</nav>'
        doc = shell(f'{p["title"]} · {vol["full"]}', p['html'], vol, nav_html(vol, pages, p['name']), pn)
        out_pages.append((f'{vol["key"]}-{p["name"]}.html', doc))
    # volume index
    toc = []
    for p in pages:
        if p['part']:
            toc.append(f'<h3 class="tpart">{html.escape(p["part"])}</h3>')
        ls = [l for l in lessons if l['page'] == p['name']]
        lhtml = ''.join(f'<li><a href="{vol["key"]}-{p["name"]}.html#{l["id"]}">{html.escape(l["title"])}</a></li>' for l in ls)
        num = f'<span class="n">{p["num"]}</span>' if p['num'] else ''
        toc.append(f'<div class="tch"><a class="c" href="{vol["key"]}-{p["name"]}.html">{num}{html.escape(p["title"])}</a>' + (f'<ul>{lhtml}</ul>' if lhtml else '') + '</div>')
    vbody = f'''<section class="volhead"><img class="volcover" src="{vol['cover']}" alt="{html.escape(vol['full'])} cover">
<div><h1 class="fm">{vol['full']}</h1><p class="lead">{vol['blurb']}</p>
<p><a class="bigbtn" href="{vol['key']}-{pages[0]['name']}.html">Start reading</a> <a class="bigbtn alt" href="{vol['key']}-lessons.html">Find a lesson</a></p></div></section>
<section class="voltoc"><h2>What's inside</h2>{''.join(toc)}</section>'''
    out_pages.append((f'{vol["key"]}-index.html', shell(vol['full'], vbody, vol, nav_html(vol, pages, None))))
    # lesson finder
    tags_here = sorted({t for l in lessons for t in l['tags']}, key=lambda t: list(TAGNAMES).index(t) if t in TAGNAMES else 99)
    data = json.dumps([{**l, 'href': f'{vol["key"]}-{l["page"]}.html#{l["id"]}'} for l in lessons])
    tagbtns = ''.join(f'<label class="tf"><input type="checkbox" value="{t}"> <span class="tag {t}">{TAGNAMES.get(t, t)}</span></label>' for t in tags_here)
    fbody = f'''<section class="chapter"><div class="chap-head"><h1>Lesson finder</h1><div class="quip">Every lesson in {vol['full']}, sorted and filtered the way you want.</div></div>
<div class="finder" data-lessons='{html.escape(data, quote=True)}'>
<div class="fcontrols">
<input class="fsearch" type="search" placeholder="Search lesson titles">
<label>Hard at most <input class="fdiff" type="range" min="1" max="5" value="5"> <b class="fdiffv">5</b></label>
<label>Payoff at least <input class="fpay" type="range" min="1" max="5" value="1"> <b class="fpayv">1</b></label>
<label>Sort <select class="fsort"><option value="book">book order</option><option value="worth">best value first</option><option value="easy">easiest first</option><option value="pay">biggest payoff first</option></select></label>
<div class="ftags">{tagbtns}</div>
</div>
<p class="fcount"></p><ol class="flist"></ol></div></section>'''
    out_pages.append((f'{vol["key"]}-lessons.html', shell(f'Lesson finder · {vol["full"]}', fbody, vol, nav_html(vol, pages, None))))
    for _, doc in out_pages:
        for s in re.findall(r'(?:src|href)="(img/[^"#]+)"', doc):
            used_imgs.add(s)
        for s in re.findall(r'url\((img/[^)]+)\)', doc):
            used_imgs.add(s)
    return out_pages

def main():
    if os.path.isdir(OUT):
        for n in os.listdir(OUT):
            if n in ('.git',):
                continue
            pth = os.path.join(OUT, n)
            shutil.rmtree(pth) if os.path.isdir(pth) else os.remove(pth)
    os.makedirs(OUT, exist_ok=True)
    allpages = []
    for v in VOLUMES:
        allpages += build_volume(v)
    # landing, playground and credits pages
    cards = ''.join(f'''<a class="volcard" href="{v['key']}-index.html"><img src="{v['cover']}" alt=""><span class="vt">{v['title']}</span><span class="vb">{v['blurb']}</span></a>''' for v in VOLUMES)
    landing = f'''<section class="hero"><div class="kicker">a game design field guide, with doodles</div><h1 class="title">GAME GUTS</h1>
<p class="lead">Game design taken apart from real, shipped code: how loops, feel, AI, generated levels, looks and speed were actually built in Gunroar's games. Volume One and Volume Stampede GP are written for people who can program and know roughly what a game loop is. Designer\u2019s Cut tells the same story with no code, for anyone who makes or thinks about games.</p></section>
<section class="volcards">{cards}</section>
<section class="playcta"><h2>Try things out</h2><p>The <a href="playground.html">playground</a> has a dungeon generator you can roll yourself, and every lesson finder lets you sort lessons by how hard they are and how much they pay off. Tier lists in the fun pages can be dragged around and rearranged.</p></section>'''
    allpages.append(('index.html', shell('Game Guts', landing)))
    play = open(SITE_SRC + 'playground.html').read()
    allpages.append(('playground.html', shell('Playground · Game Guts', play)))
    credits = open(SITE_SRC + 'credits.html').read()
    allpages.append(('credits.html', shell('Credits · Game Guts', credits)))
    for name, doc in allpages:
        open(OUT + name, 'w', encoding='utf-8').write(doc)
    # assets
    css = open(BOOK + 'book.css').read()
    for s in re.findall(r'url\((img/[^)]+)\)', css):
        used_imgs.add(s)
    open(OUT + 'book.css', 'w').write(css)
    shutil.copy(SITE_SRC + 'site.css', OUT + 'site.css')
    shutil.copy(SITE_SRC + 'site.js', OUT + 'site.js')
    shutil.copytree(BOOK + 'fonts', OUT + 'fonts')
    from PIL import Image
    for s in sorted(used_imgs):
        if banned(s):
            print('BANNED still referenced:', s)
            continue
        src = BOOK + s
        if not os.path.exists(src):
            print('missing', s)
            continue
        dst = OUT + s
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if s.lower().endswith(('.jpg', '.jpeg', '.png')) and os.path.getsize(src) > 150000:
            im = Image.open(src)
            if max(im.size) > 1600:
                im.thumbnail((1600, 1600), Image.LANCZOS)
            if s.lower().endswith(('.jpg', '.jpeg')):
                im.convert('RGB').save(dst, 'JPEG', quality=82, optimize=True, progressive=True)
            else:
                im.save(dst, optimize=True)
            if os.path.getsize(dst) > os.path.getsize(src):
                shutil.copy(src, dst)
        else:
            shutil.copy(src, dst)
    open(OUT + '.nojekyll', 'w').write('')
    print('pages', len(allpages), 'images', len(used_imgs))

if __name__ == '__main__':
    main()
