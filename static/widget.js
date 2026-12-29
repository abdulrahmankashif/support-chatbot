/* Add to any page: <script src="https://your-server/widget.js" data-title="Help" defer></script> */
(() => {
  const script = document.currentScript, api = new URL(script.src).origin, KEY = 'support-chat-id';
  const memory = { get() { try { return localStorage.getItem(KEY) } catch { return null } }, set(v) { try { localStorage.setItem(KEY, v) } catch {} } };
  let id = memory.get(), loaded = false;
  // Shadow DOM keeps the host page's styles and the widget's styles apart.
  const host = document.body.appendChild(document.createElement('div')), root = host.attachShadow({ mode: 'open' });
  root.innerHTML = `<style>
  *{box-sizing:border-box}:host{font:15px/1.5 system-ui,sans-serif;color:#1e2a26}
  button,input{font:inherit}button{cursor:pointer}:focus-visible{outline:3px solid #8fc7b1;outline-offset:1px}
  .open{position:fixed;right:20px;bottom:20px;border:0;border-radius:24px;padding:12px 20px;background:#14533f;color:#fff;font-weight:600;z-index:9999}
  .box{position:fixed;right:20px;bottom:20px;width:min(380px,calc(100vw - 24px));height:min(560px,calc(100vh - 40px));background:#fff;border:1px solid #cfd8d4;border-radius:12px;display:flex;flex-direction:column;overflow:hidden;z-index:9999;box-shadow:0 12px 32px #14312633}
  [hidden]{display:none!important}header{display:flex;justify-content:space-between;align-items:center;padding:12px 16px;background:#14533f;color:#fff;font-weight:600}
  header button{border:0;background:none;color:#fff;padding:4px 8px}.log{flex:1;overflow:auto;padding:16px;display:flex;flex-direction:column;gap:10px}
  .m{max-width:86%;padding:9px 13px;border-radius:10px;background:#eef3f1;white-space:pre-wrap;overflow-wrap:anywhere}.user{align-self:flex-end;background:#14533f;color:#fff}
  .src{display:block;margin-top:4px;font-size:13px;color:#53635d}form{display:flex;gap:8px;padding:12px;border-top:1px solid #dbe2df}
  input{flex:1;min-width:0;border:1px solid #9fb0a9;border-radius:8px;padding:9px 11px}form button{border:0;border-radius:8px;background:#14533f;color:#fff;padding:9px 14px}button:disabled{opacity:.6}
  .more{align-self:flex-start;border:0;background:none;padding:0 2px;color:#14533f;text-decoration:underline;font-size:14px}
  .mail{padding:10px;border:1px solid #cfd8d4;border-radius:10px;flex-wrap:wrap}</style>
  <button class="open">Chat with us</button>
  <section class="box" role="dialog" aria-label="Support chat" hidden><header><span></span><button class="close">Close</button></header>
  <div class="log" aria-live="polite"></div><form class="ask"><input aria-label="Your question" placeholder="Type your question" minlength="2" maxlength="500" required><button>Send</button></form></section>`;
  const $ = (s) => root.querySelector(s), log = $('.log'), ask = $('.ask');
  $('header span').textContent = script.dataset.title || 'Help';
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
  $('.open').onclick = async () => {
    $('.open').hidden = true; $('.box').hidden = false; ask.querySelector('input').focus();
    if (loaded) return; loaded = true;
    add('Hi! How can we help?', 'bot');
    if (id) try { (await call(`/api/chat/${encodeURIComponent(id)}`)).forEach((m) => add(m.text, m.role)); } catch { id = null; }
  };
  $('.close').onclick = () => { $('.box').hidden = true; $('.open').hidden = false; $('.open').focus(); };
  ask.onsubmit = async (e) => {
    e.preventDefault(); const input = ask.querySelector('input'), button = ask.querySelector('button'), question = input.value.trim();
    if (question.length < 2) return;
    input.value = ''; add(question, 'user'); button.disabled = true;
    try { const r = await call('/api/chat', { question, conversation_id: id }); id = r.conversation_id; memory.set(id); add(r.answer, 'bot', r.sources); if (r.answered) offerHelp(question); else offerTicket(question); }
    catch (err) { add(err.message, 'bot'); input.value = question; }
    finally { button.disabled = false; input.focus(); }
  };
})();
