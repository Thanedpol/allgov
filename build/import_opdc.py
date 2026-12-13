"""Convert the OPDC open datasets in data/raw/ into data/eservices.json.

Sources (Open Data Common licence, สำนักงาน ก.พ.ร.):
- รายชื่องานบริการที่เป็นอิเล็กทรอนิกส์ e-Service และสถานะการเชื่อมโยงกับแพลตฟอร์มดิจิทัลกลางภาครัฐ
- ข้อมูลรายชื่อบริการบนระบบ Biz Portal
Rows whose agency type is "หน่วยงานอื่นที่ไม่ใช่หน่วยงานของรัฐ" are left out.
"""
import csv, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / 'data' / 'raw'

# agency or ministry keyword -> need key; first match wins (agency name checked before ministry)
RULES = [
    ('tax', 'สรรพากร|สรรพสามิต|ศุลกากร'),
    ('home', 'ที่ดิน(?!พัฒนา)|ธนารักษ์|การเคหะ|โยธาธิการ|ผังเมือง'),
    ('car', 'ขนส่งทางบก|บริษัท ขนส่ง'),
    ('travel', 'ทางหลวง|ทางพิเศษ|รถไฟ|ขนส่งทางราง|เจ้าท่า|ท่าอากาศยาน|การบินพลเรือน|ขนส่งมวลชน|การท่าเรือ|ขนส่งทางอากาศ'),
    ('util', 'การไฟฟ้า|ประปา|พลังงาน|เชื้อเพลิง|กำกับกิจการพลังงาน|ปิโตรเลียม|น้ำบาดาล'),
    ('foreign', 'กงสุล|ตรวจคนเข้าเมือง|การต่างประเทศ'),
    ('welfare', 'ผู้สูงอายุ|คนพิการ|เด็กและเยาวชน|สตรี|พัฒนาสังคมและสวัสดิการ|องค์กรชุมชน|การพัฒนาสังคม'),
    ('work', 'จัดหางาน|ประกันสังคม|ฝีมือแรงงาน|คุ้มครองแรงงาน|แรงงาน|ก\\.พ\\.|ข้าราชการพลเรือน'),
    ('health', 'สาธารณสุข|อาหารและยา|ควบคุมโรค|การแพทย์|สุขภาพ|อนามัย|โรงพยาบาล|สุขภาพจิต|แพทย์แผนไทย|การแพทย์ฉุกเฉิน|สภากาชาด'),
    ('police', 'ตำรวจ|ศาล|อัยการ|บังคับคดี|คุ้มครองสิทธิ|สอบสวนคดีพิเศษ|คุมประพฤติ|ราชทัณฑ์|ยุติธรรม|ป\\.ป\\.|ป้องกันและบรรเทาสาธารณภัย|ป้องกันและปราบปราม|พินิจ|นิติวิทยาศาสตร์|ยาเสพติด'),
    ('report', 'คุ้มครองผู้บริโภค|ผู้ตรวจการแผ่นดิน|ร้องเรียน'),
    ('money', 'บัญชีกลาง|กองทุน|การออม|บำเหน็จ|หลักทรัพย์|ประกันภัย|ธนาคาร|หนี้สาธารณะ|เศรษฐกิจการคลัง|ปลัดกระทรวงการคลัง|สลากกินแบ่ง|กระทรวงการคลัง'),
    ('agri', 'เกษตร|ข้าว|ประมง|ปศุสัตว์|ชลประทาน|สหกรณ์|ยาง|หม่อนไหม|พัฒนาที่ดิน|ปฏิรูปที่ดิน|อ้อย|สินค้าเกษตร'),
    ('env', 'ทรัพยากรธรรมชาติ|อุทยาน|ป่าไม้|มลพิษ|อุตุนิยมวิทยา|ทรัพยากรน้ำ|ทางทะเล|สิ่งแวดล้อม|ก๊าซเรือนกระจก|ฝนหลวง|ทรัพยากรธรณี|สวนสัตว์|สวนพฤกษศาสตร์'),
    ('culture', 'วัฒนธรรม|ศิลปากร|พลศึกษา|ท่องเที่ยว|กีฬา|ประชาสัมพันธ์|พระพุทธศาสนา|ศาสนา|พิพิธภัณฑ์|ภาพยนตร์'),
    ('edu', 'ศึกษา|มหาวิทยาลัย|คุรุสภา|ครู|ห้องสมุด|ราชบัณฑิต|อุดมศึกษา|การเรียนรู้|วิทยาลัย'),
    ('biz', 'พาณิชย์|พัฒนาธุรกิจ|ทรัพย์สินทางปัญญา|การค้า|อุตสาหกรรม|โรงงาน|มาตรฐานผลิตภัณฑ์|ส่งเสริมการลงทุน|วิสาหกิจขนาดกลาง|ส่งออก|จัดประชุมและนิทรรศการ|ไปรษณีย์|อ้อยและน้ำตาล|ชั่งตวงวัด|การค้าภายใน'),
    ('data', 'ดิจิทัล|สถิติ|ธุรกรรมทางอิเล็กทรอนิกส์|เลือกตั้ง|สภา|ไซเบอร์|กระจายเสียง|โทรคมนาคม|วิทยาศาสตร์|เทคโนโลยี|นวัตกรรม|มาตรวิทยา|อวกาศ|ภูมิสารสนเทศ|ข้อมูล'),
    ('gov', 'การปกครอง|มหาดไทย|กลาโหม|กองทัพ|สัสดี|ปกครองท้องถิ่น|กรุงเทพมหานคร|นายกรัฐมนตรี|รัฐบาลดิจิทัล|ก\\.พ\\.ร\\.|ราชเลขาธิการ|พระราชวัง|ทหาร'),
]
CHANNEL = {
    'แอปพลิเคชันทางรัฐ': 'tangrath',
    'Biz Portal': 'bizportal',
    'NSW': 'nsw',
}


OVERRIDE = [
    ('data', 'ปรมาณูเพื่อสันติ|การวิจัยแห่งชาติ|แสงซินโครตรอน|นิวเคลียร์|คุ้มครองข้อมูลส่วนบุคคล'),
    ('work', 'คุณวุฒิวิชาชีพ'),
    ('edu', 'บริหารและพัฒนาองค์ความรู้|ทดสอบทางการศึกษา'),
    ('biz', 'วิสาหกิจเพื่อสังคม|วิชาชีพบัญชี|เศรษฐกิจสร้างสรรค์'),
    ('police', 'สภาทนายความ'),
    ('culture', 'ไนท์ซาฟารี'),
]


def need_for(agency, ministry, name):
    for key, pat in OVERRIDE:
        if re.search(pat, agency):
            return key
    for text in (agency, ministry):
        for key, pat in RULES:
            if re.search(pat, text):
                return key
    for key, pat in RULES:
        if re.search(pat, name):
            return key
    return 'gov'


def first_url(cell):
    m = re.search(r'https?://[^\s,;)\]]+', cell or '')
    return m.group(0).rstrip('.') if m else ''


def clean(s):
    return re.sub(r'\s+', ' ', (s or '').strip())


def main():
    out, seen = [], set()
    with open(RAW / 'opdc-eservice-2026-06.csv', encoding='utf-8-sig', newline='') as f:
        for r in csv.DictReader(f):
            if r['ประเภทหน่วยงาน'].strip() == 'หน่วยงานอื่นที่ไม่ใช่หน่วยงานของรัฐ':
                continue
            name = clean(r['ชื่องานบริการรายกรณี'])
            if not name:
                continue
            ag, mi = clean(r['รายชื่อหน่วยงาน']), clean(r['รายชื่อกระทรวง'])
            system = clean(r['ชื่อระบบให้บริการ'])
            if system in ('ไม่มี', '-', 'ไม่ระบุ'):
                system = ''
            status = clean(r['สถานะการเชื่อมโยง'])
            out.append({
                'n': name, 'ag': ag, 'mi': mi, 'sys': system,
                'url': first_url(r['URL เข้าถึงงานบริการ']),
                'ch': CHANNEL.get(status, 'agency'),
                'need': need_for(ag, mi, name),
            })
            seen.add((name, ag))
    with open(RAW / 'opdc-bizportal-2026-06.csv', encoding='utf-8-sig', newline='') as f:
        for r in csv.DictReader(f):
            name = clean(r['ชื่อกระบวนงานรายกรณี']) or clean(r['ชื่องานบริการ'])
            ag = clean(r['รายชื่อหน่วยงาน'])
            if not name or (name, ag) in seen or any(o['n'] == name for o in out):
                continue
            out.append({'n': name, 'ag': ag, 'mi': '', 'sys': 'Biz Portal', 'url': '',
                        'ch': 'bizportal', 'need': need_for(ag, '', name)})
            seen.add((name, ag))
    for i, o in enumerate(out, 1):
        o['id'] = i
    (ROOT / 'data' / 'eservices.json').write_text(
        json.dumps(out, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    return out


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    rows = main()
    from collections import Counter
    print(len(rows), Counter(r['ch'] for r in rows))
    print(Counter(r['need'] for r in rows).most_common())
