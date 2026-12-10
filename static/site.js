/* Workspace SG — navigation, on-site finder, homepage calculator and privacy-light event tracking.
   No cookies, no localStorage, no user or session identifier. See ANALYTICS.md. */
(function () {
  'use strict';
  var d = document;

  /* ---------- events ---------- */
  function send(name, props) {
    try {
      var body = JSON.stringify(Object.assign({ e: name, p: location.pathname }, props || {}));
      if (navigator.sendBeacon) navigator.sendBeacon('/e', new Blob([body], { type: 'text/plain' }));
      else fetch('/e', { method: 'POST', body: body, keepalive: true });
    } catch (err) { /* tracking must never break the page */ }
  }
  window.wsgEvent = send;
  d.addEventListener('click', function (ev) {
    var a = ev.target.closest && ev.target.closest('a[data-ev]');
    if (!a) return;
    send(a.getAttribute('data-ev'), { k: a.getAttribute('data-k') || '', pos: a.getAttribute('data-pos') || '' });
  });
  /* comparison engagement: a comparison table scrolled into view for 5 seconds */
  if ('IntersectionObserver' in window) {
    var seen = false, timer = null;
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (seen) return;
        if (en.isIntersecting) timer = setTimeout(function () { seen = true; send('compare_view', {}); }, 5000);
        else if (timer) clearTimeout(timer);
      });
    }, { threshold: 0.5 });
    Array.prototype.forEach.call(d.querySelectorAll('[data-track-compare] table'), function (t, i) { if (i === 0) io.observe(t); });
  }

  /* ---------- navigation ---------- */
  var menu = d.querySelector('.menu');
  if (menu) menu.addEventListener('click', function () {
    var open = d.body.classList.toggle('nav-open');
    menu.setAttribute('aria-expanded', open ? 'true' : 'false');
  });
  var dds = d.querySelectorAll('.dd');
  Array.prototype.forEach.call(dds, function (dd) {
    dd.addEventListener('toggle', function () {
      if (dd.open) Array.prototype.forEach.call(dds, function (o) { if (o !== dd) o.open = false; });
    });
  });
  d.addEventListener('click', function (ev) {
    if (!(ev.target.closest && ev.target.closest('.dd'))) Array.prototype.forEach.call(dds, function (o) { o.open = false; });
  });
  d.addEventListener('keydown', function (ev) {
    if (ev.key === 'Escape') Array.prototype.forEach.call(dds, function (o) { if (o.open) { o.open = false; o.querySelector('summary').focus(); } });
  });

  /* ---------- finder (filters the site's own pages; no network) ---------- */
  var q = d.getElementById('wsg-q'), list = d.getElementById('wsg-results'), idx = window.WSG_INDEX || [];
  if (q && list) {
    var initial = list.innerHTML, label = d.getElementById('wsg-results-label'), sent = false;
    var render = function () {
      var term = q.value.trim().toLowerCase();
      if (term.length < 2) { list.innerHTML = initial; label.textContent = 'Most asked'; return; }
      var words = term.split(/\s+/);
      var hits = idx.map(function (it) {
        var hay = (it.t + ' ' + it.k).toLowerCase(), score = 0;
        words.forEach(function (w) { if (hay.indexOf(w) > -1) score += (it.t.toLowerCase().indexOf(w) > -1 ? 2 : 1); });
        return { it: it, s: score };
      }).filter(function (h) { return h.s > 0; }).sort(function (a, b) { return b.s - a.s; }).slice(0, 6);
      label.textContent = hits.length ? 'Guides that match' : 'No guide matches yet';
      list.innerHTML = hits.length ? hits.map(function (h) {
        return '<li><a href="' + h.it.u + '" data-ev="finder_click">' + h.it.t.replace(/</g, '&lt;') + '</a></li>';
      }).join('') : '<li><p class="finder-empty">Try "price", "email", "Microsoft", "GST" or "migration".</p></li>';
      if (!sent) { sent = true; send('finder_use', {}); }
    };
    q.addEventListener('input', render);
    var form = d.getElementById('wsg-finder');
    if (form) form.addEventListener('submit', function (ev) { ev.preventDefault(); render(); var first = list.querySelector('a'); if (first) first.focus(); });
  }

  /* ---------- homepage calculator ---------- */
  var root = d.getElementById('wsg-calc');
  if (root) {
    var P = { starter: { annual: 9.4, flexible: 11.2 }, standard: { annual: 18.8, flexible: 22.4 }, plus: { annual: 29.4, flexible: 35.2 } };
    var st = { plan: 'standard', users: 5, billing: 'annual' }, used = false, resTimer = null;
    var money = function (n) { return 'S$' + n.toLocaleString('en-SG', { minimumFractionDigits: 2, maximumFractionDigits: 2 }); };
    var $ = function (id) { return d.getElementById(id); };
    var users = $('wsg-users');
    var paint = function (fromUser) {
      Array.prototype.forEach.call(root.querySelectorAll('.opt'), function (b) {
        b.setAttribute('aria-pressed', st[b.getAttribute('data-g')] === b.getAttribute('data-v') ? 'true' : 'false');
      });
      var unit = P[st.plan][st.billing], ex = unit * st.users, tax = ex * 0.09, inc = ex + tax, year = inc * 12;
      $('wsg-unit').textContent = st.users + ' × ' + money(unit) + ', before GST';
      $('wsg-ex').textContent = money(ex); $('wsg-gst').textContent = money(tax); $('wsg-inc').textContent = money(inc);
      $('wsg-year').textContent = money(year);
      $('wsg-offer').textContent = st.billing === 'annual' ? money(year * 0.9) : 'Confirmed at checkout';
      if (users.value !== String(st.users)) users.value = st.users;
      if (fromUser) {
        if (!used) { used = true; send('calc_use', { k: 'home' }); }
        clearTimeout(resTimer);
        resTimer = setTimeout(function () {
          send('calc_result', { k: st.plan + '|' + st.billing + '|' + (st.users <= 1 ? '1' : st.users <= 5 ? '2-5' : st.users <= 10 ? '6-10' : st.users <= 25 ? '11-25' : '26+') });
        }, 2500);
      }
    };
    root.addEventListener('click', function (ev) {
      var b = ev.target.closest && ev.target.closest('button');
      if (!b) return;
      if (b.classList.contains('opt')) st[b.getAttribute('data-g')] = b.getAttribute('data-v');
      else if (b.id === 'wsg-dec') st.users = Math.max(1, st.users - 1);
      else if (b.id === 'wsg-inc-btn') st.users = Math.min(300, st.users + 1);
      else return;
      paint(true);
    });
    users.addEventListener('input', function () {
      var n = parseInt(users.value, 10);
      if (n >= 1 && n <= 300) { st.users = n; paint(true); }
    });
    users.addEventListener('blur', function () { users.value = st.users; });
    paint(false);
  }

  /* ---------- full calculator page: first interaction + settled result ---------- */
  var full = d.querySelector('.calcw');
  if (full) {
    var fUsed = false, fTimer = null;
    full.addEventListener('input', function () {
      if (!fUsed) { fUsed = true; send('calc_use', { k: 'page' }); }
      clearTimeout(fTimer); fTimer = setTimeout(function () { send('calc_result', { k: 'page' }); }, 2500);
    });
  }
})();
