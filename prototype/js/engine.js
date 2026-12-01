/* FinMirror prototype – logic.
 * Real logic (as specified): sentence splitter, M3 lexicon + merge rules, verdict rules (SPEC §4.3 / M1 step 5),
 * staleness, same-origin grouping, M2 section status, M4 hold rules H1–H3, bias rules, lesson assignment.
 * Mocked: decomposition (heuristics instead of the LLM), search + reading (FM.KB instead of the web),
 * explanations (templates instead of the LLM).
 */
(function (FM) {
  const X = {};
  const DAY = 86400000;

  /* ---------- text helpers ---------- */

  // Lowercase, remove Vietnamese accents, keep the same length as the NFC input so indices map back.
  X.strip = function (s) {
    const t = String(s).normalize('NFC');
    let out = '';
    for (let i = 0; i < t.length; i++) {
      let ch = t[i].toLowerCase();
      if (ch.length !== 1) ch = t[i];
      let b = ch.normalize('NFD')[0];
      if (b === 'đ') b = 'd';
      out += b;
    }
    return out;
  };
  X.norm = (s) => X.strip(s).replace(/\s+/g, ' ').trim();

  // Split on . ! ? … followed by whitespace or end, and on line breaks. Never splits "1.000.000đ" or "TP.HCM".
  X.splitSentences = function (text) {
    const t = String(text).normalize('NFC');
    const out = [];
    let start = 0;
    const push = (end) => {
      const s = t.slice(start, end).trim().replace(/^[•\-–*·]+\s*/, '');
      if (s.length) out.push(s);
    };
    for (let i = 0; i < t.length; i++) {
      const c = t[i];
      if (c === '\n') { push(i); start = i + 1; continue; }
      if ('.!?…'.includes(c) && (i + 1 === t.length || /\s/.test(t[i + 1]))) { push(i + 1); start = i + 1; }
    }
    push(t.length);
    return out;
  };

  const escRe = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const hasWord = (st, kw) => new RegExp('(^|[^a-z0-9])' + escRe(kw) + '($|[^a-z0-9])').test(st);

  X.uni = (t) => FM.UNIVERSE.find((u) => u.ticker === t);
  X.dateOf = (days) => new Date(Date.now() - days * DAY);
  X.fmtDate = (d) => d.toLocaleDateString('vi-VN', { day: '2-digit', month: '2-digit', year: 'numeric' });

  /* ---------- tickers and labels ---------- */

  const NOT_TICKERS = new Set(['STK', 'VND', 'USD', 'CEO', 'CFO', 'ETF', 'IPO', 'EPS', 'ROE', 'GDP', 'HCM', 'OTP', 'SMS', 'VIP', 'TMCP', 'CTCP']);
  X.findTickers = function (original) {
    const st = X.strip(original);
    const found = [];
    for (const u of FM.UNIVERSE) {
      if (hasWord(st, u.ticker.toLowerCase()) || u.aliases.some((a) => st.includes(a))) found.push({ ticker: u.ticker, known: true });
    }
    const m = String(original).match(/\b[A-Z0-9]{3}\b/g) || [];
    for (const tk of m) {
      if (!/[A-Z]/.test(tk) || NOT_TICKERS.has(tk) || found.some((f) => f.ticker === tk)) continue;
      found.push({ ticker: tk, known: false });
    }
    return found;
  };

  const FORECAST = [/\bse (tang|len|giam|ve|dat|lai|co lai|x\d|tang tran)/, /chac chan (tang|len|lai|co lai|x)/, /du bao/, /du kien (tang|lai|dat)/,
    /gap doi/, /tang tran/, /\bx[2-9]\b/, /(lai|loi nhuan) \d+([.,]\d+)?\s*% (tuan|thang|ngay|nam) (nay|toi|sau)/, /sap tang/, /(tuan|thang|nam) (toi|sau) (se|gia)/, /muc tieu/];
  const OPINION = [/\b(toi|minh|em) (thay|nghi|tin|cho rang|chi|thich)\b/, /co ve/, /theo (toi|minh)/, /tiem nang/, /hap dan/, /\bre qua\b/, /rat tot/, /\bnen (mua|ban|vao)\b/,
    /ai cung (mua|vao)/, /ca nhom/, /moi nguoi deu/];
  const CTA = /^(vao|mua|ban|chuyen|hay|nhanh|lien he|inbox|ib|nhan|dang ky|tham gia|nap|goi|bam|click|xem ngay)\b/;
  const BECAUSE = /^(mua|ban) (vi|do|boi)\s+/;

  X.labelOf = function (st) {
    if (FORECAST.some((r) => r.test(st))) return 'Forecast';
    if (OPINION.some((r) => r.test(st))) return 'Opinion';
    return 'Fact';
  };

  const HEARSAY_PREFIX = /^(nghe nói|nghe đồn|nghe bảo|có tin|group bảo|nhóm bảo|người quen mách)( là| rằng)?\s+/iu;
  const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);
  const clean = (s) => cap(s.replace(HEARSAY_PREFIX, '').replace(/[.!?…]+$/, '').trim());

  /* ---------- decomposition (stand-in for the `decompose` LLM task) ---------- */

  const ORG_RE = /(?:Quỹ(?: [Đđ]ầu tư)?|Công ty (?:CP |[Cc]ổ phần )?(?:[Cc]hứng khoán|[Qq]uản lý quỹ|[Đđ]ầu tư)|Sàn|App)\s+(?:\p{Lu}[\p{L}\d]*\s?){1,4}/gu;

  X.decompose = function (text, opts) {
    opts = opts || {};
    let ctx = opts.ctxTicker || null;
    const claims = [];
    const unknownTickers = new Set();
    for (const sentence of X.splitSentences(text)) {
      const parts = sentence.split(/[,;]\s+/).map((x) => x.trim()).filter(Boolean).map((c) => {
        let st = X.strip(c);
        const bm = st.match(BECAUSE);
        if (bm) { c = c.slice(bm[0].length); st = st.slice(bm[0].length); }
        return { c, st, label: CTA.test(st) ? 'CTA' : X.labelOf(st) };
      });
      const segs = [];
      for (const p of parts) {
        const last = segs[segs.length - 1];
        if (p.label === 'Fact' && last && last.label === 'Fact') { last.c += ', ' + p.c; last.st = X.strip(last.c); } else segs.push(Object.assign({}, p));
      }
      for (const seg of segs) {
        if (seg.label === 'CTA' || seg.st.replace(/[^a-z0-9]/g, '').length < 6) continue;
        const found = X.findTickers(seg.c);
        const known = found.find((f) => f.known);
        found.filter((f) => !f.known).forEach((f) => unknownTickers.add(f.ticker));
        if (known) ctx = known.ticker;
        if (seg.label !== 'Fact') { claims.push({ text: clean(seg.c), label: seg.label, ticker: ctx }); continue; }
        const matches = ctx ? FM.KB.filter((k) => k.ticker === ctx && k.kw.some((kw) => hasWord(seg.st, kw))) : [];
        const flip = (k) => !!(k.flipIf && k.flipIf.some((f) => seg.st.includes(f)));
        if (matches.length > 1) matches.forEach((k) => claims.push({ text: k.statement, label: 'Fact', ticker: ctx, kbId: k.id, flip: flip(k) }));
        else if (matches.length === 1) claims.push({ text: clean(seg.c), label: 'Fact', ticker: ctx, kbId: matches[0].id, flip: flip(matches[0]) });
        else claims.push({ text: clean(seg.c), label: 'Fact', ticker: ctx, unknownTicker: !known && found.length > 0 });
      }
    }
    // License check (M1): one implied Fact per organisation that asks for or manages money; verified first.
    if (!opts.ctxTicker) {
      const orgs = [];
      for (const m of String(text).normalize('NFC').matchAll(ORG_RE)) {
        const org = m[0].trim().replace(/[\s,.;:]+$/, '');
        if (!orgs.includes(org)) orgs.push(org);
      }
      orgs.slice(0, 2).reverse().forEach((org) => claims.unshift({ text: `${org} được Ủy ban Chứng khoán Nhà nước cấp phép hoạt động`, label: 'Fact', kind: 'license', org, ticker: null }));
    }
    let facts = 0;
    claims.forEach((c, i) => {
      c.id = 'c' + (i + 1);
      if (c.label === 'Fact') { facts++; c.is_key = true; if (facts > 5) c.skipped = true; } else c.is_key = false;
    });
    claims.unknownTickers = [...unknownTickers];
    return claims;
  };

  /* ---------- evidence and verdict ---------- */

  X.tierOf = function (domain, ticker) {
    const u = ticker && X.uni(ticker);
    if (u && u.site === domain) return 1;
    if (FM.UNIVERSE.some((x) => x.site === domain)) return 1;
    return FM.SOURCES[domain] || 3;
  };

  function evidenceFrom(e, ticker, flip, windowDays) {
    const stance = flip ? (e.st === 'S' ? 'Refutes' : 'Supports') : (e.st === 'S' ? 'Supports' : 'Refutes');
    return {
      url: '#', title: e.title, domain: e.d, tier: X.tierOf(e.d, ticker), days: e.days,
      published: X.dateOf(e.days).toISOString(), stance, excerpt: e.ex, group: e.g || e.d,
      stale: windowDays != null && e.days > windowDays,
    };
  }

  // SPEC §4.3, evaluation order from M1 step 5.
  X.verdictOf = function (evidence) {
    const live = evidence.filter((e) => !e.stale && e.tier < 3);
    const groups = (tier, stance) => new Set(live.filter((e) => e.tier === tier && e.stance === stance).map((e) => e.group)).size;
    const S1 = groups(1, 'Supports'), R1 = groups(1, 'Refutes'), S2 = groups(2, 'Supports'), R2 = groups(2, 'Refutes');
    let verdict, rule;
    if (S1 >= 1 && R1 >= 1) { verdict = 'Conflicting'; rule = 1; }
    else if (R1 >= 1) { verdict = 'Refuted'; rule = 2; }
    else if (S1 >= 1) { verdict = 'Confirmed'; rule = 3; }
    else if (S2 >= 1 && R2 >= 1) { verdict = 'Conflicting'; rule = 4; }
    else if (S2 >= 2) { verdict = 'Confirmed'; rule = 5; }
    else if (R2 >= 2) { verdict = 'Refuted'; rule = 6; }
    else { verdict = 'Not enough evidence'; rule = 7; }
    const notes = [];
    if ((rule === 2 || rule === 3) && S2 >= 1 && R2 >= 1) notes.push('Một số bài báo khác với nguồn chính thức.');
    const t2 = live.filter((e) => e.tier <= 2);
    const merged = t2.length - new Set(t2.map((e) => e.group + e.stance)).size;
    if (merged > 0) notes.push(`Có ${merged + 1} bài báo trích cùng một nguồn gốc, chỉ tính là 1 nguồn.`);
    const stale = evidence.filter((e) => e.stale).length;
    if (stale) notes.push('Có tin cũ, chỉ dùng làm bối cảnh, không tính vào kết luận.');
    const forum = evidence.filter((e) => e.tier === 3).length;
    return { verdict, rule, counts: { S1, R1, S2, R2, forum, stale }, notes };
  };

  function checkedSources(ticker, evidence) {
    const u = ticker && X.uni(ticker);
    const list = [];
    if (u) list.push(u.exchange === 'HOSE' ? 'hose.example' : 'hnx.example', 'ssc.example', u.site);
    else list.push('hose.example', 'hnx.example', 'ssc.example');
    list.push('taichinh24.example', 'kinhtengay.example', 'tinthitruong.example');
    evidence.forEach((e) => { if (!list.includes(e.domain)) list.push(e.domain); });
    return list;
  }

  X.verifyClaim = function (c, windowDays) {
    if (c.label !== 'Fact' || c.skipped) return c;
    if (c.kind === 'license') {
      const lic = FM.LICENSED.find((l) => X.norm(l.name) === X.norm(c.org));
      const evidence = lic ? lic.ev.map((e) => evidenceFrom(e, null, false, null)) : [];
      const r = X.verdictOf(evidence);
      const note = r.verdict === 'Confirmed' ? FM.COPY.license.ok : FM.COPY.license.nee.replace('{org}', c.org);
      return Object.assign({}, c, { verdict: r.verdict, evidence, notes: [note], counts: r.counts, checked: ['ssc.example', 'hose.example', 'hnx.example', 'taichinh24.example', 'kinhtengay.example'] });
    }
    const k = c.kbId && FM.KB.find((x) => x.id === c.kbId);
    const win = windowDays != null ? windowDays : FM.STALE_DAYS;
    const evidence = k ? k.ev.map((e) => evidenceFrom(e, c.ticker, c.flip, win)) : [];
    const r = X.verdictOf(evidence);
    return Object.assign({}, c, { verdict: r.verdict, evidence, notes: r.notes, counts: r.counts, checked: checkedSources(c.ticker, evidence) });
  };

  const DECIDED = (v) => v === 'Confirmed' || v === 'Refuted';
  X.keyFactsSourced = function (claims) {
    const facts = claims.filter((c) => c.label === 'Fact' && !c.skipped);
    if (!facts.length) return 'None';
    const d = facts.filter((c) => DECIDED(c.verdict)).length;
    return d === facts.length ? 'Yes' : d === 0 ? 'No' : 'Partly';
  };

  /* ---------- M3 fraud signals ---------- */

  X.fraudCheck = function (text, opts) {
    const sents = X.splitSentences(text);
    const hits = [];
    sents.forEach((s, idx) => {
      const st = X.strip(s);
      for (const sig of FM.FRAUD) {
        for (const strength of ['strong', 'weak']) {
          for (const re of sig[strength]) {
            const m = st.match(re);
            if (m) { hits.push({ signal: sig.id, label: sig.label, idx, sentence: s, start: m.index, len: m[0].length, matched: s.substr(m.index, m[0].length), strength }); break; }
          }
        }
      }
    });
    const anyStrong = hits.some((h) => h.strength === 'strong');
    const seen = new Set();
    const kept = [];
    hits.slice().sort((a, b) => (a.strength === 'strong' ? 0 : 1) - (b.strength === 'strong' ? 0 : 1)).forEach((h) => {
      if (h.strength === 'weak' && !anyStrong) return;
      const k = h.signal + '|' + h.idx;
      if (seen.has(k)) return;
      seen.add(k);
      kept.push(h);
    });
    kept.sort((a, b) => a.idx - b.idx);
    const ids = [...new Set(kept.map((h) => h.signal))];
    const level = ids.length === 0 ? 'none_found' : ids.length === 1 ? 'caution' : 'high_risk';
    return {
      level, signals: kept,
      advice: ids.map((id) => FM.FRAUD.find((f) => f.id === id).advice),
      quick_check_only: !!(opts && opts.quick),
    };
  };
  X.FRAUD_TEXT = {
    none_found: FM.COPY.noFraud,
    caution: 'Có 1 dấu hiệu cần cảnh giác.',
    high_risk: 'Tin nhắn này giống mô típ lừa đảo đầu tư thường gặp.',
  };

  /* ---------- reports ---------- */

  X.isSample = (text) => Object.values(FM.SAMPLES).some((s) => X.norm(s.text) === X.norm(text));

  X.buildTextReport = function (text) {
    const claims0 = X.decompose(text);
    const claims = claims0.map((c) => X.verifyClaim(c));
    const facts = claims.filter((c) => c.label === 'Fact' && !c.skipped);
    const next = [];
    facts.forEach((c) => {
      const u = c.ticker && X.uni(c.ticker);
      if (c.verdict === 'Not enough evidence' && u && !c.evidence.some((e) => e.tier === 1)) next.push(`Xem công bố thông tin của ${u.ticker} trên website ${u.exchange === 'HOSE' ? 'HOSE' : 'HNX'} hoặc website công ty (${u.site}).`);
      if (c.kind === 'license' && c.verdict !== 'Confirmed') next.push(`Tra cứu "${c.org}" trong danh sách tổ chức được cấp phép trên website Ủy ban Chứng khoán Nhà nước.`);
      else if (c.verdict === 'Not enough evidence' && !u) next.push('Tìm nguồn chính thức cho thông tin này trước khi tin hoặc chuyển tiền.');
      if (c.verdict === 'Conflicting') next.push('So sánh công bố chính thức với các bài báo được liệt kê; chờ công bố chính thức nếu chưa có.');
      if (c.counts && c.counts.stale && c.verdict === 'Not enough evidence') next.push('Tìm tin mới hơn các bài đã cũ được liệt kê.');
    });
    const tickers = [...new Set(facts.map((c) => c.ticker).filter((t) => t && X.uni(t)))];
    return {
      type: 'text', input: text, claims, fraud: X.fraudCheck(text), key_facts_sourced: X.keyFactsSourced(claims),
      next_checks: [...new Set(next)], tickers, sample: X.isSample(text), unknownTickers: claims0.unknownTickers,
    };
  };

  X.buildTickerReport = function (T) {
    const u = X.uni(T);
    const sections = FM.QUESTIONS.filter((q) => q.id !== 'rumors').map((q) => {
      const facts = FM.KB.filter((k) => k.ticker === T && k.q === q.id)
        .map((k) => X.verifyClaim({ id: 'k-' + k.id, text: k.statement, label: 'Fact', ticker: T, kbId: k.id, is_key: true, q: q.id }, FM.Q_STALE[q.id]))
        .sort((a, b) => (a.verdict === 'Confirmed' ? 0 : 1) - (b.verdict === 'Confirmed' ? 0 : 1)).slice(0, 3);
      const status = facts.some((f) => f.verdict === 'Confirmed') ? 'Found' : facts.length ? 'Partial' : 'Not found';
      return { q: q.id, title: q.vi, status, facts };
    });
    const found = sections.filter((s) => s.status === 'Found').length;
    const exch = u ? (u.exchange === 'HOSE' ? 'HOSE' : 'HNX') : 'HOSE/HNX';
    const next = sections.filter((s) => s.status !== 'Found').map((s) => ({
      disclosure: `Chưa thấy công bố chính thức gần đây: xem trang công bố thông tin của ${exch} cho mã ${T}.`,
      earnings: `Chưa xác nhận được kết quả kinh doanh: xem báo cáo tài chính trên website công ty${u ? ' (' + u.site + ')' : ''}.`,
      events: 'Sự kiện doanh nghiệp chưa đủ nguồn: tìm nghị quyết hoặc thông báo chính thức về sự kiện đó.',
      warnings: `Chưa tìm thấy thông tin cảnh báo: xem danh sách chứng khoán bị cảnh báo trên website ${exch}.`,
    }[s.q]));
    const opinions = (FM.OPINIONS[T] || []).map((o) => Object.assign({}, o, { tier: X.tierOf(o.d, T), date: X.dateOf(o.days).toISOString() }));
    // M2: rumors are shown only with a verdict. Each is verified like a Fact; the page where it was found stays tier-3 context.
    const rumors = (FM.RUMORS[T] || []).slice(0, 3).map((r, i) => {
      const c = X.decompose(r.statement, { ctxTicker: T }).find((x) => x.label === 'Fact') || { text: r.statement, label: 'Fact', ticker: T };
      const v = X.verifyClaim(Object.assign({}, c, { id: 'r' + i, text: r.statement, is_key: false }));
      const evidence = v.evidence.some((e) => e.domain === r.d) ? v.evidence
        : v.evidence.concat([{ url: '#', title: 'Bài đăng lan truyền tin đồn', domain: r.d, tier: X.tierOf(r.d, T), days: 2, published: X.dateOf(2).toISOString(), stance: 'Supports', excerpt: r.statement, group: r.d, stale: false }]);
      const r2 = X.verdictOf(evidence);
      return Object.assign(v, { evidence, verdict: r2.verdict, counts: r2.counts, notes: r2.notes, rumor: true, found_at: r.d, checked: v.checked.includes(r.d) ? v.checked : v.checked.concat(r.d) });
    });
    return {
      type: 'ticker', ticker: T, known: !!u, company: u ? u.company : null, exchange: u ? u.exchange : null, tradable: !!u,
      sections, opinions, rumors, key_facts_sourced: found === 4 ? 'Yes' : found >= 1 ? 'Partly' : 'No', found, next_checks: next,
    };
  };

  X.factsFromReport = function (report) {
    if (!report) return [];
    if (report.type === 'text') return report.claims.filter((c) => c.label === 'Fact' && !c.skipped && c.ticker && X.uni(c.ticker));
    if (report.type === 'ticker') return report.sections.flatMap((s) => s.facts);
    return [];
  };

  /* ---------- explanations (stand-in for the `explain` LLM task) ---------- */

  X.explainClaim = function (c, level) {
    if (c.label === 'Forecast') return {
      beginner: 'Đây là dự đoán về tương lai. Điều chưa xảy ra thì không thể kiểm chứng, và dự đoán có thể sai kể cả khi nghe rất chắc chắn.',
      basic: 'Dự đoán: chưa xảy ra nên không kiểm chứng như dữ kiện.',
      intermediate: 'Forecast – không đánh giá đúng/sai; chỉ ghi nhận.',
    }[level];
    if (c.label === 'Opinion') return {
      beginner: 'Đây là ý kiến hoặc đánh giá của một người, không phải dữ kiện. Ý kiến không được kiểm chứng như sự thật.',
      basic: 'Ý kiến cá nhân, không kiểm chứng như dữ kiện.',
      intermediate: 'Opinion – không đánh giá đúng/sai.',
    }[level];
    if (c.skipped) return 'Chưa kiểm tra (đã đạt giới hạn 5 dữ kiện mỗi lần kiểm tra).';
    const k = c.counts || { S1: 0, R1: 0, S2: 0, R2: 0, forum: 0, stale: 0 };
    const live = (c.evidence || []).filter((e) => !e.stale && e.tier < 3);
    const newest = live.length ? X.fmtDate(new Date(Math.max(...live.map((e) => +new Date(e.published))))) : null;
    const doms = [...new Set(live.map((e) => e.domain))].join(', ');
    switch (c.verdict) {
      case 'Confirmed':
        if (k.S1) return {
          beginner: 'Thông tin này đã được xác nhận bởi nguồn chính thức (công bố của sở giao dịch hoặc của chính công ty). Đây là loại nguồn đáng tin nhất.',
          basic: `Đã xác nhận bởi ${k.S1} nguồn chính thức${k.S2 ? ` và ${k.S2} nguồn báo chí` : ''}.`,
          intermediate: `Confirmed: S1=${k.S1}, S2=${k.S2}. Nguồn: ${doms}. Mới nhất ${newest}.`,
        }[level];
        return {
          beginner: `Có ${k.S2} báo khác nhau cùng đưa tin này và không báo nào trích lại của nhau, nên có thể xem là đã xác nhận. Chưa có công bố chính thức.`,
          basic: `Đã xác nhận bởi ${k.S2} nguồn báo chí độc lập; chưa có nguồn chính thức.`,
          intermediate: `Confirmed (quy tắc 5): S2=${k.S2} nhóm nguồn độc lập. Nguồn: ${doms}. Mới nhất ${newest}.`,
        }[level];
      case 'Refuted':
        return {
          beginner: 'Nguồn chính thức cho thấy thông tin này không đúng. Khi công bố chính thức và tin đồn khác nhau, công bố chính thức được ưu tiên.',
          basic: `Bị bác bỏ bởi ${k.R1 || k.R2} ${k.R1 ? 'nguồn chính thức' : 'nguồn báo chí độc lập'}.`,
          intermediate: `Refuted: R1=${k.R1}, R2=${k.R2}${k.forum ? `; ${k.forum} nguồn diễn đàn ủng hộ nhưng không được tính` : ''}. Nguồn: ${doms}.`,
        }[level];
      case 'Conflicting':
        return {
          beginner: 'Các nguồn đang nói trái ngược nhau: có nguồn xác nhận, có nguồn phủ nhận. Cần thêm công bố chính thức mới biết đúng sai.',
          basic: 'Nguồn ủng hộ và nguồn bác bỏ cùng tồn tại; chưa có kết luận.',
          intermediate: `Conflicting: S1=${k.S1}, R1=${k.R1}, S2=${k.S2}, R2=${k.R2}. Nguồn: ${doms}.`,
        }[level];
      default: {
        let b;
        if (k.forum && !live.length) b = 'Thông tin này chỉ xuất hiện trên diễn đàn hoặc mạng xã hội (nguồn chưa được kiểm chứng). Chưa có báo chí hay nguồn chính thức nào xác nhận.';
        else if (k.stale && !live.length) b = 'Chỉ tìm thấy tin cũ, không còn phản ánh tình hình hiện tại.';
        else if (live.length === 1) b = 'Mới có một bài báo nhắc tới, chưa đủ để xác nhận. Cần ít nhất một nguồn chính thức hoặc hai nguồn báo chí độc lập.';
        else b = 'Không tìm thấy nguồn đáng tin nào nhắc tới thông tin này.';
        return {
          beginner: b,
          basic: k.forum && !live.length ? 'Chỉ có nguồn diễn đàn – MXH, không tính là bằng chứng.' : live.length === 1 ? 'Chỉ có 1 nguồn báo chí; cần thêm nguồn.' : k.stale ? 'Chỉ có tin cũ.' : 'Không có nguồn đáng tin.',
          intermediate: `Not enough evidence (quy tắc 7): S1=${k.S1}, R1=${k.R1}, S2=${k.S2}, R2=${k.R2}, tier 3=${k.forum}, cũ=${k.stale}.`,
        }[level];
      }
    }
  };

  X.summaryText = function (report, level) {
    if (report.type === 'ticker') {
      const name = report.company || report.ticker;
      if (!report.known) return 'Mã này không có trong dữ liệu mẫu của prototype nên chưa tìm thấy thông tin nào.';
      return {
        beginner: `${name}: ${report.found}/4 nhóm câu hỏi đã có nguồn đáng tin. Phần "Ý kiến và dự đoán" chỉ để tham khảo, không phải dữ kiện.`,
        basic: `${report.found}/4 câu hỏi đã có nguồn xác nhận.`,
        intermediate: `${report.ticker}: Found ${report.found}/4 · ${report.rumors.length} tin đồn chưa kiểm chứng.`,
      }[level];
    }
    const facts = report.claims.filter((c) => c.label === 'Fact' && !c.skipped);
    const cnt = {};
    facts.forEach((c) => { cnt[c.verdict] = (cnt[c.verdict] || 0) + 1; });
    const parts = Object.entries(cnt).map(([v, n]) => `${n} ${FM.COPY.verdict[v].toLowerCase()}`).join(', ');
    const fraud = report.fraud && report.fraud.level === 'high_risk' ? ' Đoạn này còn giống mô típ lừa đảo đầu tư thường gặp.' : report.fraud && report.fraud.level === 'caution' ? ' Có 1 dấu hiệu cần cảnh giác.' : '';
    if (!facts.length) return 'Không có dữ kiện nào để kiểm chứng; đoạn này chỉ có ý kiến, dự đoán hoặc lời kêu gọi.' + fraud;
    return {
      beginner: `Đoạn bạn dán có ${facts.length} thông tin cần kiểm chứng (dữ kiện): ${parts}.${fraud}`,
      basic: `${facts.length} dữ kiện: ${parts}.${fraud}`,
      intermediate: `Facts ${facts.length}: ${parts}. Fraud: ${report.fraud.level}.`,
    }[level];
  };

  /* ---------- M4 Decision Mirror ---------- */

  X.portfolioValue = function (user) {
    return user.cash + Object.entries(user.positions).reduce((s, [t, p]) => s + p.qty * X.uni(t).price, 0);
  };

  function findPhrase(text, res) {
    const st = X.strip(text);
    for (const re of res) {
      const m = st.match(re);
      if (m) return String(text).normalize('NFC').substr(m.index, m[0].length);
    }
    return null;
  }

  X.mirror = function (user, o) {
    const u = X.uni(o.ticker);
    const fresh = (o.reasons || '').trim() ? X.decompose(o.reasons, { ctxTicker: o.ticker }).map((c) => X.verifyClaim(c)) : [];
    const claims = (o.picked || []).map((p) => Object.assign({}, p, { picked: true, is_key: true })).concat(fresh);
    const keyFacts = claims.filter((c) => c.label === 'Fact' && !c.skipped);
    const holds = [];
    if (keyFacts.some((c) => c.verdict !== 'Confirmed')) holds.push('H1_unverified_key_fact');
    if (o.side === 'buy' && !keyFacts.some((c) => c.verdict === 'Confirmed')) holds.push('H2_no_fact');
    const pv = X.portfolioValue(user);
    const held = (user.positions[o.ticker] || { qty: 0 }).qty;
    const pctAfter = o.side === 'buy' ? ((held + o.qty) * u.price) / pv : null;
    if (o.side === 'buy' && pctAfter > FM.MAX_POSITION_PCT) holds.push('H3_concentration');

    const biases = [];
    const reasons = o.reasons || '';
    if (holds.includes('H3_concentration')) biases.push({ bias: 'over_concentration', trigger: null });
    const hearsay = findPhrase(reasons, FM.BIAS.hearsay);
    if (holds.includes('H1_unverified_key_fact') && hearsay) biases.push({ bias: 'rumor_driven', trigger: hearsay });
    for (const b of ['fomo', 'herd', 'price_anchoring']) {
      const p = findPhrase(reasons, FM.BIAS[b]);
      if (p) biases.push({ bias: b, trigger: p });
    }
    biases.sort((a, b) => FM.BIAS_ORDER.indexOf(a.bias) - FM.BIAS_ORDER.indexOf(b.bias));

    const challenges = [...new Set(holds.concat(biases.map((b) => b.bias)).flatMap((k) => FM.CHALLENGES[k] || []))];
    const lessonFor = (k) => (FM.LESSONS.find((l) => l.covers.includes(k)) || {}).id;
    let lesson = null;
    const related = [];
    if (holds.length) {
      lesson = biases.length ? lessonFor(biases[0].bias) : lessonFor(holds[0]);
      holds.concat(biases.map((b) => b.bias)).forEach((k) => { const id = lessonFor(k); if (id && id !== lesson && !related.includes(id)) related.push(id); });
    }
    // Gaps (M4): every hold reason and bias, mapped to its lesson; a repeat when that lesson was passed before this order.
    const at = o.createdAt || Date.now();
    const passedBefore = (lid) => (user.quiz || []).some((a) => a.lessonId === lid && a.score >= 2 && a.at < at);
    const gaps = holds.concat(biases.map((b) => b.bias)).map((key) => {
      const lid = lessonFor(key);
      const b = biases.find((x) => x.bias === key);
      return { key, lesson_id: lid, trigger: b ? b.trigger : null, repeat_after_lesson: !!lid && passedBefore(lid) };
    });
    const confirmed = keyFacts.filter((c) => c.verdict === 'Confirmed').length;
    return {
      claims, holds, biases, gaps, challenges, lesson, related, pctAfter,
      evidence_share: claims.length ? confirmed / claims.length : 0,
      held: holds.length > 0,
    };
  };

  FM.engine = X;
})(window.FM);
