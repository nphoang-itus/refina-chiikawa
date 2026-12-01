/* FinMirror prototype – UI, state and simulated runs. No backend: state lives in localStorage. */
(function () {
  const FM = window.FM, X = FM.engine, C = FM.COPY;
  const KEY = 'finmirror_proto_v3';
  let S = null;
  const UI = { quiz: null, lq: null, sheet: null, formErr: null, draft: null, prefill: null };

  /* ---------- helpers ---------- */
  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const uid = () => Math.random().toString(36).slice(2, 10);
  const vnd = (n) => Math.round(n).toLocaleString('vi-VN') + ' đ';
  const pct = (x) => Math.round(x * 100) + '%';
  const hm = (ts) => new Date(ts).toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' });
  const when = (ts) => new Date(ts).toLocaleString('vi-VN', { hour: '2-digit', minute: '2-digit', day: '2-digit', month: '2-digit' });
  const go = (h) => { if (location.hash === h) render(); else location.hash = h; };
  const user = () => S && S.session && S.users[S.session];
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) { /* storage unavailable */ } };
  const lesson = (id) => FM.LESSONS.find((l) => l.id === id);
  const TONE = { 'Confirmed': 'ok', 'Refuted': 'bad', 'Conflicting': 'warn', 'Not enough evidence': 'muted' };
  const VICON = { 'Confirmed': 'check', 'Refuted': 'x', 'Conflicting': 'alert', 'Not enough evidence': 'help' };
  const STATUS_TONE = { executed: 'ok', executed_after_hold: 'warn', held: 'warn', rejected: 'bad', failed: 'bad', cancelled: '', revised: '', checking: 'blue' };
  const LEVEL_DESC = { beginner: 'Câu ngắn, giải thích mọi thuật ngữ', basic: 'Dùng thuật ngữ phổ biến, gọn hơn', intermediate: 'Ngắn gọn, nêu số nguồn và ngày đăng' };

  const P = {
    home: '<path d="M3 10.5 12 3l9 7.5"/><path d="M5 9.5V20h14V9.5"/><path d="M10 20v-6h4v6"/>',
    shield: '<path d="M12 3 4 6v6c0 4.5 3.4 8.3 8 9 4.6-.7 8-4.5 8-9V6l-8-3z"/><path d="m9 12 2 2 4-4"/>',
    chart: '<path d="M3 3v18h18"/><path d="m7 15 4-4 3 3 5-6"/>',
    route: '<circle cx="6" cy="19" r="2"/><circle cx="18" cy="5" r="2"/><path d="M8 19h7a3.5 3.5 0 0 0 0-7H9a3.5 3.5 0 0 1 0-7h7"/>',
    user: '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 3.6-7 8-7s8 3 8 7"/>',
    back: '<path d="m15 18-6-6 6-6"/>', chev: '<path d="m9 18 6-6-6-6"/>',
    check: '<path d="M20 6 9 17l-5-5"/>', x: '<path d="M18 6 6 18M6 6l12 12"/>',
    alert: '<path d="M10.3 3.9 2.4 18a2 2 0 0 0 1.7 3h15.8a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><path d="M12 9v4M12 17h.01"/>',
    help: '<circle cx="12" cy="12" r="9"/><path d="M9.5 9a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .9-1 1.7M12 17h.01"/>',
    pause: '<circle cx="12" cy="12" r="9"/><path d="M10 9v6M14 9v6"/>',
    book: '<path d="M4 4.5A1.5 1.5 0 0 1 5.5 3H20v15H5.5A1.5 1.5 0 0 0 4 19.5z"/><path d="M4 19.5A1.5 1.5 0 0 0 5.5 21H20"/>',
    building: '<path d="M3 21h18M5 21V10M19 21V10M9 21v-7M15 21v-7"/><path d="M2 10 12 4l10 6Z"/>',
    news: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 8h10M7 12h10M7 16h6"/>',
    chat: '<path d="M21 12a8 8 0 0 1-11.5 7.2L4 20l1-4.6A8 8 0 1 1 21 12z"/>',
    search: '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
    msg: '<path d="M4 5h16v11H8l-4 4z"/><path d="M8 9h8M8 12h5"/>',
    text: '<path d="M4 18 8.5 6 13 18M5.7 14h5.6M15 18l3-8 3 8M16 16h4"/>',
    refresh: '<path d="M20 11a8 8 0 1 0-2.3 5.7"/><path d="M20 4v7h-7"/>',
    plus: '<path d="M12 5v14M5 12h14"/>', minus: '<path d="M5 12h14"/>',
    info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/>',
    bulb: '<path d="M9 18h6M10 21h4"/><path d="M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2.1h5c0-.9.4-1.6 1-2.1A6 6 0 0 0 12 3z"/>',
    logout: '<path d="M15 4h4v16h-4"/><path d="M10 17l5-5-5-5M15 12H3"/>',
    sliders: '<path d="M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12"/><circle cx="16" cy="6" r="2"/><circle cx="10" cy="12" r="2"/><circle cx="18" cy="18" r="2"/>',
    scale: '<path d="M12 3v18M7 21h10M5 7h14"/><path d="m5 7-3 6a3 3 0 0 0 6 0zM19 7l-3 6a3 3 0 0 0 6 0z"/>',
    clip: '<rect x="8" y="3" width="8" height="4" rx="1"/><path d="M8 5H6a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2h-2"/>',
    trash: '<path d="M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3"/>',
    lock: '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
    globe: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/>',
    db: '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/>',
  };
  const icon = (n, s) => `<svg width="${s || 20}" height="${s || 20}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${P[n]}</svg>`;

  /* ---------- state and seed ---------- */
  function baseUser(a) {
    return { username: a.username, role: a.role, consent: !a.fresh, levelDone: !a.fresh, level: a.fresh ? 'beginner' : 'basic',
      cash: FM.CAPITAL, positions: {}, verifs: [], orders: [], quiz: [], howSeen: !a.fresh };
  }
  function seedCache() {
    const now = Date.now();
    for (const s of Object.values(FM.SAMPLES)) S.cache['text:' + X.norm(s.text)] = { report: X.buildTextReport(s.text), checkedAt: now, pinned: true };
    S.cache['ticker:' + FM.SAMPLE_TICKER] = { report: X.buildTickerReport(FM.SAMPLE_TICKER), checkedAt: now, pinned: true };
  }
  const snap = (c, source) => ({ id: c.id, text: c.text, label: c.label, verdict: c.verdict, ticker: c.ticker, evidence: c.evidence, notes: c.notes, counts: c.counts, kbId: c.kbId, checked: c.checked, source });
  function applyFixture(u) {
    const t0 = Date.now() - 3 * 3600e3;
    const c1 = S.cache['text:' + X.norm(FM.SAMPLES.s1.text)], c2 = S.cache['ticker:ZMT'];
    u.verifs.push({ id: uid(), type: 'text', input: FM.SAMPLES.s1.text, status: 'done', createdAt: t0, report: c1.report, fromCache: true, pinned: true, checkedAt: c1.checkedAt, events: [] });
    u.verifs.push({ id: uid(), type: 'ticker', input: 'ZMT', ticker: 'ZMT', status: 'done', createdAt: t0 + 600e3, report: c2.report, fromCache: true, pinned: true, checkedAt: c2.checkedAt, events: [] });
    const facts = X.factsFromReport(c2.report);
    const earn = snap(facts.find((f) => f.kbId === 'zmt-earn'), 'Hồ sơ mã ZMT');
    const div = snap(facts.find((f) => f.kbId === 'zmt-div'), 'Hồ sơ mã ZMT');
    const A = { id: uid(), ticker: 'ZMT', side: 'buy', qty: 1200, picked: [earn], reasons: 'Giá chắc chắn tăng gấp đôi tháng sau.', createdAt: t0 + 1200e3, events: [] };
    A.mirror = X.mirror(u, A); A.price = X.uni('ZMT').price; A.wasHeld = true; A.decision = 'revise'; A.status = 'revised';
    u.orders.push(A);
    u.quiz.push({ lessonId: 'position-sizing', orderId: A.id, score: 3, at: t0 + 1500e3 });
    const B = { id: uid(), ticker: 'ZMT', side: 'buy', qty: 300, picked: [earn, div], reasons: '', revisedFrom: A.id, createdAt: t0 + 1800e3, events: [] };
    B.mirror = X.mirror(u, B); execute(u, B); B.status = 'executed';
    u.orders.push(B);
  }
  function buildUser(a) { const u = baseUser(a); if (a.role === 'judge') applyFixture(u); return u; }
  function freshState() {
    S = { v: 3, session: null, users: {}, cache: {}, ops: { ai: true }, usage: { runs: 0, hits: 0 } };
    seedCache();
    FM.ACCOUNTS.forEach((a) => { S.users[a.username] = buildUser(a); });
    save();
  }
  function load() {
    try { S = JSON.parse(localStorage.getItem(KEY)); } catch (e) { S = null; }
    if (!S || S.v !== 3) freshState();
    Object.values(S.users).forEach((u) => {
      u.verifs.filter((v) => v.status === 'running').forEach((v) => finishVerif(v, v.type === 'ticker' ? X.buildTickerReport(v.ticker) : X.buildTextReport(v.input)));
      u.orders.filter((o) => o.status === 'checking').forEach((o) => finishOrder(u, o, X.mirror(u, o)));
    });
    save();
  }

  /* ---------- simulated runs ---------- */
  const isCurrent = (id) => location.hash.includes(id);
  function play(events, onEvent, onDone) {
    events.forEach((e) => setTimeout(() => onEvent(e), e.t));
    setTimeout(onDone, (events.length ? Math.max(...events.map((e) => e.t)) : 0) + 500);
  }
  function planText(r) {
    const ev = [{ t: 250, step: 'fraud', stage: 'quick' }, { t: 600, step: 'decompose' }, { t: 1300, step: 'fraud', stage: 'final' }];
    let end = 1300;
    r.claims.forEach((c, i) => {
      if (c.label !== 'Fact' || c.skipped) return;
      const b = 800 + i * 400, pages = Math.min(6, c.checked.length);
      ev.push({ t: b + 300, cid: c.id, msg: 'Đang tìm kiếm nguồn…' });
      for (let p = 1; p <= pages; p += 2) ev.push({ t: b + 600 + p * 300, cid: c.id, msg: `Đang đọc ${c.checked[p - 1]} (${p}/${pages})` });
      ev.push({ t: b + 900 + pages * 300, cid: c.id, msg: 'Đang đối chiếu các nguồn…' });
      const t = b + 1600 + pages * 300;
      ev.push({ t, cid: c.id, msg: C.verdict[c.verdict], done: true });
      end = Math.max(end, t);
    });
    ev.push({ t: end + 500, step: 'report' });
    return ev;
  }
  function planTicker(r) {
    const ev = [];
    let end = 0;
    FM.QUESTIONS.forEach((q, i) => {
      const b = 300 + i * 450;
      ev.push({ t: b, cid: q.id, msg: 'Đang tìm kiếm…' }, { t: b + 700, cid: q.id, msg: 'Đang đọc 3/5 trang…' }, { t: b + 1400, cid: q.id, msg: 'Đang đối chiếu…' });
      const s = r.sections.find((x) => x.q === q.id);
      ev.push({ t: b + 2100, cid: q.id, msg: s ? C.sectionStatus[s.status] : `Đã kiểm chứng ${r.rumors.length} tin đồn`, done: true });
      end = b + 2100;
    });
    ev.push({ t: end + 400, step: 'report' });
    return ev;
  }
  function finishVerif(v, report) {
    v.report = report; v.status = 'done'; v.checkedAt = Date.now();
    const key = v.type === 'ticker' ? 'ticker:' + v.ticker : 'text:' + X.norm(v.input);
    const prev = S.cache[key];
    S.cache[key] = { report, checkedAt: v.checkedAt, pinned: !!(prev && prev.pinned) };
    v.pinned = !!(prev && prev.pinned);
  }
  function startCheck(type, input, fresh) {
    const u = user();
    const ticker = type === 'ticker' ? input.toUpperCase() : null;
    const v = { id: uid(), type, input: ticker || input, ticker, status: 'running', createdAt: Date.now(), events: [] };
    u.verifs.push(v);
    const c = S.cache[type === 'ticker' ? 'ticker:' + ticker : 'text:' + X.norm(input)];
    if (c && !fresh) {
      Object.assign(v, { report: c.report, status: 'done', fromCache: true, pinned: c.pinned, checkedAt: c.checkedAt });
      S.usage.hits++; save(); go('#/check/' + v.id); return;
    }
    if (!S.ops.ai) {
      v.status = 'busy';
      v.report = type === 'text' ? { type, input, fraud: X.fraudCheck(input, { quick: true }), claims: [] } : { type, ticker };
      save(); go('#/check/' + v.id); return;
    }
    S.usage.runs++;
    const report = type === 'ticker' ? X.buildTickerReport(ticker) : X.buildTextReport(input);
    if (type === 'text') v.fraud = X.fraudCheck(input, { quick: true });
    v.plan = report.type === 'text' ? report.claims.map((c) => ({ id: c.id, text: c.text, label: c.label, skipped: c.skipped, kind: c.kind })) : FM.QUESTIONS.map((q) => ({ id: q.id, text: q.vi }));
    save(); go('#/check/' + v.id);
    play(type === 'ticker' ? planTicker(report) : planText(report),
      (e) => { v.events.push(e); if (e.step === 'fraud' && e.stage === 'final') { v.fraud = report.fraud; v.fraudFinal = true; } save(); if (isCurrent(v.id)) render(); },
      () => { finishVerif(v, report); save(); if (isCurrent(v.id)) render(); });
  }

  /* ---------- orders ---------- */
  function execute(u, o) {
    const price = X.uni(o.ticker).price, cost = o.qty * price;
    if (o.side === 'buy') {
      if (cost > u.cash) return 'Không đủ tiền mặt';
      u.cash -= cost;
      const p = u.positions[o.ticker] || { qty: 0, avg: 0 };
      p.avg = (p.avg * p.qty + cost) / (p.qty + o.qty); p.qty += o.qty; u.positions[o.ticker] = p;
    } else {
      const p = u.positions[o.ticker];
      if (!p || p.qty < o.qty) return 'Không đủ cổ phiếu để bán';
      p.qty -= o.qty; u.cash += cost; if (!p.qty) delete u.positions[o.ticker];
    }
    o.price = price; o.executedAt = Date.now();
    return null;
  }
  function finishOrder(u, o, m) {
    o.mirror = m; o.price = X.uni(o.ticker).price;
    if (m.held) { o.status = 'held'; o.wasHeld = true; return; }
    const err = execute(u, o);
    if (err) { o.status = 'rejected'; o.rejectReason = err; } else o.status = 'executed';
  }
  function userFacts(u, T) {
    const out = [], seen = new Set();
    u.verifs.filter((v) => v.status === 'done' && v.report).sort((a, b) => b.createdAt - a.createdAt).forEach((v) => {
      X.factsFromReport(v.report).filter((c) => c.ticker === T).forEach((c) => {
        if (seen.has(c.text)) return;
        seen.add(c.text);
        out.push(Object.assign(snap(c, v.type === 'ticker' ? 'Hồ sơ mã ' + T : 'Kiểm tra tin đồn'), { id: 'f' + out.length + '-' + (c.kbId || c.id) }));
      });
    });
    return out;
  }
  function placeOrder(f) {
    const u = user(), uu = X.uni(f.ticker);
    const qty = parseInt(f.qty, 10);
    const held = (u.positions[f.ticker] || { qty: 0 }).qty;
    const err =
      !uu ? 'Mã không có trong danh sách mô phỏng.' :
      !(qty > 0) || qty % FM.LOT ? 'Khối lượng phải là bội số của 100.' :
      f.side === 'buy' && qty * uu.price > u.cash ? 'Không đủ tiền mặt cho lệnh này.' :
      f.side === 'sell' && qty > held ? `Bạn chỉ đang có ${held} cổ phiếu ${f.ticker}.` :
      !f.picked.length && f.reasons.trim().length < 20 ? 'Hãy chọn ít nhất một dữ kiện đã kiểm tra, hoặc viết lý do (ít nhất 20 ký tự).' :
      u.orders.some((o) => o.status === 'checking') ? 'Bạn đang có một lệnh đang được kiểm tra. Vui lòng chờ.' : null;
    if (err) { UI.formErr = err; UI.draft = f; render(); window.scrollTo(0, document.body.scrollHeight); return; }
    UI.formErr = null; UI.draft = null;
    const facts = userFacts(u, f.ticker);
    const o = { id: uid(), ticker: f.ticker, side: f.side, qty, picked: f.picked.map((id) => facts.find((x) => x.id === id)).filter(Boolean), reasons: f.reasons.trim(),
      revisedFrom: f.revisedFrom || null, status: 'checking', createdAt: Date.now(), events: [] };
    u.orders.push(o);
    if (!S.ops.ai && o.reasons) { o.status = 'failed'; save(); go('#/order/' + o.id); return; }
    const m = X.mirror(u, o);
    save(); go('#/order/' + o.id);
    if (!o.reasons) { finishOrder(u, o, m); save(); render(); return; }
    const fresh = m.claims.filter((c) => !c.picked);
    const ev = [{ t: 400, msg: 'Đọc lý do và dữ kiện bạn chọn' }];
    fresh.forEach((c, i) => ev.push({ t: 900 + i * 700, msg: c.label === 'Fact' ? `"${c.text}" → ${C.verdict[c.verdict]}` : `"${c.text}" là ${C.label[c.label].toLowerCase()}` }));
    const t = 1200 + fresh.length * 700;
    ev.push({ t, msg: 'Tìm thiên kiến trong lý do' }, { t: t + 600, msg: 'Áp dụng quy tắc giữ lệnh' });
    play(ev, (e) => { o.events.push(e); save(); if (isCurrent(o.id)) render(); }, () => { finishOrder(u, o, m); save(); if (isCurrent(o.id)) render(); });
  }

  /* ---------- components ---------- */
  const disclaimer = () => `<p class="disclaimer">${esc(C.disclaimer)}</p>`;
  const vTag = (v) => `<span class="tag ${TONE[v]}">${icon(VICON[v], 14)}${esc(C.verdict[v])}</span>`;
  const lTag = (l) => `<span class="tag outline">${esc(C.label[l])}</span>`;
  const tkAvatar = (t) => `<span class="tk">${esc(t)}</span>`;
  const note = (t) => `<div class="note">${icon('info', 14)}<span>${esc(t)}</span></div>`;
  const levelBtn = () => `<button class="icon-btn" data-act="sheet-level" aria-label="Cách giải thích">${icon('text', 22)}</button>`;
  function srcItem(e) {
    const ic = { 1: 'building', 2: 'news', 3: 'chat' }[e.tier];
    return `<div class="src t${e.tier} ${e.stale ? 'stale' : ''}"><span class="ico t${e.tier}">${icon(ic, 16)}</span><div class="src-body">
      <div class="src-top"><b>${esc(C.tier[e.tier])}</b><span>${esc(e.domain)}</span><span>${X.fmtDate(new Date(e.published))}</span>
      <span class="tag ${e.stance === 'Supports' ? 'ok' : 'bad'}">${e.stance === 'Supports' ? 'Ủng hộ' : 'Bác bỏ'}</span>${e.stale ? '<span class="tag">Tin cũ</span>' : ''}</div>
      <div class="src-title">${esc(e.title)}</div><blockquote>${esc(e.excerpt)}</blockquote>
      ${e.tier === 3 ? '<div class="xs muted">Diễn đàn – MXH không được tính là bằng chứng.</div>' : e.stale ? '<div class="xs muted">Tin cũ chỉ dùng làm bối cảnh.</div>' : ''}
      <a class="xs" href="#" data-act="nolink">Mở bài viết</a></div></div>`;
  }
  function claimCard(c) {
    const isFact = c.label === 'Fact' && !c.skipped;
    const tone = isFact ? TONE[c.verdict] : 'muted';
    const ev = c.evidence || [];
    return `<article class="claim ${tone}"><div class="row wrap">${isFact ? vTag(c.verdict) : `<span class="tag">${icon('info', 14)}${c.skipped ? 'Chưa kiểm tra' : 'Không kiểm chứng'}</span>`}${lTag(c.label)}${c.picked ? `<span class="tag blue">Từ ${esc(c.source || 'báo cáo')}</span>` : ''}${c.kind === 'license' ? `<span class="tag blue">${icon('building', 14)}${esc(C.license.tag)}</span>` : ''}${c.rumor ? `<span class="tag">Lan truyền trên ${esc(c.found_at)}</span>` : ''}</div>
      <p class="claim-text">${esc(c.text)}</p><p class="claim-expl">${esc(X.explainClaim(c, user().level))}</p>
      ${c.kind === 'license' ? `<p class="xs muted">${esc(C.license.added)}</p>` : ''}${(c.notes || []).map(note).join('')}${c.unknownTicker ? note('Prototype chỉ có dữ liệu mẫu cho 5 mã hư cấu: ZMT, ZHD, ZKN, ZLV, ZQB.') : ''}
      ${isFact ? `<details class="more"><summary>${ev.length ? `Xem ${ev.length} nguồn` : 'Xem nơi đã tìm'} ${icon('chev', 14)}</summary>
        <div class="srcs">${ev.map(srcItem).join('')}<div class="checked">Đã tìm ở ${(c.checked || []).length} nguồn: ${(c.checked || []).map(esc).join(', ')}</div></div></details>` : ''}</article>`;
  }
  function fraudCard(f, prelim) {
    const tone = { none_found: 'ok', caution: 'warn', high_risk: 'bad' }[f.level];
    if (f.level === 'none_found' && prelim) return '';
    if (f.level === 'none_found') return `<div class="card row"><span class="ico ok">${icon('shield')}</span><div class="small t2">${esc(C.noFraud)}</div></div>`;
    const hl = (s) => esc(s.sentence.slice(0, s.start)) + '<mark>' + esc(s.matched) + '</mark>' + esc(s.sentence.slice(s.start + s.len));
    return `<div class="card"><div class="row between"><h3 class="sec-title">${f.signals.length} dấu hiệu lừa đảo</h3><span class="tag ${tone}">${f.level === 'high_risk' ? 'Rủi ro cao' : 'Cần cảnh giác'}</span></div>
      ${prelim ? '<p class="xs muted"><span class="tag blue">Kết quả sơ bộ</span> Từ khoá đã quét xong; phần kiểm tra đầy đủ đang chạy.</p>' : f.quick_check_only ? '<p class="xs muted">Kiểm tra nhanh bằng từ khoá.</p>' : ''}
      ${f.signals.map((s) => `<div class="signal"><span class="ico ${tone}">${icon('alert', 16)}</span><div><div class="b small">${esc(s.label)}</div><div class="q">"${hl(s)}"</div></div></div>`).join('')}
      <div class="stack" style="margin-top:6px">${f.advice.map((a) => `<div class="advice">${icon('bulb', 16)}<span>${esc(a)}</span></div>`).join('')}</div>
      <p class="xs muted" style="margin-top:8px">${esc(C.fraudFooter)}</p></div>`;
  }
  function nextChecksCard(list) {
    if (!list.length) return '';
    return `<div class="card"><h3 class="sec-title">${esc(C.nextChecks)}</h3><div class="stack" style="margin-top:8px">${list.map((n) => `<div class="row" style="align-items:flex-start"><span class="ico muted" style="width:28px;height:28px;border-radius:8px">${icon('search', 14)}</span><span class="small t2">${esc(n)}</span></div>`).join('')}</div></div>`;
  }
  function steps(list) {
    return `<div class="steps">${list.map((s) => `<div class="step ${s.state}"><span class="st">${s.state === 'done' ? icon('check', 14) : ''}</span><div><div class="t">${esc(s.t)}</div>${s.s ? `<div class="s">${esc(s.s)}</div>` : ''}</div></div>`).join('')}</div>`;
  }
  function progressPage(title, list, sub, mid) {
    return `<div class="card"><div class="prog"><div class="spinner"></div><h2 style="font-size:17px">${esc(title)}</h2><p class="small t2">${esc(sub)}</p></div></div>${mid || ''}<div class="card">${steps(list)}</div>`;
  }
  function emptyState(ic, text, cta) { return `<div class="empty"><div class="ico">${icon(ic, 26)}</div><div>${text}</div>${cta ? `<div style="margin-top:12px">${cta}</div>` : ''}</div>`; }
  const tabbar = (on) => `<nav class="tabbar">${[['home', 'home', 'Trang chủ'], ['verify', 'shield', 'Kiểm tra'], ['invest', 'chart', 'Đầu tư'], ['journey', 'route', 'Hành trình'], ['account', 'user', 'Tài khoản']]
    .map(([p, i, t]) => `<a href="#/${p}" class="${on === p ? 'on' : ''}">${icon(i, 22)}<span>${t}</span></a>`).join('')}</nav>`;

  function sheetHtml() {
    const s = UI.sheet;
    if (!s) return '';
    let inner = '';
    if (s.type === 'level') {
      const u = user();
      inner = `<h3>Cách giải thích</h3><p class="small muted">Chỉ thay đổi phần giải thích. Kết luận và nguồn giữ nguyên.</p>${FM.LEVELS.map((l) => `<button class="sheet-opt ${u.level === l.id ? 'on' : ''}" data-act="set-level" data-level="${l.id}"><div class="main"><div class="b">${esc(l.vi)}</div><div class="s">${LEVEL_DESC[l.id]}</div></div>${u.level === l.id ? icon('check') : ''}</button>`).join('')}`;
    } else if (s.type === 'confirm') {
      inner = `<h3>${esc(s.title)}</h3><p class="small t2">${esc(s.text)}</p><button class="btn ${s.danger ? 'danger' : 'primary'} full" data-act="${s.act}" data-id="${s.id || ''}" data-d="${s.d || ''}">${esc(s.ok)}</button><button class="btn ghost full" data-act="sheet-close">Quay lại</button>`;
    }
    return `<div class="sheet-backdrop" data-act="sheet-close"></div><div class="sheet" role="dialog"><div class="grab"></div>${inner}</div>`;
  }

  /* ---------- auth and onboarding ---------- */
  function vLogin() {
    return { noBar: true, body: `<div class="auth" style="margin:-12px -16px -24px"><div class="auth-brand"><span class="logo">${icon('shield', 30)}</span><h1>FinMirror</h1><p>Kiểm chứng thông tin trước khi đầu tư</p></div>
      <div class="card stack"><form data-form="login" class="stack"><div><label class="field-label" for="login-user">Email hoặc tên đăng nhập</label><input type="text" name="username" id="login-user" autocomplete="username" placeholder="Ví dụ: judge1" required></div>
      <div><label class="field-label">Mật khẩu</label><input type="password" name="password" value="prototype" autocomplete="current-password"></div><button class="btn primary full">Đăng nhập</button></form></div>
      <div class="card"><div class="b small">Tài khoản mẫu</div><p class="xs muted" style="margin:2px 0 10px">Bấm để điền. Mật khẩu bất kỳ.</p><div class="list" style="box-shadow:none;background:var(--gray-bg)">
      ${[['judge1', 'Giám khảo – có sẵn lịch sử kiểm tra và lệnh'], ['newuser', 'Người dùng mới – đi qua từ đầu'], ['admin', 'Quản trị – kill switch, usage']].map(([n, d]) => `<button class="li" data-act="pick-account" data-u="${n}"><span class="avatar" style="width:36px;height:36px;font-size:13px">${n[0].toUpperCase()}</span><div class="main"><div class="t">${n}</div><div class="s">${d}</div></div>${icon('chev', 18)}</button>`).join('')}
      </div><p class="xs muted" style="margin-top:8px">Cũng có judge2–judge5.</p></div></div>` };
  }
  function vConsent() {
    const items = [['msg', 'Nội dung bạn dán và lý do đặt lệnh', 'Chỉ gửi tới nhà cung cấp AI không dùng dữ liệu để huấn luyện.'], ['search', 'Câu truy vấn tìm kiếm', 'Gửi tới dịch vụ tìm kiếm để tìm nguồn.'], ['globe', 'Xử lý ngoài Việt Nam', 'Một số nhà cung cấp xử lý dữ liệu ở nước ngoài.'], ['db', 'Chúng tôi lưu', 'Email, level, lịch sử kiểm tra và lệnh mô phỏng.']];
    return { title: 'Quyền riêng tư', body: `<div class="hero blue"><div class="hero-top"><span class="hero-icon">${icon('lock')}</span><div><h2>Trước khi bắt đầu</h2><p>FinMirror cần gửi một số dữ liệu tới dịch vụ AI và tìm kiếm để kiểm chứng thông tin cho bạn.</p></div></div></div>
      <div class="card">${items.map(([i, t, s]) => `<div class="consent-item"><span class="ico">${icon(i, 18)}</span><div><div class="b small">${t}</div><div class="small t2">${s}</div></div></div>`).join('')}</div>${disclaimer()}`,
      action: `<button class="btn ghost" data-act="consent-no">Không đồng ý</button><button class="btn primary" data-act="consent-yes">Tôi đồng ý</button>` };
  }
  function vLevelQuiz() {
    if (!UI.lq) UI.lq = { idx: 0, answers: [] };
    const z = UI.lq, Q = FM.LEVEL_QUIZ;
    if (z.idx >= Q.length) {
      const score = z.answers.filter((a, i) => a === Q[i].a).length;
      const lvl = score <= 1 ? 'beginner' : score <= 3 ? 'basic' : 'intermediate';
      z.level = lvl;
      return { title: 'Kết quả', body: `<div class="card" style="text-align:center"><div class="prog"><span class="hero-icon" style="background:var(--blue-600);width:56px;height:56px;border-radius:18px">${icon('check', 28)}</span>
        <p class="small t2">Bạn trả lời đúng ${score}/5 câu</p><h2 style="font-size:22px">${esc(FM.LEVELS.find((l) => l.id === lvl).vi)}</h2><p class="small t2">${LEVEL_DESC[lvl]}. Bạn có thể đổi bất cứ lúc nào bằng nút ${icon('text', 16)} trên mỗi báo cáo.</p></div></div>`,
        action: `<button class="btn primary" data-act="lq-done">Bắt đầu dùng FinMirror</button>` };
    }
    const q = Q[z.idx], sel = z.answers[z.idx];
    return { title: 'Bạn hiểu về đầu tư đến đâu?', barRight: `<button class="text-btn" data-act="lq-skip">Bỏ qua</button>`,
      body: `<div class="card"><div class="qprog">${Q.map((_, i) => `<span class="${i <= z.idx ? 'on' : ''}"></span>`).join('')}</div><div class="xs muted">Câu ${z.idx + 1}/${Q.length}</div>
        <p class="b" style="margin-top:4px">${esc(q.q)}</p>${q.o.map((o, j) => `<button class="opt ${sel === j ? 'sel' : ''}" data-act="lq-pick" data-j="${j}">${esc(o)}</button>`).join('')}</div>
        <p class="xs muted" style="text-align:center">Dùng để chọn cách giải thích phù hợp, không ảnh hưởng kết quả kiểm tra.</p>`,
      action: `${z.idx ? '<button class="btn ghost" data-act="lq-prev">Quay lại</button>' : ''}<button class="btn primary" data-act="lq-next" ${sel == null ? 'disabled' : ''}>${z.idx === Q.length - 1 ? 'Xem kết quả' : 'Tiếp tục'}</button>` };
  }

  /* ---------- tabs ---------- */
  function vHome() {
    const u = user(), pv = X.portfolioValue(u);
    const recent = u.verifs.slice().sort((a, b) => b.createdAt - a.createdAt).slice(0, 3);
    const tiles = [['#/verify', 'msg', 'Kiểm tra tin đồn'], ['#/verify?mode=ticker', 'search', 'Tra cứu mã'], ['#/trade', 'chart', 'Lệnh mô phỏng'], ['#/lessons', 'book', 'Bài học']];
    const how = !u.howSeen ? `<div class="card"><div class="row between"><h3 class="sec-title">FinMirror hoạt động thế nào?</h3><button class="text-btn" data-act="how-close">Đã hiểu</button></div>
      <div class="steps3"><div><span><b>Dán tin đồn hoặc nhập mã</b>: AI tìm và đối chiếu nguồn giúp bạn.</span></div><div><span><b>Đặt lệnh bằng tiền ảo</b>, chọn dữ kiện đã kiểm tra làm lý do.</span></div><div><span><b>Decision Mirror</b> xem lại lý do; nếu thiếu nguồn, lệnh được giữ để bạn cân nhắc.</span></div></div></div>` : '';
    const samples = [['s1', FM.SAMPLES.s1], ['s3', FM.SAMPLES.s3]].map(([k, s]) => `<button class="sample" data-act="sample" data-k="${k}"><span class="tag dark">${esc(C.simulatedRumor)}</span><p>${esc(s.text)}</p><span class="go">Kiểm tra ngay ${icon('chev', 14)}</span></button>`).join('')
      + `<button class="sample" data-act="ticker" data-t="${FM.SAMPLE_TICKER}"><span class="row">${tkAvatar(FM.SAMPLE_TICKER)}<span><span class="b">${FM.SAMPLE_TICKER}</span><br><span class="xs muted">${esc(X.uni(FM.SAMPLE_TICKER).company)}</span></span></span><p>Xem công bố, kết quả kinh doanh, sự kiện, cảnh báo và tin đồn của mã này.</p><span class="go">Xem hồ sơ mã ${icon('chev', 14)}</span></button>`;
    return { tab: 'home', noBar: true, body: `<section class="home-hero"><div class="hh-top"><div class="brand"><span class="logo">${icon('shield', 18)}</span>FinMirror</div><button class="icon-btn light" data-act="sheet-level" aria-label="Cách giải thích">${icon('text', 20)}</button></div>
      <div class="hello">Xin chào, <b>${esc(u.username)}</b></div><div class="asset-card"><div class="s">Tài sản ảo của bạn</div><div class="v">${vnd(pv)}</div><div class="s">Tiền mặt ${vnd(u.cash)} · ${Object.keys(u.positions).length} mã đang giữ</div><a href="#/invest">Xem danh mục ${icon('chev', 14)}</a></div></section>
      <nav class="grid4">${tiles.map(([h, i, t]) => `<a href="${h}"><span class="gi">${icon(i, 22)}</span>${t}</a>`).join('')}</nav>${how}
      <div class="sec-head"><h2>Thử với tin mẫu</h2></div><div class="hscroll">${samples}</div>
      <div class="sec-head"><h2>Kiểm tra gần đây</h2>${recent.length ? '<a href="#/journey">Xem tất cả</a>' : ''}</div>
      ${recent.length ? `<div class="list">${recent.map(verifRow).join('')}</div>` : `<div class="card">${emptyState('msg', 'Bạn chưa kiểm tra gì. Thử một tin mẫu ở trên nhé.')}</div>`}` };
  }
  function verifRow(v) {
    const r = v.report;
    let tone = 'muted', sub = v.status === 'running' ? 'Đang kiểm tra…' : v.status === 'busy' ? 'Hệ thống bận' : '';
    if (v.status === 'done' && r.type === 'text') { tone = r.fraud.level === 'high_risk' ? 'bad' : r.fraud.level === 'caution' ? 'warn' : 'ok'; sub = X.FRAUD_TEXT[r.fraud.level].split('.')[0]; }
    if (v.status === 'done' && r.type === 'ticker') { tone = 'muted'; sub = `${r.found}/4 câu hỏi đã có nguồn`; }
    return `<a class="li" href="#/check/${v.id}">${v.type === 'ticker' ? tkAvatar(v.ticker) : `<span class="ico ${tone}">${icon('msg', 18)}</span>`}<div class="main"><div class="t">${v.type === 'ticker' ? 'Hồ sơ mã ' + esc(v.ticker) : esc(v.input)}</div><div class="s">${esc(sub)} · ${when(v.createdAt)}</div></div>${icon('chev', 18)}</a>`;
  }
  function vVerify(q) {
    const u = user(), mode = q.mode === 'ticker' ? 'ticker' : 'text';
    const recent = u.verifs.filter((v) => v.type === (mode === 'ticker' ? 'ticker' : 'text')).sort((a, b) => b.createdAt - a.createdAt).slice(0, 5);
    const seg = `<div class="seg"><a href="#/verify" class="${mode === 'text' ? 'on' : ''}">Tin đồn, lời mời</a><a href="#/verify?mode=ticker" class="${mode === 'ticker' ? 'on' : ''}">Mã cổ phiếu</a></div>`;
    if (mode === 'ticker') {
      return { tab: 'verify', title: 'Kiểm tra', body: `${seg}<form data-form="ticker" class="search">${icon('search', 18)}<input type="text" name="ticker" id="tk-q" maxlength="3" placeholder="Nhập mã, ví dụ ZMT" autocomplete="off"></form>
        <div class="list" id="tk-list">${FM.UNIVERSE.map((t) => `<button class="li" data-act="ticker" data-t="${t.ticker}" data-s="${X.norm(t.ticker + ' ' + t.company)}">${tkAvatar(t.ticker)}<div class="main"><div class="t">${t.ticker} · ${esc(t.short)}</div><div class="s">${t.exchange} · ${vnd(t.price)}</div></div>${icon('chev', 18)}</button>`).join('')}
        <button class="li" id="tk-other" data-act="ticker" data-t="" hidden><span class="ico muted">${icon('search', 18)}</span><div class="main"><div class="t">Xem hồ sơ mã <span id="tk-other-t"></span></div><div class="s">Không có trong dữ liệu mẫu của prototype</div></div>${icon('chev', 18)}</button></div>
        ${recent.length ? `<div class="sec-head"><h2>Mã đã xem</h2></div><div class="list">${recent.map(verifRow).join('')}</div>` : ''}` };
    }
    const pre = UI.prefill || ''; UI.prefill = null;
    return { tab: 'verify', title: 'Kiểm tra', body: `${seg}<div class="card"><form data-form="rumor" id="rumor-form"><label class="field-label" for="rumor">Dán tin nhắn, tin đồn hoặc lời mời đầu tư</label>
      <textarea name="text" id="rumor" rows="7" maxlength="3000" placeholder="Ví dụ: Cổ phiếu X sắp được mua lại, vào nhóm kín để nhận tín hiệu…">${esc(pre)}</textarea>
      <div class="ta-foot"><span class="xs muted" id="rumor-count">${pre.length}/3000</span><span class="row"><button type="button" class="btn sm" data-act="paste">${icon('clip', 16)}Dán</button><button type="button" class="btn sm ghost" data-act="clear-text">Xoá</button></span></div></form></div>
      <div class="sec-head"><h2>Thử nhanh</h2></div><div class="chiprow">${Object.entries(FM.SAMPLES).map(([k, s]) => `<button class="chip" data-act="fill-sample" data-k="${k}">${esc(s.label)}</button>`).join('')}${FM.TRY_TEXTS.map((t, i) => `<button class="chip" data-act="try" data-i="${i}">${esc(t.length > 34 ? t.slice(0, 34) + '…' : t)}</button>`).join('')}</div>
      ${recent.length ? `<div class="sec-head"><h2>Đã kiểm tra</h2></div><div class="list">${recent.map(verifRow).join('')}</div>` : ''}`,
      action: `<button class="btn primary" form="rumor-form" id="rumor-go" ${pre.length >= 20 ? '' : 'disabled'}>${icon('shield', 18)}Kiểm tra ngay</button>` };
  }
  function vInvest() {
    const u = user(), pv = X.portfolioValue(u);
    const pos = Object.entries(u.positions);
    const orders = u.orders.slice().sort((a, b) => b.createdAt - a.createdAt);
    return { tab: 'invest', title: 'Đầu tư mô phỏng', body: `<div class="hero blue"><div class="xs t2">Tổng tài sản ảo</div><div style="font-size:26px;font-weight:800">${vnd(pv)}</div>
      <div class="metrics"><div class="metric"><div class="k">Tiền mặt</div><div class="v">${vnd(u.cash)}</div></div><div class="metric"><div class="k">Cổ phiếu</div><div class="v">${vnd(pv - u.cash)}</div></div></div>
      <a class="btn primary full" href="#/trade">${icon('plus', 18)}Đặt lệnh mô phỏng</a></div>
      <div class="sec-head"><h2>Danh mục</h2></div>${pos.length ? `<div class="list">${pos.map(([t, p]) => { const val = p.qty * X.uni(t).price; return `<a class="li" href="#/trade?ticker=${t}">${tkAvatar(t)}<div class="main"><div class="t">${t} · ${p.qty.toLocaleString('vi-VN')} cp</div><div class="s">${vnd(X.uni(t).price)} · ${esc(C.priceLabel)}</div><div class="bar"><div style="width:${pct(val / pv)}"></div></div></div><div style="text-align:right"><div class="b small">${vnd(val)}</div><div class="xs muted">${pct(val / pv)}</div></div></a>`; }).join('')}</div>`
        : `<div class="card">${emptyState('chart', 'Bạn chưa có cổ phiếu nào.')}</div>`}
      <div class="sec-head"><h2>Lệnh của bạn</h2></div>${orders.length ? `<div class="list">${orders.map(orderRow).join('')}</div>` : `<div class="card">${emptyState('chart', 'Chưa có lệnh nào.')}</div>`}
      <p class="xs muted" style="text-align:center">${esc(C.priceLabel)} · phí, thuế và T+ được bỏ qua.</p>` };
  }
  const orderRow = (o) => `<a class="li" href="#/order/${o.id}">${tkAvatar(o.ticker)}<div class="main"><div class="t">${o.side === 'buy' ? 'Mua' : 'Bán'} ${o.qty.toLocaleString('vi-VN')} ${o.ticker}</div><div class="s">${when(o.createdAt)}${o.mirror ? ` · lý do có nguồn ${pct(o.mirror.evidence_share)}` : ''}</div></div><span class="tag ${STATUS_TONE[o.status]}">${esc(C.orderStatus[o.status])}</span></a>`;
  const DECIDED = ['executed', 'executed_after_hold', 'revised', 'cancelled'];
  function vJourney() {
    const u = user();
    const checks = u.verifs.length;
    const adjusted = u.orders.filter((o) => o.wasHeld && ['revised', 'cancelled'].includes(o.status)).length;
    const dec = u.orders.filter((o) => DECIDED.includes(o.status)).sort((a, b) => a.createdAt - b.createdAt);
    const k = Math.min(3, Math.floor(dec.length / 2));
    const avg = (arr) => arr.reduce((s, o) => s + o.mirror.evidence_share, 0) / arr.length;
    const share = k ? `${pct(avg(dec.slice(0, k)))} → ${pct(avg(dec.slice(-k)))}` : '–';
    const ev = [
      ...u.verifs.map((v) => ({ at: v.createdAt, html: verifRow(v) })),
      ...u.orders.map((o) => ({ at: o.createdAt, html: orderRow(o) })),
      ...u.quiz.map((a) => ({ at: a.at, html: `<a class="li" href="#/lesson/${a.lessonId}"><span class="ico">${icon('book', 18)}</span><div class="main"><div class="t">${esc(lesson(a.lessonId).title)}</div><div class="s">Bài học · ${hm(a.at)}</div></div><span class="tag ${a.score >= 2 ? 'ok' : 'warn'}">${a.score}/3</span></a>` })),
    ].sort((a, b) => b.at - a.at).slice(0, 50);
    const dayKey = (ts) => { const d = new Date(ts), t = new Date(); const diff = Math.floor((new Date(t.toDateString()) - new Date(d.toDateString())) / 864e5); return diff === 0 ? 'Hôm nay' : diff === 1 ? 'Hôm qua' : d.toLocaleDateString('vi-VN'); };
    let groups = '', cur = null, buf = [];
    const flush = () => { if (buf.length) groups += `<div class="day">${cur}</div><div class="list">${buf.join('')}</div>`; buf = []; };
    ev.forEach((e) => { const dk = dayKey(e.at); if (dk !== cur) { flush(); cur = dk; } buf.push(e.html); });
    flush();
    return { tab: 'journey', title: 'Hành trình', body: `<div class="stats"><div class="stat"><div class="v">${checks}</div><div class="k">Lần kiểm tra</div></div><div class="stat"><div class="v">${adjusted}</div><div class="k">Lệnh điều chỉnh sau khi bị giữ</div></div><div class="stat"><div class="v sm">${share}</div><div class="k">Tỉ lệ lý do có nguồn</div></div></div>${knowledgeGaps(u)}
      ${u.orders.length >= 2 ? `<a class="card row" href="#/compare" style="color:inherit"><span class="ico">${icon('scale', 20)}</span><div style="flex:1"><div class="b small">So sánh hai quyết định</div><div class="xs muted">Xem lệnh bị giữ và lệnh đã sửa cạnh nhau</div></div>${icon('chev', 18)}</a>` : ''}
      ${ev.length ? groups : `<div class="card">${emptyState('route', 'Bạn chưa có hoạt động nào.', '<a class="btn primary" href="#/verify">Kiểm tra tin đầu tiên</a>')}</div>`}` };
  }
  function vAccount() {
    const u = user();
    const canReset = ['judge', 'tester', 'demo'].includes(u.role);
    const row = (act, ic, t, s, tone) => `<button class="li" data-act="${act}"><span class="ico ${tone || ''}">${icon(ic, 18)}</span><div class="main"><div class="t">${t}</div>${s ? `<div class="s">${s}</div>` : ''}</div>${icon('chev', 18)}</button>`;
    return { tab: 'account', title: 'Tài khoản', body: `<div class="card profile"><span class="avatar">${esc(u.username[0].toUpperCase())}</span><div><div class="b">${esc(u.username)}</div><div class="small muted">Vai trò: ${esc(u.role)}</div></div></div>
      <div class="list">${row('sheet-level', 'text', 'Cách giải thích', esc(FM.LEVELS.find((l) => l.id === u.level).vi))}<a class="li" href="#/lessons"><span class="ico">${icon('book', 18)}</span><div class="main"><div class="t">Bài học</div><div class="s">6 bài, mỗi bài 2 phút</div></div>${icon('chev', 18)}</a>
      ${u.role === 'admin' ? `<a class="li" href="#/admin"><span class="ico">${icon('sliders', 18)}</span><div class="main"><div class="t">Quản trị</div><div class="s">Kill switch, usage, benchmark</div></div>${icon('chev', 18)}</a>` : ''}</div>
      <div class="list">${canReset ? row('sheet-reset', 'refresh', 'Đặt lại tài khoản', 'Khôi phục dữ liệu mẫu ban đầu', 'warn') : ''}${row('sheet-wipe', 'trash', 'Xoá dữ liệu prototype', 'Đưa prototype về trạng thái ban đầu', 'bad')}${row('logout', 'logout', 'Đăng xuất', '', 'muted')}</div>
      <p class="xs muted" style="text-align:center;padding:0 8px">Prototype để hình dung sản phẩm. Mọi công ty, mã, trang web và bài viết đều là mô phỏng; không có AI hay tìm kiếm thật.</p>` };
  }

  /* ---------- detail pages ---------- */
  function vCheck(id) {
    const u = user(), v = u.verifs.find((x) => x.id === id);
    const back = v && v.type === 'ticker' ? '#/verify?mode=ticker' : '#/verify';
    if (!v) return { title: 'Kết quả', back: '#/home', body: `<div class="card">${emptyState('help', 'Không tìm thấy kết quả.')}</div>` };
    const title = v.type === 'ticker' ? `Hồ sơ mã ${v.ticker}` : 'Kết quả kiểm tra';
    if (v.status === 'running') {
      let list;
      if (v.type === 'text') {
        const dec = v.events.some((e) => e.step === 'decompose'), fr = v.events.some((e) => e.step === 'fraud' && e.stage === 'final');
        list = [{ t: 'Tìm dấu hiệu lừa đảo', s: fr ? '' : 'Đã quét từ khoá, đang kiểm tra kỹ hơn', state: fr ? 'done' : 'run' }, { t: 'Tách các thông tin cần kiểm tra', state: dec ? 'done' : 'run' }];
        if (dec) v.plan.forEach((c) => {
          const last = v.events.filter((e) => e.cid === c.id).pop();
          if (c.label !== 'Fact' || c.skipped) list.push({ t: c.text, s: c.skipped ? 'Chưa kiểm tra (đạt giới hạn)' : `${C.label[c.label]} – không cần tìm nguồn`, state: 'done' });
          else list.push({ t: c.text, s: (c.kind === 'license' ? C.license.tag + ' · ' : '') + (last ? last.msg : 'Đang chờ…'), state: last && last.done ? 'done' : last ? 'run' : 'wait' });
        });
      } else {
        list = v.plan.map((q) => { const last = v.events.filter((e) => e.cid === q.id).pop(); return { t: q.text, s: last ? last.msg : 'Đang chờ…', state: last && last.done ? 'done' : last ? 'run' : 'wait' }; });
      }
      if (v.events.some((e) => e.step === 'report')) list.push({ t: 'Viết phần giải thích', state: 'run' });
      const mid = v.type === 'text' && v.fraud && v.events.some((e) => e.step === 'fraud') ? fraudCard(v.fraud, !v.fraudFinal) : '';
      return { title, back, body: progressPage('Đang kiểm tra nguồn', list, C.waiting + ' (Prototype: chỉ vài giây.)', mid), action: `<a class="btn" href="#/home">Về trang chủ</a>` };
    }
    if (v.status === 'busy') {
      return { title, back, body: `<div class="hero warn"><div class="hero-top"><span class="hero-icon">${icon('clock')}</span><div><h2>${esc(C.busy)}</h2><p>Phần kiểm tra lừa đảo bằng từ khoá vẫn có kết quả bên dưới.</p></div></div></div>${v.report && v.report.fraud ? fraudCard(v.report.fraud) : ''}`,
        action: `<button class="btn primary" data-act="retry" data-id="${v.id}">${icon('refresh', 18)}Thử lại</button>` };
    }
    const r = v.report, lvl = user().level;
    const meta = `<div class="meta-row"><span class="row">${r.sample ? `<span class="tag dark">${esc(C.simulatedRumor)}</span>` : ''}<span>Kiểm tra lúc ${when(v.checkedAt || v.createdAt)}</span></span>${v.fromCache || v.pinned ? `<button class="text-btn" data-act="recheck" data-id="${v.id}">${icon('refresh', 14)} Kiểm tra lại</button>` : ''}</div>`;
    if (r.type === 'ticker') return vTickerReport(v, r, meta);
    const facts = r.claims.filter((c) => c.label === 'Fact' && !c.skipped);
    const anyBad = facts.some((c) => c.verdict === 'Refuted');
    const tone = r.fraud.level === 'high_risk' || anyBad ? 'bad' : r.fraud.level === 'caution' || facts.some((c) => c.verdict !== 'Confirmed') ? 'warn' : facts.length ? 'ok' : 'muted';
    const headline = r.fraud.level === 'high_risk' ? 'Giống mô típ lừa đảo đầu tư' : anyBad ? 'Có thông tin bị nguồn chính thức bác bỏ' : tone === 'warn' ? 'Thông tin chưa được xác nhận đầy đủ' : tone === 'ok' ? 'Các dữ kiện đã có nguồn' : 'Không có dữ kiện để kiểm chứng';
    const kfTone = { Yes: 'ok', Partly: 'warn', No: 'bad', None: '' }[r.key_facts_sourced];
    const frTone = { none_found: 'ok', caution: 'warn', high_risk: 'bad' }[r.fraud.level];
    const hero = `<div class="hero ${tone}"><div class="hero-top"><span class="hero-icon">${icon(tone === 'ok' ? 'check' : tone === 'muted' ? 'info' : 'alert')}</span><div><h2>${headline}</h2><p>${esc(X.summaryText(r, lvl))}</p></div></div>
      <div class="metrics"><div class="metric"><div class="k">Dấu hiệu lừa đảo</div><div class="v ${frTone}">${{ none_found: 'Không thấy', caution: '1 dấu hiệu', high_risk: r.fraud.signals.length + ' dấu hiệu' }[r.fraud.level]}</div></div><div class="metric"><div class="k">Thông tin chính có nguồn?</div><div class="v ${kfTone}">${esc(r.key_facts_sourced === 'None' ? 'Không có' : C.keyFacts[r.key_facts_sourced])}</div></div></div></div>`;
    const actions = r.tickers.length ? `<a class="btn" href="#/verify">Kiểm tra tin khác</a><button class="btn primary" data-act="ticker" data-t="${r.tickers[0]}">Xem hồ sơ mã ${r.tickers[0]}</button>` : `<a class="btn primary" href="#/verify">Kiểm tra tin khác</a>`;
    return { title, back, barRight: levelBtn(), body: `${meta}${hero}
      <details class="card more"><summary>Nội dung đã dán ${icon('chev', 14)}</summary><blockquote style="margin-top:10px;white-space:pre-wrap">${esc(r.input)}</blockquote></details>
      ${fraudCard(r.fraud)}<div class="sec-head"><h2>Từng thông tin (${r.claims.length})</h2></div>
      ${r.claims.length ? r.claims.map(claimCard).join('') : `<div class="card">${emptyState('help', 'Không tìm thấy thông tin nào kiểm chứng được.')}</div>`}
      ${facts.length ? note(C.keyFactsNote) : ''}${nextChecksCard(r.next_checks)}${disclaimer()}`, action: actions };
  }
  function vTickerReport(v, r, meta) {
    const u = X.uni(r.ticker);
    const head = `<div class="card"><div class="tk-head">${tkAvatar(r.ticker)}<div style="flex:1;min-width:0"><div class="b">${r.ticker}${u ? ' · ' + esc(u.short) : ''}</div><div class="xs muted">${u ? `${u.exchange} · ${vnd(u.price)} · ${esc(C.priceLabel)}` : 'Không có trong dữ liệu mẫu của prototype'}</div></div></div>
      <div class="qbar">${r.sections.map((s) => `<span class="${{ Found: 'ok', Partial: 'warn', 'Not found': '' }[s.status]}"></span>`).join('')}</div>
      <div class="row between"><span class="small b">${r.found}/4 câu hỏi đã có nguồn</span><span class="tag ${{ Yes: 'ok', Partly: 'warn', No: 'bad' }[r.key_facts_sourced]}">Thông tin chính: ${esc(C.keyFacts[r.key_facts_sourced])}</span></div>
</div>`;
    const secs = r.sections.map((s, i) => `<details class="qsec" ${i === 0 ? 'open' : ''}><summary><span class="dot ${{ Found: 'ok', Partial: 'warn', 'Not found': '' }[s.status]}"></span><span class="main">${esc(s.title)}</span><span class="tag ${{ Found: 'ok', Partial: 'warn', 'Not found': '' }[s.status]}">${esc(C.sectionStatus[s.status])}</span>${icon('chev', 16)}</summary>
      <div class="qbody">${s.facts.length ? s.facts.map(claimCard).join('') : '<p class="small muted" style="padding:0 4px">Không tìm thấy dữ kiện nào cho câu hỏi này.</p>'}</div></details>`).join('');
    const ops = r.opinions.length ? `<details class="qsec"><summary><span class="dot"></span><span class="main">Ý kiến và dự đoán (${r.opinions.length})</span>${icon('chev', 16)}</summary><div class="qbody">${note('Không phải dữ kiện, chỉ để tham khảo.')}${r.opinions.map((o) => `<div class="claim muted">${lTag(o.label)}<p class="small">${o.rating ? 'Một báo cáo phân tích có đưa ra ý kiến.' : esc(o.statement)}</p><div class="xs muted">${esc(o.d)} · ${X.fmtDate(new Date(o.date))} · <a href="#" data-act="nolink">Mở bài viết</a></div></div>`).join('')}</div></details>` : '';
    const rum = `<div class="sec-head"><h2>Tin đồn đang lan truyền (${r.rumors.length})</h2></div>${note(C.rumorNote)}${r.rumors.length ? r.rumors.map(claimCard).join('') : '<div class="card"><p class="small muted">Không thấy tin đồn nào.</p></div>'}`;
    const action = r.tradable ? `<button class="btn primary" data-act="trade" data-t="${r.ticker}">${icon('chart', 18)}Đặt lệnh mô phỏng ${r.ticker}</button>` : '';
    return { title: `Hồ sơ mã ${r.ticker}`, back: '#/verify?mode=ticker', barRight: levelBtn(), body: `${meta}${head}${secs}${ops}${rum}${nextChecksCard(r.next_checks)}${r.tradable ? '' : note('Mã này chưa có trong danh sách mô phỏng.')}${disclaimer()}`, action };
  }
  function vTrade(q) {
    const u = user();
    const base = q.revise ? u.orders.find((o) => o.id === q.revise) : null;
    const d = UI.draft || {};
    const T = (d.ticker || q.ticker || (base && base.ticker) || FM.UNIVERSE[0].ticker).toUpperCase();
    const uu = X.uni(T) || FM.UNIVERSE[0];
    const side = d.side || (base && base.side) || 'buy';
    const qty = d.qty || (base ? base.qty : 100);
    const reasons = d.reasons != null ? d.reasons : base ? base.reasons : '';
    const facts = userFacts(u, uu.ticker);
    const pickedTexts = d.picked ? facts.filter((f) => d.picked.includes(f.id)).map((f) => f.text) : base ? base.picked.map((p) => p.text) : [];
    return { title: base ? 'Sửa lệnh' : 'Đặt lệnh mô phỏng', back: base ? '#/order/' + base.id : '#/invest', body: `${base ? note('Bạn đang sửa lệnh bị giữ. Hai lệnh sẽ so sánh được trong Hành trình.') : ''}
      <form data-form="order" id="order-form" class="stack" style="gap:12px" data-price="${uu.price}" data-pv="${X.portfolioValue(u)}" data-held="${(u.positions[uu.ticker] || { qty: 0 }).qty}" data-cash="${u.cash}">
      <input type="hidden" name="revisedFrom" value="${base ? base.id : ''}">
      <div class="card"><span class="field-label">Mã cổ phiếu</span><div class="tkpick">${FM.UNIVERSE.map((t) => `<label><input type="radio" name="ticker" value="${t.ticker}" data-act-change="trade-ticker" ${t.ticker === uu.ticker ? 'checked' : ''}><div class="b">${t.ticker}</div><div class="p">${vnd(t.price)}</div></label>`).join('')}</div>
        <div class="xs muted" style="margin-top:6px">${esc(uu.company)} · ${esc(C.priceLabel)}</div>
        <div class="seg side" style="margin-top:12px"><label><input type="radio" name="side" value="buy" ${side === 'buy' ? 'checked' : ''}>${esc(C.buy)}</label><label><input type="radio" name="side" value="sell" ${side === 'sell' ? 'checked' : ''}>${esc(C.sell)}</label></div></div>
      <div class="card"><span class="field-label">Khối lượng (bội số 100)</span><div class="stepper"><button type="button" class="icon-btn" data-act="qty-step" data-d="-100" aria-label="Giảm">${icon('minus')}</button><input type="number" name="qty" id="qty" min="100" step="100" value="${qty}"><button type="button" class="icon-btn" data-act="qty-step" data-d="100" aria-label="Tăng">${icon('plus')}</button></div>
        <div class="alloc" id="alloc"></div></div>
      <div class="card"><span class="field-label">Vì sao bạn đặt lệnh này?</span><p class="xs muted" style="margin:-2px 0 10px">Chọn dữ kiện bạn đã kiểm tra. Decision Mirror sẽ xem lại lý do trước khi khớp lệnh.</p>
        <div class="stack">${facts.length ? facts.map((f) => `<label class="factopt"><input type="checkbox" name="picked" value="${f.id}" ${pickedTexts.includes(f.text) ? 'checked' : ''}><div><div class="ft">${esc(f.text)}</div><div class="row wrap" style="margin-top:6px">${vTag(f.verdict)}<span class="xs muted">${esc(f.source)}</span></div></div></label>`).join('')
          : `<div class="card flat">${emptyState('search', `Bạn chưa kiểm tra dữ kiện nào cho ${uu.ticker}.`, `<button type="button" class="btn sm" data-act="ticker" data-t="${uu.ticker}">Xem hồ sơ mã ${uu.ticker}</button>`)}</div>`}</div>
        <label class="field-label" style="margin-top:14px" for="reasons">Lý do khác (không bắt buộc)</label><textarea name="reasons" id="reasons" rows="3" maxlength="1000" placeholder="Viết bằng lời của bạn">${esc(reasons)}</textarea></div>
      ${UI.formErr ? `<div class="err">${esc(UI.formErr)}</div>` : ''}</form>${disclaimer()}`,
      action: `<div class="ab-total"><div class="k">Giá trị lệnh</div><div class="v" id="ab-total">–</div></div><button class="btn primary" form="order-form">Kiểm tra lý do</button>` };
  }
  function vOrder(id) {
    const u = user(), o = u.orders.find((x) => x.id === id);
    if (!o) return { title: 'Lệnh', back: '#/invest', body: `<div class="card">${emptyState('help', 'Không tìm thấy lệnh.')}</div>` };
    const price = o.price || X.uni(o.ticker).price;
    const title = `${o.side === 'buy' ? 'Mua' : 'Bán'} ${o.ticker}`;
    const summary = `<div class="card"><div class="row" style="margin-bottom:10px">${tkAvatar(o.ticker)}<div style="flex:1"><div class="b">${o.side === 'buy' ? esc(C.buy) : esc(C.sell)}</div><div class="xs muted">${when(o.createdAt)}</div></div><span class="tag ${STATUS_TONE[o.status]}">${esc(C.orderStatus[o.status])}</span></div>
      <div class="kv"><span class="k">Khối lượng</span><span class="v">${o.qty.toLocaleString('vi-VN')} cp</span><span class="k">Giá (${esc(C.priceLabel.toLowerCase())})</span><span class="v">${vnd(price)}</span><span class="k">Giá trị</span><span class="v">${vnd(o.qty * price)}</span></div></div>`;
    if (o.status === 'checking') {
      return { title, back: '#/invest', body: progressPage('Decision Mirror đang xem lại lý do', o.events.map((e) => ({ t: e.msg, state: 'done' })).concat([{ t: 'Đang xử lý…', state: 'run' }]), 'Lệnh chỉ được khớp sau khi lý do được kiểm tra.') + summary };
    }
    if (o.status === 'failed') {
      return { title, back: '#/invest', body: `<div class="hero warn"><div class="hero-top"><span class="hero-icon">${icon('clock')}</span><div><h2>${esc(C.busy)}</h2><p>Lệnh chưa được khớp vì chưa kiểm tra được lý do.</p></div></div></div>${summary}`, action: `<button class="btn primary" data-act="order-retry" data-id="${o.id}">${icon('refresh', 18)}Thử lại</button>` };
    }
    const m = o.mirror;
    const passed = (lid) => u.quiz.some((a) => a.lessonId === lid && a.score >= 2);
    const gapOf = (k) => (m.gaps || []).find((g) => g.key === k);
    const repLine = (k) => { const g = gapOf(k); return g && g.repeat_after_lesson ? `<div class="xs" style="color:var(--warn);font-weight:600;margin-top:2px">Bạn đã học bài «${esc(lesson(g.lesson_id).title)}» nhưng lần này vẫn mắc lại</div>` : ''; };
    const holdLines = m.holds.map((h) => `<li>${esc(FM.HOLD_VI[h].replace('{x}', Math.round((m.pctAfter || 0) * 100)))}${repLine(h)}</li>`).join('');
    const next = u.orders.find((x) => x.revisedFrom === o.id);
    let hero;
    if (o.status === 'executed') hero = `<div class="hero ok"><div class="hero-top"><span class="hero-icon">${icon('check')}</span><div><h2>${esc(C.reasoningChecked)}</h2><p>${esc(C.reasoningCheckedNote)}</p></div></div></div>`;
    else if (o.status === 'held') hero = `<div class="hero warn"><div class="hero-top"><span class="hero-icon">${icon('pause')}</span><div><h2>${esc(C.orderHeld)}</h2><ul class="qlist" style="margin-top:6px">${holdLines}</ul></div></div></div>`;
    else if (o.wasHeld) hero = `<div class="hero muted"><div class="hero-top"><span class="hero-icon">${icon('pause')}</span><div><h2>Lệnh đã bị giữ · bạn chọn: ${esc(C.orderStatus[o.status].toLowerCase())}</h2><ul class="qlist" style="margin-top:6px">${holdLines}</ul>${o.rejectReason ? `<p>${esc(o.rejectReason)}</p>` : ''}${next ? `<a class="btn sm" href="#/order/${next.id}" style="margin-top:8px;align-self:flex-start">Xem lệnh đã sửa ${icon('chev', 14)}</a>` : ''}</div></div></div>`;
    else hero = `<div class="hero bad"><div class="hero-top"><span class="hero-icon">${icon('x')}</span><div><h2>Lệnh bị từ chối</h2><p>${esc(o.rejectReason || '')}</p></div></div></div>`;
    const reasonsCard = `<div class="card"><div class="row between"><h3 class="sec-title">Lý do của bạn</h3><span class="small b">${pct(m.evidence_share)} có nguồn</span></div><div class="meter"><div style="width:${pct(m.evidence_share)}"></div></div>${o.reasons ? `<blockquote style="margin-top:10px">"${esc(o.reasons)}"</blockquote>` : ''}</div>`;
    const biases = m.biases.length ? `<div class="card"><h3 class="sec-title">Thiên kiến có thể có</h3>${m.biases.map((b) => `<div class="bias"><span class="ico warn" style="width:32px;height:32px;border-radius:10px">${icon('alert', 16)}</span><div><div class="b small">${esc(FM.BIAS_VI[b.bias])}</div><div class="small t2">${b.trigger ? `Trong lý do: "<mark>${esc(b.trigger)}</mark>"` : `Vị thế sau lệnh chiếm ${pct(m.pctAfter)} danh mục`}</div>${b.bias === 'over_concentration' ? '' : repLine(b.bias)}</div></div>`).join('')}</div>` : '';
    const ch = m.held && m.challenges.length ? `<div class="card"><h3 class="sec-title">Tự hỏi lại trước khi quyết định</h3><ul class="qlist" style="margin-top:8px">${m.challenges.map((c) => `<li>${esc(c)}</li>`).join('')}</ul></div>` : '';
    const L = m.lesson && lesson(m.lesson);
    const rep = L && (m.gaps || []).some((g) => g.lesson_id === L.id && g.repeat_after_lesson);
    const les = L ? `<a class="lesson-card" href="#/lesson/${L.id}?order=${o.id}" style="color:inherit"><span class="ico ${rep ? 'warn' : ''}">${icon(rep ? 'refresh' : 'book')}</span><div style="flex:1"><div class="xs muted">${rep ? 'Ôn lại bài này' : 'Bài học dành cho bạn'} · ${L.minutes} phút</div><div class="b">${esc(L.title)}</div>${rep ? '<span class="tag warn" style="margin-top:4px">Mắc lại sau khi học</span>' : passed(L.id) ? '<span class="tag ok" style="margin-top:4px">Đã học xong</span>' : ''}</div>${icon('chev', 18)}</a>
      ${m.related.length ? `<p class="xs muted" style="padding:0 4px">Liên quan: ${m.related.map((x) => `<a href="#/lesson/${x}?order=${o.id}">${esc(lesson(x).title)}</a>`).join(' · ')}</p>` : ''}` : '';
    const action = o.status === 'held' ? `<button class="btn ghost" data-act="sheet-decide" data-d="cancel" data-id="${o.id}" style="flex:.6">Huỷ</button><button class="btn" data-act="sheet-decide" data-d="place_anyway" data-id="${o.id}">Vẫn đặt</button><button class="btn primary" data-act="decide" data-d="revise" data-id="${o.id}">Sửa lệnh</button>` : '';
    return { title, back: '#/invest', barRight: levelBtn(), body: `${hero}${les}${summary}${reasonsCard}${m.claims.map(claimCard).join('')}${biases}${ch}${o.status === 'held' ? note('Quyết định cuối cùng là của bạn. Mọi lựa chọn đều được ghi vào Hành trình.') : ''}${disclaimer()}`, action };
  }
  function vLessons() {
    const u = user();
    return { title: 'Bài học', back: '#/home', body: `<div class="hero blue"><div class="hero-top"><span class="hero-icon">${icon('book')}</span><div><h2>Bài học 2 phút</h2><p>Mỗi bài kèm 3 câu hỏi nhanh. Đạt khi đúng từ 2 câu.</p></div></div></div>
      <div class="list">${FM.LESSONS.map((l) => { const best = Math.max(-1, ...u.quiz.filter((a) => a.lessonId === l.id).map((a) => a.score)); return `<a class="li" href="#/lesson/${l.id}"><span class="ico">${icon('book', 18)}</span><div class="main"><div class="t">${esc(l.title)}</div><div class="s">${l.minutes} phút · 3 câu hỏi</div></div>${best >= 0 ? `<span class="tag ${best >= 2 ? 'ok' : 'warn'}">${best}/3</span>` : icon('chev', 18)}</a>`; }).join('')}</div>` };
  }
  function vLesson(id, q) {
    const L = lesson(id);
    const back = q.order ? '#/order/' + q.order : '#/lessons';
    if (!L) return { title: 'Bài học', back, body: `<div class="card">${emptyState('help', 'Không tìm thấy bài học.')}</div>` };
    if (!UI.quiz || UI.quiz.id !== id) UI.quiz = { id, idx: -1, answers: [], picked: null };
    const z = UI.quiz;
    if (z.idx === -1) {
      return { title: 'Bài học', back, body: `<div class="lesson-hero"><span class="tag" style="background:rgba(255,255,255,.2);color:#fff">${L.minutes} phút đọc</span><h2>${esc(L.title)}</h2></div>${q.order ? whyBlock(L, q.order) : ''}<div class="card lesson-body">${L.body.map((p) => `<p>${esc(p)}</p>`).join('')}</div>`,
        action: `<button class="btn primary" data-act="quiz-start">Làm 3 câu hỏi nhanh</button>` };
    }
    if (z.idx < 3) {
      const Q = L.quiz[z.idx];
      const opts = Q.o.map((o, j) => { const st = z.picked == null ? '' : j === Q.a ? 'right' : j === z.picked ? 'wrong' : ''; return `<button class="opt ${st}" data-act="quiz-pick" data-j="${j}" ${z.picked != null ? 'disabled' : ''}>${z.picked != null && j === Q.a ? icon('check', 18) : z.picked === j ? icon('x', 18) : ''}<span>${esc(o)}</span></button>`; }).join('');
      return { title: esc(L.title), back, body: `<div class="card"><div class="qprog">${[0, 1, 2].map((i) => `<span class="${i <= z.idx ? 'on' : ''}"></span>`).join('')}</div><div class="xs muted">Câu ${z.idx + 1}/3</div><p class="b" style="margin-top:4px">${esc(Q.q)}</p>${opts}
        ${z.picked != null ? `<div class="feedback ${z.picked === Q.a ? 'ok' : 'bad'}"><b>${z.picked === Q.a ? 'Chính xác!' : 'Chưa đúng.'}</b> ${esc(Q.e)}</div>` : ''}</div>`,
        action: z.picked != null ? `<button class="btn primary" data-act="quiz-next" data-order="${q.order || ''}">${z.idx < 2 ? 'Câu tiếp theo' : 'Xem kết quả'}</button>` : '' };
    }
    const score = z.answers.filter((a, i) => a === L.quiz[i].a).length;
    return { title: esc(L.title), back, body: `<div class="card" style="text-align:center"><div class="prog"><div class="score">${score}/3</div><h2 style="font-size:18px">${score >= 2 ? 'Bạn đã đạt bài này' : 'Chưa đạt, thử lại nhé'}</h2><p class="small t2">${score >= 2 ? 'Kiến thức này sẽ giúp bạn ở lần đặt lệnh tới.' : 'Đọc lại bài và làm lại 3 câu hỏi.'}</p></div></div>`,
      action: `<button class="btn" data-act="quiz-restart">Làm lại</button><a class="btn primary" href="${back}">${q.order ? 'Quay lại lệnh của tôi' : 'Tất cả bài học'}</a>` };
  }
  // M5: "Vì sao bạn nhận bài này", built from the order's gaps (no LLM).
  function whyBlock(L, orderId) {
    const o = user().orders.find((x) => x.id === orderId);
    if (!o || !o.mirror) return '';
    const gs = (o.mirror.gaps || []).filter((g) => g.lesson_id === L.id);
    if (!gs.length) return '';
    const x = Math.round((o.mirror.pctAfter || 0) * 100), lines = [];
    gs.filter((g) => !(g.key === 'over_concentration' && gs.some((h) => h.key === 'H3_concentration'))).forEach((g) => {
      const t = g.key.startsWith('H') ? FM.HOLD_VI[g.key].replace('{x}', x) : g.trigger ? `Trong lý do bạn viết: «${g.trigger}»` : `Vị thế sau lệnh chiếm ${x}% danh mục`;
      if (!lines.includes(t)) lines.push(t);
    });
    const rep = gs.some((g) => g.repeat_after_lesson);
    return `<div class="card"><h3 class="sec-title">Vì sao bạn nhận bài này</h3><p class="xs muted" style="margin-top:2px">Từ lệnh ${o.side === 'buy' ? 'mua' : 'bán'} ${o.qty.toLocaleString('vi-VN')} ${o.ticker} của bạn</p><ul class="qlist" style="margin-top:8px">${lines.map((t) => `<li>${esc(t)}</li>`).join('')}</ul>
      ${rep ? '<div class="feedback bad">Bạn đã đạt bài này trước đây nhưng lần này vẫn mắc lại. Hãy đọc lại và làm lại quiz.</div>' : ''}</div>`;
  }
  // M7: "Kiến thức cần bổ sung".
  function knowledgeGaps(u) {
    const rows = {};
    u.orders.filter((o) => o.mirror && o.mirror.gaps).forEach((o) => {
      new Set(o.mirror.gaps.map((g) => g.lesson_id).filter(Boolean)).forEach((lid) => { (rows[lid] = rows[lid] || []).push(o.createdAt); });
    });
    const order = { repeat: 0, todo: 1, done: 2 };
    const out = Object.entries(rows).map(([lid, ats]) => {
      const passes = u.quiz.filter((a) => a.lessonId === lid && a.score >= 2).map((a) => a.at);
      const last = passes.length ? Math.max(...passes) : null;
      return { lid, times: ats.length, status: last == null ? 'todo' : ats.some((t) => t > last) ? 'repeat' : 'done' };
    }).sort((a, b) => order[a.status] - order[b.status]);
    if (!out.length) return '';
    const tag = { repeat: ['warn', 'Mắc lại sau khi học'], todo: ['', 'Chưa học'], done: ['ok', 'Đã học'] };
    return `<div class="sec-head"><h2>Kiến thức cần bổ sung</h2></div><div class="list" id="gaps">${out.map((r) => `<a class="li" href="#/lesson/${r.lid}" data-status="${r.status}"><span class="ico ${{ repeat: 'warn', done: 'ok', todo: '' }[r.status]}">${icon('book', 18)}</span><div class="main"><div class="t">${esc(lesson(r.lid).title)}</div><div class="s">Mắc ${r.times} lần</div></div><span class="tag ${tag[r.status][0]}">${tag[r.status][1]}</span></a>`).join('')}</div>`;
  }
  function vCompare(q) {
    const u = user();
    const orders = u.orders.filter((o) => o.mirror).sort((a, b) => b.createdAt - a.createdAt);
    if (orders.length < 2) return { title: 'So sánh', back: '#/journey', body: `<div class="card">${emptyState('scale', 'Đặt và sửa một lệnh để so sánh hai quyết định.')}</div>` };
    const rev = orders.find((o) => o.revisedFrom);
    const a = orders.find((o) => o.id === q.a) || (rev && orders.find((o) => o.id === rev.revisedFrom)) || orders[1];
    const b = orders.find((o) => o.id === q.b) || rev || orders[0];
    const sel = (name, cur) => `<select data-act-change="compare" name="${name}">${orders.map((o) => `<option value="${o.id}" ${o.id === cur.id ? 'selected' : ''}>${o.side === 'buy' ? 'Mua' : 'Bán'} ${o.qty} ${o.ticker} · ${hm(o.createdAt)}</option>`).join('')}</select>`;
    const holds = (o) => o.mirror.holds.map((h) => esc(FM.HOLD_VI[h].replace('{x}', Math.round((o.mirror.pctAfter || 0) * 100)))).join('<br>') || 'Không có';
    const rows = [
      ['Trạng thái', (o) => `<span class="tag ${STATUS_TONE[o.status]}">${esc(C.orderStatus[o.status])}</span>`, (o) => o.status],
      ['Khối lượng', (o) => `${o.qty.toLocaleString('vi-VN')} ${o.ticker}`, (o) => o.qty],
      ['Tỉ trọng sau lệnh', (o) => (o.mirror.pctAfter ? pct(o.mirror.pctAfter) : '–'), (o) => Math.round((o.mirror.pctAfter || 0) * 100)],
      ['Lý do có nguồn', (o) => `<b>${pct(o.mirror.evidence_share)}</b>`, (o) => o.mirror.evidence_share],
      ['Lý do', (o) => o.mirror.claims.map((c) => `<div style="margin:2px 0">${c.verdict ? vTag(c.verdict) : lTag(c.label)}<div class="xs">${esc(c.text)}</div></div>`).join('') || '–', (o) => o.mirror.claims.map((c) => c.text).join()],
      ['Lý do giữ lệnh', holds, (o) => o.mirror.holds.join()],
      ['Thiên kiến', (o) => o.mirror.biases.map((x) => esc(FM.BIAS_VI[x.bias])).join(', ') || 'Không có', (o) => o.mirror.biases.length],
      ['Bài học', (o) => (o.mirror.lesson ? esc(lesson(o.mirror.lesson).title) : '–'), (o) => o.mirror.lesson],
    ];
    return { title: 'So sánh hai quyết định', back: '#/journey', body: `<div class="cmp-head">${sel('a', a)}${sel('b', b)}</div><div class="card">${rows.map(([k, f, key]) => { const d = key(a) !== key(b) ? 'diff' : ''; return `<div class="cmp-row"><div class="k">${k}</div><div class="cmp-cells"><div class="${d}">${f(a)}</div><div class="${d}">${f(b)}</div></div></div>`; }).join('')}</div><p class="xs muted" style="text-align:center">Ô màu cam là điểm khác nhau giữa hai lệnh.</p>` };
  }
  function vAdmin() {
    const u = user();
    if (u.role !== 'admin') return { title: 'Quản trị', back: '#/account', body: `<div class="card">${emptyState('lock', 'Chỉ dành cho quản trị viên.')}</div>` };
    const spend = S.usage.runs * 0.012;
    const pools = [['bedrock-nova-prod', 8, 0.55], ['gemini-public', 5, 0.2], ['bedrock-claude-prod', 10, 0.25]];
    return { title: 'Quản trị', back: '#/account', body: `<div class="card row between"><div><div class="b small">AI đang bật</div><div class="xs muted">Tắt = kill switch: chỉ trả kết quả đã lưu hoặc báo bận</div></div><input type="checkbox" class="toggle" data-act-change="ops-ai" ${S.ops.ai ? 'checked' : ''} aria-label="AI đang bật"></div>
      <div class="stats"><div class="stat"><div class="v">${S.usage.runs}</div><div class="k">Lần chạy mới</div></div><div class="stat"><div class="v">${S.usage.hits}</div><div class="k">Trả từ cache</div></div><div class="stat"><div class="v">${S.usage.runs * 4}</div><div class="k">Lượt search / 1.000</div></div></div>
      <div class="card"><h3 class="sec-title">Credit pools</h3><p class="xs muted">Số liệu minh hoạ.</p>${pools.map(([id, cap, sh]) => { const used = spend * sh; return `<div style="margin-top:10px"><div class="row between small"><span>${id}</span><span class="muted">${used.toFixed(2)} / ${cap} USD</span></div><div class="bar"><div style="width:${Math.min(100, (used / cap) * 100)}%"></div></div></div>`; }).join('')}</div>
      <div class="card"><h3 class="sec-title">Benchmark (minh hoạ)</h3><p class="small" style="margin:6px 0">Độ chính xác <b>34/40 (85%)</b> · trung vị 48 giây/claim</p>
      <table><thead><tr><th>Thực tế \\ Kết quả</th><th>XN</th><th>BB</th><th>MT</th><th>CĐ</th></tr></thead><tbody><tr><td>Xác nhận</td><td>12</td><td>0</td><td>0</td><td>2</td></tr><tr><td>Bác bỏ</td><td>0</td><td>9</td><td>1</td><td>2</td></tr><tr><td>Mâu thuẫn</td><td>0</td><td>0</td><td>2</td><td>1</td></tr><tr><td>Chưa đủ</td><td>0</td><td>0</td><td>0</td><td>11</td></tr></tbody></table></div>` };
  }

  /* ---------- shell and router ---------- */
  function shell(v) {
    const bar = v.noBar ? '' : `<header class="appbar">${v.back ? `<a class="icon-btn" href="${v.back}" aria-label="Quay lại">${icon('back', 22)}</a>` : '<span class="ab-spacer"></span>'}<h1 class="ab-title">${v.title || ''}</h1>${v.barRight || '<span class="ab-spacer"></span>'}</header>`;
    return `<div class="phone ${v.tab ? 'has-tabs' : ''} ${v.action ? 'has-action' : ''}"><div class="proto-tag">PROTOTYPE · công ty, mã và nguồn tin đều là mô phỏng</div>${bar}<main class="page">${v.body}</main>
      ${v.action ? `<div class="actionbar">${v.action}</div>` : ''}${v.tab && !v.action ? tabbar(v.tab) : ''}${sheetHtml()}</div>`;
  }
  function route() {
    const h = location.hash.slice(1) || '/home';
    const [path, qs] = h.split('?');
    return { parts: path.split('/').filter(Boolean), q: Object.fromEntries(new URLSearchParams(qs || '')) };
  }
  function render() {
    const { parts, q } = route();
    const u = user();
    let v;
    if (!u) v = vLogin();
    else if (!u.consent) v = vConsent();
    else if (!u.levelDone) v = vLevelQuiz();
    else {
      const views = { home: vHome, verify: () => vVerify(q), invest: vInvest, journey: vJourney, account: vAccount, check: () => vCheck(parts[1]), trade: () => vTrade(q),
        order: () => vOrder(parts[1]), lessons: vLessons, lesson: () => vLesson(parts[1], q), compare: () => vCompare(q), admin: vAdmin };
      v = (views[parts[0]] || vHome)();
    }
    document.getElementById('app').innerHTML = shell(v);
    afterRender();
  }
  function afterRender() {
    const f = document.getElementById('order-form');
    if (f) {
      const upd = () => {
        const qty = Math.max(0, parseInt(f.qty.value, 10) || 0), price = +f.dataset.price, pv = +f.dataset.pv, held = +f.dataset.held;
        const side = f.side.value, val = qty * price;
        document.getElementById('ab-total').textContent = vnd(val);
        const el = document.getElementById('alloc');
        if (side === 'buy') {
          const p = ((held + qty) * price) / pv, over = p > FM.MAX_POSITION_PCT;
          el.innerHTML = `<div class="row between small"><span class="t2">Tỉ trọng mã này sau lệnh</span><b style="color:var(${over ? '--warn' : '--text'})">${pct(p)}</b></div><div class="alloc-bar"><div class="fill ${over ? 'over' : ''}" style="width:${Math.min(100, p * 100)}%"></div><div class="mark"></div></div>
            <div class="alloc-legend"><span>0%</span><span style="margin-left:-40%">Ngưỡng giữ lệnh 30%</span><span>100%</span></div>${qty * price > +f.dataset.cash ? '<div class="xs" style="color:var(--bad);margin-top:6px">Vượt quá tiền mặt hiện có.</div>' : ''}`;
        } else el.innerHTML = `<div class="small t2">Bạn đang có <b>${held.toLocaleString('vi-VN')}</b> cổ phiếu ${f.ticker.value}.</div>`;
      };
      f.addEventListener('input', upd); f.addEventListener('change', upd); upd();
    }
    const ta = document.getElementById('rumor');
    if (ta) {
      const upd = () => { document.getElementById('rumor-count').textContent = ta.value.length + '/3000'; document.getElementById('rumor-go').disabled = ta.value.trim().length < 20; };
      ta.addEventListener('input', upd);
    }
    const tq = document.getElementById('tk-q');
    if (tq) tq.addEventListener('input', () => {
      const s = X.norm(tq.value), up = tq.value.trim().toUpperCase();
      document.querySelectorAll('#tk-list [data-s]').forEach((el) => { el.hidden = s && !el.dataset.s.includes(s); });
      const other = document.getElementById('tk-other');
      other.hidden = !(/^[A-Z0-9]{3}$/.test(up) && !X.uni(up));
      other.dataset.t = up; document.getElementById('tk-other-t').textContent = up;
    });
  }

  /* ---------- actions ---------- */
  const fillTa = (t) => { const ta = document.getElementById('rumor'); if (ta) { ta.value = t; ta.dispatchEvent(new Event('input')); ta.focus(); } };
  const openSheet = (s) => { UI.sheet = s; render(); };
  const ACT = {
    'pick-account': (el) => { document.getElementById('login-user').value = el.dataset.u; },
    'consent-yes': () => { user().consent = true; save(); render(); },
    'consent-no': () => { S.session = null; save(); go('#/home'); },
    'lq-pick': (el) => { UI.lq.answers[UI.lq.idx] = +el.dataset.j; render(); },
    'lq-next': () => { UI.lq.idx++; render(); },
    'lq-prev': () => { UI.lq.idx--; render(); },
    'lq-skip': () => { const u = user(); u.levelDone = true; u.level = 'beginner'; UI.lq = null; save(); go('#/home'); },
    'lq-done': () => { const u = user(); u.level = UI.lq.level; u.levelDone = true; UI.lq = null; save(); go('#/home'); },
    'sheet-level': () => openSheet({ type: 'level' }),
    'set-level': (el) => { user().level = el.dataset.level; UI.sheet = null; save(); render(); toast('Đã đổi cách giải thích'); },
    'sheet-close': () => { UI.sheet = null; render(); },
    'how-close': () => { user().howSeen = true; save(); render(); },
    sample: (el) => startCheck('text', FM.SAMPLES[el.dataset.k].text),
    'fill-sample': (el) => fillTa(FM.SAMPLES[el.dataset.k].text),
    try: (el) => fillTa(FM.TRY_TEXTS[+el.dataset.i]),
    paste: async () => { try { fillTa(await navigator.clipboard.readText()); } catch (e) { toast('Trình duyệt không cho đọc clipboard. Hãy dán thủ công.'); } },
    'clear-text': () => fillTa(''),
    ticker: (el) => { if (el.dataset.t) startCheck('ticker', el.dataset.t); },
    recheck: (el) => { const v = user().verifs.find((x) => x.id === el.dataset.id); startCheck(v.type, v.type === 'ticker' ? v.ticker : v.input, true); },
    retry: (el) => { const v = user().verifs.find((x) => x.id === el.dataset.id); startCheck(v.type, v.type === 'ticker' ? v.ticker : v.input, true); },
    trade: (el) => { UI.draft = null; UI.formErr = null; go('#/trade?ticker=' + el.dataset.t); },
    'qty-step': (el) => { const i = document.getElementById('qty'); i.value = Math.max(100, (parseInt(i.value, 10) || 0) + +el.dataset.d); i.dispatchEvent(new Event('input', { bubbles: true })); },
    'sheet-decide': (el) => openSheet(el.dataset.d === 'place_anyway'
      ? { type: 'confirm', title: 'Vẫn đặt lệnh?', text: 'Lệnh sẽ được khớp dù lý do chưa đủ nguồn. Quyết định này được ghi vào Hành trình.', ok: 'Vẫn đặt lệnh', act: 'decide', d: 'place_anyway', id: el.dataset.id }
      : { type: 'confirm', title: 'Huỷ lệnh này?', text: 'Lệnh sẽ không được khớp. Bạn có thể đặt lệnh mới bất cứ lúc nào.', ok: 'Huỷ lệnh', danger: true, act: 'decide', d: 'cancel', id: el.dataset.id }),
    decide: (el) => {
      const u = user(), o = u.orders.find((x) => x.id === el.dataset.id), d = el.dataset.d;
      UI.sheet = null; o.decision = d;
      if (d === 'revise') { o.status = 'revised'; UI.draft = null; UI.formErr = null; save(); go('#/trade?revise=' + o.id); return; }
      if (d === 'cancel') o.status = 'cancelled';
      if (d === 'place_anyway') { const err = execute(u, o); if (err) { o.status = 'rejected'; o.rejectReason = err; } else o.status = 'executed_after_hold'; }
      save(); render(); window.scrollTo(0, 0);
    },
    'order-retry': (el) => {
      const u = user(), o = u.orders.find((x) => x.id === el.dataset.id);
      if (!S.ops.ai) { toast(C.busy); return; }
      o.status = 'checking'; save(); render();
      setTimeout(() => { finishOrder(u, o, X.mirror(u, o)); save(); render(); }, 1200);
    },
    'quiz-start': () => { UI.quiz.idx = 0; UI.quiz.answers = []; UI.quiz.picked = null; render(); window.scrollTo(0, 0); },
    'quiz-restart': () => { UI.quiz.idx = 0; UI.quiz.answers = []; UI.quiz.picked = null; render(); },
    'quiz-pick': (el) => { UI.quiz.picked = +el.dataset.j; UI.quiz.answers[UI.quiz.idx] = UI.quiz.picked; render(); },
    'quiz-next': (el) => {
      const z = UI.quiz; z.idx++; z.picked = null;
      if (z.idx === 3) { const L = lesson(z.id); user().quiz.push({ lessonId: z.id, orderId: el.dataset.order || null, score: z.answers.filter((a, i) => a === L.quiz[i].a).length, at: Date.now() }); save(); }
      render();
    },
    'sheet-reset': () => openSheet({ type: 'confirm', title: 'Đặt lại tài khoản?', text: 'Toàn bộ lịch sử của bạn được thay bằng dữ liệu mẫu ban đầu.', ok: 'Đặt lại', danger: true, act: 'reset-me' }),
    'reset-me': () => { const u = user(); UI.sheet = null; S.users[u.username] = buildUser(FM.ACCOUNTS.find((a) => a.username === u.username)); save(); go('#/home'); toast('Đã đặt lại tài khoản'); },
    'sheet-wipe': () => openSheet({ type: 'confirm', title: 'Xoá dữ liệu prototype?', text: 'Mọi tài khoản trở về trạng thái ban đầu và bạn sẽ bị đăng xuất.', ok: 'Xoá dữ liệu', danger: true, act: 'wipe' }),
    wipe: () => { UI.sheet = null; try { localStorage.removeItem(KEY); } catch (e) { /* ignore */ } freshState(); go('#/home'); },
    logout: () => { S.session = null; save(); go('#/home'); },
    nolink: () => toast('Prototype: nguồn là mô phỏng nên không có link thật.'),
  };
  function toast(t) {
    let el = document.getElementById('toast');
    if (!el) { el = document.createElement('div'); el.id = 'toast'; document.body.appendChild(el); }
    el.textContent = t; el.className = 'show';
    clearTimeout(el._t); el._t = setTimeout(() => { el.className = ''; }, 2600);
  }
  const formDraft = (f) => ({ ticker: f.ticker.value, side: f.side.value, qty: f.qty.value, picked: [...f.querySelectorAll('[name=picked]:checked')].map((x) => x.value), reasons: f.reasons.value, revisedFrom: f.revisedFrom.value || null });
  const CHANGE = {
    'trade-ticker': (el) => { const f = el.form; UI.draft = Object.assign(formDraft(f), { ticker: el.value, picked: [] }); render(); },
    compare: () => { const s = document.querySelectorAll('[data-act-change="compare"]'); go(`#/compare?a=${s[0].value}&b=${s[1].value}`); },
    'ops-ai': (el) => { S.ops.ai = el.checked; save(); toast(el.checked ? 'Đã bật AI' : 'Đã bật kill switch'); },
  };
  const FORMS = {
    login: (f) => {
      const name = f.username.value.trim().toLowerCase();
      if (!S.users[name]) { toast('Không có tài khoản này trong prototype.'); return; }
      S.session = name; save(); go('#/home');
    },
    rumor: (f) => { const t = f.text.value.trim(); if (t.length < 20) { toast('Vui lòng dán ít nhất 20 ký tự.'); return; } startCheck('text', t); },
    ticker: (f) => { const t = f.ticker.value.trim().toUpperCase(); if (!/^[A-Z0-9]{3}$/.test(t)) { toast('Mã cổ phiếu gồm 3 ký tự, ví dụ ZMT.'); return; } startCheck('ticker', t); },
    order: (f) => placeOrder(formDraft(f)),
  };

  document.addEventListener('click', (e) => {
    const el = e.target.closest('[data-act]');
    if (!el || !ACT[el.dataset.act]) return;
    e.preventDefault();
    ACT[el.dataset.act](el, e);
  });
  document.addEventListener('change', (e) => {
    const el = e.target.closest('[data-act-change]');
    if (el && CHANGE[el.dataset.actChange]) CHANGE[el.dataset.actChange](el);
  });
  document.addEventListener('submit', (e) => {
    const f = e.target.closest('[data-form]');
    if (!f) return;
    e.preventDefault();
    FORMS[f.dataset.form](f);
  });
  window.addEventListener('hashchange', () => { UI.formErr = null; UI.sheet = null; if (!location.hash.startsWith('#/trade')) UI.draft = null; render(); window.scrollTo(0, 0); });

  load();
  render();
})();
