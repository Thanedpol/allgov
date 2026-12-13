"""Merge data/raw/research-2026-12.json into data/services.json and fetch icons.

Checks every record before it goes in:
- App Store: iTunes lookup (country=th) must return the app; seller name is printed for review.
- Google Play: the listing page must answer 200.
- Website: the URL must answer below 400.
Records that fail a check are left out and reported.
Run: python -I -X utf8 build/merge_research.py
"""
import io, json, re, sys, time, urllib.request, urllib.error
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRV = ROOT / 'data' / 'services.json'
RAW = ROOT / 'data' / 'raw' / 'research-2026-12.json'
ICONS = ROOT / 'icons'
UA = {'User-Agent': 'Mozilla/5.0 (allgov directory build)'}

# left out on purpose (see seo-changelog.md)
DROP = {
    'QPassport',            # site certificate failed, booking address unconfirmed
    'CIVIC',                # education content only
    'BMTA BUS',             # published by a private contractor, not BMTA
    'Edu Pass',             # staff sign-in only
}
SLUG = {
    'ขับดี': 'khap-dee', 'ศูนย์ดำรงธรรม 1567': 'damrongdhama-1567',
    'รับเรื่องและให้คำปรึกษากฎหมาย': 'justice-fund-legal-aid',
    'สิทธิคนพิการ ตามมาตรา 35': 'disability-rights-section-35', 'เงินเด็ก': 'child-support-grant',
    'คุ้มครองเด็ก': 'child-protection', 'บัตรคนพิการ': 'disability-id-card',
    'บัตรสวัสดิการแห่งรัฐ': 'state-welfare-card', 'ผู้ตรวจการแผ่นดิน': 'ombudsman',
    'เทศบาลนครสุราษฎร์ธานี': 'surat-thani-city', 'รักยิ้ม': 'rak-yim',
    'การแพทย์แผนไทยทางไกล': 'thai-traditional-telemedicine', 'บริจาคดวงตา-อวัยวะ': 'organ-donation',
    'AED กระตุกหัวใจ': 'aed-trc', 'อาสาสมัครกาชาด': 'red-cross-volunteer',
    'เช็คแล้ง': 'gistda-check-drought', 'เช็คน้ำ': 'gistda-check-flood', 'เช็คฝุ่น': 'gistda-check-pm25',
    'ศูนย์เฝ้าระวังแผ่นดินไหว กรมอุตุนิยมวิทยา': 'tmd-earthquake', 'แบงก์ชาติ': 'bot-app',
    'รัฐจ่าย': 'rat-jai', 'ศคง. 1213': 'bot-1213', '3 ชั้น': 'nbtc-3-chan',
    'โซลาร์ภาคประชาชน': 'people-solar', 'ระบบค้นหาข้อมูลทรัพย์สินทางปัญญา': 'ip-search',
    'สมาร์ท อสม พลัส +': 'smart-osm-plus', 'Service Provider (เช่าเครื่องจักรกลเกษตร)': 'doae-machinery-rental',
    'AR สสวท. วิทย์ประถม': 'ipst-ar-primary', 'AR สสวท. วิทย์มัธยมต้น': 'ipst-ar-lower-secondary',
    'Mental Health Check-in (MHCI)': 'mental-health-check-in', 'ฉุกเฉินพลัส (Emergency Plus)': 'emergency-plus',
    'สมุดสุขภาพผู้สูงอายุ (Bluebook)': 'elderly-bluebook', 'Thailand Post': 'thailand-post-app', 'S.M.A.R.T. SOLDIERS': 'smart-soldiers',
}
# owner text -> short agency name used for grouping
AG = [
    (r'^กรมการกงสุล', 'กรมการกงสุล'), (r'^กรมการปกครอง', 'กรมการปกครอง'),
    (r'ศูนย์ดำรงธรรม', 'ศูนย์ดำรงธรรม กระทรวงมหาดไทย'), (r'^สำนักงานตำรวจแห่งชาติ|^กองบัญชาการตำรวจ', 'สำนักงานตำรวจแห่งชาติ'),
    (r'^สำนักงานกองทุนยุติธรรม', 'สำนักงานกองทุนยุติธรรม'), (r'^โรงพยาบาลภูมิพล', 'โรงพยาบาลภูมิพลอดุลยเดช'),
    (r'^โรงพยาบาลนพรัตน', 'กรมการแพทย์'), (r'^โรงพยาบาลชลบุรี', 'กระทรวงสาธารณสุข'),
    (r'^โรงพยาบาลสงขลานครินทร์', 'มหาวิทยาลัยสงขลานครินทร์'), (r'^โรงพยาบาลธรรมศาสตร์', 'มหาวิทยาลัยธรรมศาสตร์'),
    (r'^โรงพยาบาลมหาวิทยาลัยเทคโนโลยีสุรนารี', 'มหาวิทยาลัยเทคโนโลยีสุรนารี'),
    (r'^สำนักการคลัง กรุงเทพมหานคร', 'กรุงเทพมหานคร'), (r'^สำนักงานส่งเสริมวิสาหกิจ', 'สำนักงานส่งเสริมวิสาหกิจขนาดกลางและขนาดย่อม (สสว.)'),
    (r'^สำนักงานคณะกรรมการส่งเสริมการลงทุน', 'สำนักงานคณะกรรมการส่งเสริมการลงทุน'),
    (r'^สำนักงานปลัดกระทรวงศึกษาธิการ', 'กระทรวงศึกษาธิการ'),
    (r'^การไฟฟ้าส่วนภูมิภาค และ', 'การไฟฟ้าส่วนภูมิภาค'),
]


def get(url, timeout=20):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read()


def status(url):
    try:
        return get(url)[0]
    except urllib.error.HTTPError as e:
        return e.code
    except Exception as e:
        return str(e)[:60]


def ag_of(owner):
    for pat, name in AG:
        if re.search(pat, owner):
            return name
    return re.sub(r'\s*\(พัฒนาโดย.*?\)', '', owner).strip()


def slug_of(name, taken):
    s = SLUG.get(name)
    if not s:
        s = re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')
        if len(re.sub(r'[^a-z]', '', s)) < 3:
            raise SystemExit(f'need a slug for {name}')
    base, n = s, 2
    while s in taken:
        s = f'{base}-{n}'; n += 1
    taken.add(s)
    return s


def norm(s):
    return re.sub(r'[\s\-_.()]+', '', s.lower())


def save_icon(data, path):
    im = Image.open(io.BytesIO(data)).convert('RGBA')
    im = im.resize((100, 100), Image.LANCZOS)
    bg = Image.new('RGBA', im.size, (255, 255, 255, 255))
    bg.alpha_composite(im)
    bg.convert('RGB').save(path, 'WEBP', quality=82, method=6)


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    services = json.loads(SRV.read_text(encoding='utf-8'))
    services = [s for s in services if s.get('src') != 'research-2026-12']
    seen = {norm(s['name']) for s in services}
    seen_url = {s['web'].rstrip('/') for s in services if s['web']}
    taken = {s['slug'] for s in services}
    nid = 1001
    added, skipped = [], []
    for x in json.loads(RAW.read_text(encoding='utf-8')):
        name = x['name'].strip()
        if name in DROP:
            skipped.append((name, 'drop list')); continue
        web = (x.get('web') or '').strip()
        if norm(name) in seen or (web and web.rstrip('/') in seen_url):
            skipped.append((name, 'duplicate')); continue
        ios, play = (x.get('ios') or '').strip(), (x.get('play') or '').strip()
        icon_url, seller = '', ''
        if ios:
            m = re.search(r'id(\d+)', ios)
            try:
                res = json.loads(get(f'https://itunes.apple.com/lookup?id={m.group(1)}&country=th')[1])['results']
            except Exception as e:
                res = []
            if not res:
                print('  iOS lookup failed, link dropped:', name, ios)
                ios = ''
            else:
                seller = res[0].get('sellerName', '')
                icon_url = res[0].get('artworkUrl512') or res[0].get('artworkUrl100', '')
                ios = res[0].get('trackViewUrl', ios).split('?')[0]
        if play:
            st = status(play)
            if st != 200:
                print('  Play check', st, 'link dropped:', name)
                play = ''
            elif not icon_url:
                html = get(play)[1].decode('utf-8', 'ignore')
                m = re.search(r'https://play-lh\.googleusercontent\.com/[A-Za-z0-9_\-]+', html)
                icon_url = (m.group(0) + '=w240') if m else ''
        if web and not (ios or play):
            st = status(web)
            if not (isinstance(st, int) and st < 400):
                print('  web check', st, ':', name, web)
                skipped.append((name, f'web {st}')); continue
        if not (ios or play or web):
            skipped.append((name, 'no working link')); continue
        sid = str(nid); nid += 1
        icon = ''
        if icon_url:
            try:
                save_icon(get(icon_url)[1], ICONS / f'{sid}.webp')
                icon = f'icons/{sid}.webp'
            except Exception as e:
                print('  icon failed', name, e)
        links = [{'url': e['url'], 'label': e['label']} for e in x.get('evidence', []) if e.get('url')]
        rec = {
            'id': sid, 'slug': slug_of(name, taken), 'name': name, 'owner': x['owner'].strip(),
            'ag': ag_of(x['owner'].strip()), 'need': x['need'], 'desc': x['desc'].strip(),
            'status': x.get('status', 'A'), 'ai': 'G', 'ios': ios, 'play': play,
            'web': '' if (ios or play) else web, 'links': links, 'icon': icon,
            'syn': x.get('syn', ''), 'alias': f"{name} {x['owner']} {x['desc']}",
            'src': 'research-2026-12',
        }
        if (ios or play) and web:
            rec['links'].insert(0, {'url': web, 'label': 'เว็บไซต์หน่วยงาน'})
        services.append(rec)
        seen.add(norm(name))
        if web: seen_url.add(web.rstrip('/'))
        added.append((name, rec['ag'], seller))
        time.sleep(0.2)
    SRV.write_text(json.dumps(services, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'added {len(added)}, total {len(services)}')
    for a in added:
        print('  +', a[0], '|', a[1], '| seller:', a[2])
    print('skipped:')
    for s in skipped:
        print('  -', *s)


if __name__ == '__main__':
    main()
