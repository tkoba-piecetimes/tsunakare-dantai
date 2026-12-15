/* 団体の絞り込み、5問の診断、記録のひな型のコピー。答えは送信も保存もしない。 */
(function () {
  'use strict';
  function $(id) { return document.getElementById(id); }
  function track(name, data) { if (window.gtag) window.gtag('event', name, data || {}); }

  document.addEventListener('click', function (ev) {
    var a = ev.target.closest && ev.target.closest('a[data-place]');
    if (a) track('cv_team_click', { place: a.getAttribute('data-place') });
  });

  // ---- 団体の絞り込み
  if ($('grid') && $('fl')) {
    var key = '', cards = [].slice.call(document.querySelectorAll('#grid .card')), uni = $('uni');
    var btns = [].slice.call(document.querySelectorAll('#fl button'));
    var has = function (s, v) { return !v || (' ' + s + ' ').indexOf(' ' + v + ' ') > -1; };
    var run = function () {
      var n = 0;
      cards.forEach(function (c) {
        var ok = has(c.getAttribute('data-exp'), key) && has(c.getAttribute('data-univ'), uni.value);
        c.classList.toggle('hidden', !ok);
        if (ok) n++;
      });
      $('count').textContent = n + '団体を表示しています';
      $('zero').classList.toggle('hidden', n > 0);
    };
    btns.forEach(function (b) {
      b.addEventListener('click', function () {
        key = b.getAttribute('data-k');
        btns.forEach(function (x) { x.classList.toggle('on', x === b); x.setAttribute('aria-pressed', String(x === b)); });
        run();
        track('filter_experience', { key: key || 'all' });
      });
    });
    uni.addEventListener('change', run);
    run();
  }

  // ---- 診断
  if ($('quiz')) {
    var W = JSON.parse($('ways').textContent), form = $('quiz'), res = $('res'), err = $('err');
    var P = {
      none: { org: 2, launch: 2, intern: 1 }, weak: { circle: 2, baito: 2, org: 1, launch: 1 }, have: { circle: 1, baito: 1 },
      t1: { circle: 3, baito: 2, contest: 1, intern: -4 }, t2: { org: 3, launch: 3, contest: 1, intern: -1 }, t3: { intern: 3, org: 2, launch: 2 },
      m1: { intern: 3, baito: 4, org: -1, launch: -2, contest: -1 }, m2: { intern: 2 }, m3: { org: 1, launch: 1, contest: 1 },
      zero: { launch: 5, org: 1 }, join: { org: 5 }, work: { intern: 5 }, short: { contest: 5 }, now: { circle: 4, baito: 3 },
      g1: { org: 1, launch: 1 }, g2: { org: 1, launch: 1, intern: 1 }, g3: { contest: 2, circle: 1, baito: 1, launch: -5 }, g4: {}
    };
    form.addEventListener('submit', function (ev) {
      ev.preventDefault();
      var ans = [], score = {}, i, k;
      for (i = 1; i <= 5; i++) {
        var c = form.querySelector('input[name=q' + i + ']:checked');
        if (!c) { err.textContent = i + '問目の答えを選んでください。'; form.querySelector('input[name=q' + i + ']').focus(); return; }
        ans.push(c.value);
      }
      err.textContent = '';
      for (k in W) score[k] = 0;
      ans.forEach(function (v) { for (var x in P[v]) score[x] += P[v][x]; });
      var top = Object.keys(W).sort(function (x, y) { return score[y] - score[x]; }).slice(0, 2);
      var late = ans[0] === 'g3' || ans[0] === 'g4';
      var h = '<h2>あなたに合いそうな進め方</h2>';
      if (late) h += $('late').innerHTML;
      if (ans[0] !== 'g4') top.forEach(function (k, i) {
        var w = W[k];
        h += '<div class="panel"><h3>' + (i + 1) + '. ' + w.name + '</h3><dl><dt>向いている人</dt><dd>' + w.fit + '</dd><dt>得られるもの</dt><dd>' + w.get +
          '</dd><dt>先に知っておくこと</dt><dd>' + w.hard + '</dd></dl>' +
          (w.href ? '<p><a class="btn" href="../' + w.href + '">' + w.label + '</a></p>' : '<p class="note">長期インターンの求人サイトで、勤務日数と場所から探せます。</p>') + '</div>';
      });
      h += '<p><a href="../hikaku/">6つの手段をまとめて比べる</a></p>';
      res.innerHTML = h;
      res.classList.remove('hidden');
      res.focus();
      res.scrollIntoView();
      track('shindan_complete', { first: ans[0] === 'g4' ? 'g4' : top[0] });
    });
  }

  // ---- 記録のひな型
  if ($('copy')) $('copy').addEventListener('click', function () {
    var done = function (t) { $('copied').textContent = t; };
    if (!navigator.clipboard) { done('文字を選んでコピーしてください'); return; }
    navigator.clipboard.writeText($('memo').textContent).then(function () { done('コピーしました'); }, function () { done('文字を選んでコピーしてください'); });
  });
})();
