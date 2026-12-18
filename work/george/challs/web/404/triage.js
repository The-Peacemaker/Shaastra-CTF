// Staff triage: the vault UI. All rendering/search/paging is client-side; the server re-validates every action.
export async function start(root) {
  const api = window.nf.api;
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  document.title = 'Triage queue';
  root.classList.add('wide');
  let teams = [], me = null, etag = null, page = 0, filter = '', note = '';
  const PS = 25;
  async function loadSnap() {
    const h = {};
    const [r, j] = await api('/api/vault/snapshot', etag ? { headers: { 'If-None-Match': etag } } : {});
    if (r.status === 304) return;
    if (!j.teams) { note = j.message || 'could not load the queue'; return; }
    etag = r.headers.get('ETag'); teams = j.teams;
  }
  async function loadMe() { const [, j] = await api('/api/vault/me'); if (j.ok) me = j; else note = j.message || ''; }
  function view() {
    if (!me) { root.innerHTML = '<p class="err">' + esc(note || 'loading…') + '</p>'; return; }
    const R = me.rules, mine_ruins = new Set(me.ruined.map(x => x.id));
    const f = filter.toLowerCase();
    const list = teams.filter(t => !f || t[1].toLowerCase().includes(f));
    const pages = Math.max(1, Math.ceil(list.length / PS)); if (page >= pages) page = pages - 1;
    const rows = list.slice(page * PS, page * PS + PS).map(t => {
      const [id, name, ru] = t, mine = id === me.id, byme = mine_ruins.has(id), flag = mine && me.own_flag;
      let cell = flag ? '<code>' + esc(flag) + '</code>' : byme ? '<small>ruined by you</small>' : '******';
      let btns = '';
      if (mine) {
        btns += `<button class="btn" data-a="unhide" ${me.can_unhide ? '' : 'disabled'}>Unhide</button>`;
        if (R.self_ruin_allowed && !me.self_ruined) btns += ` <button data-a="ruin" data-id="${esc(id)}" class="btn danger">Ruin</button>`;
      } else if (!byme) btns = `<button data-a="ruin" data-id="${esc(id)}" class="btn danger" ${me.count >= R.max_ruins ? 'disabled' : ''}>Ruin</button>`;
      return `<tr class="${ru ? 'ru' : ''}"><td>${esc(name)}${mine ? ' <b>(you)</b>' : ''}${ru ? ' <small>ruined</small>' : ''}</td><td>${cell}</td><td>${btns}</td></tr>`;
    }).join('');
    root.innerHTML = `<h2>Triage queue</h2>
<p>Teams that don't have the flag yet. Ruin at least <b>${R.min_ruins}</b> (max <b>${R.max_ruins}</b>) other teams to unhide your own flag. A ruined team's solve is worth <b>${100 - R.ruined_score_loss_pct}%</b>. Ruining a team that's already ruined costs <b>you ${R.duplicate_ruin_penalty_pct}%</b> of your score.</p>
<p>You: <b>${esc(me.name)}</b> · ruins <b>${me.count}/${R.max_ruins}</b> (need ${R.min_ruins}) · penalty <b>${me.penalty_pct}%</b>${me.self_ruined ? ' · <b>you ruined yourself</b>' : ''}${me.solved ? ' · solved' : ''}</p>
${me.own_flag ? '<p>Your flag: <code>' + esc(me.own_flag) + '</code> (your team has left the list: nobody can ruin you now)</p>' : ''}
<p class="err">${esc(note)}</p>
<div class="bar"><input id="q" placeholder="search teams" value="${esc(filter)}"><span>${list.length} teams · page ${page + 1}/${pages} <button class="btn" data-a="prev">‹</button> <button class="btn" data-a="next">›</button></span></div>
<table><tr><th>Team</th><th>Flag</th><th></th></tr>${rows}</table>`;
    const q = root.querySelector('#q');
    q.oninput = () => { filter = q.value; page = 0; const p = q.selectionStart; view(); const n = root.querySelector('#q'); n.focus(); n.setSelectionRange(p, p); };
  }
  async function act(a, id) {
    note = '';
    if (a === 'prev') { page = Math.max(0, page - 1); return view(); }
    if (a === 'next') { page++; return view(); }
    if (a === 'unhide') {
      const [r, j] = await api('/api/vault/unhide', { method: 'POST', body: '{}' });
      if (!j.ok) note = j.message; else { me.own_flag = j.flag; me.self_ruined_view = true; note = 'Your flag: ' + j.flag; }
      return view();
    }
    if (a === 'ruin') {
      const t = teams.find(x => x[0] === id), self = id === me.id;
      if (!confirm(self ? 'Ruin YOURSELF? You will reveal your flag but it will be worth less.' : `Ruin ${t ? t[1] : id}? Their solve will be worth less.`)) return;
      const [r, j] = await api('/api/vault/ruin', { method: 'POST', body: JSON.stringify({ target: id }) });
      if (!j.ok) note = j.message;
      else { me = j.me; if (j.result === 'already_ruined') note = `That team was already ruined. Penalty on you is now ${j.penalty_pct}%.`; if (t && j.result !== 'already_ruined') t[2] = 1; }
      return view();
    }
  }
  root.onclick = e => { const b = e.target.closest('button[data-a]'); if (b) act(b.dataset.a, b.dataset.id); };
  await Promise.all([loadSnap(), loadMe()]); view();
  setInterval(async () => { await loadSnap(); view(); }, 5000);
}
