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
      group: "Every time",
      category: "dates and times",
      asked: ["22:40"],
      heard: ["10:40"],
      signature: { has: "10:40" },
      note: "The line says the flight leaves at 22:40. A listener hears 10:40.",
      second: null
    },
    {
      id: "date01",
      group: "Every time",
      category: "dates and times",
      asked: ["बजे"],
      heard: [],
      signature: { lacks: "बजे" },
      note: "बजे was dropped, so the clock reading lost its o'clock. The line still parses.",
      second: null
    },
    {
      id: "numb26",
      group: "Sometimes",
      category: "numbers and currency",
      asked: ["ब्याज"],
      heard: ["बायस"],
      signature: { has: "बायस" },
      note: "One word, wrong meaning, in a line about a bank rate.",
      second: { model: "flash", remark: "kept the word" }
    },
    {
      id: "engl18",
      group: "Sometimes",
      category: "english in hindi",
      asked: ["App", "का"],
      heard: ["आपका"],
      signature: { has: "आपका" },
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

  function loadText(file) {
    var i = 0;
    function attempt() {
      if (i >= DATA.length) return Promise.reject(new Error(file));
      var url = DATA[i++] + file;
      return fetch(url, { cache: "no-store" }).then(function (r) {
        if (!r.ok) throw new Error(r.status);
        return r.text();
      }).catch(attempt);
    }
    return attempt();
  }

  function parseLines(text) {
    return text.split(/\r?\n/).filter(function (line) {
      return line.trim();
    }).map(function (line) {
      return JSON.parse(line);
    });
  }

  function matches(signature, transcript) {
    if (!signature) return false;
    if (signature.has) return transcript.indexOf(signature.has) !== -1;
    if (signature.lacks) return transcript.indexOf(signature.lacks) === -1;
    return false;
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

  function renderFailures(byKey, repeats, host) {
    var takes = {};
    repeats.forEach(function (take) {
      if (!takes[take.line_id]) takes[take.line_id] = [];
      takes[take.line_id].push(take);
    });

    var group = null;
    FAILURES.forEach(function (failure, index) {
      var row = byKey[failure.id + "|latest"];
      if (!row) return;

      if (failure.group !== group) {
        group = failure.group;
        host.appendChild(el("h3", "group", esc(group)));
      }

      var article = el("article", "fail");
      var head = el("h4", "fail-head");
      head.appendChild(el("span", "num", ("0" + (index + 1)).slice(-2)));
      head.appendChild(el("span", "cat", esc(failure.category)));
      var list = takes[failure.id] || [];
      if (list.length) {
        var hits = list.filter(function (take) {
          return matches(failure.signature, take.transcript || "");
        }).length;
        head.appendChild(el("span", "fail-count", "\u00b7 " + hits + " of " + list.length));
      }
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

  function fillNotes(repeats) {
    var audio = document.getElementById("audioNote");
    var note = document.getElementById("repeatNote");
    if (!repeats.length) return;

    var by = {};
    repeats.forEach(function (take) {
      if (!by[take.line_id]) by[take.line_id] = [];
      by[take.line_id].push(take);
    });
    var ids = Object.keys(by);

    if (audio) {
      var allDistinct = ids.every(function (id) {
        var seen = {};
        by[id].forEach(function (take) { seen[take.sha256] = true; });
        return by[id].length === 10 && Object.keys(seen).length === 10;
      });
      audio.textContent = allDistinct
        ? "Identical input never came back as identical audio: ten takes of the same line gave ten " +
          "different files, none of them the same bytes. The voice is stochastic at the audio level " +
          "and stable in its words, so determinism here is judged on the transcript, not the bytes."
        : "Identical input did not come back as identical audio: the same line rendered more than " +
          "once gave a different file each time. The voice is stochastic at the audio level and " +
          "stable in its words, so determinism here is judged on the transcript, not the bytes.";
    }

    if (note) {
      var controls = ids.filter(function (id) { return by[id][0].role === "control"; });
      var clean = controls.length > 0 && controls.every(function (id) {
        var counts = {};
        by[id].forEach(function (take) {
          var text = take.transcript || "";
          counts[text] = (counts[text] || 0) + 1;
        });
        var top = Math.max.apply(null, Object.keys(counts).map(function (key) { return counts[key]; }));
        return top === by[id].length;
      });

      note.textContent = "Counts are read from results/repeats.jsonl: a take counts as reproduced " +
        "when its transcript carries the same signature, not when it sounds the same by ear.";
      if (clean && controls.length === 2 && by[controls[0]].length === 10) {
        note.textContent += " The two control lines came back clean in all ten takes, one " +
          "transcript each.";
      } else if (clean) {
        note.textContent += " The control lines came back clean in every take, one transcript each.";
      }
    }
  }

  function renderScores(rows, host) {
    MODELS.forEach(function (model) {
      var sel = rows.filter(function (r) { return r.model === model; });
      if (!sel.length) return;
      var range = window.bench.interval(sel, 2000);
      var chars = window.bench.cerInterval(sel, 2000);
      var tr = document.createElement("tr");
      tr.innerHTML =
        '<td class="model">' + esc(LABEL[model]) + "</td>" +
        '<td class="num">' + window.bench.werOf(sel).toFixed(2) + "%</td>" +
        '<td class="num">' + range[0].toFixed(2) + "–" + range[1].toFixed(2) + "%</td>" +
        '<td class="num">' + window.bench.cerOf(sel).toFixed(2) + "%" +
          "<em>" + chars[0].toFixed(2) + "–" + chars[1].toFixed(2) + "%</em></td>";
      host.appendChild(tr);
    });
  }

  // The floor: the same transcriber and scorer on human speech, where nothing was
  // synthesised. Every cell carries its interval because the point of the table is
  // that the models sit on top of the floor rather than above it.
  var FLOOR_ROWS = [
    ["wer", "Word error"],
    ["strict", "Word error, strict"],
    ["cer", "Character error"]
  ];

  function renderFloor(compare, host) {
    FLOOR_ROWS.forEach(function (row) {
      var key = row[0];
      var human = compare.human;
      var tr = document.createElement("tr");
      var cells = ['<td class="metric">' + row[1] + "</td>",
        '<td class="num">' + human[key].toFixed(2) + "%" +
          "<em>" + human[key + "_lo"].toFixed(2) + "\u2013" + human[key + "_hi"].toFixed(2) + "%</em></td>"];
      MODELS.forEach(function (m) {
        var model = compare.models[m];
        if (!model) return;
        cells.push('<td class="num">' + model[key].toFixed(2) + "%" +
          "<em>" + model[key + "_lo"].toFixed(2) + "\u2013" + model[key + "_hi"].toFixed(2) + "%</em></td>");
      });
      tr.innerHTML = cells.join("");
      host.appendChild(tr);
    });
  }

  var SHORT = { v3: "v3", flash: "Flash", latest: "latest" };

  function sign(value, digits) {
    return (value >= 0 ? "+" : "\u2212") + Math.abs(value).toFixed(digits);
  }

  // Every pair of models, compared on the same lines. The rows arrive from
  // scores.json, so the pairing is by line id and both models are scored on the
  // same resample.
  function renderPairs(rows, host) {
    var by = {};
    rows.forEach(function (r) { (by[r.line_id] = by[r.line_id] || {})[r.model] = r; });
    var lines = Object.keys(by).sort();
    var pairs = [["v3", "flash"], ["v3", "latest"], ["flash", "latest"]];
    var smallest = 1;

    pairs.forEach(function (pair) {
      var a = lines.map(function (l) { return by[l][pair[0]]; });
      var b = lines.map(function (l) { return by[l][pair[1]]; });
      if (a.indexOf(undefined) !== -1 || b.indexOf(undefined) !== -1) return;
      var result = window.bench.paired(a, b, 2000);
      smallest = Math.min(smallest, result.p);
      var tr = document.createElement("tr");
      tr.innerHTML =
        '<td class="pair">' + esc(SHORT[pair[0]] + " vs " + SHORT[pair[1]]) + "</td>" +
        '<td class="num">' + sign(result.diff, 2) + "</td>" +
        '<td class="num">' + sign(result.lo, 2) + " to " + sign(result.hi, 2) + "</td>" +
        '<td class="num">' + result.p.toFixed(2) + "</td>";
      host.appendChild(tr);
    });
    fill("minP", smallest.toFixed(2));
  }

  // The normaliser ladder from results/normaliser_steps.json: the rate after
  // each cumulative step, and the change that step made.
  function renderNorm(steps, host) {
    if (!steps || !steps.steps) return;
    steps.steps.forEach(function (row) {
      var tr = document.createElement("tr");
      var cells = MODELS.map(function (model) {
        var change = row.delta[model];
        return '<td class="num">' + row.wer[model].toFixed(2) + "%" +
          (change == null ? "" : "<em>" + sign(change, 2) + "</em>") + "</td>";
      }).join("");
      tr.innerHTML = '<td class="step"><b>' + esc(row.name) + "</b><span>" +
        esc(row.note) + "</span></td>" + cells;
      host.appendChild(tr);
    });
    var last = steps.steps[steps.steps.length - 1];
    var before = steps.steps[steps.steps.length - 2];
    fill("preSkel", before.wer.v3.toFixed(1) + "%");
    fill("skel", last.wer.v3.toFixed(1) + "%");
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

  var repeats = loadText("repeats.jsonl").then(parseLines).catch(function () { return []; });

  Promise.all([
    load("scores.json"),
    load("tags_scores.json"),
    load("acoustics.json"),
    load("summary.json"),
    repeats,
    load("normaliser_steps.json").catch(function () { return null; }),
    load("fleurs/compare.json").catch(function () { return null; })
  ]).then(function (all) {
    var rows = all[0], tags = all[1], acoustics = all[2], summary = all[3], takes = all[4];
    var steps = all[5];
    var floor = all[6];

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

    renderFailures(byKey, takes, document.getElementById("fails"));
    fillNotes(takes);
    renderHow(byKey, rows, summary);
    renderScores(rows, document.getElementById("scoreRows"));
    renderPairs(rows, document.getElementById("pairRows"));
    if (floor) {
      fill("floorN", String(floor.human.sentences));
      fill("floorWer", floor.human.wer.toFixed(2) + "%");
      fill("floorWerCi", floor.human.wer_lo.toFixed(2) + "\u2013" + floor.human.wer_hi.toFixed(2) + "%");
      renderFloor(floor, document.getElementById("floorRows"));
    }
    renderNorm(steps, document.getElementById("normRows"));
    fill("clips", String(rows.length));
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
