/* Copy protection: DevTools / view-source shortcuts show a formal "ACCESS DENIED" notice. */
(() => {
  const pt = (localStorage.getItem("lang") || navigator.language || "").toLowerCase().startsWith("pt");
  const MSG = pt
    ? { body: "o acesso ao código-fonte deste sistema é restrito.", close: "fechar" }
    : { body: "access to this system's source code is restricted.", close: "close" };
  const RED = "#d4282f", INK = "#e8e4da", DIM = "#7d7a72";

  const css = (el, o) => Object.assign(el.style, o);
  const mk = (tag, text, style) => { const n = document.createElement(tag); if (text != null) n.textContent = text; if (style) css(n, style); return n; };

  let overlay, hideTimer;
  function show() {
    if (!overlay) {
      overlay = mk("div", null, {
        position: "fixed", inset: "0", zIndex: "99999", display: "grid", placeItems: "center",
        background: "rgba(5,5,5,.88)", backdropFilter: "blur(3px)", cursor: "pointer", opacity: "0", transition: "opacity .18s ease"
      });
      overlay.setAttribute("role", "alertdialog");
      const card = mk("div", null, {
        width: "min(340px, calc(100vw - 40px))", padding: "24px", background: "#0d0c0b",
        border: `1px solid ${RED}`, boxShadow: "0 18px 50px rgba(0,0,0,.6)", textAlign: "center", cursor: "default"
      });
      const title = mk("div", "ACCESS DENIED", { fontSize: "17px", fontWeight: "700", letterSpacing: ".16em", color: RED, lineHeight: "1.2", marginBottom: "12px" });
      const body = mk("div", MSG.body, { fontSize: "12px", lineHeight: "1.6", color: INK, opacity: ".8" });
      const close = mk("div", MSG.close, { fontSize: "11px", color: DIM, marginTop: "16px", cursor: "pointer" });
      close.addEventListener("click", () => { overlay.style.opacity = "0"; setTimeout(() => overlay.remove(), 180); overlay = null; });
      card.append(title, body, close);
      overlay.append(card);
      document.body.append(overlay);
    }
    overlay.hidden = false;
    requestAnimationFrame(() => (overlay.style.opacity = "1"));
    clearTimeout(hideTimer);
    hideTimer = setTimeout(() => { if (overlay) { overlay.style.opacity = "0"; setTimeout(() => { if (overlay) overlay.remove(); overlay = null; }, 180); } }, 4000);
  }

  document.addEventListener("keydown", e => {
    const mod = e.ctrlKey || e.metaKey;
    if (e.key === "F12" || (mod && e.shiftKey && ["KeyI", "KeyJ", "KeyC"].includes(e.code)) || (e.metaKey && e.altKey && ["KeyI", "KeyJ", "KeyC"].includes(e.code)) || (mod && !e.shiftKey && ["KeyU", "KeyS"].includes(e.code))) {
      e.preventDefault();
      e.stopImmediatePropagation();
      show();
    }
  }, true);

  console.log("%cACCESS DENIED", "font:700 18px monospace;color:#d4282f;padding:8px 12px;border:1px solid #d4282f;background:#0d0c0b");
})();
