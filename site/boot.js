/* The intervals and the paired test on this page are computed in the browser
   from results/scores.json. These are the same 2,000-resample bootstraps that
   build_report.py and compare.py run, with CPython's Mersenne Twister and the
   same seeds ported across, so the numbers come out identical to the ones in
   the files instead of merely close. */
(function (global) {
  "use strict";

  function Twister(seedWords) {
    var N = 624, M = 397, mt = new Uint32Array(N), idx = N;

    function seedGenrand(s) {
      mt[0] = s >>> 0;
      for (var i = 1; i < N; i++) {
        mt[i] = (Math.imul(1812433253, mt[i - 1] ^ (mt[i - 1] >>> 30)) >>> 0) + i >>> 0;
      }
      idx = N;
    }

    function seedByArray(key) {
      seedGenrand(19650218);
      var i = 1, j = 0, keyLength = key.length;
      var k = Math.max(N, keyLength);
      for (; k > 0; k--) {
        mt[i] = ((mt[i] ^ Math.imul(mt[i - 1] ^ (mt[i - 1] >>> 30), 1664525)) >>> 0) + key[j] + j >>> 0;
        i++; j++;
        if (i >= N) { mt[0] = mt[N - 1]; i = 1; }
        if (j >= keyLength) j = 0;
      }
      for (k = N - 1; k > 0; k--) {
        mt[i] = ((mt[i] ^ Math.imul(mt[i - 1] ^ (mt[i - 1] >>> 30), 1566083941)) >>> 0) - i >>> 0;
        i++;
        if (i >= N) { mt[0] = mt[N - 1]; i = 1; }
      }
      mt[0] = 0x80000000;
    }

    function genrand() {
      if (idx >= N) {
        var kk = 0;
        for (; kk < N - M; kk++) {
          var y = (mt[kk] & 0x80000000) | (mt[kk + 1] & 0x7fffffff);
          mt[kk] = mt[kk + M] ^ (y >>> 1) ^ ((y & 1) ? 0x9908b0df : 0);
        }
        for (; kk < N - 1; kk++) {
          var z = (mt[kk] & 0x80000000) | (mt[kk + 1] & 0x7fffffff);
          mt[kk] = mt[kk + (M - N)] ^ (z >>> 1) ^ ((z & 1) ? 0x9908b0df : 0);
        }
        var w = (mt[N - 1] & 0x80000000) | (mt[0] & 0x7fffffff);
        mt[N - 1] = mt[M - 1] ^ (w >>> 1) ^ ((w & 1) ? 0x9908b0df : 0);
        idx = 0;
      }
      var v = mt[idx++];
      v ^= v >>> 11;
      v ^= (v << 7) & 0x9d2c5680;
      v ^= (v << 15) & 0xefc60000;
      v ^= v >>> 18;
      return v >>> 0;
    }

    seedByArray(seedWords);

    return {
      randbelow: function (n) {
        var k = Math.ceil(Math.log2(n)) || 1;
        var r = genrand() >>> (32 - k);
        while (r >= n) r = genrand() >>> (32 - k);
        return r;
      }
    };
  }

  function werOf(sel) {
    var edits = 0, words = 0;
    for (var i = 0; i < sel.length; i++) { edits += sel[i].edits; words += sel[i].ref_words; }
    return 100 * edits / Math.max(words, 1);
  }

  function interval(sel, iters) {
    iters = iters || 2000;
    var rnd = Twister([7]);
    var values = new Array(iters);
    var sample = new Array(sel.length);
    for (var i = 0; i < iters; i++) {
      for (var j = 0; j < sel.length; j++) sample[j] = sel[rnd.randbelow(sel.length)];
      values[i] = werOf(sample);
    }
    values.sort(function (a, b) { return a - b; });
    return [values[Math.floor(0.025 * iters)], values[Math.floor(0.975 * iters)]];
  }

  // Character error rate: character edits over reference characters, summed
  // over lines, on the consonant skeleton score.py records per line.
  function cerOf(sel) {
    var edits = 0, chars = 0;
    for (var i = 0; i < sel.length; i++) { edits += sel[i].cer_edits; chars += sel[i].cer_chars; }
    return 100 * edits / Math.max(chars, 1);
  }

  function cerInterval(sel, iters) {
    iters = iters || 2000;
    var rnd = Twister([7]);
    var values = new Array(iters);
    var sample = new Array(sel.length);
    for (var i = 0; i < iters; i++) {
      for (var j = 0; j < sel.length; j++) sample[j] = sel[rnd.randbelow(sel.length)];
      values[i] = cerOf(sample);
    }
    values.sort(function (a, b) { return a - b; });
    return [values[Math.floor(0.025 * iters)], values[Math.floor(0.975 * iters)]];
  }

  // Paired comparison of two models run on the same lines. One resample of the
  // lines is scored for both models and the difference is taken inside the
  // resample, so the line-to-line noise that is common to both cancels. The
  // permutation pass swaps the two models' line scores at random, which is what
  // the world looks like if the two are the same model.
  function paired(a, b, iters) {
    iters = iters || 2000;
    var n = a.length, i, j;
    var ea = 0, na = 0, eb = 0, nb = 0;
    for (i = 0; i < n; i++) {
      ea += a[i].edits; na += a[i].ref_words;
      eb += b[i].edits; nb += b[i].ref_words;
    }
    var obs = 100 * ea / Math.max(na, 1) - 100 * eb / Math.max(nb, 1);

    var rnd = Twister([7]);
    var diffs = new Array(iters);
    for (i = 0; i < iters; i++) {
      var ea2 = 0, na2 = 0, eb2 = 0, nb2 = 0, k;
      for (j = 0; j < n; j++) {
        k = rnd.randbelow(n);
        ea2 += a[k].edits; na2 += a[k].ref_words;
        eb2 += b[k].edits; nb2 += b[k].ref_words;
      }
      diffs[i] = 100 * ea2 / Math.max(na2, 1) - 100 * eb2 / Math.max(nb2, 1);
    }
    diffs.sort(function (x, y) { return x - y; });

    var rnd2 = Twister([11]);
    var count = 0;
    for (i = 0; i < iters; i++) {
      var ea3 = 0, na3 = 0, eb3 = 0, nb3 = 0, x, y;
      for (j = 0; j < n; j++) {
        x = a[j]; y = b[j];
        if (rnd2.randbelow(2)) { x = b[j]; y = a[j]; }
        ea3 += x.edits; na3 += x.ref_words;
        eb3 += y.edits; nb3 += y.ref_words;
      }
      var d = 100 * ea3 / Math.max(na3, 1) - 100 * eb3 / Math.max(nb3, 1);
      if (Math.abs(d) >= Math.abs(obs)) count++;
    }

    return {
      diff: obs,
      lo: diffs[Math.floor(0.025 * iters)],
      hi: diffs[Math.floor(0.975 * iters)],
      p: (count + 1) / (iters + 1)
    };
  }

  global.bench = { werOf: werOf, interval: interval, cerOf: cerOf,
                   cerInterval: cerInterval, paired: paired };
})(window);
