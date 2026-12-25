/* The confidence intervals on this page are computed in the browser from
   results/scores.json. This is the same 2,000-resample bootstrap that
   build_report.py runs, with CPython's Mersenne Twister and seed(7) ported
   across, so the intervals come out identical to the ones in REPORT.md
   instead of merely close. */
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

  global.bench = { werOf: werOf, interval: interval };
})(window);
