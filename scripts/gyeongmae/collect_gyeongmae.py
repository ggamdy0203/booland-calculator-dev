"""
법원경매 물건 전체 수집 → GitHub 저장소(data/gyeongmae/YYYYMMDD.json)에 올리기

- 출처: 대법원 「법원경매정보」 물건상세검색 (https://www.courtauction.go.kr) — 무료 공개 정보
- 법원경매정보는 해외 서버(GitHub Actions)에서 접속이 막혀 있어서, 한국에 있는 내 PC에서 실행합니다.
  (설치.bat 이 매주 월요일 아침 자동 실행되도록 윈도우 작업 스케줄러에 등록해 줍니다)
- 필요한 것: 파이썬 3.9 이상, 사진 줄이기용 Pillow (없으면 처음 실행할 때 자동 설치)
- 실행:  python collect_gyeongmae.py            → 목록 수집 + 대표사진 + GitHub 올리기
         python collect_gyeongmae.py --photos   → 목록은 그대로 두고 대표사진만 더 받기
         python collect_gyeongmae.py --local    → 수집만 (이 폴더의 결과 폴더에 저장)
- 대표사진: 사건마다 법원 사진(전경도·관련사진) 중 「건물 전체가 보이는 사진」 1장을 골라 작게 줄여 data/gyeongmae/photos/ 에 올림.
  고르는 법: 사진 설명(본건 전경·현관·내부 등) + 사진 생김새(위쪽 하늘, 가운데 창문 무늬)로 점수를 매겨 가장 높은 것.
         python collect_gyeongmae.py --repick   → 이미 받은 부산 사진을 위 방법으로 다시 골라 바꾸기 (사진다시고르기.bat)
  법원 서버는 사진을 따로 주지 않고 상세정보(사진 전부 포함, 수 MB)로만 주므로, 한 번 받은 사건은 다시 받지 않고
  한 번 실행에 최대 PHOTO_BUDGET 분까지만 받습니다 (나머지는 다음 실행 때 이어서).
- 설정: 같은 폴더의 설정.json  { "github_token": "...", "repo": "ggamdy0203/booland-calculator-dev" }
- 수집 항목에는 사람 이름 같은 개인정보가 없습니다 (주소·감정가·최저가·기일·법원 등 물건 정보만).
"""
import base64, http.cookiejar, json, math, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
CONF_PATH = os.path.join(HERE, '설정.json')
OUT_DIR = os.path.join(HERE, '결과')
LOG_PATH = os.path.join(HERE, '수집기록.txt')
CACHE_PATH = os.path.join(HERE, 'geocache.json')

BASE = 'https://www.courtauction.go.kr'
SEARCH_URL = BASE + '/pgj/pgjsearch/searchControllerMain.on'
PAGE_SIZE = 50            # 법원경매정보가 한 번에 주는 최대 줄 수
DELAY = 0.7               # 요청 사이 쉬는 시간(초) — 사이트에 부담 주지 않도록
KEEP_FILES = 8            # 저장소에 최근 8주치만 보관
KAKAO_KEY = '665c3a3b10292afb05411a6cd25599da'
PHOTO_DIR = os.path.join(HERE, 'photos')          # 받은 대표사진 (작게 줄인 것)
NOPHOTO_PATH = os.path.join(HERE, 'nophoto.json')  # 사진이 없던 사건 (2주 뒤 다시 확인)
REPICK_PATH = os.path.join(HERE, 'repick.json')    # 「전체 전경」 방식으로 다시 고른 사건
PHOTO_BUDGET = int(os.environ.get('PHOTO_BUDGET_MIN', '150'))   # 한 번 실행에 사진 받는 최대 시간(분)
PHOTO_DELAY = 2.5               # 상세정보 요청 사이 쉬는 시간 — 너무 빠르면 법원이 IP를 잠시 막음
PHOTO_W = 240                                      # 저장할 사진 가로 크기(px)
DETAIL_URL = BASE + '/pgj/pgj15B/selectAuctnCsSrchRslt.on'
KST = timezone(timedelta(hours=9))
UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36')

# 용도 코드 (법원경매정보 용도 분류)
USE = {
    '10101': '전', '10102': '답', '10103': '과수원', '10104': '목장용지', '10105': '임야', '10106': '광천지',
    '10107': '염전', '10108': '대지', '10109': '공장용지', '10110': '학교용지', '10111': '주차장',
    '10112': '주유소용지', '10113': '창고용지', '10114': '도로', '10115': '철도용지', '10116': '제방',
    '10117': '하천', '10118': '구거', '10119': '유지', '10120': '양어장', '10121': '수도용지', '10122': '공원',
    '10123': '체육용지', '10124': '유원지', '10125': '종교용지', '10126': '사적지', '10127': '묘지', '10128': '잡종지',
    '20101': '단독주택', '20102': '다가구주택', '20103': '다중주택', '20104': '아파트', '20105': '연립주택',
    '20106': '다세대주택', '20107': '기숙사', '20108': '빌라', '20109': '상가주택', '20110': '오피스텔',
    '20111': '주상복합', '21101': '근린생활시설', '21102': '문화및집회시설', '21103': '종교시설',
    '21104': '판매시설', '21105': '운수시설', '21106': '의료시설', '21107': '교육연구시설', '21108': '노유자시설',
    '21109': '수련시설', '21110': '운동시설', '21111': '업무시설', '21112': '숙박시설', '21113': '위락시설',
    '21114': '교정및군사시설', '21115': '방송통신시설', '21116': '발전시설', '21117': '묘지관련시설',
    '21118': '관광휴게시설', '22101': '공장', '22102': '창고시설', '22103': '위험물저장및처리시설',
    '22104': '자동차관련시설', '22105': '동물및식물관련시설', '22106': '분뇨및쓰레기처리시설',
    '23101': '주/상용건물', '23102': '주/산용건물', '23103': '기타복합용건물', '40101': '어업권',
    '40102': '광업권', '40103': '농업권', '40201': '기타',
}
MID = {'101': '토지', '201': '주거용건물', '211': '상업용및업무용', '221': '산업용및기타특수용',
       '231': '용도복합용', '401': '권리', '402': '기타'}
# 비고(특수조건)에서 찾아 표시할 단어
SPECIAL = ['지분', '일괄', '유치권', '법정지상권', '분묘기지권', '선순위', '대항력', '위반건축물', '맹지', '농지취득',
           '토지별도등기', '대지권미등기', '대지권없음', '재매각', '임차권등기', '공유자우선매수']


def log(msg):
    line = f'[{datetime.now(KST):%Y-%m-%d %H:%M:%S}] {msg}'
    print(line, flush=True)
    try:
        with open(LOG_PATH, 'a', encoding='utf-8') as f:
            f.write(line + '\n')
    except OSError:
        pass


# ── 법원경매정보 접속 ──────────────────────────────────────────
class Blocked(Exception):
    pass


class Court:
    def __init__(self):
        self.jar = http.cookiejar.CookieJar()
        self.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))
        self.referer = BASE + '/pgj/index.on?w2xPath=/pgj/ui/pgj100/PGJ151F00.xml'

    def open_site(self):
        """첫 화면을 한 번 열어 쿠키를 받아 둠 (실패해도 검색은 쿠키 없이 되므로 계속 진행)"""
        req = urllib.request.Request(self.referer, headers={
            'User-Agent': UA, 'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'ko-KR,ko;q=0.9'})
        try:
            with self.op.open(req, timeout=30) as r:
                html = r.read().decode('utf-8', 'ignore')
        except Exception as e:  # noqa: BLE001
            log(f'  첫 화면 열기 실패({e}) — 그냥 검색을 시도합니다')
            return
        if '시스템 작업' in html[:5000] or '<title>시스템안내' in html[:3000]:
            raise RuntimeError('법원경매정보가 점검 중이거나 접속을 막았습니다 (VPN을 쓰고 있다면 꺼 주세요).')

    def search(self, page, start, end):
        body = {
            'dma_pageInfo': {'pageNo': page, 'pageSize': PAGE_SIZE, 'bfPageNo': '', 'startRowNo': 1,
                             'totalCnt': '', 'totalYn': 'Y', 'groupTotalCount': ''},
            'dma_srchGdsDtlSrchInfo': {
                'rletDspslSpcCondCd': '', 'bidDvsCd': '000331', 'mvprpRletDvsCd': '00031R',
                'cortAuctnSrchCondCd': '0004601', 'rprsAdongSdCd': '', 'rprsAdongSggCd': '', 'rprsAdongEmdCd': '',
                'rdnmSdCd': '', 'rdnmSggCd': '', 'rdnmNo': '', 'mvprpDspslPlcAdongSdCd': '',
                'mvprpDspslPlcAdongSggCd': '', 'mvprpDspslPlcAdongEmdCd': '', 'rdDspslPlcAdongSdCd': '',
                'rdDspslPlcAdongSggCd': '', 'rdDspslPlcAdongEmdCd': '', 'cortOfcCd': '', 'jdbnCd': '',
                'execrOfcDvsCd': '', 'lclDspslGdsLstUsgCd': '', 'mclDspslGdsLstUsgCd': '',
                'sclDspslGdsLstUsgCd': '', 'cortAuctnMbrsId': '', 'aeeEvlAmtMin': '', 'aeeEvlAmtMax': '',
                'lwsDspslPrcRateMin': '', 'lwsDspslPrcRateMax': '', 'flbdNcntMin': '', 'flbdNcntMax': '',
                'objctArDtsMin': '', 'objctArDtsMax': '', 'mvprpArtclKndCd': '', 'mvprpArtclNm': '',
                'mvprpAtchmPlcTypCd': '', 'notifyLoc': 'off', 'lafjOrderBy': '', 'pgmId': 'PGJ151F01',
                'csNo': '', 'cortStDvs': '1', 'statNum': 1, 'bidBgngYmd': start, 'bidEndYmd': end,
                'dspslDxdyYmd': '', 'fstDspslHm': '', 'scndDspslHm': '', 'thrdDspslHm': '', 'fothDspslHm': '',
                'dspslPlcNm': '', 'lwsDspslPrcMin': '', 'lwsDspslPrcMax': '', 'grbxTypCd': '', 'gdsVendNm': '',
                'fuelKndCd': '', 'carMdyrMax': '', 'carMdyrMin': '', 'carMdlNm': '', 'sideDvsCd': ''},
        }
        data = json.dumps(body).encode('utf-8')
        for i in range(4):
            try:
                req = urllib.request.Request(SEARCH_URL, data=data, method='POST', headers={
                    'User-Agent': UA, 'Content-Type': 'application/json;charset=UTF-8',
                    'Accept': 'application/json', 'Accept-Language': 'ko-KR,ko;q=0.9',
                    'Origin': BASE, 'Referer': self.referer, 'X-Requested-With': 'XMLHttpRequest',
                    'submissionid': 'mf_wfm_mainFrame_sbm_selectGdsDtlSrch', 'SC-Userid': 'SYSTEM'})
                with self.op.open(req, timeout=60) as r:
                    j = json.loads(r.read().decode('utf-8'))
                d = j.get('data') or {}
                if d.get('ipcheck') is False or '차단' in (j.get('message') or ''):
                    raise Blocked(f"법원경매정보가 요청을 막았습니다: {j.get('message')}")
                return d.get('dma_pageInfo') or {}, d.get('dlt_srchResult') or []
            except Blocked:
                raise
            except Exception as e:  # noqa: BLE001
                if isinstance(e, urllib.error.HTTPError):
                    try:
                        e = f'{e} / {e.read().decode("utf-8", "ignore")[:200]}'
                    except Exception:  # noqa: BLE001
                        pass
                if i == 3:
                    raise RuntimeError(f'{page}쪽 검색 실패: {e}') from None
                log(f'  {page}쪽 다시 시도 ({e})')
                time.sleep(5 * (i + 1))


def court_detail(court, cs, bo, ms):
    """물건 상세정보 (사진 + 매각물건명세서 요약)"""
    body = {'dma_srchGdsDtlSrch': {'csNo': cs, 'cortOfcCd': bo, 'dspslGdsSeq': str(ms), 'pgmId': 'PGJ151F01'}}
    req = urllib.request.Request(DETAIL_URL, data=json.dumps(body).encode('utf-8'), method='POST', headers={
        'User-Agent': UA, 'Content-Type': 'application/json;charset=UTF-8', 'Accept': 'application/json',
        'Accept-Language': 'ko-KR,ko;q=0.9', 'Origin': BASE, 'Referer': court.referer,
        'X-Requested-With': 'XMLHttpRequest',
        'submissionid': 'mf_wfm_mainFrame_sbm_selectAuctnCsSrchRslt', 'SC-Userid': 'SYSTEM'})
    with court.op.open(req, timeout=120) as r:
        j = json.loads(r.read().decode('utf-8'))
    d = j.get('data') or {}
    if d.get('ipcheck') is False or '차단' in (j.get('message') or ''):
        raise Blocked(f"법원경매정보가 요청을 막았습니다: {j.get('message')}")
    return d.get('dma_result') or {}


RIGHTS_PATH = os.path.join(HERE, 'rights.json')     # 매각물건명세서 요약 (사건별)
NOT_ANY = re.compile(r'^\s*(해당\s*사항\s*없음|해당\s*없음|없음|-)?\s*$')


def rights_from_detail(res):
    """매각물건명세서 요약에서 인수 권리·말소기준권리 뽑기 (이름 등 원문은 저장하지 않음)"""
    g = res.get('dspslGdsDxdyInfo') or {}
    ins = (g.get('ndstrcRghCtt') or '').strip()        # 매각으로 소멸되지 않고 매수인이 인수하는 권리
    sup = (g.get('sprfcExstcDts') or '').strip()       # 매각에 따라 설정된 것으로 보는 지상권 (법정지상권)
    rmk = ' '.join(dict.fromkeys(x for x in ((g.get('gdsSpcfcRmk') or '').strip(), (g.get('dspslGdsRmk') or '').strip()) if x))
    ma = re.sub(r'\s+', ' ', (g.get('tprtyRnkHypthcStngDts') or '')).strip()   # 최선순위 설정 (말소기준권리)
    tags = []
    if ins and not NOT_ANY.match(ins):
        found = False
        for w, t in (('임차권', '임차권등기 인수'), ('전세권', '전세권 인수'), ('가처분', '가처분 인수'),
                     ('가등기', '가등기 인수'), ('지상권', '지상권 인수'), ('지역권', '지역권 인수')):
            if w in ins:
                tags.append(t); found = True
        if '대항' in ins:
            tags.append('대항력')
        if not found:
            tags.append('인수권리')
    if sup and not NOT_ANY.match(sup):
        tags.append('법정지상권')
    if rmk:
        found = special_tags(rmk)
        if ('주택도시보증공사' in rmk or 'HUG' in rmk.upper()) and re.search(r'대항력\S{0,3}\s*포기', rmk):
            # HUG(주택도시보증공사)가 대항력 포기·임차권등기 말소 확약 → 인수 위험이 사라진 경우
            tags.append('HUG 대항력포기')
            found = [t + '(해소 언급)' if t in ('대항력', '임차권등기') else t for t in found]
            found = [t for t in found if t != '대항력(해소 언급)']
        elif '주택도시보증공사' in rmk or 'HUG' in rmk.upper():
            tags.append('HUG')
        tags += [t for t in found if t not in tags]
    if re.search(r'대항할\s*수\s*있', ins + ' ' + rmk) and 'HUG 대항력포기' not in tags and '대항력' not in tags:
        tags.append('대항력')
    # 같은 뜻 겹침 정리 ('임차권등기 인수' 가 있으면 '임차권등기' 는 뺌)
    if '임차권등기 인수' in tags:
        tags = [t for t in tags if not t.startswith('임차권등기') or t == '임차권등기 인수']
    amt = None
    m = re.search(r'보증금\s*(?:\D{0,6})?([\d,]{6,})\s*원', ins)
    if m:
        amt = num(m.group(1).replace(',', ''))
    return {'t': datetime.now(KST).strftime('%Y%m%d'), 'w': g.get('gdsSpcfcWrtYmd') or '',
            'ma': ma[:40], 'tags': list(dict.fromkeys(tags)), 'amt': amt}


def ensure_pillow():
    try:
        from PIL import Image  # noqa: F401
        return True
    except ImportError:
        pass
    log('사진 줄이기 프로그램(Pillow)을 설치합니다... (처음 한 번)')
    import subprocess, importlib
    try:
        subprocess.run([sys.executable, '-m', 'pip', 'install', '--user', '--quiet', 'pillow'], check=True, timeout=600)
        importlib.invalidate_caches()
        import site
        sp = site.getusersitepackages()
        if sp not in sys.path:
            sys.path.append(sp)
        from PIL import Image  # noqa: F401,F811
        return True
    except Exception as e:  # noqa: BLE001
        log(f'  Pillow 설치 실패({e}) — 이번엔 사진을 건너뜁니다')
        return False


def shrink(b64):
    from io import BytesIO
    from PIL import Image
    im = Image.open(BytesIO(base64.b64decode(b64)))
    im = im.convert('RGB')
    if im.width > PHOTO_W:
        im = im.resize((PHOTO_W, max(1, round(im.height * PHOTO_W / im.width))), Image.LANCZOS)
    out = BytesIO()
    im.save(out, 'JPEG', quality=68, optimize=True, progressive=True)
    return out.getvalue()


PIC_OK_CODES = ('000241', '000245')               # 전경도, 관련사진 (위치도·개황도는 제외)
_pic_keys_logged = False


def _pic_text(p):
    """사진 항목의 설명 글 (사진 데이터 자체는 빼고 글자로 된 값만)"""
    return ' '.join(str(v) for k, v in p.items() if k != 'picFile' and isinstance(v, str) and len(v) < 200)


def _pic_bands(im):
    """(위쪽 하늘 비율, 가운데 무늬 비율, 가운데 밋밋함 비율) — 건물 전체 사진은 위에 하늘, 가운데 창문 무늬가 많음"""
    from PIL import ImageFilter
    g = im.convert('L')
    w = 96
    h = max(8, round(g.height * w / g.width))
    g = g.resize((w, h))
    e = g.filter(ImageFilter.FIND_EDGES)
    gp, ep = list(g.tobytes()), list(e.tobytes())   # 회색조 1바이트씩 (getdata 는 새 Pillow 에서 경고)

    def frac(y0, y1, cond):
        tot = hit = 0
        for y in range(int(h * y0), max(int(h * y0) + 1, int(h * y1))):
            for x in range(w):
                i = y * w + x
                tot += 1
                hit += cond(gp[i], ep[i])
        return hit / tot if tot else 0
    return (frac(0, .22, lambda v, ed: v > 105 and ed < 18),
            frac(.35, .8, lambda v, ed: ed >= 30),
            frac(.35, .8, lambda v, ed: v > 105 and ed < 18))


def photo_score(text, im):
    """건물 전체가 보이는 사진일수록 높은 점수"""
    s = 0.0
    if re.search(r'전경|원경|외관|전체', text):
        s += 3
    if re.search(r'본건|건물|단지|아파트|동\s*전경', text):
        s += 1.5
    if re.search(r'현관|출입|내부|실내|복도|계단|승강기|엘리베이터|호실|우편|계량|간판|위치|지도|개황|도면|평면|입구|대문|주차|도로|공용', text):
        s -= 4
    if im is not None:
        sky, busy, flat = _pic_bands(im)
        s += min(3, sky * 5) + min(2, busy * 4) - max(0, flat - .45) * 4
        if im.width >= im.height:
            s += .3
    return s


def pick_photo(pics):
    """법원 사진 목록에서 대표사진 1장 고르기 → (사진 항목, 점수) / 없으면 (None, None)"""
    global _pic_keys_logged
    from io import BytesIO
    from PIL import Image
    if pics and not _pic_keys_logged:
        _pic_keys_logged = True
        p0 = pics[0]
        log('  (참고) 법원 사진 항목: ' + ', '.join(f'{k}={str(v)[:20]}' for k, v in p0.items() if k != 'picFile'))
    cands = [p for p in pics if p.get('picFile') and p.get('cortAuctnPicDvsCd') in PIC_OK_CODES]
    if not cands:
        cands = [p for p in pics if p.get('picFile') and not re.search(r'위치|지도|개황|도면', _pic_text(p))]
    best, best_s = None, None
    for p in cands:
        try:
            im = Image.open(BytesIO(base64.b64decode(p['picFile'])))
            im.load()
        except Exception:  # noqa: BLE001
            im = None
        sc = photo_score(_pic_text(p), im) - (num(p.get('cortAuctnPicSeq')) or 0) * 0.01   # 같은 점수면 앞 번호
        if best_s is None or sc > best_s:
            best, best_s = p, sc
    return best, best_s


def case_key(it):
    return '-'.join(it['id'].split('-')[:2])          # 법원코드-사건번호 (사진은 사건 단위)


def collect_photos(items, repick=False):
    """상세정보 받기: 대표사진이 없는 사건 + 명세서 요약이 없거나 오래된 사건 (부산 → 매각기일 빠른 순)
    repick=True 면 이미 받은 부산 사진도 「건물 전체가 보이는 사진」으로 다시 고름 (한 번 고른 사건은 repick.json 에 기록)"""
    pil = ensure_pillow()
    os.makedirs(PHOTO_DIR, exist_ok=True)
    have = {f[:-4] for f in os.listdir(PHOTO_DIR) if f.endswith('.jpg')}
    try:
        nophoto = json.load(open(NOPHOTO_PATH, encoding='utf-8'))
    except (OSError, ValueError):
        nophoto = {}
    try:
        rights = json.load(open(RIGHTS_PATH, encoding='utf-8'))
    except (OSError, ValueError):
        rights = {}
    try:
        repicked = json.load(open(REPICK_PATH, encoding='utf-8'))
    except (OSError, ValueError):
        repicked = {}
    now = datetime.now(KST)
    recheck = (now - timedelta(days=14)).strftime('%Y%m%d')
    stale = (now - timedelta(days=21)).strftime('%Y%m%d')
    soon = (now + timedelta(days=21)).strftime('%Y-%m-%d')
    cases = {}
    for it in sorted(items, key=lambda r: (r['sd'] != '부산광역시', r['dt'] or '9999')):
        k = case_key(it)
        if k in cases:
            continue
        need_pic = pil and k not in have and nophoto.get(k, '0') < recheck
        if repick:   # 다시 고르기: 이미 받은 부산 사진만 대상, 명세서는 건드리지 않음
            need_pic = pil and k in have and k not in repicked and it['sd'] == '부산광역시'
            need_rt = False
        else:
            rr = rights.get(k)
            need_rt = rr is None or (rr.get('t', '0') < stale and (it['dt'] or '9999') <= soon)
        if need_pic or need_rt:
            bo, _, ms = it['id'].split('-')
            cases[k] = (re.sub(r'\(\d+\)$', '', it['cs']), bo, ms, need_pic)
    log(f'상세정보(사진·명세서): 사진 {len(have)}건·명세서 {len(rights)}건 있음, 이번에 볼 사건 {len(cases)}건 (최대 {PHOTO_BUDGET}분)'
        + (' — 부산 사진 다시 고르기' if repick else ''))
    if not cases:
        return
    court = Court()
    court.open_site()
    t0, got, none, errs = time.time(), 0, 0, 0
    for n, (k, (cs, bo, ms, need_pic)) in enumerate(cases.items(), 1):
        if time.time() - t0 > PHOTO_BUDGET * 60:
            log(f'  시간 한도 → 남은 {len(cases) - n + 1}건은 다음 실행 때')
            break
        try:
            res = court_detail(court, cs, bo, ms)
            errs = 0
        except Blocked as e:
            log(f'  {e} → 상세정보 받기 중단 (보통 잠시 뒤 풀립니다. 몇 시간 뒤 사진더받기.bat 을 다시 실행하세요)')
            break
        except Exception as e:  # noqa: BLE001
            errs += 1
            if errs >= 5:
                log(f'  오류가 계속되어 상세정보 받기 중단 ({e})')
                break
            time.sleep(10)
            continue
        try:
            rights[k] = rights_from_detail(res)
        except Exception:  # noqa: BLE001
            pass
        if need_pic:
            pics = res.get('csPicLst') or []
            try:
                pick, _ = pick_photo(pics)
            except Exception:  # noqa: BLE001  (고르기 실패 시 예전 방식: 전경도 → 관련사진 첫 장)
                pick = None
                for code in PIC_OK_CODES:
                    c = [p for p in pics if p.get('cortAuctnPicDvsCd') == code and p.get('picFile')]
                    if c:
                        pick = sorted(c, key=lambda p: num(p.get('cortAuctnPicSeq')) or 0)[0]
                        break
            if pick:
                try:
                    with open(os.path.join(PHOTO_DIR, k + '.jpg'), 'wb') as f:
                        f.write(shrink(pick['picFile']))
                    got += 1
                    if repick:
                        repicked[k] = now.strftime('%Y%m%d')
                except Exception:  # noqa: BLE001
                    none += 1
            elif repick:
                repicked[k] = now.strftime('%Y%m%d')     # 사진이 없어졌으면 기존 사진 그대로 두고 다시 보지 않음
            else:
                nophoto[k] = now.strftime('%Y%m%d')
                none += 1
        if n % 100 == 0:
            log(f'  상세 {n}/{len(cases)}건 확인 (사진 받음 {got}, 사진 없음 {none})')
            time.sleep(30)                          # 100건마다 30초 쉬기
            json.dump(nophoto, open(NOPHOTO_PATH, 'w', encoding='utf-8'))
            json.dump(rights, open(RIGHTS_PATH, 'w', encoding='utf-8'), ensure_ascii=False)
            json.dump(repicked, open(REPICK_PATH, 'w', encoding='utf-8'))
        time.sleep(PHOTO_DELAY)
    json.dump(nophoto, open(NOPHOTO_PATH, 'w', encoding='utf-8'))
    json.dump(rights, open(RIGHTS_PATH, 'w', encoding='utf-8'), ensure_ascii=False)
    json.dump(repicked, open(REPICK_PATH, 'w', encoding='utf-8'))
    log(f'상세정보 {n}건 확인 — 대표사진 {got}건 새로 받음 (사진 없음 {none}건), 명세서 요약 {len(rights)}건')


# ── 임차인 현황 (현황조사서 + 문건접수내역) ─────────────────────────
# 법원은 현황조사서를 매각기일 1~2주 전부터 공개하고 매각이 끝나면 내림 → 매각기일 15일 안쪽 물건만 확인
# 공개 자료에는 이름을 넣지 않음: 전입일·확정일자·보증금·배당요구 여부·대항력만 저장
TENANT_PATH = os.path.join(HERE, 'tenants.json')
TENANT_MAX = int(os.environ.get('TENANT_MAX', '500'))     # 한 번 실행에 확인할 최대 사건 수 (요청 2번씩) — 막히면 거기서 멈추고 다음에 이어서
# 임차인 현황은 영남부터: 부산 → 경남 → 울산 → 대구 → 경북 → 나머지
REGION_RANK = {'부산광역시': 0, '경상남도': 1, '울산광역시': 2, '대구광역시': 3, '경상북도': 4}
TENANT_DELAY = 3.5                                         # 임차인 현황 요청 사이 쉬는 시간(초)
CURST_URL = BASE + '/pgj/pgj15B/selectCurstExmndc.on'
OFDOC_URL = BASE + '/pgj/pgj15A/selectDlvrOfdocDtsDtl.on'
LES_USG = {'01': '주거', '02': '점포', '03': '사무실'}


def court_post(court, url, body, sid):
    req = urllib.request.Request(url, data=json.dumps(body).encode('utf-8'), method='POST', headers={
        'User-Agent': UA, 'Content-Type': 'application/json;charset=UTF-8', 'Accept': 'application/json',
        'Accept-Language': 'ko-KR,ko;q=0.9', 'Origin': BASE, 'Referer': court.referer,
        'X-Requested-With': 'XMLHttpRequest', 'submissionid': sid, 'SC-Userid': 'SYSTEM'})
    with court.op.open(req, timeout=120) as r:
        j = json.loads(r.read().decode('utf-8'))
    d = j.get('data') or {}
    if d.get('ipcheck') is False or '차단' in (j.get('message') or ''):
        raise Blocked(f"법원경매정보가 요청을 막았습니다: {j.get('message')}")
    return d


def ymd(text):
    """'2019년 6월 17일(전입세대확인서)', '2025.11.10.' → '2019-06-17' (없거나 미상이면 '')"""
    m = re.search(r'((?:19|20)\d{2})\s*[.년\-/]\s*(\d{1,2})\s*[.월\-/]\s*(\d{1,2})', str(text or ''))
    return f'{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}' if m else ''


def won(text):
    """'1억 5,000만원', '150,000,000원', '5천만원' → 원 (미상·없음이면 -1)"""
    t = re.sub(r'\s+', '', str(text or ''))
    t = re.split(r'월|차임', t)[0]                     # '보증금 5000만원 월 50만원' → 보증금 부분만
    if not t or '미상' in t or not re.search(r'\d', t):
        return -1
    tot, hit = 0, False
    for n, u in re.findall(r'([\d,.]+)(억|천만|백만|만|천|원)?', t):
        try:
            v = float(n.replace(',', ''))
        except ValueError:
            continue
        mul = {'억': 1e8, '천만': 1e7, '백만': 1e6, '만': 1e4, '천': 1e3}.get(u, 1)
        if not u and v < 100000 and '만' in t:          # '1억5000만' 의 5000 처럼 단위가 뒤에 오는 경우
            continue
        tot += v * mul
        hit = True
    return int(tot) if hit and tot >= 100000 else -1


def ma_date(ma):
    return ymd(ma)


def unit_no(text):
    """'3층308호', '101동 201호(전입세대확인서)' → '308' / '201' (마지막 호수)"""
    m = re.findall(r'(?:제\s*)?([0-9]{1,5})\s*호', str(text or ''))
    return m[-1].lstrip('0') if m else ''


def tenants_from(curst, docs):
    """현황조사서 임대차 목록 + 문건(권리신고·배당요구) → 이름 없는 임차인 요약"""
    rows = curst.get('dlt_ordTsLserLtn') or []
    if rows:                                            # 여러 차례 조사했으면 마지막 회차만
        last = max(num(r.get('ordTsCnt')) or 0 for r in rows)
        rows = [r for r in rows if (num(r.get('ordTsCnt')) or 0) == last]
    claims, lease_claim = [], 0
    tenant_sn = {(r.get('intrpsNm') or '').strip()[:1] for r in rows} - {''}
    for d in docs:
        t = re.sub(r'\s+', ' ', d.get('rcptDts') or '')
        if not re.search(r'배당요구|권리신고', t):
            continue
        m = re.search(r'채권자\s+([가-힣])O', t)            # 임차인이 직접 경매를 신청한 경우 (채권자 = 임차인)
        if m and m.group(1) in tenant_sn:
            claims.append(m.group(1))
        tenant_doc = re.search(r'임차', t.split('권리신고')[0].split('배당요구')[0]) or re.search(r'임대차\)', t)
        if not tenant_doc:
            continue
        lease_claim += 1
        m = re.search(r'(?:임차인|임차권자|배당요구권자|신청인|권리신고인)\s+([가-힣])', t)
        if m:
            claims.append(m.group(1))
    out, seen = [], set()
    for r in rows:
        nm = (r.get('intrpsNm') or '').strip()
        key = (nm, ymd(r.get('mvinDtlCtt')))
        if key in seen:
            continue
        seen.add(key)
        if nm[:1] and nm[:1] in claims:
            dr = 1
        elif len(rows) == 1 and lease_claim:
            dr = 1                                      # 임차인이 한 명이고 임대차 배당요구가 있으면 그 사람 것으로 봄
        else:
            dr = 0
        x = {'m': ymd(r.get('mvinDtlCtt')), 'd': won(r.get('lesDposDts')), 'f': ymd(r.get('rgstryCrtcpCfmtnCtt')),
             'r': dr, 'u': LES_USG.get(str(r.get('auctnLesUsgCd') or ''), '기타')}
        h = unit_no(' '.join(str(r.get(k) or '') for k in ('lesPartCtt', 'objctDtlAddr', 'bldDtlDts')))
        if h:
            x['h'] = h                                   # 어느 호수의 임차인인지 (물건번호별로 나누는 데 씀)
        out.append(x)
    return out


def collect_tenants(items, court=None):
    try:
        ten = json.load(open(TENANT_PATH, encoding='utf-8'))
    except (OSError, ValueError):
        ten = {}
    now = datetime.now(KST)
    today, until = (now + timedelta(days=1)).strftime('%Y-%m-%d'), (now + timedelta(days=15)).strftime('%Y-%m-%d')   # 매각 당일 물건은 법원이 곧 내려서 내일부터
    again = (now - timedelta(days=2)).strftime('%Y%m%d')
    cases = {}
    try:
        rights = json.load(open(RIGHTS_PATH, encoding='utf-8'))
    except (OSError, ValueError):
        rights = {}
    for it in sorted(items, key=lambda r: (r['u2'] != '주거용건물', REGION_RANK.get(r['sd'], 9), r['dt'] or '9999')):
        if it['u2'] not in ('주거용건물', '상업용및업무용') or not (today <= (it['dt'] or '') <= until):
            continue
        k = case_key(it)
        if k in cases:
            continue
        tt = ten.get(k)
        # 아직 공개 전(빈 결과)이면 2일마다 다시, 받은 건 매각기일 사흘 전에 한 번 더 (배당요구 추가 반영)
        if tt and tt.get('v') and (tt.get('L') or tt.get('n')):
            continue
        if tt and not tt.get('L') and not tt.get('n') and tt.get('t', '0') > again:
            continue
        cases[k] = it
        if len(cases) >= TENANT_MAX:
            break
    log(f'임차인 현황: {len(ten)}건 있음, 이번에 볼 사건 {len(cases)}건 (매각기일 15일 안쪽)')
    if not cases:
        return
    if court is None:
        court = Court()
        court.open_site()
    errs, n = 0, 0
    for n, (k, it) in enumerate(cases.items(), 1):
        bo, sa = k.split('-')
        try:
            cur = court_post(court, CURST_URL, {'dma_srchCurstExmn': {'cortOfcCd': bo, 'csNo': sa, 'auctnInfOriginDvsCd': '2', 'ordTsCnt': ''}},
                             'mf_wfm_mainFrame_sbm_selectCurstExmn')
            time.sleep(TENANT_DELAY)
            published = bool(cur.get('dlt_spotExmnOrdCntLst'))
            docs = []
            base = ma_date((rights.get(k) or {}).get('ma') or it.get('ma'))
            lessees = cur.get('dlt_ordTsLserLtn') or []
            need_docs = any(not base or not ymd(r.get('mvinDtlCtt')) or ymd(r.get('mvinDtlCtt')) < base for r in lessees)
            if published and need_docs:
                docs = court_post(court, OFDOC_URL, {'dma_srchDlvrOfdocDts': {'cortOfcCd': bo, 'csNo': sa, 'srchFlag': 'F'}},
                                  'mf_wfm_mainFrame_sbm_selectPopUpOfdocDts').get('dlt_ofdocDtsLst') or []
                time.sleep(TENANT_DELAY)
            errs = 0
        except Blocked as e:
            log(f'  {e} → 임차인 현황 받기 중단')
            break
        except Exception as e:  # noqa: BLE001
            errs += 1
            if errs >= 5:
                log(f'  오류가 계속되어 임차인 현황 받기 중단 ({e})')
                break
            time.sleep(10)
            continue
        rec = {'t': now.strftime('%Y%m%d'), 'v': 2}
        if published:
            rec['L'] = tenants_from(cur, docs)
            if not rec['L']:
                rec['n'] = 1                             # 현황조사서는 있는데 임차인 없음 (소유자 점유 등)
        ten[k] = rec
        if n % 50 == 0:
            log(f'  임차인 현황 {n}/{len(cases)}건 확인')
            json.dump(ten, open(TENANT_PATH, 'w', encoding='utf-8'), ensure_ascii=False)
            time.sleep(20)
    # 오래된 기록 정리 (60일 지난 것)
    old = (now - timedelta(days=60)).strftime('%Y%m%d')
    ten = {k: v for k, v in ten.items() if v.get('t', '0') >= old}
    json.dump(ten, open(TENANT_PATH, 'w', encoding='utf-8'), ensure_ascii=False)
    log(f'임차인 현황 {n}건 확인 (저장 {len(ten)}건)')


# ── 공매(온비드) 압류재산 임차인·등기 요약 ─────────────────────────
#  온비드 물건 상세 화면이 불러오는 「임대차 정보」「등기사항증명서 주요정보」「배분요구 및 채권신고현황」을
#  한 건씩 받아 이름 없이 요약 → data/gongmae/rights.json 으로 올림 (공매 탭의 임차인 조건에 씀)
#  · 압류재산(세금 체납)만 온비드가 이 정보를 줌. 신탁 공매 등은 없음
#  · 배분요구 현황은 입찰 시작 7일 전부터 공개 → 그때 한 번 더 받음
GM_PATH = os.path.join(HERE, 'gongmae_rights.json')
GM_MAX = int(os.environ.get('GM_MAX', '250'))          # 한 번 실행에 확인할 최대 물건 수
GM_DELAY = 2.0                                         # 온비드 요청 사이 쉬는 시간(초)
GM_DTL = 'https://www.onbid.co.kr/op/cltrpbancinf/cltrdtl/CltrDtlController/'
GM_LIST = 'https://raw.githubusercontent.com/ggamdy0203/booland-calculator-dev/main/data/gongmae/'
GM_BASE_RE = re.compile(r'근저당|저당|압류|가압류|위임기관|담보가등기|경매')   # 말소기준권리가 될 수 있는 것


def gm_post(path, data):
    req = urllib.request.Request(GM_DTL + path, data=urllib.parse.urlencode(data).encode('utf-8'), headers={
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36',
        'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8', 'X-Requested-With': 'XMLHttpRequest',
        'Referer': 'https://www.onbid.co.kr/'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode('utf-8', 'ignore')


def gm_rows(html, caption):
    """caption 이 붙은 표의 행 → 칸 글자 목록"""
    i = html.find(caption)
    if i < 0:
        return None
    j = html.find('</table>', i)
    body = html[i:j]
    out = []
    for tr in re.findall(r'<tr[^>]*scrop="row"[^>]*>(.*?)</tr>', body, re.S):
        cells = [re.sub(r'<[^>]+>|&nbsp;', ' ', c) for c in re.findall(r'<td[^>]*>(.*?)</td>', tr, re.S)]
        cells = [re.sub(r'\s+', ' ', c).strip() for c in cells]
        if cells and not (len(cells) == 1 and '조회된 결과가 없습니다' in cells[0]):
            out.append(cells)
    return out


def gm_won(s):
    s = re.sub(r'[^\d]', '', s or '')
    return int(s) if s else -1


def gm_date(s):
    m = re.search(r'(\d{4})-(\d{2})-(\d{2})', s or '')
    return f'{m.group(1)}-{m.group(2)}-{m.group(3)}' if m else ''


def gm_fetch(it):
    """한 물건: 임대차·등기 (+ 입찰 7일 전부터는 배분요구) → 이름 없는 요약"""
    base = {'cltrScrnGrpCd': '0001', 'cltrPrptDivCd': it.get('kc') or '0007', 'onbidCltrno': it['no'],
            'onbidPbancNo': it['pb'], 'pbctNo': it['pn'], 'pbctCdtnNo': it['cn']}
    q = {**base, 'pageUnit': 30, 'pageIndex': 1, 'viewMode': 'PC', '_page_load_flag': 'true'}
    les = gm_rows(gm_post('inqLeasInfClg.do', q), '임대차 정보 테이블')
    time.sleep(GM_DELAY)
    reg = gm_rows(gm_post('inqRgstMtrsCrtiClg.do', q), '등기사항증명서 주요정보 테이블')
    if les is None and reg is None:
        raise RuntimeError('온비드 응답에 임대차·등기 표가 없음')
    bond, rls = None, 'CLOSE'
    days = (datetime.strptime(it['bs'][:10], '%Y-%m-%d').date() - datetime.now(KST).date()).days if it.get('bs') else 99
    if days <= 7:                                       # 배분요구 현황은 입찰 시작 7일 전부터 공개
        time.sleep(GM_DELAY)
        page = gm_post('mvmnCltrDtl.do', base)
        m = re.search(r"szrPrptRls\s*=\s*'(\w+)'", page)
        rls = m.group(1) if m else 'CLOSE'
        if rls == 'OPEN':
            f = re.search(r'<form[^>]*id="srchCltrDtlFrm".*?</form>', page, re.S)
            p = {}
            for tag in re.findall(r'<input[^>]*>', f.group(0) if f else ''):
                n, v = re.search(r'name="([^"]+)"', tag), re.search(r'value="([^"]*)"', tag)
                if n:
                    p[n.group(1)] = v.group(1) if v else ''
            time.sleep(GM_DELAY)
            bond = gm_rows(gm_post('inqBondDclrPscdClg.do', {**base, **p, 'pageUnit': 30, 'pageIndex': 1, 'viewMode': 'PC',
                                                              '_page_load_flag': 'true', 'szrPrptRls': 'OPEN'}),
                           '배분요구 및 채권신고현황 테이블') or []
    reg = reg or []
    # 말소기준권리: 근저당·저당·압류·가압류·담보가등기 중 가장 빠른 날짜
    bases = sorted(gm_date(r[3]) for r in reg if len(r) >= 4 and GM_BASE_RE.search(r[1]) and gm_date(r[3]))
    mb = bases[0] if bases else ''
    lease_reg = any('임차권' in r[1] for r in reg if len(r) >= 2)
    # 배분요구한 사람 (성씨 첫 글자) — 이름은 온비드가 이미 가려서 줌
    claim_sn = {r[2][:1] for r in (bond or []) if len(r) >= 6 and gm_date(r[5]) and r[2][:1]}
    lease_claim = sum(1 for r in (bond or []) if len(r) >= 6 and gm_date(r[5]) and re.search(r'임차|임대', r[1]))
    L = []
    rows = [r for r in (les or []) if len(r) >= 7 and (gm_date(r[6]) or gm_date(r[5]) or gm_won(r[2]) > 0)]   # 아무 정보 없는 칸(임차인 미상 표시)은 뺌
    ten_mv = {gm_date(r[6]) for r in rows if r[0] != '전입세대주'}
    rows = [r for r in rows if not (r[0] == '전입세대주' and gm_date(r[6]) in ten_mv)]   # 같은 날 전입한 임차인과 한 세대
    for r in rows:
        mv = gm_date(r[6])
        x = {'k': r[0] or '임차인', 'd': gm_won(r[2]), 'f': gm_date(r[5]), 'm': mv}
        mo = gm_won(r[3])
        if mo > 0:
            x['mo'] = mo
        x['a'] = (1 if mv < mb else 0) if (mv and mb) else None
        if bond is not None:
            x['r'] = 1 if (r[1][:1] and r[1][:1] in claim_sn) or (len(rows) == 1 and lease_claim) else 0
        if lease_reg:
            x['g'] = 1
        L.append(x)
    ia = sum(x['d'] for x in L if x.get('a') == 1 and x['d'] > 0 and x.get('r') != 1)   # 배분요구 안 한 대항력 임차인 보증금 = 매수인이 떠안음
    out = {'t': datetime.now(KST).strftime('%Y%m%d'), 'bs': (it.get('bs') or '')[:10], 'rls': rls, 'mb': mb, 'L': L}
    if ia:
        out['ia'] = ia
    return out


def collect_gongmae(conf):
    """공매 압류재산 임차인·등기 요약 받기 → 저장소 data/gongmae/rights.json"""
    try:
        idx = json.loads(urllib.request.urlopen(GM_LIST + 'index.json?t=' + str(int(time.time())), timeout=60).read())
        date = idx['files'][0]['date']
        items = json.loads(urllib.request.urlopen(GM_LIST + f'{date}.json', timeout=300).read())['items']
    except Exception as e:  # noqa: BLE001
        log(f'공매 목록을 못 받아서 공매 임차인 확인은 건너뜁니다 ({e})')
        return
    try:
        cache = json.load(open(GM_PATH, encoding='utf-8'))
    except (OSError, ValueError):
        cache = {}
    now = datetime.now(KST)
    today, until = now.strftime('%Y-%m-%d'), (now + timedelta(days=45)).strftime('%Y-%m-%d')
    stale = (now - timedelta(days=10)).strftime('%Y%m%d')
    todo = []
    for it in sorted(items, key=lambda r: (REGION_RANK.get(r.get('sd'), 9), r.get('bs') or '9')):
        if it.get('kd') != '압류재산' or it.get('u1') != '부동산' or it.get('u2') == '토지' or it.get('pvo'):
            continue
        if not (it.get('no') and it.get('pb') and it.get('pn') and it.get('cn')):
            continue
        if not (today <= (it.get('bs') or '')[:10] <= until):
            continue
        c = cache.get(it['id'])
        days = (datetime.strptime(it['bs'][:10], '%Y-%m-%d').date() - now.date()).days
        need = (not c or c.get('t', '0') < stale or c.get('bs') != it['bs'][:10]
                or (days <= 7 and c.get('rls') != 'OPEN' and c.get('t') != now.strftime('%Y%m%d')))
        if need:
            todo.append(it)
    log(f'공매 압류재산 임차인·등기 확인: 받을 물건 {len(todo)}건 (이번에 최대 {GM_MAX}건, 영남부터)')
    done = fail = 0
    for it in todo[:GM_MAX]:
        try:
            cache[it['id']] = gm_fetch(it)
            done += 1
            fail = 0
        except Exception as e:  # noqa: BLE001
            fail += 1
            log(f'  {it["id"]} 실패 ({e})')
            if fail >= 3:
                log('  온비드 응답이 연달아 실패해서 이번엔 여기서 멈춥니다 (다음 실행 때 이어서)')
                break
            time.sleep(10)
        if done and done % 50 == 0:
            log(f'  {done}건 확인')
            json.dump(cache, open(GM_PATH, 'w', encoding='utf-8'), ensure_ascii=False)
        time.sleep(GM_DELAY)
    keep = (now - timedelta(days=3)).strftime('%Y-%m-%d')
    cache = {k: v for k, v in cache.items() if v.get('bs', '9') >= keep}     # 입찰 끝난 물건은 정리
    json.dump(cache, open(GM_PATH, 'w', encoding='utf-8'), ensure_ascii=False)
    log(f'공매 압류재산 {done}건 새로 확인 (보관 {len(cache)}건)')
    if not conf.get('github_token') or not cache:
        return
    pub = {'updated': now.isoformat(timespec='seconds'), 'items': {k: {x: v[x] for x in ('mb', 'L', 'ia', 'rls') if x in v} for k, v in cache.items()}}
    try:
        gh = GitHub(conf['github_token'].strip(), conf.get('repo') or 'ggamdy0203/booland-calculator-dev')
        gh.commit({'data/gongmae/rights.json': json.dumps(pub, ensure_ascii=False, separators=(',', ':')).encode('utf-8')}, [],
                  f'공매 압류재산 임차인·등기 요약 {len(cache)}건')
        log('공매 임차인 요약 올리기 완료')
    except Exception as e:  # noqa: BLE001
        log(f'공매 임차인 요약 올리기 오류({e})')


def merge_spec(it, L):
    """현황조사서(보증금 미상)와 매각물건명세서 요약(인수 보증금·임차권등기)을 한 사람 정보로 합침"""
    da = [x for x in L if x.get('a') == 1]
    if len(da) == 1:
        x = da[0]
        if x.get('d') == -1 and it.get('ia'):
            x['d'], x['ds'] = it['ia'], '명세서'          # 명세서에 적힌 인수 보증금 = 그 대항력 임차인 보증금
        if any('임차권등기' in t for t in (it.get('sp') or [])):
            x['g'] = 1                                   # 임차권등기 (배당요구 없이도 배당받는 경우가 많음)


def mark_tenants(items):
    """임차인 요약을 물건에 합침 — 대항력 = 전입일이 말소기준권리 날짜보다 앞"""
    try:
        ten = json.load(open(TENANT_PATH, encoding='utf-8'))
    except (OSError, ValueError):
        return
    per_case = {}
    for it in items:
        per_case[case_key(it)] = per_case.get(case_key(it), 0) + 1
    for it in items:
        it.pop('tn', None)
        it.pop('tx', None)
        tt = ten.get(case_key(it))
        if not tt or not (tt.get('L') or tt.get('n')):
            continue
        multi = per_case[case_key(it)] > 1 or not it['id'].endswith('-1')
        src = tt.get('L') or []
        if multi:                                        # 물건번호가 여러 개인 사건: 이 물건 호수의 임차인만
            if not tt.get('v') or any(not x.get('h') for x in src):
                continue                                 # 호수를 모르는 기록 → 섞일 수 있어 표시 안 함 (다음에 다시 받음)
            h = unit_no(it.get('nm'))
            src = [x for x in src if h and x.get('h') == h]
        base = ma_date(it.get('ma'))
        L = []
        for x in src:
            y = dict(x)
            y['a'] = (1 if x['m'] and x['m'] < base else 0) if (base and x.get('m')) else None
            L.append(y)
        merge_spec(it, L)
        it['tx'] = 1                                     # 현황조사서 확인함
        if L:
            it['tn'] = L


def mark_photos(items):
    """대표사진 표시 + 명세서 요약(인수 권리 표시·말소기준권리·인수 보증금)을 물건에 합침"""
    have = {f[:-4] for f in os.listdir(PHOTO_DIR) if f.endswith('.jpg')} if os.path.isdir(PHOTO_DIR) else set()
    try:
        rights = json.load(open(RIGHTS_PATH, encoding='utf-8'))
    except (OSError, ValueError):
        rights = {}
    for it in items:
        it.pop('ph', None)
        k = case_key(it)
        if k in have:
            it['ph'] = 1
        rr = rights.get(k)
        if rr:
            base = [t for t in it.get('sp0', it.get('sp', []))]
            it['sp0'] = base
            if 'HUG 대항력포기' in rr.get('tags', []):      # HUG 확약으로 해소된 건 비고 쪽 대항력·임차권등기 표시를 뺌
                base = [t for t in base if t not in ('대항력', '임차권등기')]
            tags = list(dict.fromkeys(base + rr.get('tags', [])))
            # 명세서에서 '해소'로 나온 단어는 비고 쪽 '(해소 언급)' 표시와 겹치지 않게 정리
            tags = [t for t in tags if not (t.endswith('(해소 언급)') and t.replace('(해소 언급)', '') in tags)]
            if tags:
                it['sp'] = tags
            if rr.get('ma'):
                it['ma'] = rr['ma']
            if rr.get('amt'):
                it['ia'] = rr['amt']
            it['rv'] = 1                                   # 명세서 확인함
    mark_tenants(items)
    return have


def fetch_all():
    c = Court()
    c.open_site()
    today = datetime.now(KST)
    start, end = today.strftime('%Y%m%d'), (today + timedelta(days=365)).strftime('%Y%m%d')
    info, rows = c.search(1, start, end)
    total = int(info.get('totalCnt') or 0)
    if not total:
        raise RuntimeError('검색 결과가 0건입니다 (사이트 구조가 바뀌었을 수 있음).')
    pages = math.ceil(total / PAGE_SIZE)
    log(f'전국 진행 물건 {info.get("groupTotalCount")}건 ({total}줄, {pages}쪽) 수집 시작')
    seen, out = set(), []

    def add(rs):
        for r in rs:
            if r.get('docid') and r['docid'] not in seen:
                seen.add(r['docid'])
                out.append(r)
    add(rows)
    global FETCH_PARTIAL
    FETCH_PARTIAL = False
    for p in range(2, pages + 1):
        time.sleep(DELAY)
        try:
            _, rs = c.search(p, start, end)
            for k in range(3):                  # 빈 쪽 = 법원이 잠깐 막은 경우가 많음 → 쉬었다가 다시
                if rs:
                    break
                log(f'  {p}쪽이 비어 있음 → {60 * (k + 1)}초 쉬고 다시')
                time.sleep(60 * (k + 1))
                _, rs = c.search(p, start, end)
        except (Blocked, RuntimeError) as e:
            log(f'  {p}쪽에서 멈춤 ({e})')
            rs = []
        if not rs:
            FETCH_PARTIAL = True
            log(f'  {p}/{pages}쪽에서 더 받지 못함 → 받은 데까지만 쓰고, 나머지는 지난 목록으로 채웁니다')
            break
        add(rs)
        if p % 100 == 0:
            log(f'  {p}/{pages}쪽')
    if len(out) < total * 0.95:
        FETCH_PARTIAL = True
    log(f'원본 {len(out)}줄 받음' + (f' (전체 {total}줄 중 일부)' if FETCH_PARTIAL else ''))
    return out


FETCH_PARTIAL = False


def fill_from_previous(payload, today_ymd):
    """수집이 중간에 끊긴 목록이면 지난 목록에서 매각기일이 남은 물건을 채움 (부산 등이 통째로 빠지는 것 방지)"""
    items = payload['items']
    prevs = sorted(f for f in os.listdir(OUT_DIR) if re.match(r'^\d{8}\.json$', f) and f[:8] < payload['date'])
    if not prevs:
        return
    try:
        prev = json.load(open(os.path.join(OUT_DIR, prevs[-1]), encoding='utf-8'))
    except (OSError, ValueError):
        return
    small = len(items) < len(prev.get('items') or []) * 0.6
    if not (payload.get('partial') or small) or payload.get('filled_from') == prevs[-1][:8]:
        return
    have = {r['id'] for r in items}
    d0 = f'{today_ymd[:4]}-{today_ymd[4:6]}-{today_ymd[6:8]}'
    add = [r for r in prev['items'] if r['id'] not in have and (r.get('dt') or '') >= d0]
    for r in add:
        r.setdefault('old', prev.get('date') or prevs[-1][:8])
    items.extend(add)
    payload['partial'] = True
    payload['filled_from'] = prevs[-1][:8]
    payload['count'] = len(items)
    if add:
        log(f'목록이 덜 받아져서 지난 목록({prevs[-1][:8]})에서 매각기일 남은 물건 {len(add)}건을 채웠습니다')


# ── 좌표: 법원경매정보 좌표(KATEC) → 위경도(WGS84) ──────────────
def katec_to_wgs84(x, y):
    a = 6377397.155; f = 1 / 299.1528128; e2 = 2 * f - f * f
    k0, lat0, lon0, x0, y0 = 0.9999, math.radians(38), math.radians(128), 400000, 600000
    ep2 = e2 / (1 - e2)
    c0 = 1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256

    def M(phi):
        return a * (c0 * phi - (3 * e2 / 8 + 3 * e2 ** 2 / 32 + 45 * e2 ** 3 / 1024) * math.sin(2 * phi)
                    + (15 * e2 ** 2 / 256 + 45 * e2 ** 3 / 1024) * math.sin(4 * phi)
                    - (35 * e2 ** 3 / 3072) * math.sin(6 * phi))
    mu = (M(lat0) + (y - y0) / k0) / (a * c0)
    e1 = (1 - math.sqrt(1 - e2)) / (1 + math.sqrt(1 - e2))
    p1 = (mu + (3 * e1 / 2 - 27 * e1 ** 3 / 32) * math.sin(2 * mu) + (21 * e1 ** 2 / 16 - 55 * e1 ** 4 / 32) * math.sin(4 * mu)
          + (151 * e1 ** 3 / 96) * math.sin(6 * mu) + (1097 * e1 ** 4 / 512) * math.sin(8 * mu))
    C1 = ep2 * math.cos(p1) ** 2; T1 = math.tan(p1) ** 2
    N1 = a / math.sqrt(1 - e2 * math.sin(p1) ** 2); R1 = a * (1 - e2) / (1 - e2 * math.sin(p1) ** 2) ** 1.5
    D = (x - x0) / (N1 * k0)
    lat = p1 - (N1 * math.tan(p1) / R1) * (D * D / 2 - (5 + 3 * T1 + 10 * C1 - 4 * C1 * C1 - 9 * ep2) * D ** 4 / 24
                                           + (61 + 90 * T1 + 298 * C1 + 45 * T1 * T1 - 252 * ep2 - 3 * C1 * C1) * D ** 6 / 720)
    lon = lon0 + (D - (1 + 2 * T1 + C1) * D ** 3 / 6 + (5 - 2 * C1 + 28 * T1 - 3 * C1 * C1 + 8 * ep2 + 24 * T1 * T1) * D ** 5 / 120) / math.cos(p1)
    # Bessel → WGS84
    N = a / math.sqrt(1 - e2 * math.sin(lat) ** 2)
    X = N * math.cos(lat) * math.cos(lon); Y = N * math.cos(lat) * math.sin(lon); Z = N * (1 - e2) * math.sin(lat)
    tx, ty, tz = -115.80, 474.99, 674.11
    rx, ry, rz = [math.radians(v / 3600) for v in (1.16, -2.31, -1.63)]; s = 6.43e-6
    X2 = tx + (1 + s) * (X - rz * Y + ry * Z)
    Y2 = ty + (1 + s) * (rz * X + Y - rx * Z)
    Z2 = tz + (1 + s) * (-ry * X + rx * Y + Z)
    a2 = 6378137.0; f2 = 1 / 298.257223563; e22 = 2 * f2 - f2 * f2
    lon2 = math.atan2(Y2, X2); p = math.hypot(X2, Y2); lat2 = math.atan2(Z2, p * (1 - e22))
    for _ in range(6):
        N2 = a2 / math.sqrt(1 - e22 * math.sin(lat2) ** 2)
        lat2 = math.atan2(Z2 + e22 * N2 * math.sin(lat2), p)
    return round(math.degrees(lat2), 6), round(math.degrees(lon2), 6)


def kakao_geocode(items):
    """법원 좌표가 없는 물건만 카카오 주소검색으로 위치 찾기 (찾은 건 geocache.json 에 보관)"""
    try:
        cache = json.load(open(CACHE_PATH, encoding='utf-8'))
    except (OSError, ValueError):
        cache = {}
    need = [r for r in items if r.get('lat') is None and r.get('_q')]
    hit = 0
    for r in need[:800]:
        q = r['_q']
        if q not in cache:
            try:
                req = urllib.request.Request('https://dapi.kakao.com/v2/local/search/address.json?size=1&query='
                                             + urllib.parse.quote(q), headers={'Authorization': f'KakaoAK {KAKAO_KEY}'})
                with urllib.request.urlopen(req, timeout=20) as resp:
                    d = json.loads(resp.read().decode('utf-8'))
                doc = (d.get('documents') or [None])[0]
                cache[q] = [round(float(doc['y']), 6), round(float(doc['x']), 6)] if doc else None
            except Exception:  # noqa: BLE001
                continue
            time.sleep(0.05)
        if cache.get(q):
            r['lat'], r['lon'] = cache[q]
            hit += 1
    json.dump(cache, open(CACHE_PATH, 'w', encoding='utf-8'), ensure_ascii=False)
    if need:
        log(f'좌표 없는 물건 {len(need)}건 중 {hit}건 카카오로 위치 찾음')


# ── 물건 단위로 묶기 ───────────────────────────────────────────
SQM = re.compile(r'([\d,]+(?:\.\d+)?)\s*㎡')


# 비고 문장에 단어가 있어도 「말소동의서 제출」「실효」「없음」처럼 해소됐다는 내용이면 '(해소 언급)' 으로 약하게 표시
RESOLVED = re.compile(r'말소\s*동의|말소될|말소\s*예정|실효|소멸|해당\s*없|종료하였|종료됨|없음|아님')
RISKY = re.compile(r'배당요구\s*(를\s*)?(하지\s*않|없|안\s*함|안함)|인수|대항력\s*(이\s*)?있')


def special_tags(bigo):
    flat = bigo.replace(' ', '')
    # 문장 나누기: 줄바꿈, ①② / - / 1. 같은 글머리, '~다. ~음. ~함.' 끝 (날짜 '2014. 2. 21.' 은 안 나눔)
    sents = [x for x in re.split(r'\n|(?<=[다음함됨임요])\.\s+|\s(?=[①-⑩])|\s(?=-\s)', bigo) if x.strip()]
    tags = []
    for w in SPECIAL:
        if w not in flat:
            continue
        hit = [x for x in sents if w in x.replace(' ', '')]
        if w in ('지분', '일괄', '농지취득', '맹지', '재매각', '공유자우선매수') or not hit:
            tags.append(w)
        elif all(RESOLVED.search(x) and not RISKY.search(x) for x in hit):
            tags.append(w + '(해소 언급)')
        else:
            tags.append(w)
    return tags


def sqm_sum(text):
    tot = 0.0
    for m in SQM.finditer(text or ''):
        try:
            tot += float(m.group(1).replace(',', ''))
        except ValueError:
            pass
    return round(tot, 2) if tot else None


def num(v):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return None


def build(raw):
    groups = {}
    for r in raw:
        if str(r.get('lclsUtilCd', '')).startswith('3') or r.get('mokGbncd') == '04':
            continue          # 자동차·중기·선박 제외 (부동산만)
        key = f"{r.get('boCd')}-{r.get('saNo')}-{r.get('maemulSer')}"
        groups.setdefault(key, []).append(r)
    per_case = {}
    for k in groups:
        bo, sa, _ = k.split('-')
        per_case[(bo, sa)] = per_case.get((bo, sa), 0) + 1

    items = []
    for key, rs in groups.items():
        rs.sort(key=lambda r: num(r.get('mokmulSer')) or 0)
        f = rs[0]
        bo, sa, ms = key.split('-')
        cs = f.get('srnSaNo', '')
        if per_case[(bo, sa)] > 1 or ms != '1':          # 물건번호가 있는 사건은 항상 (번호) 표시
            cs += f'({ms})'
        main = next((r for r in rs if r.get('mokGbncd') == '03'), None) \
            or next((r for r in rs if r.get('mokGbncd') == '02'), None) or f
        sc = str(main.get('sclsUtilCd') or '')
        u3 = USE.get(sc) or (main.get('dspslUsgNm') or '').split(',')[0] or '기타'
        u2 = MID.get(sc[:3], '토지' if sc.startswith('10') else '기타')
        ba = sum(filter(None, (sqm_sum(r.get('pjbBuldList') or r.get('areaList')) for r in rs if r.get('mokGbncd') in ('02', '03')))) or None
        la = sum(filter(None, (sqm_sum(r.get('areaList')) for r in rs if r.get('mokGbncd') == '01'))) or None
        lots = {(r.get('hjguDong'), r.get('daepyoLotno')) for r in rs if r.get('daepyoLotno')}
        nm = re.sub(r'\s+', ' ', (f.get('printSt') or '')).strip()
        if main is not f and main.get('printSt'):
            nm = re.sub(r'\s+', ' ', main['printSt']).strip()
        if len(lots) > 1:
            nm += f' 외 {len(lots) - 1}필지'
        bigo = re.sub(r'\s+', ' ', ' '.join(dict.fromkeys(r.get('mulBigo') or '' for r in rs))).strip()
        # 최저가 = 다가오는 매각기일의 최저매각가격 (notifyMinmaePrice1). minmaePrice 는 직전 회차 값이라 유찰 뒤엔 높게 나옴
        ap = num(f.get('gamevalAmt'))
        mn = num(f.get('notifyMinmaePrice1')) or num(f.get('minmaePrice'))
        gd = f.get('maeGiil') or ''
        hh = f.get('maeHh1') or ''
        it = {
            'id': key, 'cs': cs, 'ct': f.get('jiwonNm', ''), 'dp': f.get('jpDeptNm', ''), 'tel': f.get('tel', ''),
            'nm': nm, 'sd': {'강원도': '강원특별자치도', '전라북도': '전북특별자치도', '서울': '서울특별시', '강릉시': '강원특별자치도', '창원시': '경상남도', '포항시': '경상북도'}.get(f.get('hjguSido', ''), f.get('hjguSido', '')), 'sgg': f.get('hjguSigu', ''), 'emd': f.get('hjguDong', ''),
            'u2': u2, 'u3': u3, 'ap': ap, 'mn': mn,
            'rt': round(mn * 100 / ap) if ap and mn is not None else None,
            'uf': num(f.get('yuchalCnt')) or 0,
            'dt': f'{gd[:4]}-{gd[4:6]}-{gd[6:8]}' if len(gd) == 8 else '',
            'tm': f'{hh[:2]}:{hh[2:4]}' if len(hh) == 4 else '',
            'plc': f.get('maePlace', ''), 'ba': ba, 'la': la,
            'sh': 'Y' if '지분' in bigo else '', 'bt': 'Y' if '일괄' in bigo else '',
            # 비고 원문은 사람 이름(임차인 등)이 섞일 수 있어 공개 자료에는 넣지 않고, 특수조건 단어만 표시
            'sp': special_tags(bigo),
            'ds': re.sub(r'<br\s*/?>', ', ', ' '.join(filter(None, [f.get('dupSaNo'), f.get('byungSaNo')]))),
            'lat': None, 'lon': None,
        }
        if not it['sp']:
            del it['sp']
        for k in ('ds', 'sh', 'bt', 'tel'):
            if not it[k]:
                del it[k]
        x, y = num(main.get('xCordi')) or num(f.get('xCordi')), num(main.get('yCordi')) or num(f.get('yCordi'))
        if x and y and 100000 < x < 700000 and 100000 < y < 800000:
            it['lat'], it['lon'] = katec_to_wgs84(x, y)
        else:
            q = ' '.join(filter(None, [f.get('hjguSido'), f.get('hjguSigu'), f.get('hjguDong'), f.get('daepyoLotno')]))
            it['_q'] = q
        it['_addr'] = (it['sd'], it['sgg'], it['emd'], f.get('daepyoLotno'))
        items.append(it)

    kakao_geocode(items)
    cnt = {}
    for it in items:
        cnt[it['_addr']] = cnt.get(it['_addr'], 0) + 1
    for it in items:
        it['dup'] = cnt[it.pop('_addr')]
        it.pop('_q', None)
    items.sort(key=lambda r: (r['dt'], r['ct'], r['cs']))
    return items


# ── GitHub 저장소에 올리기 (git 설치 없이 GitHub API로 한 번에 커밋) ──
class GitHub:
    def __init__(self, token, repo):
        self.token, self.repo = token, repo

    def call(self, method, path, body=None):
        url = f'https://api.github.com/repos/{self.repo}{path}'
        data = json.dumps(body).encode('utf-8') if body is not None else None
        req = urllib.request.Request(url, data=data, method=method, headers={
            'Authorization': f'Bearer {self.token}', 'Accept': 'application/vnd.github+json',
            'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'booland-gyeongmae',
            'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return json.loads(r.read().decode('utf-8') or 'null')
        except urllib.error.HTTPError as e:
            msg = e.read().decode('utf-8', 'ignore')[:300]
            if e.code == 404 and method == 'GET':
                return None
            raise RuntimeError(f'GitHub {e.code}: {msg}') from None

    def list_dir(self, path):
        """저장소 폴더의 파일 이름 목록 (파일이 많아도 됨)"""
        ref = self.call('GET', '/git/ref/heads/main')
        sha = self.call('GET', f"/git/commits/{ref['object']['sha']}")['tree']['sha']
        for part in path.strip('/').split('/'):
            t = self.call('GET', f'/git/trees/{sha}')
            sha = next((e['sha'] for e in t['tree'] if e['path'] == part and e['type'] == 'tree'), None)
            if not sha:
                return set()
        return {e['path'] for e in self.call('GET', f'/git/trees/{sha}')['tree'] if e['type'] == 'blob'}

    def commit(self, files, delete, message):
        from concurrent.futures import ThreadPoolExecutor
        def mk(item):
            path, content = item
            blob = self.call('POST', '/git/blobs', {
                'content': base64.b64encode(content).decode('ascii'), 'encoding': 'base64'})
            return {'path': path, 'mode': '100644', 'type': 'blob', 'sha': blob['sha']}
        if len(files) > 20:
            log(f'  파일 {len(files)}개 올리는 중...')
        with ThreadPoolExecutor(2) as ex:
            blobs = list(ex.map(mk, files.items()))
        for attempt in range(3):
            ref = self.call('GET', '/git/ref/heads/main')
            head = ref['object']['sha']
            base_tree = self.call('GET', f'/git/commits/{head}')['tree']['sha']
            tree = list(blobs)
            for path in delete:
                tree.append({'path': path, 'mode': '100644', 'type': 'blob', 'sha': None})
            t = self.call('POST', '/git/trees', {'base_tree': base_tree, 'tree': tree})
            c = self.call('POST', '/git/commits', {'message': message, 'tree': t['sha'], 'parents': [head]})
            try:
                self.call('PATCH', '/git/refs/heads/main', {'sha': c['sha']})
                return c['sha']
            except RuntimeError as e:
                if attempt == 2:
                    raise
                log(f'  저장소가 그 사이 바뀌어 다시 올림 ({e})')
                time.sleep(3)


PHOTO_REPO = os.path.join(HERE, 'photo-repo')     # 사진 올리기용 git 작업 폴더 (사진 폴더만 받아 둠)


def find_git():
    import shutil
    for g in (shutil.which('git'), r'C:\Program Files\Git\cmd\git.exe', r'C:\Program Files (x86)\Git\cmd\git.exe'):
        if g and os.path.exists(g):
            return g
    log('사진 올리기에 필요한 Git 을 설치합니다... (처음 한 번, 1~3분)')
    import subprocess
    try:
        subprocess.run(['winget', 'install', '-e', '--id', 'Git.Git', '--silent',
                        '--accept-package-agreements', '--accept-source-agreements'], timeout=900)
    except Exception as e:  # noqa: BLE001
        log(f'  Git 설치 실패({e})')
    for g in (r'C:\Program Files\Git\cmd\git.exe', r'C:\Program Files (x86)\Git\cmd\git.exe'):
        if os.path.exists(g):
            return g
    return None


def push_photos(token, repo, active, have):
    """대표사진은 git 으로 한 번에 올림 (GitHub API 는 파일을 시간당 수백 개까지만 만들 수 있어서)"""
    import shutil, subprocess
    git = find_git()
    if not git:
        log('Git 이 없어 이번엔 사진을 올리지 못했습니다 (목록은 정상 반영)')
        return set()
    url = os.environ.get('PHOTO_GIT_URL') or f'https://x-access-token:{token}@github.com/{repo}.git'
    hide = lambda t: (t or '').replace(token, '***')

    def run(*args, cwd=PHOTO_REPO, check=True):
        r = subprocess.run([git, *args], cwd=cwd, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=1800)
        if check and r.returncode:
            raise RuntimeError(f'git {args[0]} 실패: {hide(r.stderr)[-300:]}')
        return r
    if not os.path.isdir(os.path.join(PHOTO_REPO, '.git')):
        log('사진 저장소 준비 중... (처음 한 번)')
        shutil.rmtree(PHOTO_REPO, ignore_errors=True)
        run('clone', '--depth', '1', '--filter=blob:none', '--no-checkout', url, PHOTO_REPO, cwd=HERE)
        run('sparse-checkout', 'set', 'data/gyeongmae/photos')
        run('config', 'user.name', 'booland-gyeongmae')
        run('config', 'user.email', 'booland-gyeongmae@users.noreply.github.com')
    # 지난 실행이 중간에 끊기면 .git 안에 잠금 파일(shallow.lock 등)이 남아 다음부터 계속 실패 → 지우고 시작
    for root, _, files in os.walk(os.path.join(PHOTO_REPO, '.git')):
        for f in files:
            if f.endswith('.lock'):
                try:
                    os.remove(os.path.join(root, f))
                except OSError:
                    pass
    run('remote', 'set-url', 'origin', url)
    for attempt in range(3):
        run('fetch', '--depth', '1', 'origin', 'main')
        run('reset', '--hard', 'FETCH_HEAD')
        dst = os.path.join(PHOTO_REPO, 'data', 'gyeongmae', 'photos')
        os.makedirs(dst, exist_ok=True)
        remote = {f[:-4] for f in os.listdir(dst) if f.endswith('.jpg')}
        up = sorted((set(have) & active) - remote)
        gone = sorted(remote - active)
        import filecmp   # 다시 고른 사진(이름은 같고 내용이 바뀐 것)도 올림
        changed = sorted(k for k in (set(have) & active & remote)
                         if not filecmp.cmp(os.path.join(PHOTO_DIR, k + '.jpg'), os.path.join(dst, k + '.jpg'), shallow=False))
        if not up and not gone and not changed:
            return remote
        for k in up + changed:
            shutil.copyfile(os.path.join(PHOTO_DIR, k + '.jpg'), os.path.join(dst, k + '.jpg'))
        for k in gone:
            os.remove(os.path.join(dst, k + '.jpg'))
        run('add', '-A', 'data/gyeongmae/photos')
        run('commit', '-q', '-m', f'경매 대표사진 +{len(up)} -{len(gone)}' + (f' 바꿈 {len(changed)}' if changed else ''))
        r = run('push', '-q', 'origin', 'HEAD:main', check=False)
        if r.returncode == 0:
            log(f'대표사진 올리기 완료 (+{len(up)} / 끝난 사건 -{len(gone)})')
            return (remote | set(up)) - set(gone)
        log(f'  사진 올리기 재시도 ({hide(r.stderr)[-150:]})')
        time.sleep(5)
    raise RuntimeError('사진 올리기 실패 (저장소가 계속 바뀜)')


def upload(conf, today, payload, have=()):
    token = conf['github_token'].strip()
    repo = conf.get('repo') or 'ggamdy0203/booland-calculator-dev'
    gh = GitHub(token, repo)
    # 1) 대표사진 (git) — 올라간 사진만 목록에 ph 표시
    active = {case_key(it) for it in payload['items']}
    online = set()
    if have:
        try:
            online = push_photos(token, repo, active, have)
        except Exception as e:  # noqa: BLE001
            log(f'대표사진 올리기 오류({e}) — 목록은 그대로 올립니다')
            online = set(gh_photo_names(gh))
    for it in payload['items']:
        it.pop('ph', None)
        if case_key(it) in online:
            it['ph'] = 1
    # 2) 목록 JSON (GitHub API, 파일 2개)
    listing = gh.call('GET', '/contents/data/gyeongmae') or []
    dates = sorted({x['name'][:8] for x in listing if re.match(r'^\d{8}\.json$', x['name'])} | {today}, reverse=True)
    keep, drop = dates[:KEEP_FILES], dates[KEEP_FILES:]
    old_idx = gh.call('GET', '/contents/data/gyeongmae/index.json')
    meta = {}
    if old_idx and old_idx.get('content'):
        try:
            for f in json.loads(base64.b64decode(old_idx['content']).decode('utf-8')).get('files', []):
                meta[f['date']] = f
        except ValueError:
            pass
    meta[today] = {'date': today, 'count': payload['count'], 'source': 'court'}
    index = {'files': [meta.get(d, {'date': d, 'count': 0, 'source': 'court'}) for d in keep]}
    files = {
        f'data/gyeongmae/{today}.json': json.dumps(payload, ensure_ascii=False, separators=(',', ':')).encode('utf-8'),
        'data/gyeongmae/index.json': json.dumps(index, ensure_ascii=False, indent=1).encode('utf-8'),
    }
    sha = gh.commit(files, [f'data/gyeongmae/{d}.json' for d in drop],
                    f'경매 물건 자동 수집 {today[:4]}-{today[4:6]}-{today[6:]} ({payload["count"]}건, 사진 {len(online)})')
    log(f'GitHub 올리기 완료 ({sha[:7]}, 대표사진 있는 물건 {sum(1 for r in payload["items"] if r.get("ph"))}건) — 사이트 반영까지 1~2분')


def gh_photo_names(gh):
    try:
        return {f[:-4] for f in gh.list_dir('data/gyeongmae/photos') if f.endswith('.jpg')}
    except Exception:  # noqa: BLE001
        return set()


def load_conf():
    try:
        return json.load(open(CONF_PATH, encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def read_clipboard():
    """윈도우 클립보드 글자 읽기 (PowerShell Get-Clipboard)"""
    import subprocess
    try:
        r = subprocess.run(['powershell', '-NoProfile', '-Command', 'Get-Clipboard -Raw'],
                           capture_output=True, timeout=20)
        for enc in ('utf-8', 'cp949'):
            try:
                return r.stdout.decode(enc).strip()
            except UnicodeDecodeError:
                pass
    except Exception:  # noqa: BLE001
        pass
    return ''


def set_token():
    """GitHub 토큰을 클립보드에서 읽어 설정.json 에 저장 (화면에 표시하지 않음)"""
    for _ in range(3):
        input('GitHub 에서 토큰 복사 버튼을 누른 뒤, 여기서 Enter 만 누르세요 (붙여 넣기 필요 없음) ')
        t = re.sub(r'\s+', '', read_clipboard())
        if not re.match(r'^(github_pat_|ghp_)[A-Za-z0-9_]{20,}$', t):
            print(f'클립보드에 토큰이 없습니다 (지금 복사된 글자 수 {len(t)}). 토큰 복사 버튼을 다시 누른 뒤 Enter 를 눌러 주세요.')
            continue
        conf = load_conf()
        conf.update({'github_token': t, 'repo': conf.get('repo') or 'ggamdy0203/booland-calculator-dev'})
        with open(CONF_PATH, 'w', encoding='utf-8') as f:
            json.dump(conf, f, ensure_ascii=False, indent=1)
        try:
            info = GitHub(t, conf['repo']).call('GET', '')
            if info and (info.get('permissions') or {}).get('push'):
                print(f'저장했습니다. 토큰 확인 완료 (…{t[-4:]}, 쓰기 권한 있음)')
            elif info:
                print('저장했습니다. 그런데 이 토큰에 쓰기 권한이 없습니다 → Contents 를 Read and write 로 만들었는지 확인해 주세요.')
            else:
                print('저장했습니다. 그런데 저장소를 찾지 못했습니다 → 토큰 만들 때 booland-calculator-dev 를 선택했는지 확인해 주세요.')
        except Exception as e:  # noqa: BLE001
            print(f'저장은 했지만 GitHub 확인에 실패했습니다: {e}')
        # 클립보드에 토큰이 남지 않도록 비움
        try:
            import subprocess
            subprocess.run(['powershell', '-NoProfile', '-Command', 'Set-Clipboard -Value " "'], timeout=20)
        except Exception:  # noqa: BLE001
            pass
        return True
    return False


LOCK_PATH = os.path.join(HERE, '실행중.lock')


def take_lock():
    """수집기가 두 개 동시에 돌면 법원 사이트에 요청이 두 배로 가서 차단됨 → 하나만 돌게"""
    try:
        if os.path.exists(LOCK_PATH) and time.time() - os.path.getmtime(LOCK_PATH) < 5 * 3600:
            pid = open(LOCK_PATH, encoding='utf-8').read().strip()
            alive = True
            try:
                import subprocess
                out = subprocess.run(['tasklist', '/FI', f'PID eq {pid}'], capture_output=True, text=True, timeout=20).stdout
                alive = pid and pid in out
            except Exception:  # noqa: BLE001
                pass
            if alive:
                return False
        with open(LOCK_PATH, 'w', encoding='utf-8') as f:
            f.write(str(os.getpid()))
        import atexit
        atexit.register(lambda: os.path.exists(LOCK_PATH) and os.remove(LOCK_PATH))
    except OSError:
        pass
    return True


def ensure_daily_task():
    """임차인 현황은 매각기일 1~2주 전에만 공개돼서 매일 한 번 「사진·임차인 더 받기」를 자동 실행 (한 번만 등록)"""
    if os.name != 'nt' or os.path.exists(os.path.join(HERE, 'no_daily.flag')):   # 자동수집해제.bat 으로 끈 경우
        return
    try:
        import subprocess
        ensure_startup()
        flag = os.path.join(HERE, 'task_v3.flag')
        chk = subprocess.run(['schtasks', '/Query', '/TN', 'Booland Gyeongmae Daily'], capture_output=True, timeout=30)
        if chk.returncode == 0 and os.path.exists(flag):
            return
        pyw = sys.executable.replace('python.exe', 'pythonw.exe')
        if not os.path.exists(pyw):
            pyw = sys.executable
        ps = ("$a=New-ScheduledTaskAction -Execute '%s' -Argument '\"%s\" --auto' -WorkingDirectory '%s'; "
              "$t=@((New-ScheduledTaskTrigger -Daily -At 8:20am),(New-ScheduledTaskTrigger -Daily -At 1:20pm),(New-ScheduledTaskTrigger -Daily -At 7:20pm)); "
              "$s=New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 3); "
              "Register-ScheduledTask -TaskName 'Booland Gyeongmae Daily' -Description '부랜드 경매: 매일 임차인 현황·대표사진 더 받기' -Action $a -Trigger $t -Settings $s -Force | Out-Null"
              ) % (pyw, os.path.join(HERE, 'collect_gyeongmae.py'), HERE)
        r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', ps], capture_output=True, timeout=60)
        if r.returncode == 0:
            open(flag, 'w').write('3')
        log('매일 08:20·13:20·19:20 자동 실행을 등록했습니다 (그 시간에 PC가 꺼져 있었으면 켜질 때 바로 돎)' if r.returncode == 0 else '매일 자동 실행 등록 실패 (사진더받기.bat 을 매일 직접 실행해 주세요)')
    except Exception as e:  # noqa: BLE001
        log(f'매일 자동 실행 등록 실패({e})')


def ensure_startup():
    """PC를 켜고 로그인하면 3분 뒤 자동으로 수집기를 돌림 (시작프로그램 폴더에 작은 실행 파일 하나, 관리자 권한 필요 없음)"""
    try:
        sd = os.path.join(os.environ.get('APPDATA', ''), 'Microsoft', 'Windows', 'Start Menu', 'Programs', 'Startup')
        if not os.path.isdir(sd):
            return
        pyw = sys.executable.replace('python.exe', 'pythonw.exe')
        if not os.path.exists(pyw):
            pyw = sys.executable
        q = '"'
        cmd = q * 2 + pyw + q * 2 + ' ' + q * 2 + os.path.join(HERE, 'collect_gyeongmae.py') + q * 2 + ' --auto'
        vbs = 'WScript.Sleep 180000\r\nCreateObject("WScript.Shell").Run "' + cmd + '", 0, False\r\n'
        path = os.path.join(sd, 'booland-gyeongmae.vbs')
        old = open(path, encoding='utf-16').read() if os.path.exists(path) else ''
        if old.replace('\r\n', '\n') != vbs.replace('\r\n', '\n'):
            with open(path, 'w', encoding='utf-16', newline='') as f:
                f.write(vbs)
            log('PC를 켜면 3분 뒤 자동으로 수집기가 돌도록 시작프로그램에 등록했습니다')
    except Exception as e:  # noqa: BLE001
        log(f'시작프로그램 등록 실패({e})')


LIST_EVERY = 2          # 목록(전체 물건)은 이틀에 한 번 새로 받음 — 매일 받으면 법원이 막을 수 있어서


SELF_URL = 'https://raw.githubusercontent.com/ggamdy0203/booland-calculator-dev/main/scripts/gyeongmae/collect_gyeongmae.py'


def self_update():
    """실행할 때마다 깃허브의 최신 수집기와 비교해서 바뀌었으면 스스로 바꾸고 다시 시작 (파일을 따로 받을 필요 없게)"""
    if '--no-update' in sys.argv or os.environ.get('BOOLAND_UPDATED'):
        return
    try:
        new = urllib.request.urlopen(urllib.request.Request(SELF_URL + '?t=' + str(int(time.time())), headers={'User-Agent': UA}), timeout=20).read()
        me = os.path.abspath(__file__)
        cur = open(me, 'rb').read()
        if new.replace(b'\r\n', b'\n') == cur.replace(b'\r\n', b'\n') or len(new) < 20000:
            return
        compile(new, me, 'exec')                # 깨진 파일이면 바꾸지 않음
        open(me + '.bak', 'wb').write(cur)
        open(me, 'wb').write(new)
        log('수집기를 최신 버전으로 바꿨습니다 → 다시 시작')
        os.environ['BOOLAND_UPDATED'] = '1'
        os.execv(sys.executable, [sys.executable, me] + sys.argv[1:])
    except Exception as e:  # noqa: BLE001
        log(f'(최신 버전 확인 건너뜀: {e})')


def main():
    if '--set-token' in sys.argv:
        sys.exit(0 if set_token() else 1)
    self_update()
    if not take_lock():
        log('다른 수집 창이 이미 돌고 있어서 이번 실행은 건너뜁니다 (동시에 돌면 법원이 IP를 막습니다)')
        return
    local_only = '--local' in sys.argv
    conf = load_conf()
    if not local_only and not conf.get('github_token'):
        log('설정.json 에 github_token 이 없습니다 → 설치.bat 을 먼저 실행해 주세요. (이번엔 수집만 합니다)')
        local_only = True
    t0 = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)
    repick = '--repick' in sys.argv
    auto_mark = os.path.join(HERE, 'last_auto.txt')
    if '--auto' in sys.argv:            # 자동 실행(PC 켤 때·매일 13:20): 하루 한 번만
        try:                            # 하루 세 번(4시간 넘게 간격) — 임차인 현황은 법원이 한 번에 300건쯤에서 막아서 나눠 받음
            last_t = float(open(auto_mark).read().strip())
            if time.time() - last_t < 4 * 3600:
                log('최근 4시간 안에 자동 수집을 했습니다 — 이번엔 건너뜁니다')
                return
        except (OSError, ValueError):
            pass
        sys.argv.append('--photos')     # 기본은 사진·임차인 더 받기 — 목록이 묵었으면 아래에서 목록부터
    if repick and '--photos' not in sys.argv:
        sys.argv.append('--photos')        # 다시 고르기도 목록은 그대로
    if '--photos' in sys.argv and not repick:
        last = sorted(f for f in os.listdir(OUT_DIR) if re.match(r'^\d{8}\.json$', f))
        age = (datetime.now(KST).date() - datetime.strptime(last[-1][:8], '%Y%m%d').date()).days if last else 99
        partial = False
        if last and age >= 1:
            try:
                partial = bool(json.load(open(os.path.join(OUT_DIR, last[-1]), encoding='utf-8')).get('partial'))
            except (OSError, ValueError):
                pass
        if age >= LIST_EVERY or partial:   # 목록이 묵었거나, 지난번에 법원 차단으로 덜 받았으면 → 목록부터 다시
            log(f'마지막 목록이 {age}일 전({last[-1][:8] if last else "-"})이라 목록부터 새로 받습니다')
            sys.argv.remove('--photos')
    if '--photos' in sys.argv:          # 목록은 마지막 수집 결과 그대로, 사진만 더 받기
        last = sorted(f for f in os.listdir(OUT_DIR) if re.match(r'^\d{8}\.json$', f))
        if not last:
            raise RuntimeError('먼저 지금수집.bat 으로 목록을 한 번 수집해 주세요.')
        payload = json.load(open(os.path.join(OUT_DIR, last[-1]), encoding='utf-8'))
        items, today = payload['items'], payload['date']
    else:
        raw = fetch_all()
        items = build(raw)
        today = datetime.now(KST).strftime('%Y%m%d')
        payload = {'date': today, 'source': 'court', 'fetched_at': datetime.now(KST).isoformat(timespec='seconds'),
                   'count': len(items), 'items': items}
        if FETCH_PARTIAL:
            payload['partial'] = True
    fill_from_previous(payload, datetime.now(KST).strftime('%Y%m%d'))
    items = payload['items']
    out_path = os.path.join(OUT_DIR, f'{today}.json')

    def save_and_upload():
        have = mark_photos(items)
        with open(out_path, 'w', encoding='utf-8') as f:
            json.dump(payload, f, ensure_ascii=False, separators=(',', ':'))
        nogeo = sum(1 for r in items if r['lat'] is None)
        log(f'물건 {len(items)}건 정리 (위치 없음 {nogeo}건, 대표사진 {sum(1 for r in items if r.get("ph"))}건) → {out_path}')
        if not local_only:
            upload(conf, today, payload, have)

    if '--photos' not in sys.argv:
        save_and_upload()                       # 목록부터 바로 사이트에 반영
    if '--no-photos' not in sys.argv and not repick:
        try:
            collect_tenants(items)
            save_and_upload()                   # 임차인 현황 먼저 반영
        except Exception as e:  # noqa: BLE001
            log(f'임차인 현황 받기 중 오류({e})')
        if not local_only:
            try:
                collect_gongmae(conf)           # 공매 압류재산 임차인·등기 (온비드)
            except Exception as e:  # noqa: BLE001
                log(f'공매 임차인 확인 중 오류({e})')
        ensure_daily_task()
    if '--no-photos' not in sys.argv:
        before = len(os.listdir(PHOTO_DIR)) if os.path.isdir(PHOTO_DIR) else 0
        try:
            collect_photos(items, repick=repick)
        except Exception as e:  # noqa: BLE001
            log(f'대표사진 받기 중 오류({e})')
        after = len(os.listdir(PHOTO_DIR)) if os.path.isdir(PHOTO_DIR) else 0
        if after != before or '--photos' in sys.argv:   # (다시 고르기는 파일 수가 그대로라 --photos 로 항상 올림)
            save_and_upload()                   # 새로 받은 사진 반영
    if '--auto' in sys.argv:
        open(auto_mark, 'w').write(str(time.time()))
    log(f'끝 ({int(time.time() - t0)}초)')


if __name__ == '__main__':
    try:
        main()
    except Exception as e:  # noqa: BLE001
        log(f'오류: {e}')
        sys.exit(1)
