"""Build the static AllGov site from data/*.json.

Writes index.html, s/<slug>/, c/<need>/, a/<agency>/, a/, about/, 404.html,
robots.txt, llms.txt, assets/es.json and (when SITE_URL is set) sitemap.xml.
Run: python -I -X utf8 build/build.py
"""
import datetime, html, json, re, shutil
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / 'data'

# Leave empty until the owner picks a domain. When set (e.g. "https://allgov.example/"),
# canonical, og:url, og:image, BreadcrumbList and sitemap.xml are switched on.
SITE_URL = ''
BASE_PATH = '/allgov/'          # path of the site on its host, used by 404.html only
BRAND = 'AllGov'
TAGLINE = 'รวมแอพฯ รัฐบาลทั้งหมด'
AUTHOR = 'Thanedpol (ธเนศพล)'
AUTHOR_URL = 'https://github.com/Thanedpol'
REPO = 'https://github.com/Thanedpol/allgov'
OPDC_ES = 'https://dataportal.opdc.go.th/en/dataset/dataset_2_1302_digi_013'
OPDC_PORTAL = 'https://dataportal.opdc.go.th/'
TANGRATH_NEWS = [
    ('https://www.kaohoon.com/news/884741', 'ข่าวหุ้น'),
    ('https://www.thansettakij.com/technology/659774', 'ฐานเศรษฐกิจ'),
]
ST = {'A': 'พบช่องทางทางการ', 'C': 'ยุติบริการ', 'H': 'หลักฐานย้อนหลัง', 'M': 'ประกาศย้ายระบบ'}
CH = {'tangrath': 'ทำผ่านแอปทางรัฐ', 'bizportal': 'ยื่นผ่าน Biz Portal', 'nsw': 'ผ่านระบบ NSW', 'agency': 'เว็บไซต์ระบบงาน'}
HOME_FAQ = ['ยื่นภาษีเงินได้ออนไลน์ใช้แอปไหน', 'ต่อภาษีรถยนต์ออนไลน์ใช้แอปไหน', 'ไฟดับแจ้งที่ไหน',
            'เช็กสิทธิบัตรทองหรือสิทธิรักษาพยาบาล', 'เช็กสิทธิประกันสังคม', 'โดนหลอกโอนเงินต้องแจ้งความที่ไหน',
            'ลงทะเบียนบัตรสวัสดิการแห่งรัฐ', 'แอปไหนรวมบริการรัฐไว้มากที่สุด', 'ทำพาสปอร์ตหรือหนังสือเดินทาง',
            'ร้องเรียนเจ้าหน้าที่รัฐหรือร้องทุกข์']
QUICK = ['ไฟดับแจ้งที่ไหน', 'ต่อภาษีรถ', 'บัตรทอง', 'ยื่นภาษี', 'โดนหลอกโอนเงิน', 'ประกันสังคม', 'ค่าฝุ่น PM2.5', 'ทำพาสปอร์ต']

TH_MONTH = ['ม.ค.', 'ก.พ.', 'มี.ค.', 'เม.ย.', 'พ.ค.', 'มิ.ย.', 'ก.ค.', 'ส.ค.', 'ก.ย.', 'ต.ค.', 'พ.ย.', 'ธ.ค.']
TODAY = datetime.date.today()
BUILD_DATE = f'{TODAY.day} {TH_MONTH[TODAY.month - 1]} {TODAY.year + 543}'

e = lambda s: html.escape(str(s), quote=True)
EXT = '<svg class="i" viewBox="0 0 24 24" aria-hidden="true"><path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/></svg>'
SEARCH_I = '<svg class="i" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>'
MIC_I = '<svg class="i" viewBox="0 0 24 24" aria-hidden="true"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/></svg>'
X_I = '<svg class="i" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>'
FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' "
           "fill='%231846c4'/%3E%3Cpath d='M10 23l6-14 6 14M12.5 18h7' fill='none' stroke='%23fff' stroke-width='2.6' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E")


def load():
    apps = json.loads((DATA / 'services.json').read_text(encoding='utf-8'))
    needs = json.loads((DATA / 'needs.json').read_text(encoding='utf-8'))
    intents = json.loads((DATA / 'intents.json').read_text(encoding='utf-8'))
    es = json.loads((DATA / 'eservices.json').read_text(encoding='utf-8'))
    return apps, needs, intents, es


def ag_slug(name):
    s = re.sub(r'[()\[\].\'",/&:;?#%+]+', '', name).strip()
    return re.sub(r'\s+', '-', s)


def slim_alias(a):
    t = a.get('alias', '')
    for part in (a['name'], a['owner'], a['ag'], a['desc']):
        t = t.replace(part, ' ')
    return re.sub(r'\s+', ' ', t).strip()


def is_app(a):
    return bool(a['ios'] or a['play'])


def kind(a):
    return 'แอปมือถือ' if is_app(a) else 'เว็บไซต์'


def logo(a, p, size=40):
    if a.get('icon'):
        return f'<img class="logo" src="{p}{e(a["icon"])}" alt="" width="{size}" height="{size}" loading="lazy" decoding="async">'
    ch = (re.search(r'[ก-ฮA-Za-z0-9]', a['name']) or re.search('.', a['name'])).group(0).upper()
    return f'<span class="mono" aria-hidden="true">{e(ch)}</span>'


def row(a, p):
    extra = f' ({ST[a["status"]]})' if a['status'] != 'A' else ''
    return (f'<a class="row" href="{p}s/{a["slug"]}/" data-id="{a["slug"]}">{logo(a, p)}'
            f'<span><b>{e(a["name"])}</b><span class="d">{e(a["desc"])}</span></span>'
            f'<span class="sd"><span class="a">{e(a["ag"])}</span><span class="p">{kind(a)}{extra}</span></span></a>')


def ext_link(url, text, cls=''):
    c = f' class="{cls}"' if cls else ''
    return f'<a{c} href="{e(url)}" target="_blank" rel="noopener noreferrer">{e(text)}{EXT}</a>'


def buttons(a):
    b = []
    if a['ios']:
        b.append(ext_link(a['ios'], 'เปิดใน App Store', 'btn pri'))
    if a['play']:
        b.append(ext_link(a['play'], 'เปิดใน Google Play', 'btn ' + ('sec' if a['ios'] else 'pri')))
    if a['web']:
        b.append(ext_link(a['web'], 'ไปที่เว็บไซต์', 'btn pri'))
    return ''.join(b)


def host(u):
    m = re.match(r'https?://(?:www\.)?([^/]+)', u)
    return m.group(1) if m else ''


def ch_html(r, p):
    ch, url = r['ch'], r['url'] if r['url'].startswith('http') else ''
    if ch == 'tangrath':
        out = f'<a href="{p}s/tang-rath/">{CH[ch]}</a>'
        return out
    if ch == 'bizportal':
        return ext_link(url or 'https://bizportal.go.th/', CH[ch])
    if ch == 'nsw':
        return ext_link(url or 'https://www.thainsw.net/', CH[ch])
    if url:
        return ext_link(url, CH[ch])
    return '<span class="c">ติดต่อหน่วยงานโดยตรง</span>'


def es_item(r, p, show_ag=True, ag_pages=None):
    meta = ''
    if show_ag:
        meta = f'<a href="{p}a/{quote(ag_pages[r["ag"]])}/">{e(r["ag"])}</a>' if ag_pages and r['ag'] in ag_pages else e(r['ag'])
    elif r.get('sys'):
        meta = e(r['sys'])
    m = f'<p class="m">{meta}</p>' if meta else ''
    return f'<li><div><p class="n">{e(r["n"])}</p>{m}</div><div class="ch">{ch_html(r, p)}</div></li>'


def ld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/') + '</script>'


def faq_ld(items):
    return {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': i['q'], 'acceptedAnswer': {'@type': 'Answer', 'text': i['a']}} for i in items]}


def crumbs_ld(trail):
    if not SITE_URL:
        return None
    return {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': n + 1, 'name': t, 'item': SITE_URL + u} for n, (t, u) in enumerate(trail)]}


def person():
    return {'@type': 'Person', 'name': AUTHOR, 'url': AUTHOR_URL}


def search_form(p, hero):
    ph = 'เช่น ไฟดับแจ้งที่ไหน หรือ ต่อภาษีรถ' if hero else 'ค้นหรือถามเรื่องบริการรัฐ'
    return (f'<form class="sbox" id="sform" role="search" action="{p or "./"}" method="get">'
            f'<label class="sr" for="q">พิมพ์หรือพูดเรื่องที่อยากทำ</label>{SEARCH_I}'
            f'<input id="q" name="q" type="search" autocomplete="off" enterkeyhint="search" placeholder="{ph}">'
            f'<span class="sbtns"><button type="button" id="qx" aria-label="ล้างคำค้น" hidden>{X_I}</button>'
            f'<button type="button" id="mic" aria-label="พูดคำถาม" aria-pressed="false" hidden>{MIC_I}</button></span></form>'
            f'<p class="vstat" id="vstat" aria-live="polite"></p>')


def page(path, title, desc, body, p, jsonld=(), hero_html=None, og_type='website', home=False):
    canon = ''
    if SITE_URL:
        u = SITE_URL + path
        canon = (f'<link rel="canonical" href="{e(u)}"><meta property="og:url" content="{e(u)}">'
                 f'<meta property="og:image" content="{e(SITE_URL)}assets/og.png">')
    top = (f'<div class="top"><a class="brand" href="{p or "./"}"><b>{BRAND}</b><span>{TAGLINE}</span></a>'
           f'<nav aria-label="เมนูหลัก"><a class="hm" href="{p}c/">หมวดหมู่</a><a class="hm" href="{p}a/">หน่วยงาน</a>'
           f'<a href="{p}about/">เกี่ยวกับ</a></nav></div>')
    head_band = (f'<header class="band"><div class="wrap">{top}{hero_html}</div></header>' if hero_html is not None else
                 f'<header class="band"><div class="wrap">{top}<div class="mini">{search_form(p, False)}</div></div></header>')
    lds = ''.join(ld(x) for x in jsonld if x)
    return f'''<!DOCTYPE html>
<html lang="th">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta name="author" content="{e(AUTHOR)}">
<meta name="theme-color" content="#1846c4">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{BRAND} {TAGLINE}">
<meta property="og:locale" content="th_TH">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta name="twitter:card" content="summary">
{canon}
<link rel="icon" href="{FAVICON}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Thai:wght@400;500;600&display=swap">
<link rel="stylesheet" href="{p}assets/site.css">
{lds}
</head>
<body{' class="home"' if home else ''} data-root="{p or './'}">
<a class="sr" href="#main">ข้ามไปที่เนื้อหา</a>
{head_band}
{body}
{footer(p)}
<script src="{p}assets/site.js" defer></script>
</body>
</html>
'''


def footer(p):
    return f'''<footer><div class="wrap fgrid">
<div><h2>{BRAND} {TAGLINE}</h2><p>สารบบแอปและบริการออนไลน์ของหน่วยงานรัฐไทย จัดทำโดย {e(AUTHOR)} เป็นโครงการอิสระ ไม่ใช่เว็บไซต์ของหน่วยงานรัฐ</p><p>ข้อมูลอัปเดต {BUILD_DATE}</p></div>
<div><h2>แหล่งข้อมูล</h2><ul><li>{ext_link(OPDC_ES, 'ชุดข้อมูล e-Service ของสำนักงาน ก.พ.ร.')}</li><li>หน้าแอปใน App Store และ Google Play</li><li>เว็บไซต์ทางการของแต่ละหน่วยงาน</li></ul></div>
<div><h2>ติดต่อและแก้ไขข้อมูล</h2><ul><li><a href="{p}about/">เกี่ยวกับ {BRAND}</a></li><li>{ext_link(REPO + '/issues', 'แจ้งข้อมูลผิดหรือบริการที่ขาด')}</li><li>{ext_link(REPO, 'ซอร์สโค้ดบน GitHub')}</li></ul></div>
</div></footer>'''


def detail_core(a, needs_by, ag_pages, p, h='h1'):
    facts = [
        ('เรื่อง', f'<a href="{p}c/{a["need"]}/">{e(needs_by[a["need"]]["label"])}</a>'),
        ('หน่วยงาน', f'<a href="{p}a/{quote(ag_pages[a["ag"]])}/">{e(a["ag"])}</a>'),
        ('ช่องทาง', kind(a)),
        ('สถานะ', ST[a['status']]),
    ]
    if a['owner'] != a['ag']:
        facts.insert(2, ('ผู้ให้บริการ', e(a['owner'])))
    return (f'<div class="dh">{logo(a, p, 56)}<div><{h}>{e(a["name"])}</{h}><p>{e(a["owner"])}</p></div></div>'
            f'<p class="ddesc">{e(a["desc"])}</p><div class="acts">{buttons(a)}</div>'
            '<dl class="facts">' + ''.join(f'<div><dt>{k}</dt><dd>{v}</dd></div>' for k, v in facts) + '</dl>')


def refs(a):
    seen, out = set(), []
    for l in a['links']:
        if l['url'] in seen:
            continue
        seen.add(l['url'])
        out.append(f'<li>{ext_link(l["url"], l["label"])}<span>{e(host(l["url"]))}</span></li>')
    return '<ul class="refs">' + ''.join(out) + '</ul>'


def write(rel, text):
    f = ROOT / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding='utf-8')


def main():
    apps, needs, intents, es = load()
    needs_by = {n['key']: n for n in needs}
    order = {n['key']: i for i, n in enumerate(needs)}
    th = lambda s: s
    apps.sort(key=lambda a: (order[a['need']], a['name'].lower()))
    by_slug = {a['slug']: a for a in apps}
    es = [r for r in es if r['n']]

    # agencies
    ag_names = sorted({a['ag'] for a in apps} | {r['ag'] for r in es})
    ag_pages, used = {}, set()
    for g in ag_names:
        s = ag_slug(g) or 'agency'
        base, n = s, 2
        while s in used:
            s = f'{base}-{n}'; n += 1
        used.add(s); ag_pages[g] = s
    ag_apps, ag_es = {}, {}
    for a in apps:
        ag_apps.setdefault(a['ag'], []).append(a)
    for r in es:
        ag_es.setdefault(r['ag'], []).append(r)
    n_ag = len(ag_names)
    n_apps, n_es = len(apps), len(es)
    ch_rank = {'tangrath': 0, 'bizportal': 1, 'nsw': 2, 'agency': 3}

    # clean old output
    for d in ('s', 'c', 'a', 'about'):
        shutil.rmtree(ROOT / d, ignore_errors=True)

    # ---- client data
    es_ags = sorted({r['ag'] for r in es})
    es_ix = {g: i for i, g in enumerate(es_ags)}
    write('assets/es.json', json.dumps({'ags': es_ags, 'pages': [ag_pages[g] for g in es_ags], 'rows': [
        [r['n'], es_ix[r['ag']], r['need'], r['ch'], r['url'] if r['url'].startswith('http') else '', r.get('sys', '')]
        for r in sorted(es, key=lambda r: (ch_rank[r['ch']], r['n']))]}, ensure_ascii=False, separators=(',', ':')))
    client = {
        'needs': [{'k': n['key'], 'l': n['label'], 'kw': n['kw']} for n in needs],
        'apps': [{'i': a['slug'], 'n': a['name'], 'o': a['owner'], 'g': a['ag'], 'gp': ag_pages[a['ag']], 'k': a['need'],
                  'd': a['desc'], 's': a['status'], 'c': a.get('icon', ''), 'a': a['ios'], 'p': a['play'], 'w': a['web'],
                  'y': (a.get('syn') or ''), 'x': slim_alias(a), 'l': [[l['url'], l['label']] for l in a['links']]}
                 for a in apps],
        'intents': intents,
        'esCount': n_es,
    }

    # ---- home
    p = ''
    lead = f'รวม {n_apps} แอปและเว็บไซต์ของรัฐ กับงานบริการออนไลน์อีก {n_es:,} รายการจาก {n_ag} หน่วยงาน พร้อมลิงก์ทางการของทุกบริการ'
    hero = (f'<div class="hero"><h1>ถามเรื่องที่อยากทำ แล้วรู้ว่าต้องใช้แอปรัฐตัวไหน</h1><p class="lead">{e(lead)}</p>'
            f'{search_form(p, True)}<div class="quick" id="quick"><span>คนมักถาม</span>'
            + ''.join(f'<a href="?q={quote(q)}" data-q="{e(q)}">{e(q)}</a>' for q in QUICK) + '</div></div>')
    cnt = {}
    for a in apps:
        cnt[a['need']] = cnt.get(a['need'], 0) + 1
    needs_nav = (f'<li><a href="./" data-need="" aria-current="true"><span>ทุกเรื่อง</span><span class="c">{n_apps}</span></a></li>' +
                 ''.join(f'<li><a href="c/{n["key"]}/" data-need="{n["key"]}"><span>{e(n["label"])}</span><span class="c">{cnt.get(n["key"], 0)}</span></a></li>' for n in needs))
    chips = (f'<a href="./" data-need="" aria-current="true">ทุกเรื่อง<span class="c">{n_apps}</span></a>' +
             ''.join(f'<a href="c/{n["key"]}/" data-need="{n["key"]}">{e(n["label"])}<span class="c">{cnt.get(n["key"], 0)}</span></a>' for n in needs))
    ag_opts = '<option value="">ทุกหน่วยงาน</option>' + ''.join(
        f'<option value="{e(g)}">{e(g)} ({len(ag_apps[g])})</option>' for g in sorted(ag_apps))
    groups = []
    for n in needs:
        items = [a for a in apps if a['need'] == n['key']]
        if items:
            groups.append(f'<h3 class="ghead">{e(n["label"])}<span class="c">{len(items)}</span></h3>' + ''.join(row(a, p) for a in items))
    first = by_slug['tang-rath']
    faq_items = [i for q in HOME_FAQ for i in intents if i['q'] == q]
    faq_html = ''.join(
        f'<div><dt>{e(i["q"])}</dt><dd>{e(i["a"])} ' + ' '.join(f'<a href="s/{s}/">{e(by_slug[s]["name"])}</a>' for s in i['apps'][:3]) + '</dd></div>'
        for i in faq_items)
    cgrid = ''.join(f'<a href="c/{n["key"]}/"><span>{e(n["label"])}</span><span class="c">{cnt.get(n["key"], 0)}</span></a>' for n in needs)
    body = f'''<div class="wrap layout" id="main">
<aside aria-label="ตัวกรอง">
<h2>เรื่องที่อยากทำ</h2><ul class="needs" id="needs">{needs_nav}</ul>
<div class="grp"><span class="fl">ช่องทาง</span><div class="seg" id="seg"><button type="button" data-pf="" aria-pressed="true">ทั้งหมด</button><button type="button" data-pf="app" aria-pressed="false">แอป</button><button type="button" data-pf="web" aria-pressed="false">เว็บไซต์</button></div></div>
<div class="grp"><label class="fl" for="ag">หน่วยงาน</label><select id="ag">{ag_opts}</select></div>
</aside>
<div class="chips"><div class="chipsc" id="chips">{chips}</div>
<div class="frow"><label class="sr" for="pf2">ช่องทาง</label><select id="pf2"><option value="">ทุกช่องทาง</option><option value="app">แอป</option><option value="web">เว็บไซต์</option></select><label class="sr" for="ag2">หน่วยงาน</label><select id="ag2">{ag_opts}</select></div></div>
<section aria-labelledby="rtitle">
<div id="answer"></div>
<div class="rhead"><h2 id="rtitle">{n_apps} แอปและเว็บไซต์ <small>ทั้งหมด</small></h2><div class="rtools"><label class="sr" for="sort">จัดเรียง</label><select id="sort"><option value="need">จัดกลุ่มตามเรื่อง</option><option value="name">ชื่อ ก ถึง ฮ</option><option value="ag">จัดกลุ่มตามหน่วยงาน</option></select><button type="button" class="btn-t" id="clear" hidden>ล้างตัวกรอง</button></div></div>
<div id="list">{''.join(groups)}</div>
<div id="esbox"><h2 class="ghead" id="estitle">งานบริการรัฐออนไลน์ {n_es:,} รายการ</h2><p class="c" id="esnote">พิมพ์คำค้นหรือเลือกเรื่อง เพื่อดูงานบริการที่เกี่ยวข้องจากชุดข้อมูล e-Service ของสำนักงาน ก.พ.ร. (มิ.ย. 2569)</p><ul class="es" id="eslist"></ul><button type="button" class="btn-t more" id="esmore" hidden>ดูเพิ่ม</button></div>
</section>
<div class="detail" id="detail" tabindex="-1" aria-live="polite">{detail_core(first, needs_by, ag_pages, p, 'h2')}<div class="dsec"><a class="btn-t" href="s/{first["slug"]}/">ดูรายละเอียดเต็ม</a></div></div>
</div>
<div class="wrap below">
<h2 class="sec" id="categories">ค้นตามหมวดหมู่</h2><div class="cgrid">{cgrid}</div>
<h2 class="sec">คำถามที่คนถามบ่อย</h2><dl class="faq faqg">{faq_html}</dl>
</div>
<script type="application/json" id="data">{json.dumps(client, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')}</script>'''
    web = {'@context': 'https://schema.org', '@type': 'WebSite', 'name': f'{BRAND} {TAGLINE}', 'alternateName': BRAND,
           'inLanguage': 'th', 'description': lead, 'creator': person()}
    if SITE_URL:
        web['url'] = SITE_URL
        web['potentialAction'] = {'@type': 'SearchAction', 'target': SITE_URL + '?q={search_term_string}', 'query-input': 'required name=search_term_string'}
    write('index.html', page('', f'{BRAND} {TAGLINE} | ค้นแอปและบริการรัฐไทย',
                             f'ถามเรื่องที่อยากทำ แล้วรู้ว่าต้องใช้แอปรัฐตัวไหน {lead}', body, p,
                             [web, faq_ld(faq_items)], hero_html=hero, home=True))

    # ---- service pages
    p = '../../'
    for a in apps:
        nb = needs_by[a['need']]
        rel_need = [x for x in apps if x['need'] == a['need'] and x['slug'] != a['slug'] and x['status'] == 'A'][:8]
        rel_ag = [x for x in ag_apps[a['ag']] if x['slug'] != a['slug']]
        es_ag = sorted(ag_es.get(a['ag'], []), key=lambda r: (ch_rank[r['ch']], r['n']))
        qs = [i for i in intents if a['slug'] in i['apps']]
        side = ''
        if rel_ag:
            side += f'<div class="side"><h2>บริการอื่นของ{e(a["ag"])}</h2><ul>' + ''.join(
                f'<li><a href="{p}s/{x["slug"]}/"><span>{e(x["name"])}</span><span class="c">{kind(x)}</span></a></li>' for x in rel_ag[:12]) + '</ul></div>'
        side += f'<div class="side side2"><h2>แอปอื่นในหมวด{e(nb["label"])}</h2><ul>' + ''.join(
            f'<li><a href="{p}s/{x["slug"]}/"><span>{e(x["name"])}</span><span class="c">{kind(x)}</span></a></li>' for x in rel_need) + \
            f'</ul><p class="note"><a href="{p}c/{a["need"]}/">ดูทั้งหมวด</a></p></div>'
        extra = ''
        if a['slug'] == 'tang-rath':
            extra = ('<h2 class="sec">ทางรัฐเชื่อมบริการได้กี่รายการ</h2><div class="prose"><p>ข่าวการเปิดตัวแอปทางรัฐเวอร์ชันใหม่เมื่อ 25 พ.ย. 2569 '
                     'รายงานว่าแอปเชื่อม 2,028 บริการจาก 182 หน่วยงาน ตัวเลขนี้คือจำนวนงานบริการที่เปิดผ่านแอป ไม่ใช่จำนวนแอปรัฐ</p>'
                     '<p>อ่านข่าวได้ที่ ' + ' และ '.join(ext_link(u, t) for u, t in TANGRATH_NEWS) + '</p>'
                     f'<p>ชุดข้อมูล e-Service ของสำนักงาน ก.พ.ร. ฉบับ มิ.ย. 2569 ระบุสถานะ "แอปพลิเคชันทางรัฐ" ไว้ {sum(1 for r in es if r["ch"] == "tangrath"):,} รายการ '
                     f'ดูรายการเหล่านี้ได้ในหน้าแต่ละหมวด</p></div>')
        es_html = ''
        if es_ag:
            es_html = (f'<h2 class="sec">งานบริการออนไลน์ของ{e(a["ag"])} ({len(es_ag):,})</h2><ul class="es">' +
                       ''.join(es_item(r, p, False) for r in es_ag[:12]) + '</ul>' +
                       (f'<p class="more"><a class="btn-t" href="{p}a/{quote(ag_pages[a["ag"]])}/">ดูทั้งหมด {len(es_ag):,} รายการ</a></p>' if len(es_ag) > 12 else '') +
                       f'<p class="note">จากชุดข้อมูล e-Service ของสำนักงาน ก.พ.ร. ฉบับ มิ.ย. 2569</p>')
        faq_html = ''
        if qs:
            faq_html = '<h2 class="sec">คำถามที่เกี่ยวข้อง</h2><dl class="faq">' + ''.join(
                f'<dt>{e(i["q"])}</dt><dd>{e(i["a"])}</dd>' for i in qs) + '</dl>'
        crumb = (f'<ol class="crumb"><li><a href="{p}">หน้าแรก</a></li><li><a href="{p}c/{a["need"]}/">{e(nb["label"])}</a></li>'
                 f'<li aria-current="page">{e(a["name"])}</li></ol>')
        body = f'''<main class="wrap page" id="main">{crumb}<div class="cols"><article>
{detail_core(a, needs_by, ag_pages, p)}
{extra}
<h2 class="sec">แหล่งข้อมูลอ้างอิง</h2>{refs(a)}
<p class="note">เงื่อนไขและพื้นที่ที่รองรับขึ้นกับหน่วยงานผู้ให้บริการ ตรวจข้อมูลล่าสุด {BUILD_DATE}</p>
{faq_html}
{es_html}
</article><aside>{side}</aside></div></main>'''
        app_ld = {'@context': 'https://schema.org', '@type': 'MobileApplication' if is_app(a) else 'WebSite', 'name': a['name'],
                  'description': a['desc'], 'inLanguage': 'th',
                  'publisher': {'@type': 'GovernmentOrganization', 'name': a['owner']}}
        if is_app(a):
            app_ld['operatingSystem'] = ', '.join(x for x, y in (('iOS', a['ios']), ('Android', a['play'])) if y)
            app_ld['applicationCategory'] = 'GovernmentApplication'
            app_ld['installUrl'] = a['ios'] or a['play']
            app_ld['sameAs'] = [u for u in (a['ios'], a['play']) if u]
        else:
            app_ld['url'] = a['web']
        what = 'ใช้ทำอะไร ดาวน์โหลดที่ไหน' if is_app(a) else 'ใช้ทำอะไร เข้าที่ไหน'
        title = f'{a["name"]} {"แอป" if is_app(a) else "เว็บไซต์"}ของ{a["ag"]} {what} | {BRAND}'
        where = 'ลิงก์ App Store และ Google Play ทางการ' if is_app(a) else 'ลิงก์เว็บไซต์ทางการ'
        desc = f'{a["name"]} เป็น{kind(a)}ของ{a["owner"]} {a["desc"]} {where} พร้อมบริการรัฐอื่นในหมวด{nb["label"]}'
        trail = [('หน้าแรก', ''), (nb['label'], f'c/{a["need"]}/'), (a['name'], f's/{a["slug"]}/')]
        write(f's/{a["slug"]}/index.html', page(f's/{a["slug"]}/', title, desc, body, p,
                                                [app_ld, faq_ld(qs) if qs else None, crumbs_ld(trail)], og_type='article'))

    # ---- category pages
    p = '../../'
    cat_links = []
    for n in needs:
        items = [a for a in apps if a['need'] == n['key']]
        rows = [r for r in es if r['need'] == n['key']]
        qs = [i for i in intents if i['need'] == n['key']]
        cat_links.append((n, len(items), len(rows)))
        by_ag = {}
        for r in rows:
            by_ag.setdefault(r['ag'], []).append(r)
        es_html = ''
        if rows:
            es_html = (f'<h2 class="sec">งานบริการรัฐออนไลน์เรื่อง{e(n["label"])} ({len(rows):,})</h2>'
                       f'<p class="note">จากชุดข้อมูล e-Service และ Biz Portal ของสำนักงาน ก.พ.ร. ฉบับ มิ.ย. 2569 จัดตามหน่วยงาน</p>' +
                       ''.join(f'<h3 class="ghead"><a href="{p}a/{quote(ag_pages[g])}/">{e(g)}</a><span class="c">{len(v)}</span></h3><ul class="es">' +
                               ''.join(es_item(r, p, False) for r in sorted(v, key=lambda r: (ch_rank[r['ch']], r['n']))) + '</ul>'
                               for g, v in sorted(by_ag.items(), key=lambda kv: -len(kv[1]))))
        faq_html = ''
        if qs:
            faq_html = '<h2 class="sec">คำถามที่พบบ่อย</h2><dl class="faq">' + ''.join(
                f'<dt>{e(i["q"])}</dt><dd>{e(i["a"])} ' + ' '.join(f'<a href="{p}s/{s}/">{e(by_slug[s]["name"])}</a>' for s in i['apps'][:3]) + '</dd>'
                for i in qs) + '</dl>'
        side = '<div class="side"><h2>หมวดอื่น</h2><ul>' + ''.join(
            f'<li><a href="{p}c/{m["key"]}/"><span>{e(m["label"])}</span></a></li>' for m in needs if m['key'] != n['key']) + '</ul></div>'
        intro = f'รวม {len(items)} แอปและเว็บไซต์ของรัฐเรื่อง{n["label"]}' + (f' และงานบริการออนไลน์อีก {len(rows):,} รายการ' if rows else '') + ' พร้อมลิงก์ทางการ'
        body = f'''<main class="wrap page" id="main"><ol class="crumb"><li><a href="{p}">หน้าแรก</a></li><li><a href="{p}c/">หมวดหมู่</a></li><li aria-current="page">{e(n["label"])}</li></ol>
<div class="cols"><article><h1>{e(n["label"])}</h1><p class="intro">{e(intro)}</p>
<h2 class="sec">แอปและเว็บไซต์ ({len(items)})</h2><div>{''.join(row(a, p) for a in items)}</div>
{faq_html}{es_html}</article><aside>{side}</aside></div></main>'''
        coll = {'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': n['label'], 'description': intro, 'inLanguage': 'th',
                'isPartOf': {'@type': 'WebSite', 'name': f'{BRAND} {TAGLINE}'}}
        write(f'c/{n["key"]}/index.html', page(f'c/{n["key"]}/', f'แอปรัฐเรื่อง{n["label"]} ({len(items)} แอป) | {BRAND}', intro, body, p,
                                              [coll, faq_ld(qs) if qs else None, crumbs_ld([('หน้าแรก', ''), (n['label'], f'c/{n["key"]}/')])]))
    p = '../'
    body = (f'<main class="wrap page" id="main"><ol class="crumb"><li><a href="{p}">หน้าแรก</a></li><li aria-current="page">หมวดหมู่</li></ol>'
            f'<h1>หมวดหมู่บริการรัฐ</h1><p class="intro">เลือกเรื่องที่อยากทำ ทุกหมวดมีทั้งแอป เว็บไซต์ และงานบริการออนไลน์ของหน่วยงานรัฐ</p>'
            '<div class="cgrid cgap">' + ''.join(
                f'<a href="{n["key"]}/"><span>{e(n["label"])}</span><span class="c">{c1}</span></a>' for n, c1, c2 in cat_links) + '</div></main>')
    write('c/index.html', page('c/', f'หมวดหมู่แอปและบริการรัฐไทย | {BRAND}', 'หมวดหมู่แอปและบริการออนไลน์ของรัฐไทย ตั้งแต่ภาษี รถ สุขภาพ สวัสดิการ ไปจนถึงการร้องเรียน', body, p))

    # ---- agency pages
    p = '../../'
    ag_list = []
    for g in ag_names:
        A, R = ag_apps.get(g, []), sorted(ag_es.get(g, []), key=lambda r: (order.get(r['need'], 99), ch_rank[r['ch']], r['n']))
        ag_list.append((g, len(A), len(R)))
        parts = []
        if A:
            parts.append(f'<h2 class="sec">แอปและเว็บไซต์ ({len(A)})</h2><div>' + ''.join(row(a, p) for a in A) + '</div>')
        if R:
            by_need = {}
            for r in R:
                by_need.setdefault(r['need'], []).append(r)
            parts.append(f'<h2 class="sec">งานบริการออนไลน์ ({len(R):,})</h2><p class="note">จากชุดข้อมูลของสำนักงาน ก.พ.ร. ฉบับ มิ.ย. 2569</p>' + ''.join(
                f'<h3 class="ghead"><a href="{p}c/{k}/">{e(needs_by[k]["label"])}</a><span class="c">{len(v)}</span></h3><ul class="es">' +
                ''.join(es_item(r, p, False) for r in v) + '</ul>' for k, v in by_need.items()))
        bits = []
        if A: bits.append(f'{len(A)} แอปและเว็บไซต์')
        if R: bits.append(f'งานบริการออนไลน์ {len(R):,} รายการ')
        intro = f'{g} มี' + ' และ'.join(bits) + ' รวบรวมพร้อมลิงก์ทางการ'
        s = ag_pages[g]
        body = (f'<main class="wrap page" id="main"><ol class="crumb"><li><a href="{p}">หน้าแรก</a></li><li><a href="{p}a/">หน่วยงาน</a></li>'
                f'<li aria-current="page">{e(g)}</li></ol><h1>{e(g)}</h1><p class="intro">{e(intro)}</p>{"".join(parts)}</main>')
        org = {'@context': 'https://schema.org', '@type': 'GovernmentOrganization', 'name': g}
        write(f'a/{s}/index.html', page(f'a/{quote(s)}/', f'{g}: แอปและบริการออนไลน์ทั้งหมด | {BRAND}', intro, body, p,
                                       [org, crumbs_ld([('หน้าแรก', ''), (g, f'a/{quote(s)}/')])]))
    p = '../'
    ag_list.sort(key=lambda t: t[0])
    body = (f'<main class="wrap page" id="main"><ol class="crumb"><li><a href="{p}">หน้าแรก</a></li><li aria-current="page">หน่วยงาน</li></ol>'
            f'<h1>หน่วยงานรัฐทั้งหมด ({len(ag_list)})</h1><p class="intro">รายชื่อหน่วยงานที่มีแอป เว็บไซต์ หรืองานบริการออนไลน์ เรียงตามตัวอักษร</p>'
            '<ul class="side aglist">' + ''.join(
                f'<li><a href="{quote(ag_pages[g])}/"><span>{e(g)}</span><span class="c">{c1 + c2:,}</span></a></li>' for g, c1, c2 in ag_list) + '</ul></main>')
    write('a/index.html', page('a/', f'หน่วยงานรัฐทั้งหมดและบริการออนไลน์ | {BRAND}', f'รายชื่อ {len(ag_list)} หน่วยงานรัฐไทย พร้อมแอปและงานบริการออนไลน์ของแต่ละหน่วยงาน', body, p))

    # ---- about
    p = '../'
    n_research = sum(1 for a in apps if a.get('src') == 'research-2026-12')
    body = f'''<main class="wrap page" id="main"><ol class="crumb"><li><a href="{p}">หน้าแรก</a></li><li aria-current="page">เกี่ยวกับ</li></ol>
<div class="cols"><article class="prose"><h1>เกี่ยวกับ {BRAND}</h1>
<p class="intro">{BRAND} {TAGLINE} คือสารบบที่ช่วยให้คนไทยหาแอปและบริการออนไลน์ของรัฐได้จากเรื่องที่อยากทำ พิมพ์หรือพูดคำถาม เช่น "ไฟดับแจ้งที่ไหน" แล้วเว็บจะบอกว่าควรใช้แอปไหน</p>
<h2 class="sec">ใครทำ</h2><p>จัดทำโดย {e(AUTHOR)} เป็นโครงการอิสระ ไม่ใช่เว็บไซต์ของหน่วยงานรัฐ และไม่ได้รับมอบหมายจากหน่วยงานใด ทุกลิงก์พาไปที่ช่องทางทางการของหน่วยงานเจ้าของบริการ</p>
<h2 class="sec">ข้อมูลมาจากไหน</h2><ul>
<li>รายการแอปและแพลตฟอร์มของไทย ฉบับ 11 ธ.ค. 2569 คัดเฉพาะบริการของหน่วยงานรัฐและรัฐวิสาหกิจ</li>
<li>แอปที่ค้นเพิ่ม {n_research} รายการ ตรวจผู้เผยแพร่ในหน้าร้าน App Store และ Google Play ว่าเป็นหน่วยงานรัฐ และตรวจว่าลิงก์ยังใช้งานได้ เมื่อ 12 ธ.ค. 2569</li>
<li>{ext_link(OPDC_ES, 'รายชื่องานบริการ e-Service และสถานะการเชื่อมโยงกับแพลตฟอร์มกลาง')} และ{ext_link(OPDC_PORTAL, 'รายชื่อบริการบน Biz Portal')} ของสำนักงาน ก.พ.ร. ฉบับ มิ.ย. 2569 สัญญาอนุญาต Open Data Common ตัดรายการที่ระบุว่าไม่ใช่หน่วยงานรัฐออกแล้ว</li>
</ul>
<h2 class="sec">ช่องทางของงานบริการ</h2><p>"ทำผ่านแอปทางรัฐ" หมายถึงชุดข้อมูลระบุว่างานนั้นเชื่อมกับแอปทางรัฐแล้ว ณ มิ.ย. 2569 ส่วน "เว็บไซต์ระบบงาน" คือลิงก์ที่หน่วยงานแจ้งไว้ในชุดข้อมูล สถานะจริงอาจเปลี่ยนหลังวันที่ของชุดข้อมูล</p>
<h2 class="sec">การถามด้วยเสียง</h2><p>ปุ่มไมค์ใช้ระบบรู้จำเสียงที่มากับเบราว์เซอร์ เช่น Chrome และ Safari เสียงอาจถูกส่งไปประมวลผลที่ผู้ให้บริการเบราว์เซอร์ {BRAND} ไม่ได้เก็บเสียงหรือคำค้นของคุณ ถ้าเบราว์เซอร์ไม่รองรับ ปุ่มไมค์จะไม่แสดง</p>
<h2 class="sec">แจ้งแก้ไข</h2><p>เจอข้อมูลผิด ลิงก์เสีย หรือบริการที่ยังไม่มี {ext_link(REPO + '/issues', 'แจ้งได้ที่ GitHub')}</p>
</article><aside><div class="side"><h2>ตัวเลขล่าสุด</h2><ul>
<li><a href="{p}"><span>แอปและเว็บไซต์</span><span class="c">{n_apps}</span></a></li>
<li><a href="{p}c/"><span>งานบริการออนไลน์</span><span class="c">{n_es:,}</span></a></li>
<li><a href="{p}a/"><span>หน่วยงาน</span><span class="c">{n_ag}</span></a></li></ul><p class="note">อัปเดต {BUILD_DATE}</p></div></aside></div></main>'''
    write('about/index.html', page('about/', f'เกี่ยวกับ {BRAND} {TAGLINE}', f'{BRAND} สารบบแอปและบริการออนไลน์ของรัฐไทย จัดทำโดย {AUTHOR} โครงการอิสระ บอกแหล่งข้อมูลและวิธีตรวจสอบ', body, p,
                                   [{'@context': 'https://schema.org', '@type': 'AboutPage', 'name': f'เกี่ยวกับ {BRAND}', 'inLanguage': 'th', 'author': person()}]))

    # ---- 404 (served at any depth, so it uses absolute paths)
    p = BASE_PATH
    body = (f'<main class="wrap page" id="main"><h1>ไม่พบหน้านี้</h1><p class="intro">ลิงก์อาจเปลี่ยนไปแล้ว ลองค้นหาบริการจากช่องค้นด้านบน หรือกลับไปที่หน้าแรก</p>'
            f'<div class="acts"><a class="btn pri" href="{p}">กลับไปที่หน้าแรก</a><a class="btn sec" href="{p}c/">ดูหมวดหมู่</a></div></main>')
    write('404.html', page('404.html', f'ไม่พบหน้านี้ | {BRAND}', 'ไม่พบหน้าที่ต้องการ', body, p).replace('<meta name="description"', '<meta name="robots" content="noindex"><meta name="description"', 1))

    # ---- robots, llms, sitemap
    bots = ['GPTBot', 'OAI-SearchBot', 'ChatGPT-User', 'ClaudeBot', 'Claude-SearchBot', 'PerplexityBot', 'Google-Extended', 'Applebot-Extended']
    robots = 'User-agent: *\nAllow: /\n\n' + ''.join(f'User-agent: {b}\nAllow: /\n\n' for b in bots)
    if SITE_URL:
        robots += f'Sitemap: {SITE_URL}sitemap.xml\n'
    write('robots.txt', robots)
    u = SITE_URL or ''
    llms = [f'# {BRAND} {TAGLINE}', '',
            f'> สารบบแอปและบริการออนไลน์ของรัฐไทย {n_apps} แอปและเว็บไซต์ กับงานบริการออนไลน์ {n_es:,} รายการจาก {n_ag} หน่วยงาน ผู้ใช้พิมพ์หรือพูดปัญหา แล้วเว็บแนะนำแอปรัฐที่ตรงเรื่อง',
            '', f'จัดทำโดย {AUTHOR} โครงการอิสระ ไม่ใช่เว็บไซต์ของหน่วยงานรัฐ ข้อมูลอัปเดต {BUILD_DATE}', '', '## หมวดหมู่', '']
    llms += [f'- [{n["label"]}]({u}c/{n["key"]}/): {c1} แอปและเว็บไซต์, งานบริการออนไลน์ {c2:,} รายการ' for n, c1, c2 in cat_links]
    llms += ['', '## คำถามที่พบบ่อย', '']
    llms += [f'- {i["q"]}: {i["a"]} ([{by_slug[i["apps"][0]]["name"]}]({u}s/{i["apps"][0]}/))' for i in intents]
    llms += ['', '## อื่น ๆ', '', f'- [เกี่ยวกับและแหล่งข้อมูล]({u}about/)', f'- [หน่วยงานทั้งหมด]({u}a/)', f'- [ซอร์สโค้ด]({REPO})', '']
    write('llms.txt', '\n'.join(llms))
    write('.nojekyll', '')
    sm = ROOT / 'sitemap.xml'
    if SITE_URL:
        urls = [''] + ['c/', 'a/', 'about/'] + [f'c/{n["key"]}/' for n in needs] + [f's/{a["slug"]}/' for a in apps] + [f'a/{quote(ag_pages[g])}/' for g in ag_names]
        sm.write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(
            f'<url><loc>{e(SITE_URL + x)}</loc><lastmod>{TODAY.isoformat()}</lastmod></url>\n' for x in urls) + '</urlset>\n', encoding='utf-8')
    elif sm.exists():
        sm.unlink()
    print(f'apps {n_apps}, e-services {n_es}, agencies {n_ag}, intents {len(intents)}, pages {1 + n_apps + len(needs) + 1 + len(ag_names) + 1 + 1}')


if __name__ == '__main__':
    main()
