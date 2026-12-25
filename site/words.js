/* Word-level alignment shared by both pages. The marks on a transcript are
   computed from the two texts at load time, so they follow the files rather
   than a hand-kept list. Punctuation is ignored on the edges of a word; the
   word itself is compared exactly. */
(function () {
  "use strict";

  function bare(token) {
    return token.replace(/^[«"'(\[]+/, "").replace(/[।,.!?"'’)\]:;]+$/, "").toLowerCase();
  }

  function tokens(text) {
    var t = String(text == null ? "" : text).trim();
    return t ? t.split(/\s+/) : [];
  }

  function changed(refText, hypText) {
    var a = tokens(refText), b = tokens(hypText);
    var ka = a.map(bare), kb = b.map(bare);
    var n = ka.length, m = kb.length;
    var d = [], i, j;
    for (i = 0; i <= n; i++) { d.push(new Array(m + 1).fill(0)); }
    for (i = n - 1; i >= 0; i--) {
      for (j = m - 1; j >= 0; j--) {
        d[i][j] = ka[i] === kb[j] ? d[i + 1][j + 1] + 1 : Math.max(d[i + 1][j], d[i][j + 1]);
      }
    }
    var keepA = {}, keepB = {};
    i = 0; j = 0;
    while (i < n && j < m) {
      if (ka[i] === kb[j]) { keepA[i] = true; keepB[j] = true; i++; j++; }
      else if (d[i + 1][j] >= d[i][j + 1]) i++;
      else j++;
    }
    var outA = [], outB = [];
    for (i = 0; i < n; i++) if (!keepA[i]) outA.push(i);
    for (j = 0; j < m; j++) if (!keepB[j]) outB.push(j);
    return { ref: a, hyp: b, refChanged: outA, hypChanged: outB };
  }

  function escape(s) {
    return String(s).replace(/[&<>"]/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c];
    });
  }

  function mark(list, indexes) {
    var set = {};
    (indexes || []).forEach(function (i) { set[i] = true; });
    return list.map(function (word, i) {
      return set[i] ? "<mark>" + escape(word) + "</mark>" : escape(word);
    }).join(" ");
  }

  window.words = { changed: changed, mark: mark, escape: escape, tokens: tokens };
})();
