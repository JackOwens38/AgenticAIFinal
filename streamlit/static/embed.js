/* Raclin Murphy Museum — Gallery Guide embeddable widget
 *
 * Drop the guide onto any page with one line:
 *
 *   <script src="https://YOUR-GUIDE-HOST/embed.js"
 *           data-src="https://YOUR-GUIDE-HOST"
 *           data-label="Ask the Gallery Guide"></script>
 *
 * It renders a floating button that opens the full guide in a panel (an iframe
 * to the guide page, so nothing about the host site's styling leaks in or out).
 * Everything lives in a Shadow DOM, so it won't clash with the host page's CSS.
 */
(function () {
  "use strict";
  if (window.__rmmaGuideWidget) return;        // guard against double-inject
  window.__rmmaGuideWidget = true;

  var script = document.currentScript;
  // Where the guide is hosted. Defaults to the origin that served embed.js.
  var SRC = (script && script.getAttribute("data-src")) || "";
  if (!SRC && script && script.src) {
    try { SRC = new URL(script.src).origin; } catch (e) { SRC = ""; }
  }
  SRC = SRC.replace(/\/$/, "");
  var LABEL = (script && script.getAttribute("data-label")) || "Ask the Gallery Guide";
  var NAVY = "#0C2340", GOLD = "#b0882d";

  var host = document.createElement("div");
  host.setAttribute("aria-live", "polite");
  document.body.appendChild(host);
  var root = host.attachShadow({ mode: "open" });

  root.innerHTML =
    '<style>' +
    ':host,*{box-sizing:border-box}' +
    '.bubble{position:fixed;right:20px;bottom:20px;z-index:2147483000;display:flex;align-items:center;gap:10px;' +
      'background:' + NAVY + ';color:#fff;border:none;border-radius:999px;cursor:pointer;' +
      'padding:13px 18px 13px 15px;font:600 14.5px/1 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;' +
      'box-shadow:0 8px 28px rgba(12,35,64,.34);transition:transform .15s ease,box-shadow .15s ease}' +
    '.bubble:hover{transform:translateY(-2px);box-shadow:0 12px 32px rgba(12,35,64,.4)}' +
    '.bubble .mk{color:' + GOLD + ';font-size:19px;line-height:1}' +
    '.panel{position:fixed;right:20px;bottom:20px;z-index:2147483001;width:396px;height:min(640px,86vh);' +
      'background:#faf7f0;border-radius:18px;overflow:hidden;box-shadow:0 20px 60px rgba(12,35,64,.4);' +
      'display:none;flex-direction:column;opacity:0;transform:translateY(12px) scale(.98);' +
      'transition:opacity .2s ease,transform .2s ease}' +
    '.panel.open{display:flex;opacity:1;transform:none}' +
    '.panel-head{display:flex;align-items:center;justify-content:space-between;background:' + NAVY + ';color:#fff;' +
      'padding:12px 14px;font:600 14px/1.1 "Iowan Old Style",Palatino,Georgia,serif}' +
    '.panel-head .x{background:none;border:none;color:rgba(255,255,255,.85);font-size:22px;cursor:pointer;line-height:1;padding:2px 6px;border-radius:8px}' +
    '.panel-head .x:hover{background:rgba(255,255,255,.12);color:#fff}' +
    '.panel iframe{border:none;width:100%;height:100%;flex:1 1 auto;background:#faf7f0}' +
    '@media (max-width:520px){' +
      '.panel{right:0;bottom:0;width:100vw;height:92dvh;border-radius:16px 16px 0 0}' +
      '.bubble{right:14px;bottom:14px}' +
    '}' +
    '</style>' +
    '<button class="bubble" part="button" aria-haspopup="dialog" aria-expanded="false">' +
      '<span class="mk" aria-hidden="true">◈</span><span class="lbl"></span>' +
    '</button>' +
    '<div class="panel" role="dialog" aria-label="Gallery Guide">' +
      '<div class="panel-head"><span>Gallery Guide</span>' +
        '<button class="x" aria-label="Close">×</button></div>' +
    '</div>';

  root.querySelector(".lbl").textContent = LABEL;

  var bubble = root.querySelector(".bubble");
  var panel = root.querySelector(".panel");
  var closeBtn = root.querySelector(".x");
  var frame = null;

  function open() {
    if (!frame) {
      frame = document.createElement("iframe");
      frame.title = "Raclin Murphy Museum Gallery Guide";
      frame.src = (SRC || "") + "/?embed=1";
      frame.setAttribute("loading", "lazy");
      panel.appendChild(frame);        // load the guide only on first open
    }
    panel.classList.add("open");
    bubble.style.display = "none";
    bubble.setAttribute("aria-expanded", "true");
  }
  function close() {
    panel.classList.remove("open");
    bubble.style.display = "flex";
    bubble.setAttribute("aria-expanded", "false");
  }

  bubble.addEventListener("click", open);
  closeBtn.addEventListener("click", close);
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && panel.classList.contains("open")) close();
  });
})();
