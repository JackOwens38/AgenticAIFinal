/* Raclin Murphy Museum — Gallery Guide (frontend)
 *
 * Talks to the FastAPI backend at {backend}/api/ask. If there is no backend
 * (the page was opened as a static preview), it answers client-side from
 * demo_data.json using the same keyword logic as guide_backend.py's demo mode.
 */
(function () {
  "use strict";

  var CFG = window.MUSEUM_CONFIG || { backend: "", demoDataUrl: "static/demo_data.json" };
  var API = (CFG.backend || "").replace(/\/$/, "");

  var SUGGESTIONS = [
    "Where is the chapel?",
    "What's on view right now?",
    "Tell me about the African art collection",
    "Who painted A Mayan Prince?",
    "Where can I get coffee?",
    "What's on the lower level?"
  ];

  var el = {
    transcript: document.getElementById("transcript"),
    welcome: document.getElementById("welcome"),
    suggestions: document.getElementById("suggestions"),
    form: document.getElementById("composer"),
    input: document.getElementById("input"),
    send: document.getElementById("send"),
    badge: document.getElementById("modeBadge")
  };

  var state = { busy: false, offline: false, demo: null };

  // ---- utilities ---------------------------------------------------------

  function elem(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }

  function scrollDown() {
    requestAnimationFrame(function () {
      el.transcript.scrollTop = el.transcript.scrollHeight;
    });
  }

  function hideWelcome() {
    if (el.welcome && el.welcome.parentNode) el.welcome.parentNode.removeChild(el.welcome);
  }

  function titleCase(s) { return s ? s.charAt(0).toUpperCase() + s.slice(1) : s; }

  // ---- rendering ---------------------------------------------------------

  function addUser(text) {
    var row = elem("div", "msg user");
    row.appendChild(elem("div", "bubble-user", text));
    el.transcript.appendChild(row);
    scrollDown();
  }

  function addTyping() {
    var row = elem("div", "msg guide");
    var t = elem("div", "answer-body typing");
    t.appendChild(elem("span")); t.appendChild(elem("span")); t.appendChild(elem("span"));
    row.appendChild(t);
    el.transcript.appendChild(row);
    scrollDown();
    return row;
  }

  function sourceCard(s) {
    var href = s.marble_url || s.page_url || "";
    var card = elem(href ? "a" : "div", "source");
    if (href) { card.href = href; card.target = "_blank"; card.rel = "noopener noreferrer"; }

    if (s.thumb_url || s.image_url) {
      var img = elem("img", "source-thumb");
      img.loading = "lazy"; img.alt = s.title || "";
      img.src = s.thumb_url || s.image_url;
      img.onerror = function () {
        var ph = elem("div", "source-thumb placeholder", "◈");
        if (img.parentNode) img.parentNode.replaceChild(ph, img);
      };
      card.appendChild(img);
    } else {
      card.appendChild(elem("div", "source-thumb placeholder", "◈"));
    }

    var meta = elem("div", "source-meta");
    meta.appendChild(elem("div", "source-title", s.title || "Untitled"));
    var subbits = [];
    if (s.artist) subbits.push(s.artist);
    if (s.date) subbits.push(s.date);
    var sub = subbits.join(" · ") || s.locator || "";
    if (sub) meta.appendChild(elem("div", "source-sub", sub));
    if (s.artist && s.locator) meta.appendChild(elem("div", "source-sub", s.locator));
    if (href) {
      var link = elem("div", "source-link", (s.marble_url ? "View on Marble" : "View page") + " ↗");
      meta.appendChild(link);
    }
    card.appendChild(meta);

    if (s.kind) card.appendChild(elem("span", "source-kind", s.kind));
    return card;
  }

  function addAnswer(payload) {
    var row = elem("div", "msg guide");
    var wrap = elem("div", "answer");

    var body = elem("div", "answer-body");
    String(payload.answer || "").split(/\n{2,}/).forEach(function (para) {
      if (para.trim()) body.appendChild(elem("p", null, para.trim()));
    });
    wrap.appendChild(body);

    var sources = (payload.sources || []).filter(function (s) { return s && s.title; });
    if (sources.length) {
      var box = elem("div", "sources");
      box.appendChild(elem("div", "sources-label", "Sources"));
      var grid = elem("div", "source-grid");
      sources.forEach(function (s) { grid.appendChild(sourceCard(s)); });
      box.appendChild(grid);
      wrap.appendChild(box);
    }

    if (payload.mode === "demo") {
      wrap.appendChild(elem("div", "notice",
        "Demo mode — answers are keyword matches from the collection records, not the AI guide. Connect an OpenAI key for full answers."));
    }

    row.appendChild(wrap);
    el.transcript.appendChild(row);
    scrollDown();
  }

  function setBadge(mode) {
    if (!el.badge) return;
    var live = mode === "live";
    el.badge.textContent = live ? "Live" : "Demo";
    el.badge.className = "mode-badge " + (live ? "is-live" : "is-demo");
    el.badge.title = live
      ? "Answering with the AI gallery guide"
      : "Preview — keyword matches from the collection records";
  }

  // ---- asking ------------------------------------------------------------

  function ask(question) {
    if (state.busy || !question.trim()) return;
    state.busy = true; el.send.disabled = true;
    hideWelcome();
    addUser(question);
    var typing = addTyping();

    answerFor(question).then(function (payload) {
      if (typing.parentNode) typing.parentNode.removeChild(typing);
      addAnswer(payload);
      if (payload.mode) setBadge(payload.mode);
    }).catch(function () {
      if (typing.parentNode) typing.parentNode.removeChild(typing);
      addAnswer({
        answer: "Sorry — something went wrong reaching the guide. Please try again.",
        sources: [], mode: "demo"
      });
    }).finally(function () {
      state.busy = false; el.send.disabled = false; el.input.focus();
    });
  }

  function answerFor(question) {
    if (state.offline) return answerClientSide(question);
    return fetch(API + "/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: question })
    }).then(function (r) {
      if (!r.ok) throw new Error("bad status " + r.status);
      return r.json();
    }).catch(function () {
      // No backend reachable -> fall back to the embedded demo for this and future turns.
      state.offline = true;
      setBadge("demo");
      return answerClientSide(question);
    });
  }

  // ---- client-side demo retriever (mirrors guide_backend.py) --------------

  var STOP = ("the a an of in on at is are was were and or to for with by what which who whom where " +
    "when how why do does did can could i me my you your it this that these those there here about any " +
    "some from as be have has show tell find see near around please art artwork museum").split(" ");
  var STOPSET = {}; STOP.forEach(function (w) { STOPSET[w] = 1; });

  function tokens(s) {
    var out = [], m = (s || "").toLowerCase().match(/[a-z0-9]+/g) || [];
    for (var i = 0; i < m.length; i++) if (!STOPSET[m[i]] && m[i].length > 1) out.push(m[i]);
    return out;
  }

  function loadDemo() {
    if (state.demo) return Promise.resolve(state.demo);
    return fetch(CFG.demoDataUrl).then(function (r) { return r.json(); }).then(function (data) {
      var recs = data.records || [];
      state.demo = recs.map(function (r) {
        var tt = tokens(r.title), bt = tokens(r.text);
        var titleSet = {}; tt.forEach(function (t) { titleSet[t] = 1; });
        return { rec: r, toks: tt.concat(bt), titleSet: titleSet };
      });
      return state.demo;
    });
  }

  function describe(r) {
    if (r.kind === "artwork") {
      var who = r.artist ? " by " + r.artist : "";
      var when = r.date ? " (" + r.date + ")" : "";
      return "“" + r.title + "”" + who + when + " is in the " + r.locator + ".";
    }
    if (r.kind === "gallery") return "The " + r.title + " gallery is on " + r.locator + ".";
    if (r.kind === "exhibition") return "“" + r.title + "” — " + r.locator + ".";
    if (r.kind === "space" || r.kind === "wayfinding") return r.title + ": " + r.locator + ".";
    return r.title + " (" + r.locator + ").";
  }

  function answerClientSide(question) {
    return loadDemo().then(function (docs) {
      var q = tokens(question);
      var qset = {}; q.forEach(function (t) { qset[t] = 1; });
      var scored = [];
      for (var i = 0; i < docs.length; i++) {
        var d = docs[i], overlap = 0;
        for (var j = 0; j < d.toks.length; j++) if (qset[d.toks[j]]) overlap++;
        if (!overlap) continue;
        var th = 0; for (var k in d.titleSet) if (qset[k]) th++;
        scored.push({ score: overlap + 3 * th, rec: d.rec });
      }
      scored.sort(function (a, b) { return b.score - a.score; });
      var hits = scored.slice(0, 6).map(function (s) { return s.rec; });

      var msg;
      if (!hits.length) {
        msg = "I couldn't find anything matching that in the collection records. " +
              "Try an artwork title, an artist, a gallery, or a place like “chapel” or “café.”";
      } else {
        msg = describe(hits[0]);
        if (hits.length > 1) msg += " You may also want " + hits[1].title + ".";
      }
      var sources = hits.map(function (r) {
        return {
          title: r.title, locator: r.locator, kind: r.kind, artist: r.artist, date: r.date,
          thumb_url: r.thumb_url, image_url: r.image_url,
          marble_url: r.kind === "artwork" ? r.url : "",
          page_url: r.kind !== "artwork" ? r.url : ""
        };
      });
      return { answer: msg, sources: sources, mode: "demo" };
    });
  }

  // ---- wiring ------------------------------------------------------------

  function buildSuggestions() {
    if (!el.suggestions) return;
    SUGGESTIONS.forEach(function (q) {
      var c = elem("button", "chip", q);
      c.type = "button";
      c.addEventListener("click", function () { ask(q); });
      el.suggestions.appendChild(c);
    });
  }

  function checkHealth() {
    fetch(API + "/api/health").then(function (r) { return r.json(); }).then(function (h) {
      setBadge(h.mode === "live" ? "live" : "demo");
    }).catch(function () {
      state.offline = true;      // no backend -> go straight to client demo on first ask
      setBadge("demo");
    });
  }

  el.form.addEventListener("submit", function (e) {
    e.preventDefault();
    var q = el.input.value.trim();
    if (!q) return;
    el.input.value = "";
    ask(q);
  });

  buildSuggestions();
  checkHealth();
  el.input.focus();
})();
