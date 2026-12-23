// ================= CivicAI chat + voice + AI brain panel =================
const box = document.getElementById('messages');
const input = document.getElementById('input');
const brain = document.getElementById('brainBody');
let voiceLang = 'en-IN';
let speakOn = false;
let busy = false;

function scroll() { box.scrollTop = box.scrollHeight; }
function addMsg(html, who) {
  const d = document.createElement('div');
  d.className = 'msg ' + who;
  d.innerHTML = html;
  box.appendChild(d); scroll();
  return d;
}
function typing() {
  return addMsg('<span class="typing"><i></i><i></i><i></i></span>', 'bot');
}
const sleep = ms => new Promise(r => setTimeout(r, ms));

function speak(html) {
  if (!speakOn || !window.speechSynthesis) return;
  const tmp = document.createElement('div'); tmp.innerHTML = html;
  const text = tmp.textContent.replace(/[\u{1F300}-\u{1FAFF}☀-➿]/gu, '');
  const u = new SpeechSynthesisUtterance(text);
  u.lang = /[ऀ-ॿ]/.test(text) ? 'hi-IN' : 'en-IN';
  speechSynthesis.speak(u);
}

async function send(text) {
  text = (text || '').trim();
  if (!text || busy) return;
  busy = true;
  document.getElementById('examples').style.display = 'none';
  box.querySelectorAll('.chips').forEach(c => c.remove());
  addMsg(esc(text), 'user');
  input.value = '';
  const t = typing();
  try {
    const [r] = await Promise.all([api('/api/chat', {message: text}), sleep(650)]);
    t.remove();
    await render(r);
  } catch (e) { t.remove(); addMsg('⚠️ ' + esc(e.message), 'bot'); }
  busy = false;
  input.focus();
}

async function render(r) {
  if (r.analysis) showBrain(r.analysis);
  for (const m of r.messages) {
    addMsg(m, 'bot'); speak(m);
    await sleep(350);
  }
  if (r.card) showCard(r.card);
  if (r.chips && r.chips.length) showChips(r.chips);
}

function showChips(chips) {
  const w = document.createElement('div'); w.className = 'chips';
  chips.forEach(c => {
    const b = document.createElement('button'); b.textContent = c;
    b.onclick = () => {
      w.remove();
      if (c.startsWith('Open tracking: ')) { location.href = '/track/' + c.split(': ')[1]; return; }
      send(c);
    };
    w.appendChild(b);
  });
  box.appendChild(w); scroll();
}

function showCard(c) {
  const d = document.createElement('div'); d.className = 'summary-card';
  d.innerHTML = `<div class="top">📝 Complaint Summary</div>
    <table>
      <tr><td>Problem</td><td>${esc(c.description)}</td></tr>
      <tr><td>Location</td><td>📍 ${esc(c.location)}</td></tr>
      <tr><td>Category</td><td>${esc(c.category)} → <b>${esc(c.subtype)}</b></td></tr>
      <tr><td>Department</td><td>🏢 ${esc(c.department)}</td></tr>
      <tr><td>Priority</td><td><span class="badge p-${c.priority}">${c.priority}</span> severity ${c.severity}/100</td></tr>
      <tr><td>Deadline</td><td>⏱️ within <b>${c.deadline_hours} hours</b></td></tr>
      ${c.duration ? `<tr><td>Issue since</td><td>~${c.duration} hours</td></tr>` : ''}
    </table>
    <div class="acts"><button class="btn green" id="submitBtn">✅ Submit complaint</button>
      <button class="btn ghost" id="editBtn">✏️ Add detail</button>
      <button class="btn ghost" id="cancelBtn">✖</button></div>`;
  box.appendChild(d); scroll();
  d.querySelector('#submitBtn').onclick = async (e) => {
    e.target.disabled = true; e.target.textContent = 'Submitting…';
    try {
      const r = await api('/api/submit', {});
      d.querySelector('.acts').remove();
      markPipeline(8);
      await render(r);
      confetti();
    } catch (err) { toast(err.message); e.target.disabled = false; }
  };
  d.querySelector('#editBtn').onclick = () => { d.querySelector('.acts').remove(); addMsg('Sure — type any extra detail and I will update the analysis. ✏️', 'bot'); input.focus(); };
  d.querySelector('#cancelBtn').onclick = () => { d.querySelector('.acts').remove(); send('cancel'); };
}

// ------------------------------------------------ AI brain panel
function ring(score, color) {
  const r = 34, c = 2 * Math.PI * r, off = c * (1 - score / 100);
  return `<svg width="90" height="90" viewBox="0 0 90 90"><circle cx="45" cy="45" r="${r}" stroke="#252e5e" stroke-width="9" fill="none"/>
    <circle cx="45" cy="45" r="${r}" stroke="${color}" stroke-width="9" fill="none" stroke-linecap="round" stroke-dasharray="${c}" stroke-dashoffset="${c}"
      transform="rotate(-90 45 45)" style="transition:stroke-dashoffset 1s ease" data-off="${off}"/>
    <text x="45" y="51" text-anchor="middle" fill="#fff" font-size="20" font-weight="800">${score}</text></svg>`;
}
const PRI_COLOR = {Critical: '#ff4d6a', High: '#ff8a3d', Medium: '#f5c030', Low: '#3dd68c'};
const STEPS = ['Language detected', 'Category classified (ML)', 'Sub-type identified', 'Location extracted', 'Duration understood',
  'Duplicate / repeat check', 'Severity scored', 'Department & deadline assigned', 'Ticket created'];
function markPipeline(n) {
  document.querySelectorAll('#pipe div').forEach((d, i) => d.classList.toggle('on', i <= n));
}

function showBrain(a) {
  const loc = a.location ? '📍 ' + esc(a.location) : '<span style="color:#ff8a3d">missing → asking citizen</span>';
  const dur = a.duration_hours != null ? `~${a.duration_hours} h ${a.duration_text ? '(“' + esc(a.duration_text) + '”)' : ''}` : '<span style="color:#8d95c7">not mentioned</span>';
  const sim = a.similar_open.length ? `${a.similar_open.length} similar open complaint(s) in same area → priority boosted<br>` +
      a.similar_open.map(s => `<span class="kw">${s.id} · ${s.similarity}%</span>`).join('') : 'No duplicate found';
  const rep = a.similar_resolved.length ? `<div style="color:#ffb86b;margin-top:6px">⚠️ Re-appeared after ${a.similar_resolved[0].id} was resolved → flagged for review</div>` : '';
  brain.innerHTML = `
    <div class="blk"><h5>Processing pipeline</h5><div class="pipeline" id="pipe">${STEPS.map(s => `<div>${s}</div>`).join('')}</div></div>
    <div class="blk"><h5>1 · Language</h5><div class="big">${esc(a.language_name)}</div></div>
    <div class="blk"><h5>2 · Category (ML model + keyword lexicon)</h5>
      ${a.top3.map(t => `<div class="row"><span>${esc(t.category)}</span><b>${t.prob}%</b></div><div class="bar"><i style="width:0" data-w="${t.prob}"></i></div>`).join('')}
      <div class="small" style="color:#8d95c7">Words that decided it:</div>
      ${(a.keywords.length ? a.keywords : ['(none)']).map(k => `<span class="kw">${esc(k)}</span>`).join('')}
    </div>
    <div class="blk"><h5>3 · Understanding</h5>
      <div class="row"><span>Sub-type</span><b>${esc(a.subtype)}</b></div>
      <div class="row"><span>Location</span><b>${loc}</b></div>
      <div class="row"><span>Duration</span><b>${dur}</b></div>
    </div>
    <div class="blk"><h5>4 · Duplicate & repeat check</h5><div class="small">${sim}</div>${rep}</div>
    <div class="blk"><h5>5 · Severity score (hybrid, 0-100)</h5>
      <div class="gauge">${ring(a.severity, PRI_COLOR[a.priority])}
        <div><div class="big" style="color:${PRI_COLOR[a.priority]}">${a.priority}</div><div class="small" style="color:#8d95c7">Resolve within ${a.deadline_hours} h</div></div></div>
      ${a.breakdown.map(b => `<div class="row small" style="margin-top:6px"><span>${b.factor}</span><b>${b.points}/${b.max}</b></div>
        <div class="bar"><i style="width:0" data-w="${100 * b.points / b.max}"></i></div><div class="small" style="color:#6f78ad;margin-top:-4px">${esc(b.detail)}</div>`).join('')}
    </div>
    <div class="blk"><h5>6 · Routing</h5><div class="big">🏢 ${esc(a.department)}</div><div class="small" style="color:#8d95c7">Responsible officer: ${esc(a.officer)}</div></div>`;
  requestAnimationFrame(() => setTimeout(() => {
    brain.querySelectorAll('.bar i').forEach(i => i.style.width = i.dataset.w + '%');
    brain.querySelectorAll('circle[data-off]').forEach(c => c.style.strokeDashoffset = c.dataset.off);
  }, 50));
  // animate pipeline
  const last = a.location ? 7 : 2;
  let i = -1;
  const iv = setInterval(() => { i++; markPipeline(i); if (i >= last) clearInterval(iv); }, 140);
}

function confetti() {
  for (let i = 0; i < 40; i++) {
    const s = document.createElement('div');
    s.textContent = ['🎉', '✨', '✅', '🟠', '🟢'][i % 5];
    s.style.cssText = `position:fixed;left:${Math.random() * 100}vw;top:-20px;font-size:${14 + Math.random() * 14}px;z-index:200;transition:transform 2.2s ease-in, opacity 2.2s;pointer-events:none`;
    document.body.appendChild(s);
    requestAnimationFrame(() => { s.style.transform = `translateY(${100 + Math.random() * 20}vh) rotate(${Math.random() * 720}deg)`; s.style.opacity = '0.2'; });
    setTimeout(() => s.remove(), 2400);
  }
}

// ------------------------------------------------ voice input (Web Speech API - works in Chrome / Edge)
const mic = document.getElementById('mic');
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
let rec = null;
mic.onclick = () => {
  if (!SR) { toast('Voice input needs Google Chrome or Microsoft Edge'); return; }
  if (rec) { rec.stop(); return; }
  rec = new SR();
  rec.lang = voiceLang; rec.interimResults = true; rec.continuous = false;
  mic.classList.add('rec'); input.placeholder = voiceLang === 'hi-IN' ? 'बोलिए… सुन रहा हूँ 🎧' : 'Listening… speak now 🎧';
  let finalText = '';
  rec.onresult = e => {
    let txt = '';
    for (const r of e.results) { txt += r[0].transcript; if (r.isFinal) finalText = txt; }
    input.value = txt;
  };
  rec.onerror = e => toast('Mic: ' + e.error);
  rec.onend = () => {
    mic.classList.remove('rec'); rec = null; input.placeholder = 'Type your problem… / अपनी समस्या लिखें…';
    if ((finalText || input.value).trim()) send(finalText || input.value);
  };
  rec.start();
};
document.querySelectorAll('.lang-toggle button').forEach(b => b.onclick = () => {
  document.querySelectorAll('.lang-toggle button').forEach(x => x.classList.remove('on'));
  b.classList.add('on'); voiceLang = b.dataset.l;
});
document.getElementById('speakBtn').onclick = (e) => {
  speakOn = !speakOn; e.target.textContent = speakOn ? '🔊' : '🔇';
  toast(speakOn ? 'Replies will be read aloud' : 'Read-aloud off');
};

// ------------------------------------------------ wiring
document.getElementById('composer').onsubmit = e => { e.preventDefault(); send(input.value); };
document.querySelectorAll('#examples button').forEach(b => b.onclick = () => send(b.textContent));
(async () => {
  const t = typing(); await sleep(500); t.remove();
  addMsg(`Hello ${esc(ME.name.split(' ')[0])}! 👋 I am <b>CivicAI</b>. Tell me your problem in your own words — English, हिंदी or Hinglish.<br>You can also press 🎤 and speak.`, 'bot');
  input.focus();
})();
