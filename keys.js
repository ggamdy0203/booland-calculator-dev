/* ══════════════════════════════════════════════════════════════
   부랜드 인증키 한곳 관리 (BOOKEYS)
   · 키마다 예전부터 쓰던 저장 이름(별칭)이 여러 개라서, 한 곳에 넣으면 나머지에도 똑같이 넣어 줌
     → 기존 화면 코드(실거래가·추천물건 글·공시가 등)를 건드리지 않고도 같은 키를 씀
   · 키는 이 브라우저(localStorage)에만 저장. 「다른 PC와 동기화」를 켜면 로그인 계정(Firestore)에도 저장
   ══════════════════════════════════════════════════════════════ */
(function () {
  const DEFS = [
    { id: 'datago', aliases: ['re_api_key', 'dataGoApiKey'], decode: true },
    { id: 'kakao',  aliases: ['kakaoApiKey', 're_kakao_key'], def: '665c3a3b10292afb05411a6cd25599da' },
    { id: 'vworld', aliases: ['vworldApiKey'], def: '6B1FB0CA-A5B8-434F-AFD2-709AFD6ACA02', dead: /^68E62C9C-/ },
    { id: 'claude', aliases: ['bl_ai_key'] },
    { id: 'github', aliases: ['bl_gh_token'] },
  ];
  const META = 'booland_key_meta';   // { id: { exp:'YYYY-MM-DD', savedAt } }
  const SYNC = 'booland_key_sync';   // 'Y' = 계정 동기화 켬
  const ls = {
    get(k) { try { return localStorage.getItem(k) || ''; } catch (_) { return ''; } },
    set(k, v) { try { v ? localStorage.setItem(k, v) : localStorage.removeItem(k); } catch (_) {} },
  };
  const byId = id => DEFS.find(d => d.id === id);
  const clean = (d, v) => {
    v = String(v || '').replace(/[\s​﻿]+/g, '').replace(/^["'`]+|["'`]+$/g, '');
    if (d && d.decode && /%[0-9A-Fa-f]{2}/.test(v)) { try { v = decodeURIComponent(v); } catch (_) {} }
    if (d && d.dead && d.dead.test(v)) v = '';
    return v;
  };
  // 사용자가 직접 넣은 값 (기본 키 제외)
  function own(id) {
    const d = byId(id); if (!d) return '';
    for (const a of d.aliases) { const v = clean(d, ls.get(a)); if (v) return v; }
    return '';
  }
  function get(id) { const d = byId(id); return own(id) || (d && d.def) || ''; }
  function set(id, v) {
    const d = byId(id); if (!d) return;
    v = clean(d, v);
    d.aliases.forEach(a => ls.set(a, v));
    const m = meta(); m[id] = Object.assign({}, m[id], { savedAt: Date.now() }); ls.set(META, JSON.stringify(m));
    BOOKEYS.pushCloud && BOOKEYS.pushCloud();
  }
  function meta() { try { return JSON.parse(ls.get(META) || '{}') || {}; } catch (_) { return {}; } }
  function setExp(id, exp) { const m = meta(); m[id] = Object.assign({}, m[id], { exp: exp || '' }); ls.set(META, JSON.stringify(m)); BOOKEYS.pushCloud && BOOKEYS.pushCloud(); }
  // 별칭끼리 맞추기: 값이 있는 첫 별칭 기준으로 나머지 채움 (만료된 키는 지움)
  function syncAliases() {
    DEFS.forEach(d => {
      const v = own(d.id);
      d.aliases.forEach(a => { const cur = ls.get(a); if (v ? cur !== v : (cur && d.dead && d.dead.test(cur))) ls.set(a, v); });
    });
  }
  syncAliases();
  // 다른 탭(iframe)에서 별칭 하나를 바꾸면 나머지 별칭도 같이 바꿈
  window.addEventListener('storage', e => {
    if (!e.key) return;
    const d = DEFS.find(x => x.aliases.includes(e.key)); if (!d) return;
    const v = clean(d, e.newValue || '');
    d.aliases.forEach(a => { if (a !== e.key && ls.get(a) !== v) ls.set(a, v); });
    BOOKEYS.pushCloud && BOOKEYS.pushCloud();
  });
  // 계정 동기화용 묶음
  function bundle() { const o = { meta: meta(), ai_model: ls.get('bl_ai_model'), author: ls.get('bl_author'), srv: ls.get('bl_srv') }; DEFS.forEach(d => { o[d.id] = own(d.id); }); return o; }
  function applyBundle(o) {
    if (!o) return;
    DEFS.forEach(d => { if (o[d.id] && !own(d.id)) d.aliases.forEach(a => ls.set(a, clean(d, o[d.id]))); });
    if (o.meta) { const m = meta(); Object.keys(o.meta).forEach(k => { m[k] = Object.assign({}, o.meta[k], m[k]); }); ls.set(META, JSON.stringify(m)); }
    [['ai_model', 'bl_ai_model'], ['author', 'bl_author'], ['srv', 'bl_srv']].forEach(([k, a]) => { if (o[k] && !ls.get(a)) ls.set(a, o[k]); });
  }
  window.BOOKEYS = {
    DEFS, get, own, set, meta, setExp, syncAliases, bundle, applyBundle,
    syncOn: () => ls.get(SYNC) === 'Y',
    setSync: on => ls.set(SYNC, on ? 'Y' : ''),
    pushCloud: null,   // index.html에서 로그인 상태일 때 채움
  };
})();
