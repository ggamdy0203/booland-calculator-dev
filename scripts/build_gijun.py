"""
국세청 「상업용건물·오피스텔 기준시가」 엑셀 → 사이트용 법정동별 JSON 변환 스크립트

매년 갱신 방법 (보통 3월 공공데이터포털에 새 파일이 올라옴)
  1. https://www.data.go.kr/data/3036455/fileData.do 에서 파일 다운로드 (zip)
  2. 압축을 풀어 나온 xlsx 파일 경로를 넣고 실행
       pip install python-calamine
       python scripts/build_gijun.py "상업용건물 및 오피스텔 기준시가(2027년 1월 1일 기준).xlsx" data/gijun
     (기존 data/gijun 폴더는 먼저 지우고 실행)
  3. index.html 의 GS_GIJUN_DATE 값을 새 기준일로 바꾸고 커밋

출력: data/gijun/{시군구코드 5자리}/{법정동코드 10자리}.json
  { "본번-부번": { "n": 건물명, "u": [[종류(O=오피스텔,S=상가), 동, 층, 호, ㎡당 고시가격, 전용면적, 공용면적, 건물명(대표명과 다를 때만, 아니면 0)], ...] } }
  산 지번은 키 앞에 "산"이 붙음 (예: "산12-3"). 가지번(확정예정지번)은 제외.
  기준시가 = ㎡당 고시가격 × (전용면적 + 공용면적)
"""
import sys, json, os, collections
from python_calamine import CalamineWorkbook

def num(v):
    try: return float(v)
    except (TypeError, ValueError): return 0.0

def main(src, outdir):
    wb = CalamineWorkbook.from_path(src)
    data = collections.defaultdict(lambda: collections.defaultdict(lambda: {'n': '', 'u': []}))
    stats = collections.Counter()
    for sn in wb.sheet_names:
        it = wb.get_sheet_by_name(sn).iter_rows()
        next(it)  # 헤더
        for r in it:
            if not r or r[3] in ('', None):
                continue
            (_, kind, _, ld, sp, bun, ji, bname, dong, ftype, floor, ho, price, excl, share) = r[:15]
            ld, kind, sp, bname = str(ld).strip(), str(kind).strip(), str(sp).strip(), str(bname).strip()
            try:
                bun_i, ji_i = int(str(bun).strip() or 0), int(str(ji).strip() or 0)
            except ValueError:
                stats['제외(가지번)'] += 1
                continue
            key = f"{'산' if '산' in sp else ''}{bun_i}-{ji_i}"
            b = data[ld][key]
            b['n'] = b['n'] or bname
            fl = str(floor).strip()
            if str(ftype).strip().startswith('지하') and fl and not fl.startswith('B'):
                fl = 'B' + fl
            b['u'].append(['O' if kind == '오피스텔' else 'S', str(dong).strip(), fl, str(ho).strip(),
                           int(num(price)), round(num(excl), 3), round(num(share), 3),
                           bname if bname != b['n'] else 0])
            stats[kind] += 1
    for ld, bl in data.items():
        d = os.path.join(outdir, ld[:5])
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, ld + '.json'), 'w', encoding='utf-8') as f:
            json.dump(bl, f, ensure_ascii=False, separators=(',', ':'))
    print(f'법정동 파일 {len(data)}개 생성', dict(stats))

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
