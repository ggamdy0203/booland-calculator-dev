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
  .rp .ft { padding:10px 14px; border-top:1px solid #e5e7eb; display:flex; gap:6px; flex-wrap:wrap; align-items:center; }
  .rp .ft button { padding:7px 12px; border-radius:7px; border:1px solid #d0d7e4; background:white; font-weight:700; cursor:pointer; }
  .rp .ft .pri { background:#1a56db; border-color:#1a56db; color:white; }
  .rp .msg { padding:30px 10px; text-align:center; color:#6b7280; line-height:1.7; }
  .rp .tabs2 { display:flex; gap:4px; margin:6px 0; }
  .rp .tabs2 button { padding:4px 10px; border-radius:14px; border:1px solid #d0d7e4; background:white; font-size:12px; font-weight:700; cursor:pointer; }
  .rp .tabs2 button.on { background:#1a56db; color:white; border-color:#1a56db; }`;
  const st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
})();

const BOO = {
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
  const norm = o => ({
    nm: (o.aptNm || o.offiNm || o.mhouseNm || '').toString().trim(),
    dong: (o.umdNm || '').toString().trim(),
    jb: (o.jibun || '').toString().trim(),
    ar: parseFloat(o.excluUseAr || o.totalFloorAr || 0) || 0,
    fl: (o.floor || '').toString().trim(),
    d: `${o.dealYear}.${String(o.dealMonth).padStart(2, '0')}.${String(o.dealDay).padStart(2, '0')}`,
    price: _num(o.dealAmount) != null ? _num(o.dealAmount) * 1e4 : null,
    dep: _num(o.deposit) != null ? _num(o.deposit) * 1e4 : null,
    mon: _num(o.monthlyRent) || 0,
    cancel: !!(o.cdealType && String(o.cdealType).trim()),
  });
  const inDong = x => x.dong === dong;
  const sameBld = x => inDong(x) && ((jibun && x.jb === jibun) || (bname && x.nm && (bname.includes(x.nm) || x.nm.includes(bname))));
  const S = sale.map(norm).filter(x => inDong(x) && !x.cancel), R = rent.map(norm).filter(inDong);
  let scope = '같은 건물(지번)';
  let s1 = S.filter(sameBld), r1 = R.filter(sameBld);
  if (!s1.length && !r1.length) { scope = `같은 동(${dong}) 비슷한 면적`; s1 = S; r1 = R; }
  const area = r.ba && type !== 'sh' ? r.ba : null;
  const near = x => !area || Math.abs(x.ar - area) <= Math.max(3, area * 0.1);
  if (scope !== '같은 건물(지번)') { s1 = s1.filter(near); r1 = r1.filter(near); }
  const sNear = s1.filter(near), jNear = r1.filter(x => near(x) && !x.mon);
  const avg = a => a.length ? Math.round(a.reduce((s, v) => s + v, 0) / a.length) : null;
  const saleAvg = avg(sNear.map(x => x.price).filter(Boolean)), jeonseAvg = avg(jNear.map(x => x.dep).filter(Boolean));
  const sorted = (arr) => arr.sort((x, y) => y.d.localeCompare(x.d));
  const last = sorted([...sNear])[0];
  let view = 'sale';
  const draw = () => {
    const rows = view === 'sale' ? sorted([...s1]) : sorted([...r1]);
    bd.innerHTML = `
      <div style="color:#6b7280;margin-bottom:6px">기준: <b style="color:#111827">${BOO.esc(scope)}</b>${bname ? ` · ${BOO.esc(bname)}` : ''} · 최근 ${months}개월${area ? ` · 비교 면적 ${area}㎡ ±10%` : ''}</div>
      <div class="sum">
        <div><small>매매 평균 (${sNear.length}건)</small><b>${saleAvg ? BOO.eok(saleAvg) : '-'}</b></div>
        <div><small>전세 평균 (${jNear.length}건)</small><b>${jeonseAvg ? BOO.eok(jeonseAvg) : '-'}</b></div>
        <div><small>최저가 ÷ 매매 평균</small><b style="color:${saleAvg && r.mn / saleAvg < .8 ? '#059669' : '#111827'}">${saleAvg && r.mn ? Math.round(r.mn * 100 / saleAvg) + '%' : '-'}</b></div>
      </div>
      ${last ? `<div style="margin-bottom:6px">최근 거래: <b>${BOO.esc(last.d)}</b> ${last.fl ? BOO.esc(last.fl) + '층 ' : ''}${last.ar}㎡ <b>${BOO.eok(last.price)}</b></div>` : ''}
      <div class="tabs2"><button data-v="sale" class="${view === 'sale' ? 'on' : ''}">매매 ${s1.length}건</button><button data-v="rent" class="${view === 'rent' ? 'on' : ''}">전월세 ${r1.length}건</button></div>
      ${rows.length ? `<table><thead><tr><th>계약일</th><th>${type === 'sh' ? '지번' : '단지·건물'}</th><th>면적㎡</th><th>층</th><th>${view === 'sale' ? '거래금액' : '보증금 / 월세'}</th></tr></thead><tbody>
        ${rows.slice(0, 80).map(x => `<tr class="${near(x) ? 'same' : ''}"><td>${BOO.esc(x.d)}</td><td class="l">${BOO.esc(x.nm || x.jb)}</td><td>${x.ar}</td><td>${BOO.esc(x.fl)}</td>
          <td>${view === 'sale' ? BOO.eok(x.price) : `${BOO.eok(x.dep)}${x.mon ? ` / ${x.mon}만` : ' (전세)'}`}</td></tr>`).join('')}</tbody></table>
        <div style="color:#9ca3af;font-size:11px;margin-top:6px">파란 줄 = 비교 면적과 비슷한 거래 · 출처: 국토교통부 실거래가 공개시스템 (해제된 거래 제외)</div>`
        : '<div class="msg">이 기간에 거래가 없습니다.</div>'}`;
    bd.querySelectorAll('.tabs2 button').forEach(b => b.onclick = () => { view = b.dataset.v; draw(); });
  };
  draw();
  ft.innerHTML = `
    ${months < 36 ? `<button id="rpMore">기간 늘리기 (${months === 12 ? 24 : 36}개월)</button>` : ''}
    <span style="flex:1"></span>
    <button class="pri" id="rpCalc" ${saleAvg || jeonseAvg ? '' : 'disabled'}>이 시세로 수익률 분석</button>`;
  ft.querySelector('#rpMore')?.addEventListener('click', () => BOO.openRealPrice(r, months === 12 ? 24 : 36));
  ft.querySelector('#rpCalc').onclick = () => { sendToCalc(r.id, { salePrice: saleAvg, jeonse: jeonseAvg }); p.remove(); };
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
}, true);

// 관심물건 탭 → 「목록·지도에서 보기」
window.focusItem = id => {
  let r = ALL.find(x => x.id === id);
  if (!r) { toast('이 물건은 최신 자료에 없습니다 (매각·취하되었을 수 있음)'); return; }
  if (!VIEW.some(x => x.id === id)) { document.getElementById('resetBtn').click(); }
  setTimeout(() => selectRow(id), 300);
};
