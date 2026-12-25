/* The corpus page: every line, and what each model's transcript came back as.
   Reads corpus.json from the repository root and results/scores.json for the
   transcripts, so the list follows the files. No audio is requested until a
   play button is pressed: the element and its source are made on that click. */
(function () {
  "use strict";

  var ROOT = [
    "../",
    "./",
    "https://raw.githubusercontent.com/MRIARC-08/sarvam-tts-bench/main/"
  ];
  var DATA = ROOT.map(function (base) { return base + "results/"; });
  var AUDIO = [
    "../audio/",
    "./audio/",
    "https://raw.githubusercontent.com/MRIARC-08/sarvam-tts-bench/main/audio/"
  ];

  var LABEL = {
    v3: "bulbul v3",
    flash: "bulbul v4 Flash",
    latest: "Sarvam's latest TTS model"
  };
  var MODELS = ["v3", "flash", "latest"];

  var CATEGORY = {
    numbers_currency: "numbers and currency",
    dates_times: "dates and times",
    english_in_hindi: "english in hindi",
    names_places: "names and places",
    compounds: "compounds",
    hinglish_casual: "casual hinglish",
    long_sentences: "long sentences",
    hesitation_punctuation: "hesitations"
  };

  var PLAY_ICON =
    '<svg class="icon-play" viewBox="0 0 11 12" aria-hidden="true"><path d="M0 0l11 6-11 6z"/></svg>' +
    '<svg class="icon-pause" viewBox="0 0 11 12" aria-hidden="true"><path d="M0 0h4v12H0zM7 0h4v12H7z"/></svg>';

  function escape(s) { return window.words.escape(s); }

  function load(bases, file) {
    var i = 0;
    function attempt() {
      if (i >= bases.length) return Promise.reject(new Error(file));
      var url = bases[i++] + file;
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

  function makePlayer(id, model, number) {
    var button = el("button", "play play-sm");
    button.type = "button";
    button.setAttribute("aria-pressed", "false");
    button.setAttribute("aria-label", "Play line " + number + " from " + LABEL[model]);
    button.innerHTML = PLAY_ICON;

    var audio = null;
    var attempt = 0;

    function source() {
      audio.src = AUDIO[attempt] + model + "/" + id + ".wav";
    }

    button.addEventListener("click", function () {
      if (!audio) {
        audio = document.createElement("audio");
        audio.preload = "none";
        audio.setAttribute("aria-label", "Audio of line " + number + " from " + LABEL[model]);
        audio.addEventListener("error", function () {
          if (attempt < AUDIO.length - 1) {
            attempt++;
            source();
            var again = audio.play();
            if (again && again.catch) again.catch(function () {});
          }
        });
        audio.addEventListener("play", function () {
          if (playing && playing.audio !== audio) playing.audio.pause();
          playing = { audio: audio };
          button.setAttribute("aria-pressed", "true");
        });
        ["pause", "ended"].forEach(function (event) {
          audio.addEventListener(event, function () {
            button.setAttribute("aria-pressed", "false");
          });
        });
        source();
      }
      if (audio.paused) {
        var promise = audio.play();
        if (promise && promise.catch) promise.catch(function () {});
      } else {
        audio.pause();
      }
    });

    return button;
  }

  function buildLine(entry, index, byKey) {
    var item = el("li", "line");
    item.setAttribute("data-cat", entry.category);

    var head = el("p", "line-head");
    head.appendChild(el("span", "line-num", ("00" + (index + 1)).slice(-3)));
    head.appendChild(el("span", "line-cat", escape(CATEGORY[entry.category] || entry.category)));
    item.appendChild(head);

    var text = el("p", "line-text", escape(entry.text));
    text.setAttribute("lang", "hi");
    item.appendChild(text);

    var takes = el("div", "takes");
    MODELS.forEach(function (model) {
      var row = byKey[entry.id + "|" + model];
      if (!row) return;
      var take = el("div", "take");
      take.appendChild(makePlayer(entry.id, model, index + 1));

      var body = el("div", "take-body");
      body.appendChild(el("p", "take-model", escape(LABEL[model])));

      var diff = window.words.changed(row.ref || entry.text, row.hyp);
      var hyp = el("p", "take-hyp", window.words.mark(diff.hyp, diff.hypChanged));
      hyp.setAttribute("lang", "hi");
      body.appendChild(hyp);

      take.appendChild(body);
      takes.appendChild(take);
    });
    item.appendChild(takes);

    return item;
  }

  function buildFilter(lines, host) {
    var counts = {};
    lines.forEach(function (line) {
      var cat = line.getAttribute("data-cat");
      counts[cat] = (counts[cat] || 0) + 1;
    });

    function button(label, value, count) {
      var b = el("button", null, escape(label) + '<span class="n">' + count + "</span>");
      b.type = "button";
      b.setAttribute("aria-pressed", value === "all" ? "true" : "false");
      b.addEventListener("click", function () {
        Array.prototype.forEach.call(host.querySelectorAll("button"), function (other) {
          other.setAttribute("aria-pressed", other === b ? "true" : "false");
        });
        lines.forEach(function (line) {
          line.hidden = value !== "all" && line.getAttribute("data-cat") !== value;
        });
      });
      return b;
    }

    host.appendChild(button("all", "all", lines.length));
    Object.keys(CATEGORY).forEach(function (key) {
      if (!counts[key]) return;
      host.appendChild(button(CATEGORY[key], key, counts[key]));
    });
  }

  Promise.all([load(ROOT, "corpus.json"), load(DATA, "scores.json")]).then(function (all) {
    var corpus = all[0], rows = all[1];
    var byKey = {};
    rows.forEach(function (r) { byKey[r.line_id + "|" + r.model] = r; });

    var host = document.getElementById("lines");
    var fragment = document.createDocumentFragment();
    var items = [];
    corpus.forEach(function (entry, index) {
      var item = buildLine(entry, index, byKey);
      items.push(item);
      fragment.appendChild(item);
    });
    host.appendChild(fragment);

    buildFilter(items, document.getElementById("filter"));
  }).catch(function (error) {
    var host = document.getElementById("lines");
    if (host) {
      host.innerHTML = '<li class="line"><p class="line-text">This page reads <code>corpus.json</code> ' +
        "and <code>results/scores.json</code> from the repository. Serve it from the root of the " +
        "repository and reload.</p></li>";
    }
    if (window.console) console.error("corpus not loaded:", error);
  });
})();
