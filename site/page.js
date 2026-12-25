/* Reads every number on this page from the repository's results files at load
   time, so nothing here can drift from the data. Only the four failures, the
   words marked in them, and the cost figure are written by hand: the four come
   from REPORT.md's curated list, and Rs 65.21 is the figure checked against the
   provider's billing page, which no results file holds. */
(function () {
  "use strict";

  var DATA = [
    "../results/",
    "./results/",
    "https://raw.githubusercontent.com/MRiARC/sarvam-tts-bench/main/results/"
  ];
  var AUDIO = [
    "../audio/",
    "./audio/",
    "https://raw.githubusercontent.com/MRiARC/sarvam-tts-bench/main/audio/"
  ];

  var LABEL = {
    v3: "bulbul v3",
    flash: "bulbul v4 Flash",
    latest: "Sarvam's latest TTS model"
  };
  var MODELS = ["v3", "flash", "latest"];

  // The four failures curated in REPORT.md, with the tokens that carry each one.
  // "second" adds the same line on another model, but only where that render says
  // something different: on date16 and date01 every model heard the same thing.
  var FAILURES = [
    {
      id: "date16",
      category: "dates and times",
      asked: ["22:40"],
      heard: ["10:40"],
      note: "The line says the flight leaves at 22:40. A listener hears 10:40.",
      second: null
    },
    {
      id: "numb26",
      category: "numbers and currency",
      asked: ["ब्याज"],
      heard: ["बायस"],
      note: "One word, wrong meaning, in a line about a bank rate.",
      second: { model: "flash", remark: "kept the word" }
    },
    {
      id: "date01",
      category: "dates and times",
      asked: ["बजे"],
      heard: [],
      note: "बजे was dropped, so the clock reading lost its o'clock. The line still parses.",
      second: null
    },
    {
      id: "engl18",
      category: "english in hindi",
      asked: ["App", "का"],
      heard: ["आपका"],
      note: "The opening words went missing and the line still reads cleanly, which is what makes this kind of loss easy to miss.",
      second: { model: "flash", remark: "kept them, as ऐप का" }
    }
  ];

  var COST = "65.21";

  // The line walked through in "How this was tested". One of the 40 that came
  // back different, and the clearest kind: nothing was lost, the transcriber
  // wrote a spoken number as a digit.
  var EXAMPLE = "date12";

  function esc(s) {
    return String(s).replace(/[&<>"]/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c];
    });
  }

  function withMarks(text, marks) {
    if (!marks || !marks.length) return esc(text);
    var pending = {};
    marks.forEach(function (m) { pending[m] = true; });
    return text.split(" ").map(function (token) {
      var bare = token.replace(/[।,.!?"'’]+$/, "");
      if (pending[bare]) {
        delete pending[bare];
        return "<mark>" + esc(token) + "</mark>";
      }
      return esc(token);
    }).join(" ");
  }

  function clock(seconds) {
    if (!isFinite(seconds) || seconds <= 0) return "";
    var s = Math.round(seconds);
    return Math.floor(s / 60) + ":" + ("0" + (s % 60)).slice(-2);
  }

  function load(file) {
    var i = 0;
    function attempt() {
      if (i >= DATA.length) return Promise.reject(new Error(file));
      var url = DATA[i++] + file;
      return fetch(url, { cache: "no-store" }).then(function (r) {
        if (!r.ok) throw new Error(r.status);
        return r.json();
      }).catch(attempt);
    }
    return attempt();
  }

  function el(tag, className, html) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (html != null) node.innerHTML = html;
    return node;
  }

  var playing = null;

  function buildClip(line, model, marks, remark) {
    var clip = el("div", "clip");
    var button = el("button", "play");
    button.type = "button";
    button.setAttribute("aria-pressed", "false");
    button.setAttribute("aria-label", "Play this line from " + LABEL[model]);
    button.innerHTML =
      '<svg class="icon-play" viewBox="0 0 11 12" aria-hidden="true"><path d="M0 0l11 6-11 6z"/></svg>' +
      '<svg class="icon-pause" viewBox="0 0 11 12" aria-hidden="true"><path d="M0 0h4v12H0zM7 0h4v12H7z"/></svg>';

    var audio = document.createElement("audio");
    audio.preload = "metadata";
    audio.setAttribute("aria-label", "Audio of the line from " + LABEL[model]);
    var source = 0;
    function setSource() {
      audio.src = AUDIO[source] + model + "/" + line + ".wav";
    }
    audio.addEventListener("error", function () {
      if (source < AUDIO.length - 1) { source++; setSource(); }
    });
    setSource();

    var body = el("div", "clip-body");
    var meta = el("div", "clip-meta");
    meta.appendChild(el("span", "clip-model", esc(LABEL[model])));
    var time = el("span", "clip-time", "");
    meta.appendChild(time);

    var bar = el("div", "bar", "<i></i>");
    var fill = bar.firstChild;

    body.appendChild(meta);
    body.appendChild(bar);

    if (marks && marks.text) {
      body.appendChild(el("p", "label", "Heard"));
      var heard = el("p", "heard", withMarks(marks.text, marks.tokens));
      heard.setAttribute("lang", "hi");
      body.appendChild(heard);
    }
    if (remark) body.appendChild(el("p", "remark", esc(remark)));

    clip.appendChild(button);
    clip.appendChild(body);
    clip.appendChild(audio);

    audio.addEventListener("loadedmetadata", function () {
      time.textContent = clock(audio.duration);
    });
    audio.addEventListener("play", function () {
      if (playing && playing.audio !== audio) playing.audio.pause();
      playing = { audio: audio, button: button, fill: fill };
      button.setAttribute("aria-pressed", "true");
      clip.classList.add("playing");
    });
    ["pause", "ended"].forEach(function (event) {
      audio.addEventListener(event, function () {
        button.setAttribute("aria-pressed", "false");
        fill.style.width = "0";
        clip.classList.remove("playing");
      });
    });
    audio.addEventListener("timeupdate", function () {
      if (!audio.duration) return;
      fill.style.width = (100 * audio.currentTime / audio.duration) + "%";
    });

    button.addEventListener("click", function () {
      if (audio.paused) {
        var promise = audio.play();
        if (promise && promise.catch) promise.catch(function () {});
      } else {
        audio.pause();
      }
    });

    return clip;
  }

  function renderFailures(byKey, host) {
    FAILURES.forEach(function (failure, index) {
      var row = byKey[failure.id + "|latest"];
      if (!row) return;
      var article = el("article", "fail");
      var head = el("h3", "fail-head");
      head.appendChild(el("span", "num", ("0" + (index + 1)).slice(-2)));
      head.appendChild(el("span", "cat", esc(failure.category)));
      article.appendChild(head);

      article.appendChild(el("p", "label", "Asked"));
      var asked = el("p", "asked", withMarks(row.ref, failure.asked));
      asked.setAttribute("lang", "hi");
      article.appendChild(asked);

      article.appendChild(buildClip(failure.id, "latest", { text: row.hyp, tokens: failure.heard }, null));

      if (failure.second) {
        var other = byKey[failure.id + "|" + failure.second.model];
        if (other) {
          article.appendChild(buildClip(failure.id, failure.second.model, { text: other.hyp, tokens: null }, failure.second.remark));
        }
      }

      article.appendChild(el("p", "note", esc(failure.note)));
      host.appendChild(article);
    });
  }

  function renderHow(byKey, rows, summary) {
    var row = byKey[EXAMPLE + "|latest"];
    var sent = document.getElementById("howSent");
    var heard = document.getElementById("howHeard");
    var marked = document.getElementById("howMarked");
    var note = document.getElementById("howNote");
    var clip = document.getElementById("howClip");
    var counts = document.getElementById("howCounts");
    if (!row || !sent || !clip) return;

    sent.textContent = row.ref;
    heard.textContent = row.hyp;
    clip.appendChild(buildClip(EXAMPLE, "latest", null, null));

    var diff = window.words.changed(row.ref, row.hyp);
    var sentWords = diff.refChanged.map(function (i) { return diff.ref[i]; });
    var heardWords = diff.hypChanged.map(function (i) { return diff.hyp[i]; });
    function all(list) { return list.map(function (_, i) { return i; }); }
    marked.innerHTML = window.words.mark(sentWords, all(sentWords)) + " heard as " +
      window.words.mark(heardWords, all(heardWords));

    var scored = Math.round(row.wer * 100);
    var literal = Math.round(row.wer_strict * 100);
    note.textContent = sentWords.length === 1 && heardWords.length === 1
      ? "The line says " + sentWords[0] + ", the transcript says " + heardWords[0] +
        ": the same clock time in a different notation. The scored run counts the two as one " +
        "word, so this line scores " + scored + "%. Counted literally, any difference at all, " +
        "it costs " + literal + "%."
      : "Marked where the transcript departs from the line. This line scores " + scored +
        "% on the normalised run, and " + literal + "% counting any difference at all.";

    if (counts) {
      var lines = rows.filter(function (r) { return r.model === "latest"; }).length;
      var models = Object.keys(summary.models).length;
      counts.textContent = lines + " lines \u00b7 " + models + " models \u00b7 " +
        rows.length + " clips \u00b7 " + rows.length + " transcripts \u00b7 scored word by word";
    }
  }

  function renderScores(rows, host) {
    MODELS.forEach(function (model) {
      var sel = rows.filter(function (r) { return r.model === model; });
      if (!sel.length) return;
      var range = window.bench.interval(sel, 2000);
      var tr = document.createElement("tr");
      tr.innerHTML =
        '<td class="model">' + esc(LABEL[model]) + "</td>" +
        '<td class="num">' + window.bench.werOf(sel).toFixed(2) + "%</td>" +
        '<td class="num">' + range[0].toFixed(2) + "–" + range[1].toFixed(2) + "%</td>";
      host.appendChild(tr);
    });
  }

  function renderTags(tags, acoustics, host) {
    var order = [];
    var grouped = {};
    acoustics.forEach(function (row) {
      if (!grouped[row.tag]) { grouped[row.tag] = []; order.push(row.tag); }
      grouped[row.tag].push(row);
    });
    order.forEach(function (tag) {
      var sel = grouped[tag];
      var length = sel.reduce(function (sum, r) { return sum + r.dur_delta_pct; }, 0) / sel.length;
      var pitch = sel.reduce(function (sum, r) { return sum + r.f0_delta_hz; }, 0) / sel.length;
      var spread = sel.reduce(function (sum, r) { return sum + ((r.f0iqr_tag || 0) - (r.f0iqr_base || 0)); }, 0) / sel.length;
      var name = /^[A-Z]+$/.test(tag) ? "[" + tag + "]" : tag;
      var tr = document.createElement("tr");
      tr.innerHTML =
        '<td class="tag">' + esc(name) + "</td>" +
        '<td class="num">' + (length >= 0 ? "+" : "−") + Math.abs(length).toFixed(0) + "%</td>" +
        '<td class="num">' + (pitch >= 0 ? "+" : "−") + Math.abs(pitch).toFixed(0) + " Hz</td>" +
        '<td class="num">' + (spread >= 0 ? "+" : "−") + Math.abs(spread).toFixed(0) + " Hz</td>";
      host.appendChild(tr);
    });
  }

  function followScroll() {
    var links = Array.prototype.slice.call(document.querySelectorAll(".toc a"));
    if (!links.length) return;
    var targets = links.map(function (link) {
      return document.querySelector(link.getAttribute("href"));
    });
    function mark() {
      var line = window.scrollY + window.innerHeight * 0.32;
      var active = 0;
      targets.forEach(function (target, index) {
        if (target && target.getBoundingClientRect().top + window.scrollY <= line) active = index;
      });
      links.forEach(function (link, index) {
        if (index === active) link.setAttribute("aria-current", "location");
        else link.removeAttribute("aria-current");
      });
    }

    window.addEventListener("scroll", mark, { passive: true });
    window.addEventListener("resize", mark);
    mark();
  }

  function fill(key, value) {
    var nodes = document.querySelectorAll('[data-fill="' + key + '"]');
    for (var i = 0; i < nodes.length; i++) nodes[i].textContent = value;
  }

  Promise.all([
    load("scores.json"),
    load("tags_scores.json"),
    load("acoustics.json"),
    load("summary.json")
  ]).then(function (all) {
    var rows = all[0], tags = all[1], acoustics = all[2], summary = all[3];

    var byKey = {};
    rows.forEach(function (r) { byKey[r.line_id + "|" + r.model] = r; });

    var latest = rows.filter(function (r) { return r.model === "latest"; });
    var changed = latest.filter(function (r) { return r.wer > 0; }).length;

    var strict = MODELS.map(function (m) {
      return summary.models[m].wer_strict.toFixed(1) + "%";
    });
    var strictText = strict.length > 1
      ? strict.slice(0, -1).join(", ") + " and " + strict[strict.length - 1]
      : strict[0];

    var tagWer = tags.reduce(function (sum, t) { return sum + t.wer_tag; }, 0) / tags.length;

    fill("lines", String(latest.length));
    fill("diffLines", String(changed));
    fill("strict", strictText);
    fill("tagCount", String(tags.length));
    fill("tagWer", (100 * tagWer).toFixed(1) + "%");
    fill("words", summary.models.latest.words.toLocaleString("en-US"));
    fill("cost", COST);

    renderFailures(byKey, document.getElementById("fails"));
    renderHow(byKey, rows, summary);
    renderScores(rows, document.getElementById("scoreRows"));
    renderTags(tags, acoustics, document.getElementById("tagRows"));
    followScroll();
  }).catch(function (error) {
    var host = document.getElementById("fails");
    if (!host) return;
    host.innerHTML = '<p class="note">This page reads its numbers from the repository\'s ' +
      "<code>results/</code> directory and its clips from <code>audio/</code>. Serve it from " +
      "the root of the repository (or copy both directories beside the page) and reload.</p>";
    if (window.console) console.error("results not loaded:", error);
  });
})();
