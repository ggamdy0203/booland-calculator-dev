// ─────────────────────────────────────────────────────────────
//  경매·공매 물건 탭 공통 기능 (gyeongmae.html / gongmae.html 에서 불러 씀)
//   · ⭐ 관심물건 (부모 화면 index.html 의 booFav 사용 — 로그인하면 계정에 저장)
//   · 카카오 로드뷰 (새 창)
//   · 📈 실거래가 (국토교통부 실거래가 API — 「실거래가 조회」 탭에 저장한 공공데이터 인증키 사용)
//  각 페이지는 favSnap(r), sendToCalc(id, extra) 를 정의해 둬야 함
// ─────────────────────────────────────────────────────────────
(function () {
  const css = `
  .favb { position:absolute; top:8px; right:10px; width:30px; height:30px; border-radius:50%; border:1px solid #e5e7eb; background:white; font-size:16px; line-height:1; cursor:pointer; color:#9ca3af; display:flex; align-items:center; justify-content:center; z-index:1; }
  .favb:hover { border-color:#f59e0b; color:#f59e0b; }
  .favb.on { color:#f59e0b; border-color:#fcd34d; background:#fffbeb; }
  .card { position:relative; }
  .card .fmemo { margin-top:3px; font-size:11.5px; color:#92400e; background:#fffbeb; border-radius:5px; padding:2px 7px; display:inline-block; max-width:100%; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
  .tools { display:flex; gap:4px; margin-top:4px; flex-wrap:wrap; }
  .tools button { padding:2px 8px; border-radius:5px; border:1px solid #d0d7e4; background:white; font-size:11px; font-weight:700; color:#374151; cursor:pointer; }
  .tools button:hover { border-color:#1a56db; color:#1a56db; }
  .bmodal { position:fixed; inset:0; background:rgba(15,23,42,.45); z-index:6000; display:flex; align-items:center; justify-content:center; padding:16px; }
  .bmodal .box { background:white; border-radius:12px; width:min(460px,100%); padding:18px; box-shadow:0 20px 50px rgba(0,0,0,.25); }
  .bmodal h3 { margin:0 0 4px; font-size:16px; }
  .bmodal .sub { color:#6b7280; font-size:12px; margin-bottom:10px; }
  .bmodal textarea { width:100%; min-height:120px; border:1.5px solid #d0d7e4; border-radius:8px; padding:9px; font-family:inherit; font-size:13px; resize:vertical; box-sizing:border-box; }
  .bmodal .row { display:flex; gap:6px; margin-top:12px; }
  .bmodal .row button { padding:8px 14px; border-radius:7px; border:1px solid #d0d7e4; background:white; font-weight:700; cursor:pointer; font-size:13px; }
  .bmodal .row .pri { background:#f59e0b; border-color:#f59e0b; color:white; flex:1; }
  .bmodal .row .del { color:#b91c1c; }
  .rp { position:fixed; top:0; right:0; bottom:0; width:min(560px,100%); background:white; z-index:5500; box-shadow:-10px 0 30px rgba(0,0,0,.15); display:flex; flex-direction:column; font-size:12.5px; }
  .rp .hd { padding:12px 14px; border-bottom:1px solid #e5e7eb; display:flex; gap:8px; align-items:flex-start; }
  .rp .hd b { font-size:15px; }
  .rp .hd .x { margin-left:auto; border:none; background:#f1f5f9; border-radius:6px; width:30px; height:30px; cursor:pointer; font-size:16px; }
  .rp .bd { flex:1; overflow:auto; padding:12px 14px; }
  .rp .sum { display:grid; grid-template-columns:repeat(3,1fr); gap:8px; margin-bottom:10px; }
  .rp .sum div { background:#f8fafc; border-radius:8px; padding:8px; }
  .rp .sum small { color:#6b7280; display:block; font-size:11px; }
  .rp .sum b { font-size:14px; }
  .rp table { width:100%; border-collapse:collapse; }
  .rp th, .rp td { padding:5px 6px; border-bottom:1px solid #f1f5f9; text-align:right; white-space:nowrap; }
  .rp th:first-child, .rp td:first-child, .rp td.l { text-align:left; }
  .rp th { background:#f8fafc; position:sticky; top:0; font-size:11.5px; }
  .rp tr.same td { background:#eff6ff; }
  .rp table.rpt td { padding:7px 6px; font-size:12.5px; }
  .rp table.rpt tr.ym td { border-top:1px solid #e5e7eb; }
  .rp .sum small:last-child { margin-top:2px; }
  .rp .tabs2 button[disabled] { opacity:.4; cursor:default; }
  .rp .tabs2 { margin:4px 0 8px; }
  .rp .ft { padding:10px 14px; border-top:1px solid #e5e7eb; display:flex; gap:6px; flex-wrap:wrap; align-items:center; }
  .rp .ft button { padding:7px 12px; border-radius:7px; border:1px solid #d0d7e4; background:white; font-weight:700; cursor:pointer; }
  .rp .ft .pri { background:#1a56db; border-color:#1a56db; color:white; }
  .rp .msg { padding:30px 10px; text-align:center; color:#6b7280; line-height:1.7; }
  .rp .tabs2 { display:flex; gap:4px; margin:6px 0; }
  .rp .tabs2 button { padding:4px 10px; white-space:nowrap; border-radius:14px; border:1px solid #d0d7e4; background:white; font-size:12px; font-weight:700; cursor:pointer; }
  .pop { width:300px !important; }
  .pop-short .pop .ph2 { float:right; width:112px; height:84px; margin:0 0 6px 8px; }
  .pop-short .pop .kg { clear:both; gap:4px; }
  .pop-short .pop .kg > div { padding:4px 8px; }
  .pop-short .pop .kg b { font-size:14px; }
  .pop-short .pop .cs2 { font-size:15px; }
  .pop-short .leaflet-popup-content { margin:10px 12px; }
  .pop .ph2 { width:100%; height:150px; object-fit:cover; border-radius:8px; margin-bottom:8px; background:#f1f5f9; display:block; }
  .pop .bg { display:flex; flex-wrap:wrap; gap:4px; align-items:center; margin-bottom:3px; }
  .pop .bg .u { color:#1d4ed8; font-weight:800; font-size:13px; margin-right:2px; }
  .pop .bg span.b { font-size:10.5px; font-weight:700; padding:0 6px; border-radius:5px; border:1px solid; line-height:17px; }
  .pop .cs2 { font-size:17px; font-weight:800; color:#111827; letter-spacing:-.3px; line-height:1.3; }
  .pop .ad2 { color:#4b5563; font-size:12px; margin:2px 0 8px; line-height:1.45; }
  .pop .kg { display:grid; grid-template-columns:1fr 1fr; gap:6px; margin-bottom:6px; }
  .pop .kg > div { background:#f8fafc; border-radius:8px; padding:7px 9px; line-height:1.3; }
  .pop .kg small { display:block; color:#6b7280; font-size:10.5px; font-weight:600; }
  .pop .kg b { display:block; font-size:15px; color:#111827; margin-top:1px; }
  .pop .kg i { font-style:normal; color:#9ca3af; font-size:10.5px; }
  .pop .kg .mn { background:#eff6ff; } .pop .kg .mn b { color:#1d4ed8; }
  .pop .rbar { height:7px; background:#e5e7eb; border-radius:4px; overflow:hidden; margin:6px 0 2px; }
  .pop .rbar div { height:100%; border-radius:4px; }
  .pop .mini { color:#6b7280; font-size:11.5px; display:flex; justify-content:space-between; gap:8px; margin-top:2px; }
  .pop .mini b { color:#374151; font-weight:600; text-align:right; }
  .rp .tabs2 button.on { background:#1a56db; color:white; border-color:#1a56db; }`;
  const st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
})();

const BOO = {
  // 지도 팝업이 지도 높이보다 길면 아래가 잘림 → 열 때마다 지도 높이에 맞추고(넘치면 팝업 안에서 스크롤), 팝업 전체가 보이게 지도를 옮김
  fitPopups(map) {
    map.on('popupopen', e => {
      const p = e.popup, h = map.getSize().y;
      const el = p.getElement && p.getElement();
      if (el) el.classList.toggle('pop-short', h < 760);          // 지도가 낮으면 사진을 작게
      p.options.maxHeight = Math.max(240, h - 40);
      p.options.autoPanPaddingTopLeft = L.point(10, 10);
      p.options.autoPanPaddingBottomRight = L.point(10, 10);
      p.update();
      if (p._adjustPan) setTimeout(() => map.hasLayer(p) && p._adjustPan(), 50);   // 크기를 맞춘 뒤 다시 한 번 화면 안으로
    });
  },
  // 1.21억 / 9,800만
  ok: v => { if (v == null || v === '') return '-'; v = +v; if (v >= 1e8) { const e = v / 1e8; return (e >= 10 ? e.toFixed(1) : e.toFixed(2)).replace(/\.?0+$/, '') + '억'; } return Math.round(v / 1e4).toLocaleString('ko-KR') + '만'; },
  rtColor: rt => rt == null ? '#6b7280' : rt <= 50 ? '#dc2626' : rt <= 70 ? '#d97706' : '#1d4ed8',
  dday: d => { if (!d) return ''; const t = new Date(); t.setHours(0,0,0,0); const n = Math.round((new Date(d.slice(0,10) + 'T00:00:00') - t) / 864e5); return n < 0 ? '' : n === 0 ? '<span style="color:#dc2626;font-weight:800">오늘</span>' : `<span style="color:${n <= 3 ? '#dc2626' : '#475569'};font-weight:800">D-${n}</span>`; },
  pyeong: v => (v / 3.3058).toFixed(v / 3.3058 >= 100 ? 0 : 1),
  esc: s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])),
  won: v => (v == null || v === '') ? '-' : Number(v).toLocaleString('ko-KR'),
  eok: v => v == null ? '-' : v >= 1e8 ? `${(v / 1e8).toFixed(v >= 1e9 ? 1 : 2).replace(/\.?0+$/, '')}억` : `${Math.round(v / 1e4).toLocaleString('ko-KR')}만`,
};

// ── ⭐ 관심물건 ──────────────────────────────────────────────
BOO.fav = (() => { try { return window.parent !== window && window.parent.booFav ? window.parent.booFav : null; } catch { return null; } })();
BOO.favKey = r => `${typeof PAGE_KIND !== 'undefined' ? PAGE_KIND : 'x'}:${r.id}`;
BOO.favBtn = r => BOO.fav
  ? `<button class="favb ${BOO.fav.has(BOO.favKey(r)) ? 'on' : ''}" data-fav="${BOO.esc(r.id)}" title="관심물건 (메모)">${BOO.fav.has(BOO.favKey(r)) ? '★' : '☆'}</button>` : '';
BOO.favMemo = r => {
  const f = BOO.fav && BOO.fav.get(BOO.favKey(r));
  return f && f.memo ? `<div class="fmemo" title="${BOO.esc(f.memo)}">📝 ${BOO.esc(f.memo.split('\n')[0])}</div>` : '';
};
BOO.openFav = r => {
  if (!BOO.fav) { toast('부랜드 계산기 안에서 열었을 때만 관심물건을 쓸 수 있습니다'); return; }
  const k = BOO.favKey(r), f = BOO.fav.get(k);
  const m = document.createElement('div');
  m.className = 'bmodal';
  m.innerHTML = `<div class="box">
    <h3>${f ? '⭐ 관심물건 메모' : '☆ 관심물건에 추가'}</h3>
    <div class="sub">${BOO.esc(favSnap(r).title)} · ${BOO.esc(r.nm)}</div>
    <textarea placeholder="메모 (권리관계, 현장조사, 입찰가 생각 등) — 수익률 분석 메모와 연결됩니다">${BOO.esc(f ? f.memo : '')}</textarea>
    <div class="row">
      ${f ? '<button class="del">관심 해제</button>' : ''}
      <button class="cancel">취소</button>
      <button class="pri">${f ? '메모 저장' : '⭐ 저장'}</button>
    </div></div>`;
  document.body.appendChild(m);
  const ta = m.querySelector('textarea'); ta.focus();
  const close = () => m.remove();
  m.addEventListener('click', e => { if (e.target === m) close(); });
  m.querySelector('.cancel').onclick = close;
  m.querySelector('.pri').onclick = () => { BOO.fav.add(favSnap(r), ta.value.trim()); close(); toast(f ? '메모를 저장했습니다' : '⭐ 관심물건에 저장했습니다 (상단 「⭐ 관심물건」 탭)'); };
  if (f) m.querySelector('.del').onclick = () => { BOO.fav.remove(k); close(); toast('관심물건에서 뺐습니다'); };
};
if (BOO.fav) BOO.fav.subscribe(() => {
  // 다른 화면에서 바뀌면 별표·메모만 다시 그림
  if (typeof renderTable === 'function') { const y = document.querySelector('.list')?.scrollTop; renderTable(); if (y != null) document.querySelector('.list').scrollTop = y; }
});
let favOnly = false;
BOO.favFilter = r => !favOnly || (BOO.fav && BOO.fav.has(BOO.favKey(r)));

// ── 로드뷰 (카카오맵 새 창) ─────────────────────────────────
BOO.roadview = (lat, lon) => window.open(`https://map.kakao.com/link/roadview/${lat},${lon}`, '_blank', 'noopener');
BOO.tools = r => `<div class="tools">
    ${r.lat != null ? `<button data-act="rv" data-id="${BOO.esc(r.id)}" title="카카오맵 로드뷰 (새 창)">🛣 로드뷰</button>` : ''}
    ${BOO.rpType(r) ? `<button data-act="rp" data-id="${BOO.esc(r.id)}" title="국토교통부 실거래가 (매매·전월세)">📈 실거래가</button>` : ''}
    ${typeof window.sendToReco === 'function' ? `<button data-act="reco" data-id="${BOO.esc(r.id)}" title="카페·프리미엄콘텐츠용 추천물건 글 만들기">📝 추천글</button>` : ''}
  </div>`;

// ── 📈 실거래가 ─────────────────────────────────────────────
const RP_EP = {
  apt:   ['https://apis.data.go.kr/1613000/RTMSDataSvcAptTrade/getRTMSDataSvcAptTrade', 'https://apis.data.go.kr/1613000/RTMSDataSvcAptRent/getRTMSDataSvcAptRent', '아파트'],
  offi:  ['https://apis.data.go.kr/1613000/RTMSDataSvcOffiTrade/getRTMSDataSvcOffiTrade', 'https://apis.data.go.kr/1613000/RTMSDataSvcOffiRent/getRTMSDataSvcOffiRent', '오피스텔'],
  villa: ['https://apis.data.go.kr/1613000/RTMSDataSvcRHTrade/getRTMSDataSvcRHTrade', 'https://apis.data.go.kr/1613000/RTMSDataSvcRHRent/getRTMSDataSvcRHRent', '연립·다세대'],
  sh:    ['https://apis.data.go.kr/1613000/RTMSDataSvcSHTrade/getRTMSDataSvcSHTrade', 'https://apis.data.go.kr/1613000/RTMSDataSvcSHRent/getRTMSDataSvcSHRent', '단독·다가구'],
};
BOO.rpType = r => {
  const u = `${r.u3 || ''}`;
  if (/아파트|주상복합/.test(u)) return 'apt';
  if (/오피스텔/.test(u)) return 'offi';
  if (/다세대|연립|빌라|도시형/.test(u)) return 'villa';
  if (/단독|다가구|다중|상가주택/.test(u)) return 'sh';
  return null;
};
const _rpCache = new Map();
async function _rpFetch(ep, lawd, ym, key) {
  const ck = `${ep}|${lawd}|${ym}`;
  if (_rpCache.has(ck)) return _rpCache.get(ck);
  const p = (async () => {
    let all = [], page = 1, total = 0;
    do {
      const qs = new URLSearchParams({ serviceKey:key, LAWD_CD:lawd, DEAL_YMD:ym, pageNo:page, numOfRows:1000, _type:'json' });
      const res = await fetch(`${ep}?${qs}`);
      const txt = await res.text();
      const fail = () => { const e = new Error(/SERVICE_KEY|인증|등록/.test(txt) ? 'KEY' : 'API'); e.detail = (txt.match(/(errMsg|returnAuthMsg|resultMsg)\"?\s*[:>]\s*\"?([^\"<,}]+)/g) || []).join(' / ') || txt.slice(0, 120); e.status = res.status; return e; };
      let d; try { d = JSON.parse(txt); } catch { throw fail(); }
      const body = d?.response?.body;
      if (!body) throw fail();
      total = +body.totalCount || 0;
      let items = body.items; items = Array.isArray(items) ? items : (items?.item ?? []);
      if (!Array.isArray(items)) items = items ? [items] : [];
      all = all.concat(items);
      page++;
    } while (all.length < total && page < 10);
    return all;
  })();
  _rpCache.set(ck, p);
  p.catch(() => _rpCache.delete(ck));
  return p;
}
async function _kakaoAddr(nm) {
  const KEY = '665c3a3b10292afb05411a6cd25599da';
  const tries = [];
  const m = nm.match(/^(.*?\s산?\d+(?:-\d+)?)(?=[\s,(]|$)/);
  if (m) tries.push(m[1]);
  tries.push(nm.replace(/\s*\(.*$/, ''));
  for (const q of tries) {
    try {
      const d = await fetch('https://dapi.kakao.com/v2/local/search/address.json?size=1&query=' + encodeURIComponent(q),
        { headers:{ Authorization:`KakaoAK ${KEY}` } }).then(r => r.json());
      const doc = d.documents?.[0];
      if (doc && doc.address) return doc;
    } catch {}
  }
  return null;
}
const _num = s => { const n = parseInt(String(s ?? '').replace(/[^0-9]/g, ''), 10); return isNaN(n) ? null : n; };
BOO.openRealPrice = async (r, months = 12) => {
  const type = BOO.rpType(r);
  if (!type) return;
  document.querySelector('.rp')?.remove();
  const p = document.createElement('div');
  p.className = 'rp';
  p.innerHTML = `<div class="hd"><div><b>📈 실거래가 · ${BOO.esc(RP_EP[type][2])}</b><div style="color:#6b7280;margin-top:2px">${BOO.esc(r.nm)}</div>
    <div style="margin-top:2px">${r.ba ? `전용(건물) ${r.ba}㎡ · ` : ''}최저가 <b style="font-size:12.5px;color:#1d4ed8">${BOO.won(r.mn)}</b>원</div></div>
    <button class="x" title="닫기">✕</button></div><div class="bd"><div class="msg">불러오는 중...</div></div><div class="ft"></div>`;
  document.body.appendChild(p);
  p.querySelector('.x').onclick = () => p.remove();
  const bd = p.querySelector('.bd'), ft = p.querySelector('.ft');
  let key = ''; try { key = (localStorage.getItem('re_api_key') || '').trim(); } catch {}
  if (/%[0-9A-Fa-f]{2}/.test(key)) { try { key = decodeURIComponent(key); } catch {} }   // Encoding 키를 넣었어도 그대로 쓸 수 있게
  if (!key) {
    bd.innerHTML = `<div class="msg">실거래가를 보려면 공공데이터포털 인증키가 필요합니다.<br>「🏠 실거래가 조회」 탭에 저장한 키를 같이 씁니다.<br><br>
      <input id="rpKey" type="text" placeholder="공공데이터포털 일반 인증키 (Decoding)" style="width:100%;padding:8px;border:1.5px solid #d0d7e4;border-radius:6px"><br><br>
      <button class="pri" id="rpKeySave" style="padding:8px 14px;border-radius:7px;border:none;background:#1a56db;color:white;font-weight:700;cursor:pointer">저장하고 조회</button>
      <div style="font-size:11.5px;margin-top:8px">국토교통부 아파트·오피스텔·연립다세대·단독다가구 매매/전월세 실거래가 API 활용신청이 되어 있어야 합니다.</div></div>`;
    bd.querySelector('#rpKeySave').onclick = () => { const v = bd.querySelector('#rpKey').value.trim(); if (!v) return; try { localStorage.setItem('re_api_key', v); } catch {} BOO.openRealPrice(r, months); };
    return;
  }
  const loc = await _kakaoAddr(r.nm || '');
  if (!loc) { bd.innerHTML = '<div class="msg">주소를 찾지 못해 실거래가를 조회할 수 없습니다.</div>'; return; }
  const a = loc.address;
  const lawd = (a.b_code || '').slice(0, 5);
  const dong = a.region_3depth_name;
  const jibun = a.main_address_no ? `${a.main_address_no}${a.sub_address_no && a.sub_address_no !== '0' ? '-' + a.sub_address_no : ''}` : '';
  const bname = loc.road_address?.building_name || '';
  const now = new Date();
  const yms = []; for (let i = 0; i < months; i++) { const d = new Date(now.getFullYear(), now.getMonth() - i, 1); yms.push(`${d.getFullYear()}${String(d.getMonth() + 1).padStart(2, '0')}`); }
  bd.innerHTML = `<div class="msg">${BOO.esc(a.region_2depth_name)} ${BOO.esc(dong)} 최근 ${months}개월 실거래 불러오는 중... (0/${yms.length * 2})</div>`;
  let done = 0;
  const tick = () => { const el = bd.querySelector('.msg'); if (el) el.textContent = el.textContent.replace(/\(\d+\//, `(${++done}/`); };
  let sale = [], rent = [];
  try {
    const run = async (ep, ym) => { const x = await _rpFetch(ep, lawd, ym, key); tick(); return x.map(o => ({ ...o, _ym: ym })); };
    const res = await Promise.all(yms.flatMap(ym => [run(RP_EP[type][0], ym).then(x => sale.push(...x)), run(RP_EP[type][1], ym).then(x => rent.push(...x))]));
    void res;
  } catch (e) {
    const det = `<div style="margin-top:10px;font-size:11px;color:#9ca3af">서버 응답: ${BOO.esc(e.detail || e.message)}${e.status ? ` (HTTP ${e.status})` : ''}</div>`;
    bd.innerHTML = e.message === 'KEY'
      ? `<div class="msg"><b>공공데이터포털이 이 인증키를 아직 인정하지 않습니다.</b><br><br>
          · 오늘 활용신청을 했다면 서버에 반영되기까지 <b>최대 1~2시간</b> 걸립니다. 잠시 뒤 다시 눌러 주세요.<br>
          · 「국토교통부_${BOO.esc(RP_EP[type][2])} 매매/전월세 실거래가 자료」가 승인됐는지 확인해 주세요.<br>
          · 키는 <b>일반 인증키</b>여야 합니다 (Encoding·Decoding 어느 쪽이든 됨).<br><br>
          <button class="rk" style="padding:6px 12px;border-radius:6px;border:1px solid #d0d7e4;background:white;cursor:pointer">인증키 다시 넣기</button>${det}</div>`
      : `<div class="msg">실거래가를 불러오지 못했습니다. 잠시 뒤 다시 시도해 주세요.${det}</div>`;
    bd.querySelector('.rk')?.addEventListener('click', () => { try { localStorage.removeItem('re_api_key'); } catch {} BOO.openRealPrice(r, months); });
    return;
  }
  const norm = (o, kind) => {
    const mon = _num(o.monthlyRent) || 0;
    return {
      kind: kind === 'sale' ? '매매' : (mon ? '월세' : '전세'),
      nm: (o.aptNm || o.offiNm || o.mhouseNm || '').toString().trim(),
      bd: (o.aptDong || '').toString().trim(),
      dong: (o.umdNm || '').toString().trim(),
      jb: (o.jibun || '').toString().trim(),
      ar: parseFloat(o.excluUseAr || o.totalFloorAr || 0) || 0,
      fl: (o.floor || '').toString().trim(),
      y: +o.dealYear, m: +o.dealMonth, dd: +o.dealDay,
      d: `${o.dealYear}${String(o.dealMonth).padStart(2, '0')}${String(o.dealDay).padStart(2, '0')}`,
      price: kind === 'sale' ? (_num(o.dealAmount) != null ? _num(o.dealAmount) * 1e4 : null) : null,
      dep: kind === 'rent' ? (_num(o.deposit) != null ? _num(o.deposit) * 1e4 : null) : null,
      mon,
      renew: /갱신/.test(String(o.contractType || '')),
      cancel: kind === 'sale' && !!(o.cdealType && String(o.cdealType).trim()),
    };
  };
  const ALLROWS = [...sale.map(o => norm(o, 'sale')), ...rent.map(o => norm(o, 'rent'))]
    .filter(x => x.dong === dong && !x.cancel && x.ar > 0);
  const sameBld = x => (jibun && x.jb === jibun) || (bname && x.nm && (bname.replace(/아파트$/, '').includes(x.nm.replace(/아파트$/, '')) || x.nm.includes(bname.replace(/아파트$/, ''))));
  const PY = 3.3058;
  const objAr = type === 'sh' ? null : (r.ba || null);       // 물건 면적 (지분이면 지분 면적)
  const objPy = objAr ? objAr / PY : null;
  const hasBld = ALLROWS.some(sameBld);
  const st = { scope: hasBld ? 'bld' : 'dong', area: 'all', kind: 'all' };
  // 면적 그룹: 물건 면적과 가까운 그룹을 처음에 골라 줌
  const areaKey = ar => String(Math.round(ar));
  const KO = v => {           // 4억 2,000 / 9,500
    if (v == null) return '-';
    const man = Math.round(v / 1e4), e = Math.floor(man / 1e4), rest = man % 1e4;
    return e ? `${e}억${rest ? ' ' + rest.toLocaleString('ko-KR') : ''}` : rest.toLocaleString('ko-KR');
  };
  const scopeRows = () => ALLROWS.filter(x => st.scope === 'dong' || sameBld(x));
  const areaGroups = () => {
    const m = new Map();
    scopeRows().forEach(x => { const k = areaKey(x.ar); m.set(k, (m.get(k) || 0) + 1); });
    return [...m.entries()].sort((a, b) => +a[0] - +b[0]);
  };
  const pickNearArea = () => {
    if (!objAr) return 'all';
    const g = areaGroups().filter(([k]) => Math.abs(+k - objAr) <= Math.max(3, objAr * 0.1));
    return g.length ? g.sort((a, b) => Math.abs(+a[0] - objAr) - Math.abs(+b[0] - objAr))[0][0] : 'all';
  };
  st.area = pickNearArea();
  const avg = a => a.length ? a.reduce((s, v) => s + v, 0) / a.length : null;
  const chip = (on, label, data) => `<button class="${on ? 'on' : ''}" ${data}>${label}</button>`;
  const color = { 매매:'#1d4ed8', 전세:'#ea580c', 월세:'#16a34a' };

  function chart(rows, minPy) {
    const pts = rows.filter(x => x.kind !== '월세').map(x => ({ t: Date.UTC(x.y, x.m - 1, x.dd), v: (x.kind === '매매' ? x.price : x.dep) / (x.ar / PY) / 1e4, k: x.kind })).filter(p => p.v > 0);
    if (pts.length < 2) return '';
    const W = 520, H = 150, L = 46, R = 8, T = 10, B = 22;
    const t0 = Math.min(...pts.map(p => p.t)), t1 = Math.max(...pts.map(p => p.t)) || t0 + 1;
    const vs = pts.map(p => p.v).concat(minPy ? [minPy] : []);
    let v0 = Math.min(...vs), v1 = Math.max(...vs); const pad = (v1 - v0) * 0.12 || v1 * 0.1; v0 = Math.max(0, v0 - pad); v1 += pad;
    const X = t => L + (t - t0) / ((t1 - t0) || 1) * (W - L - R), Y = v => T + (1 - (v - v0) / ((v1 - v0) || 1)) * (H - T - B);
    const ticks = [0, .5, 1].map(f => v0 + (v1 - v0) * f);
    const fmtT = t => { const d = new Date(t); return `${String(d.getUTCFullYear()).slice(2)}.${String(d.getUTCMonth() + 1).padStart(2, '0')}`; };
    return `<svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto;display:block;margin:4px 0 2px">
      ${ticks.map(v => `<line x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}" stroke="#eef2f7"/><text x="${L - 5}" y="${Y(v) + 3}" font-size="9.5" text-anchor="end" fill="#9ca3af">${Math.round(v).toLocaleString('ko-KR')}</text>`).join('')}
      <text x="${L}" y="${H - 6}" font-size="9.5" fill="#9ca3af">${fmtT(t0)}</text><text x="${W - R}" y="${H - 6}" font-size="9.5" text-anchor="end" fill="#9ca3af">${fmtT(t1)}</text>
      ${minPy ? `<line x1="${L}" x2="${W - R}" y1="${Y(minPy)}" y2="${Y(minPy)}" stroke="#dc2626" stroke-dasharray="4 3"/><text x="${W - R}" y="${Y(minPy) - 4}" font-size="10" text-anchor="end" fill="#dc2626" font-weight="700">이 물건 최저가 ${Math.round(minPy).toLocaleString('ko-KR')}만/평</text>` : ''}
      ${pts.map(p => `<circle cx="${X(p.t).toFixed(1)}" cy="${Y(p.v).toFixed(1)}" r="3.6" fill="${color[p.k]}" fill-opacity=".75"/>`).join('')}
    </svg>
    <div style="font-size:10.5px;color:#6b7280;margin-bottom:6px"><span style="color:${color.매매}">●</span> 매매 <span style="color:${color.전세};margin-left:6px">●</span> 전세 · 세로축 = 평당가(만원) — 면적이 달라도 비교할 수 있게 평당으로 맞춤</div>`;
  }

  const draw = () => {
    const sRows = scopeRows();
    const aRows = sRows.filter(x => st.area === 'all' || areaKey(x.ar) === st.area);
    const sales = aRows.filter(x => x.kind === '매매'), jeon = aRows.filter(x => x.kind === '전세'), wol = aRows.filter(x => x.kind === '월세');
    const salePy = avg(sales.map(x => x.price / (x.ar / PY))), jeonPy = avg(jeon.map(x => x.dep / (x.ar / PY)));
    const saleAvg = avg(sales.map(x => x.price)), jeonAvg = avg(jeon.map(x => x.dep));
    const est = salePy && objPy ? salePy * objPy : null, estJ = jeonPy && objPy ? jeonPy * objPy : null;
    const minPy = objPy && r.mn ? r.mn / objPy / 1e4 : null;
    const ratio = est && r.mn ? Math.round(r.mn * 100 / est) : null;
    const list = aRows.filter(x => st.kind === 'all' || x.kind === st.kind).sort((a, b) => b.d.localeCompare(a.d));
    const bldCnt = ALLROWS.filter(sameBld).length;
    let prevYm = '';
    bd.innerHTML = `
      <div class="tabs2">
        ${chip(st.scope === 'bld', `같은 건물 ${bldCnt}건`, `data-scope="bld" ${bldCnt ? '' : 'disabled'}`)}
        ${chip(st.scope === 'dong', `${BOO.esc(dong)} 전체 ${ALLROWS.length}건`, 'data-scope="dong"')}
        <span style="margin-left:auto;color:#6b7280;font-size:11.5px;align-self:center">${bname && st.scope === 'bld' ? BOO.esc(bname) + ' · ' : ''}최근 ${months}개월</span>
      </div>
      <div class="tabs2" style="flex-wrap:wrap">
        ${chip(st.area === 'all', '전체 면적', 'data-area="all"')}
        ${areaGroups().slice(0, 14).map(([k, n]) => chip(st.area === k, `${k}㎡ <small style="opacity:.7">${Math.round(+k / PY)}평 · ${n}</small>${objAr && Math.abs(+k - objAr) <= Math.max(3, objAr * .1) ? ' ◀' : ''}`, `data-area="${k}"`)).join('')}
      </div>
      <div class="sum" style="grid-template-columns:repeat(4,1fr)">
        <div><small>매매 평균 (${sales.length}건)</small><b style="color:${color.매매}">${saleAvg ? KO(saleAvg) : '-'}</b><small>${salePy ? `평당 ${Math.round(salePy / 1e4).toLocaleString('ko-KR')}만` : ''}</small></div>
        <div><small>전세 평균 (${jeon.length}건)</small><b style="color:${color.전세}">${jeonAvg ? KO(jeonAvg) : '-'}</b><small>${jeonPy && salePy ? `전세가율 ${Math.round(jeonPy * 100 / salePy)}%` : jeonPy ? `평당 ${Math.round(jeonPy / 1e4).toLocaleString('ko-KR')}만` : ''}</small></div>
        <div style="background:#eff6ff"><small>이 물건 추정 시세</small><b>${est ? KO(est) : '-'}</b><small>${objAr ? `${objAr}㎡(${objPy.toFixed(1)}평) × 평당가` : '면적 정보 없음'}</small></div>
        <div style="background:${ratio != null && ratio < 80 ? '#ecfdf5' : '#f8fafc'}"><small>최저가 ÷ 추정 시세</small><b style="color:${ratio != null && ratio < 80 ? '#059669' : '#111827'}">${ratio != null ? ratio + '%' : '-'}</b><small>최저가 ${KO(r.mn)}</small></div>
      </div>
      ${r.sh === 'Y' ? '<div style="color:#b91c1c;font-size:11.5px;margin:-4px 0 6px">⚠ 지분 물건 — 지분 면적 기준으로 환산한 값입니다</div>' : ''}
      ${chart(aRows, minPy)}
      <div class="tabs2">
        ${chip(st.kind === 'all', `전체 ${aRows.length}`, 'data-kind="all"')}
        ${chip(st.kind === '매매', `매매 ${sales.length}`, 'data-kind="매매"')}
        ${chip(st.kind === '전세', `전세 ${jeon.length}`, 'data-kind="전세"')}
        ${chip(st.kind === '월세', `월세 ${wol.length}`, 'data-kind="월세"')}
      </div>
      ${list.length ? `<table class="rpt"><thead><tr><th>계약</th><th>일</th><th>정보</th><th style="text-align:right">가격</th><th>면적</th><th>${type === 'apt' ? '동' : type === 'sh' ? '지번' : '건물'}</th><th>층</th></tr></thead><tbody>
        ${list.slice(0, 150).map(x => {
          const ym = `${String(x.y).slice(2)}.${String(x.m).padStart(2, '0')}`;
          const show = ym !== prevYm; prevYm = ym;
          const near = objAr && Math.abs(x.ar - objAr) <= Math.max(3, objAr * .1);
          const amt = x.kind === '매매' ? KO(x.price) : x.kind === '전세' ? KO(x.dep) : `${KO(x.dep)} /${x.mon}`;
          return `<tr class="${show ? 'ym' : ''}${near ? ' same' : ''}"><td><b>${show ? ym : ''}</b></td><td>${x.dd}</td><td>${x.renew ? '<b style="color:#111827">갱신</b>' : ''}</td>
            <td style="text-align:right"><span style="color:${color[x.kind]};font-size:11px;margin-right:4px">${x.kind}</span><b style="color:${color[x.kind]};font-size:13.5px">${amt}</b></td>
            <td>${x.ar}<small style="color:#9ca3af"> ${Math.round(x.ar / PY)}평</small></td>
            <td class="l">${BOO.esc(type === 'apt' ? (x.bd ? x.bd + '동' : (st.scope === 'dong' ? x.nm : '')) : type === 'sh' ? x.jb : x.nm)}</td><td>${BOO.esc(x.fl ? x.fl + '층' : '')}</td></tr>`;
        }).join('')}</tbody></table>
        <div style="color:#9ca3af;font-size:11px;margin-top:6px">파란 줄 = 이 물건과 면적이 비슷한 거래 · 출처: 국토교통부 실거래가 공개시스템 (해제된 거래 제외)</div>`
        : '<div class="msg">조건에 맞는 거래가 없습니다. 위에서 「전체 면적」이나 「동 전체」를 눌러 보세요.</div>'}`;
    bd.querySelectorAll('[data-scope]').forEach(b => b.onclick = () => { st.scope = b.dataset.scope; st.area = pickNearArea(); draw(); });
    bd.querySelectorAll('[data-area]').forEach(b => b.onclick = () => { st.area = b.dataset.area; draw(); });
    bd.querySelectorAll('[data-kind]').forEach(b => b.onclick = () => { st.kind = b.dataset.kind; draw(); });
    ft.querySelector('#rpCalc').disabled = !(est || estJ || saleAvg);
    ft.querySelector('#rpCalc').onclick = () => { sendToCalc(r.id, { salePrice: est ? Math.round(est / 1e4) * 1e4 : saleAvg, jeonse: estJ ? Math.round(estJ / 1e4) * 1e4 : jeonAvg }); p.remove(); };
  };
  ft.innerHTML = `
    ${months < 36 ? `<button id="rpMore">기간 늘리기 (${months === 12 ? 24 : 36}개월)</button>` : ''}
    <span style="flex:1"></span>
    <button class="pri" id="rpCalc" title="추정 시세를 매도가, 추정 전세가를 전세가 칸에 넣습니다">이 시세로 수익률 분석</button>`;
  ft.querySelector('#rpMore')?.addEventListener('click', () => BOO.openRealPrice(r, months === 12 ? 24 : 36));
  draw();
};

// 카드·팝업의 버튼 처리 (별표, 로드뷰, 실거래가) — 카드 선택보다 먼저 가로챔
document.addEventListener('click', e => {
  const b = e.target.closest('[data-fav],[data-act]');
  if (!b) return;
  e.stopPropagation(); e.preventDefault();
  const id = b.dataset.fav || b.dataset.id;
  const r = ALL.find(x => x.id === id);
  if (!r) return;
  if (b.dataset.fav) BOO.openFav(r);
  else if (b.dataset.act === 'rv') BOO.roadview(r.lat, r.lon);
  else if (b.dataset.act === 'rp') BOO.openRealPrice(r);
  else if (b.dataset.act === 'reco' && typeof window.sendToReco === 'function') window.sendToReco(r.id);
}, true);

// 관심물건 탭 → 「목록·지도에서 보기」
window.focusItem = id => {
  let r = ALL.find(x => x.id === id);
  if (!r) { toast('이 물건은 최신 자료에 없습니다 (매각·취하되었을 수 있음)'); return; }
  if (!VIEW.some(x => x.id === id)) { document.getElementById('resetBtn').click(); }
  setTimeout(() => selectRow(id), 300);
};
