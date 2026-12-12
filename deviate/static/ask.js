// Ask Deviate: the question button that stays in the corner of every page and every screen.
// Answers are shown as text only, so nothing from the web or the model is treated as HTML.
(() => {
  const el = (tag, props = {}, ...kids) => {
    const n = Object.assign(document.createElement(tag), props);
    n.append(...kids.filter(k => k != null && k !== "" && k !== false));
    return n;
  };
  // The answers the person has given so far, kept in this browser by the main page.
  const answers = () => { try { return JSON.parse(localStorage.getItem("deviate:v2") || "{}").answers || {}; } catch { return {}; } };

  const open = el("button", { type: "button", id: "ask-open", className: "btn" }, "Ask Deviate");
  open.setAttribute("aria-expanded", "false"); open.setAttribute("aria-controls", "ask-panel");
  const close = el("button", { type: "button", className: "ask-x" }, "×");
  close.setAttribute("aria-label", "Close Ask Deviate");
  const log = el("div", { className: "ask-log" });
  log.setAttribute("aria-live", "polite");
  const input = el("input", { type: "text", maxLength: 500, minLength: 3, required: true, placeholder: "Type your question" });
  input.setAttribute("aria-label", "Your question");
  const send = el("button", { className: "btn alt" }, "Ask");
  const form = el("form", { className: "ask-form" }, input, send);
  const panel = el("aside", { id: "ask-panel", hidden: true },
    el("div", { className: "ask-head" }, el("div", {}, el("b", {}, "Ask Deviate"), el("small", {}, "Answers from your plan and from official city, county and state sites.")), close),
    log, form);
  panel.setAttribute("aria-label", "Ask Deviate");

  const say = (who, ...kids) => { const m = el("div", { className: "ask-msg " + who }, ...kids); log.append(m); log.scrollTop = log.scrollHeight; return m; };
  say("bot", el("p", {}, "Ask anything about opening a food business in Cook County. If you have started your plan, the answer will fit your business and your town."));

  const show = on => {
    panel.hidden = !on; open.hidden = on; open.setAttribute("aria-expanded", String(on));
    (on ? input : open).focus();
  };
  open.onclick = () => show(true);
  close.onclick = () => show(false);
  panel.onkeydown = e => { if (e.key === "Escape") show(false); };

  form.onsubmit = async e => {
    e.preventDefault();
    const question = input.value.trim();
    if (question.length < 3) return;
    say("me", el("p", {}, question));
    input.value = ""; send.disabled = true;
    const wait = say("bot", el("p", { className: "soft" }, "Searching official sites…"));
    try {
      const r = await fetch("/api/ask", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ question, answers: answers() }) });
      const data = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(typeof data.detail === "string" ? data.detail : "That did not work. Try again in a minute.");
      const links = (data.sources || []).filter(u => /^https?:/.test(u)).map(u => el("li", {}, el("a", { href: u, target: "_blank", rel: "noopener" }, u)));
      wait.replaceChildren(el("p", { className: "answer" }, data.answer), links.length && el("ul", { className: "small" }, ...links));
    } catch (err) {
      wait.replaceChildren(el("p", { className: "warn" }, err.message));
    }
    send.disabled = false; log.scrollTop = log.scrollHeight; input.focus();
  };

  document.body.append(open, panel);
})();
