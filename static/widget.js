/* Add to any page: <script src="https://your-server/widget.js" data-title="Help" defer></script> */
(() => {
  const script = document.currentScript, api = new URL(script.src).origin, KEY = 'support-chat-id';
  const memory = { get() { try { return localStorage.getItem(KEY) } catch { return null } }, set(v) { try { localStorage.setItem(KEY, v) } catch {} } };
  let id = memory.get(), loaded = false;
  // Shadow DOM keeps the host page's styles and the widget's styles apart.
  const host = document.body.appendChild(document.createElement('div')), root = host.attachShadow({ mode: 'open' });
  const icon = (path) => `<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${path}</svg>`;
  root.innerHTML = `<style>
  *{box-sizing:border-box}
  :host{--accent:#0b6480;--on-accent:#fff;--ink:#10242c;--soft:#3d545e;font:15px/1.5 var(--support-chat-font,-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif);color:var(--ink)}
  button,input{font:inherit;color:inherit}button{cursor:pointer}:focus-visible{outline:3px solid var(--accent);outline-offset:2px}[hidden]{display:none!important}
  /* Glass: a tinted blur of the page behind, a bright rim where light would catch the edge, and a soft shadow.
     The tint stays strong enough to keep text readable over a dark page. */
  .glass{background:linear-gradient(160deg,#ffffffc7,#ffffff9e);-webkit-backdrop-filter:blur(26px) saturate(180%);backdrop-filter:blur(26px) saturate(180%);
    border:1px solid #ffffff8c;box-shadow:inset 0 1px 0 #fff,inset 1px 0 0 #ffffff80,inset 0 -1px 0 #ffffff59,0 24px 60px -12px #06202b66,0 4px 14px #06202b24}
  .open{position:fixed;right:20px;bottom:20px;display:flex;align-items:center;gap:10px;border-radius:99px;padding:9px 20px 9px 9px;font-weight:600;z-index:9999;transition:transform .2s}
  .open:hover{transform:translateY(-2px)}.open:active{transform:scale(.97)}
  .orb{display:grid;place-items:center;width:36px;height:36px;border-radius:50%;background:var(--accent);color:var(--on-accent);box-shadow:inset 0 1px 0 #ffffff66;flex:none}svg{display:block}
  .box{position:fixed;right:20px;bottom:20px;width:min(390px,calc(100vw - 24px));height:min(620px,calc(100vh - 40px));border-radius:28px;display:flex;flex-direction:column;overflow:hidden;z-index:9999;transform-origin:100% 100%;animation:grow .34s cubic-bezier(.2,1.1,.3,1)}
  @keyframes grow{from{opacity:0;transform:scale(.86) translateY(16px)}}
  header{display:flex;align-items:center;gap:12px;padding:16px 16px 10px;font-weight:650;font-size:17px}header .name{flex:1;overflow-wrap:anywhere}
  .close{display:grid;place-items:center;width:36px;height:36px;border:0;border-radius:50%;background:#10242c14}.close:hover{background:#10242c26}
  .log{flex:1;overflow:auto;padding:10px 16px 16px;display:flex;flex-direction:column;gap:10px;scrollbar-width:thin}
  .m{max-width:86%;padding:10px 14px;border-radius:20px 20px 20px 6px;background:#ffffffd9;box-shadow:0 1px 2px #06202b1a;white-space:pre-wrap;overflow-wrap:anywhere;align-self:flex-start}
  .user{align-self:flex-end;border-radius:20px 20px 6px 20px;background:var(--accent);color:var(--on-accent)}
  .src{display:block;margin-top:6px;font-size:13px;color:var(--soft)}
  .chips{display:flex;flex-direction:column;align-items:flex-start;gap:8px;margin-top:2px}
  .chip,.more{border:1px solid #ffffffd9;border-radius:99px;background:#ffffffa6;padding:7px 14px;font-size:14px;font-weight:550;text-align:left;box-shadow:0 1px 2px #06202b14}.chip:hover,.more:hover{background:#fff}.more{align-self:flex-start}
  .typing{display:flex;gap:5px;padding:15px 16px}.typing i{width:7px;height:7px;border-radius:50%;background:var(--soft);animation:blink 1.1s infinite}.typing i:nth-child(2){animation-delay:.15s}.typing i:nth-child(3){animation-delay:.3s}
  @keyframes blink{0%,70%,100%{opacity:.25}35%{opacity:1}}
  form{display:flex;gap:6px;align-items:center}input{flex:1;min-width:0;border:0;background:none;padding:8px 4px 8px 14px}input:focus-visible{outline:0}input::placeholder{color:var(--soft);opacity:1}
  .ask,.mail{border-radius:99px;background:#ffffffd1;border:1px solid #fff;padding:5px;box-shadow:0 1px 3px #06202b1f}.ask{margin:0 14px 14px}.ask:focus-within,.mail:focus-within{box-shadow:0 0 0 2px var(--accent)}
  form button{border:0;border-radius:99px;background:var(--accent);color:var(--on-accent);font-weight:600;padding:8px 16px;min-height:38px}.ask button{width:38px;padding:0;display:grid;place-items:center;flex:none}button:disabled{opacity:.55}
  @media(prefers-reduced-transparency:reduce){.glass{background:#f3f7f9;-webkit-backdrop-filter:none;backdrop-filter:none}}
  @media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}</style>
  <button class="open glass"><span class="orb">${icon('<path d="M4 5.5h16v10.5H11l-4.5 3.5V16H4z"/>')}</span>Chat with us</button>
  <section class="box glass" role="dialog" aria-label="Support chat" hidden><header><span class="orb">${icon('<path d="M4 5.5h16v10.5H11l-4.5 3.5V16H4z"/>')}</span><span class="name"></span><button class="close" aria-label="Close chat">${icon('<path d="M6 9l6 6 6-6"/>')}</button></header>
  <div class="log" aria-live="polite"></div><form class="ask"><input aria-label="Your question" placeholder="Ask a question" minlength="2" maxlength="500" required><button aria-label="Send">${icon('<path d="M12 19V5M6 11l6-6 6 6"/>')}</button></form></section>`;
  const $ = (s) => root.querySelector(s), log = $('.log'), ask = $('.ask');
  $('.name').textContent = script.dataset.title || 'Help';
  // data-accent="#7a1fa2" sets the brand color. Text on top of it switches to dark or white, whichever has more contrast.
  const accent = /^#[0-9a-f]{6}$/i.exec(script.dataset.accent || '');
  if (accent) {
    const [r, g, b] = [1, 3, 5].map((i) => parseInt(accent[0].slice(i, i + 2), 16) / 255).map((c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
    host.style.setProperty('--accent', accent[0]);
    host.style.setProperty('--on-accent', 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.19 ? '#10242c' : '#fff');
  }
  const add = (text, role, sources = []) => {
    const el = document.createElement('div'); el.className = `m ${role}`; el.textContent = text;
    if (sources.length) { const s = el.appendChild(document.createElement('span')); s.className = 'src'; s.textContent = `From: ${sources.join(', ')}`; }
    log.append(el); log.scrollTop = log.scrollHeight;
  };
  const call = async (path, body) => {
    const res = await fetch(api + path, body && { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) });
    if (!res.ok) throw new Error(res.status === 429 ? 'Too many messages. Please wait a minute.' : 'Something went wrong. Please try again.');
    return res.json();
  };
  function offerTicket(question) {
    root.querySelectorAll('.mail, .more').forEach((f) => f.remove());
    const f = document.createElement('form'); f.className = 'mail';
    f.innerHTML = '<input type="email" aria-label="Your email" placeholder="you@example.com" required><button>Ask the team</button>';
    f.onsubmit = async (e) => {
      e.preventDefault(); const button = f.querySelector('button'); button.disabled = true;
      try { await call('/api/tickets', { conversation_id: id, email: f.querySelector('input').value, note: question }); f.remove(); add('Thanks. Our team will reply by email.', 'bot'); }
      catch (err) { add(err.message, 'bot'); button.disabled = false; }
    };
    log.append(f); log.scrollTop = log.scrollHeight;
  }
  /* A matching article is not always the right answer, so a person is always one click away. */
  function offerHelp(question) {
    root.querySelectorAll('.more, .mail').forEach((b) => b.remove());
    const b = document.createElement('button'); b.className = 'more'; b.textContent = 'Not what you needed? Ask the team';
    b.onclick = () => { b.remove(); offerTicket(question); };
    log.append(b); log.scrollTop = log.scrollHeight;
  }
  /* data-suggestions="First question?|Second question?" shows starter questions in a new chat. */
  function suggest() {
    const list = (script.dataset.suggestions || '').split('|').map((q) => q.trim()).filter(Boolean).slice(0, 4);
    if (!list.length) return;
    const chips = document.createElement('div'); chips.className = 'chips';
    chips.append(...list.map((q) => { const b = document.createElement('button'); b.className = 'chip'; b.textContent = q; b.onclick = () => send(q); return b; }));
    log.append(chips);
  }
  $('.open').onclick = async () => {
    $('.open').hidden = true; $('.box').hidden = false; ask.querySelector('input').focus();
    if (loaded) return; loaded = true;
    add('Hi! How can we help?', 'bot');
    if (id) try { (await call(`/api/chat/${encodeURIComponent(id)}`)).forEach((m) => add(m.text, m.role)); } catch { id = null; }
    if (!id) suggest();
  };
  $('.close').onclick = () => { $('.box').hidden = true; $('.open').hidden = false; $('.open').focus(); };
  async function send(question) {
    const input = ask.querySelector('input'), button = ask.querySelector('button');
    if (question.length < 2 || button.disabled) return;
    root.querySelectorAll('.chips, .more, .mail').forEach((e) => e.remove());
    input.value = ''; add(question, 'user'); button.disabled = true;
    const typing = document.createElement('div'); typing.className = 'm typing'; typing.setAttribute('aria-label', 'Writing a reply'); typing.innerHTML = '<i></i><i></i><i></i>';
    log.append(typing); log.scrollTop = log.scrollHeight;
    try { const r = await call('/api/chat', { question, conversation_id: id }); typing.remove(); id = r.conversation_id; memory.set(id); add(r.answer, 'bot', r.sources); if (r.answered) offerHelp(question); else offerTicket(question); }
    catch (err) { typing.remove(); add(err.message, 'bot'); input.value = question; }
    finally { button.disabled = false; input.focus(); }
  }
  ask.onsubmit = (e) => { e.preventDefault(); send(ask.querySelector('input').value.trim()); };
})();
