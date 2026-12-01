"""
온비드 부동산 공매 물건 전체 수집 → data/gongmae/YYYYMMDD.json

- 출처: 공공데이터포털 「한국자산관리공사_차세대 온비드 부동산 물건목록 조회서비스」
        https://www.data.go.kr/data/15157207/openapi.do
- GitHub Actions(.github/workflows/gongmae.yml)가 매주 월요일 새벽에 자동 실행
- 직접 실행:  ONBID_KEY=인증키 python scripts/fetch_gongmae.py
- 위경도: 지번PNU로 카카오 주소검색 → data/gongmae/geocache.json 에 저장해 두고 재사용
- 필요한 것: 파이썬 3.9+ (추가 설치 없음)
"""
import json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone, timedelta

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
OUT = os.path.join(ROOT, 'data', 'gongmae')
ONBID_URL = 'https://apis.data.go.kr/B010003/OnbidRlstListSrvc2/getRlstCltrList2'
# 재산유형: 압류·국유·기타일반·공유·금융권담보·유입·수탁·공공개발·파산 (불용품 제외)
PRPT_CODES = '0007,0010,0005,0002,0003,0006,0008,0011,0013'
KEEP_FILES = 12          # 최근 12주치만 보관
ROWS = 1000

KST = timezone(timedelta(hours=9))
ONBID_KEY = os.environ.get('ONBID_KEY', '').strip()
KAKAO_KEY = os.environ.get('KAKAO_REST_KEY', '').strip() or '665c3a3b10292afb05411a6cd25599da'


def get_json(url, headers=None, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=headers or {})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode('utf-8'))
        except Exception as e:  # noqa: BLE001
            if i == tries - 1:
                raise
            print(f'  재시도 {i + 1}: {e}', file=sys.stderr)
            time.sleep(3 * (i + 1))


def find(d, key):
    """중첩 dict 안에서 key를 찾아 반환 (응답 구조가 response/body 로 감싸였는지 여부와 무관하게)"""
    if isinstance(d, dict):
        if key in d:
            return d[key]
        for v in d.values():
            r = find(v, key)
            if r is not None:
                return r
    return None


def fetch_all():
    items = []
    for pv in ('N', 'Y'):          # 수의계약 가능여부가 필수 조건이라 두 번 조회
        page, total = 1, None
        while True:
            q = urllib.parse.urlencode({
                'serviceKey': ONBID_KEY, 'pageNo': page, 'numOfRows': ROWS,
                'resultType': 'json', 'prptDivCd': PRPT_CODES, 'pvctTrgtYn': pv,
            }, safe=',')
            d = get_json(f'{ONBID_URL}?{q}')
            code = find(d, 'resultCode')
            if code not in (None, '00', '0', '000'):
                raise RuntimeError(f'온비드 오류: {code} {find(d, "resultMsg")}')
            if find(d, 'returnReasonCode'):
                raise RuntimeError(f'온비드 오류: {find(d, "returnAuthMsg")} ({find(d, "errMsg")})')
            total = int(find(d, 'totalCount') or 0)
            got = find(find(d, 'items') or {}, 'item') or []
            if isinstance(got, dict):
                got = [got]
            items += got
            print(f'  수의계약={pv} {page}페이지: {len(got)}건 (전체 {total})')
            if not got or page * ROWS >= total:
                break
            page += 1
            time.sleep(0.5)
    return items


def num(v):
    try:
        return float(str(v).replace(',', '').strip())
    except (TypeError, ValueError):
        return None


def ymdhm(s):
    s = re.sub(r'\D', '', str(s or ''))
    return f'{s[:4]}-{s[4:6]}-{s[6:8]} {s[8:10]}:{s[10:12]}' if len(s) >= 12 else (s or '')


def normalize(it):
    mn_txt = str(it.get('lowstBidPrcIndctCont') or '')
    mn = num(re.sub(r'[^\d.]', '', mn_txt)) if re.search(r'\d', mn_txt) else None
    ap = num(it.get('apslEvlAmt'))
    return {
        'id':  it.get('cltrMngNo') or '',
        'cn':  it.get('pbctCdtnNo'),
        'no':  it.get('onbidCltrno'),
        'pb':  it.get('onbidPbancNo'),
        'pn':  it.get('pbctNo'),                 # 공매번호(내부) — 온비드 상세 페이지 열 때 필요
        'kc':  it.get('prptDivCd') or '',        # 재산유형코드 — 온비드 상세 페이지 열 때 필요
        'nm':  (it.get('onbidCltrNm') or '').strip(),
        'kd':  it.get('prptDivNm') or '',
        'u1':  it.get('cltrUsgLclsCtgrNm') or '',
        'u2':  it.get('cltrUsgMclsCtgrNm') or '',
        'u3':  it.get('cltrUsgSclsCtgrNm') or '',
        'sd':  it.get('lctnSdnm') or '',
        'sgg': it.get('lctnSggnm') or '',
        'emd': it.get('lctnEmdNm') or '',
        'ba':  num(it.get('bldSqms')),
        'la':  num(it.get('landSqms')),
        'ap':  int(ap) if ap else None,
        'mn':  int(mn) if mn else None,
        'mnt': None if mn else (mn_txt or None),      # '비공개' 등
        'rt':  num(it.get('apslPrcCtrsLowstBidRto')) or (round(mn / ap * 100, 1) if ap and mn else None),
        'uf':  it.get('usbdNft'),
        'nsq': (f"{it.get('pbctNsq')}회차" if str(it.get('pbctNsq') or '').isdigit() else (it.get('pbctNsq') or '')),
        'bs':  ymdhm(it.get('cltrBidBgngDt')),
        'be':  ymdhm(it.get('cltrBidEndDt')),
        'st':  it.get('pbctStatNm') or '',
        'dm':  it.get('dspsMthodNm') or '',
        'cp':  it.get('cptnMthodNm') or '',
        'org': it.get('orgNm') or '',
        'rq':  it.get('rqstOrgNm') or '',
        'pv':  it.get('pvctTrgtYn') or '',
        'sh':  it.get('alcYn') or '',
        'bt':  it.get('batcBidYn') or '',
        'img': it.get('thnlImgUrlAdr') or '',
        'pnu': it.get('ltnoPnu') or '',
    }


GEO_BUDGET = int(os.environ.get('GEO_BUDGET_MIN', '80')) * 60   # 한 번 실행에 새 위치 찾기는 최대 80분


class Stop(Exception):
    pass


def kakao(q, hdr):
    for i in range(3):
        try:
            req = urllib.request.Request('https://dapi.kakao.com/v2/local/search/address.json?size=1&query='
                                         + urllib.parse.quote(q), headers=hdr)
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 429):   # 키 문제·하루 한도 초과 → 이번 실행은 위치 찾기 중단
                raise Stop(f'카카오 {e.code}')
            if i == 2:
                raise
        except Exception:  # noqa: BLE001
            if i == 2:
                raise
        time.sleep(2 * (i + 1))


def geocode(rows):
    path = os.path.join(OUT, 'geocache.json')
    cache = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}
    hdr = {'Authorization': f'KakaoAK {KAKAO_KEY}'}
    new = miss = skipped = 0
    t0 = time.time()
    stop = None
    # 입찰 진행 물건 먼저, 수의계약 물건은 나중에 (시간이 모자라면 다음 주에 이어서 찾음)
    for r in sorted(rows, key=lambda r: r.get('pvo', 0)):
        if stop or time.time() - t0 > GEO_BUDGET:
            if not stop:
                stop = '시간 한도'
        pnu = r['pnu'] if len(r['pnu'] or '') == 19 and int(r['pnu'][11:15]) else ''   # 본번 0 = 잘못된 PNU
        key = pnu or r['nm']
        if cache.get(key):
            r['lat'], r['lon'] = cache[key][:2]
            if len(cache[key]) > 2:
                r['ga'] = 1          # 대략 위치(읍면동 중심)
            continue
        queries = []
        # 물건명에서 첫 지번까지만 사용 ('512-3, 513', '373외 17필지', '604-10 아크힐빌라' 등)
        m = re.match(r'^(.*?\s산?\d+(?:-\d+)?)(?:번지)?(?=[\s,]|외|$)', r['nm'])
        if m:
            queries.append(m.group(1))
        if len(pnu) == 19 and int(pnu[11:15]):
            bun, ji = int(pnu[11:15]), int(pnu[15:19])
            jb = f"{'산' if pnu[10] == '2' else ''}{bun}{f'-{ji}' if ji else ''}"
            queries.append(f"{r['sd']} {r['sgg']} {r['emd']} {jb}")
        # 새 시도 이름(예: 전남광주통합특별시)을 지도 서비스가 아직 모를 때 → 시도 빼고 다시 검색
        for q in list(queries):
            parts = q.split(' ', 1)
            if len(parts) == 2:
                queries.append(parts[1])
        if not queries:
            queries.append(r['nm'])
        # 체비지·블록/로트처럼 지번이 아직 없는 물건 → 읍면동 중심을 '대략 위치'로 표시
        area_q = ' '.join(x for x in (r['sd'], r['sgg'], r['emd']) if x)
        if area_q:
            queries.append('@' + area_q)
            queries.append('@' + area_q.split(' ', 1)[-1])
        hit = None
        for q in queries:
            if stop:
                break
            approx = q.startswith('@')
            q = q.lstrip('@')
            try:
                d = kakao(q, hdr)
            except Stop as e:
                stop = str(e)
                break
            except Exception as e:  # noqa: BLE001
                print('  카카오 오류', e, file=sys.stderr)
                continue
            doc = (d.get('documents') or [None])[0]
            if doc:
                hit = [round(float(doc['y']), 7), round(float(doc['x']), 7)] + ([1] if approx else [])
                break
            time.sleep(0.05)
        if hit:
            cache[key] = hit
            if len(hit) > 2:
                r['ga'] = 1
        r['lat'], r['lon'] = hit[:2] if hit else (None, None)
        if stop and not hit:
            r['lat'], r['lon'] = None, None
            skipped += 1
            continue
        new += 1
        miss += hit is None
        if new % 500 == 0:
            json.dump(cache, open(path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
            print(f'  위경도 {new}건 조회 중… ({int(time.time() - t0)}초)', flush=True)
        time.sleep(0.05)
    json.dump(cache, open(path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f'위경도: 새로 조회 {new}건 (실패 {miss}건), 캐시 {len(cache)}건'
          + (f' / {stop}로 {skipped}건은 다음 실행 때 찾음' if stop else ''))


def main():
    if not ONBID_KEY:
        sys.exit('ONBID_KEY 환경변수(공공데이터포털 인증키)가 필요합니다.')
    os.makedirs(OUT, exist_ok=True)
    raw = fetch_all()
    # API는 물건 하나의 회차(1·2·3회차…)를 각각 한 줄씩 줌 → 물건별로 묶어 '현재 회차' 한 줄만 남김
    #  · 현재 회차 = 일정이 잡힌(2999년 = 미정 제외) 입찰준비중/입찰진행중 회차 중 가장 빠른 것
    #  · 진행 회차가 없고 '수의계약가능'인 물건은 마지막 회차 한 줄을 남기고 pvo=1 로 표시
    #    (화면에서 「수의계약 물건」 버튼을 켰을 때만 보임)
    #  · 그 외(입찰마감만 남은 물건 등)는 제외
    groups, seen = {}, set()
    for it in raw:
        r = normalize(it)
        k = (r['id'], r['cn'])
        if not r['id'] or k in seen:
            continue
        seen.add(k)
        groups.setdefault(r['id'], []).append(r)
    rows = []
    n_of = lambda r: int(re.sub(r'\D', '', r['nsq']) or 0)  # noqa: E731
    n_pvo = 0
    for rs in groups.values():
        active = [r for r in rs if r['bs'] and not r['bs'].startswith('2999')
                  and r['st'] in ('입찰준비중', '입찰진행중')]
        if not active:
            pvs = [r for r in rs if r['st'] == '수의계약가능']
            if pvs:
                last = dict(max(pvs, key=lambda r: (n_of(r), r['bs'] or '')))
                last['pvo'] = 1
                last['pv'] = 'Y'
                last['rd'] = []
                rows.append(last)
                n_pvo += 1
            continue
        cur = dict(min(active, key=lambda r: r['bs']))
        later = sorted([r for r in rs if n_of(r) > n_of(cur)], key=n_of)[:6]
        # 다음 회차 예정: [회차, 입찰시작(미정이면 ''), 최저입찰가]
        cur['rd'] = [[r['nsq'], '' if r['bs'].startswith('2999') else r['bs'], r['mn']] for r in later]
        cur['pv'] = 'Y' if any(r['pv'] == 'Y' for r in rs) else cur['pv']
        rows.append(cur)
    print(f'원본 {len(raw)}줄 → 물건 {len(groups)}개 → 입찰 진행 {len(rows) - n_pvo}건 + 수의계약만 {n_pvo}건')
    # 같은 지번에 걸린 물건 수 (토지기상청의 '중복물건'과 같은 개념)
    cnt = {}
    for r in rows:
        if r['pnu']:
            cnt[r['pnu']] = cnt.get(r['pnu'], 0) + 1
    for r in rows:
        r['dup'] = cnt.get(r['pnu'], 1)
    geocode(rows)

    today = datetime.now(KST).strftime('%Y%m%d')
    out = {'date': today, 'source': 'onbid', 'fetched_at': datetime.now(KST).isoformat(timespec='seconds'),
           'count': len(rows), 'items': rows}
    json.dump(out, open(os.path.join(OUT, f'{today}.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, separators=(',', ':'))

    files = sorted([f for f in os.listdir(OUT) if re.fullmatch(r'\d{8}\.json', f)], reverse=True)
    # 실제 수집 자료가 생기면 화면 시험용(sample) 자료는 지움
    for f in list(files):
        if f != f'{today}.json' and json.load(open(os.path.join(OUT, f), encoding='utf-8')).get('source') == 'sample':
            os.remove(os.path.join(OUT, f))
            files.remove(f)
    for old in files[KEEP_FILES:]:
        os.remove(os.path.join(OUT, old))
    index = []
    for f in files[:KEEP_FILES]:
        d = json.load(open(os.path.join(OUT, f), encoding='utf-8'))
        index.append({'date': d['date'], 'count': d['count'], 'source': d.get('source', ''),
                      'pvo': sum(1 for x in d['items'] if x.get('pvo'))})
    json.dump({'files': index}, open(os.path.join(OUT, 'index.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print(f'저장 완료: {today}.json {len(rows)}건')


if __name__ == '__main__':
    main()
