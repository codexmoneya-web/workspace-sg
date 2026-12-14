/* Workspace SG: SG Business Email Security Check (free) + Fix Pack unlock (paid, Gumroad licence key).
   Runs entirely in the visitor's browser. DNS answers come from Google Public DNS (dns.google JSON API);
   the only other call is Gumroad's licence check when a buyer pastes a key. Nothing is stored; the only
   thing sent to Workspace SG is an anonymous counter (event name + grade letter), never the domain. */
(function () {
  'use strict';
  var root = document.getElementById('ec');
  if (!root) return;
  var DOH = 'https://dns.google/resolve';
  var PRODUCT_ID = root.getAttribute('data-product-id') || '';
  var BUY_URL = root.getAttribute('data-buy-url') || '';
  var REF = root.getAttribute('data-ref') || '';
  var form = document.getElementById('ec-form');
  var input = document.getElementById('ec-domain');
  var out = document.getElementById('ec-out');
  var live = document.getElementById('ec-status');
  var state = null;         // last result
  var unlockedFor = '';     // domain the current unlock applies to
  var lastKey = '';         // kept in memory only (never stored)

  /* ---------- helpers ---------- */
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function say(msg) { if (live) { live.textContent = ''; setTimeout(function () { live.textContent = msg; }, 50); } }
  function ev(name, props) { try { if (window.wsgEvent) window.wsgEvent(name, props || {}); } catch (e) { /* never break */ } }
  function txtData(d) {
    d = String(d || '');
    if (/^".*"$/.test(d)) d = d.replace(/"\s+"/g, '').replace(/^"|"$/g, '');
    return d;
  }
  var cache = {};
  function q(name, type) {
    var key = name + '|' + type;
    if (cache[key]) return cache[key];
    var ctl = ('AbortController' in window) ? new AbortController() : null;
    var timer = ctl ? setTimeout(function () { ctl.abort(); }, 10000) : null;
    var url = DOH + '?name=' + encodeURIComponent(name) + '&type=' + type;
    cache[key] = fetch(url, { headers: { accept: 'application/dns-json' }, signal: ctl ? ctl.signal : undefined }).then(function (r) {
      if (!r.ok) throw new Error('DNS lookup failed (HTTP ' + r.status + ')');
      return r.json();
    }, function (e) {
      throw new Error(e && e.name === 'AbortError' ? 'DNS lookup timed out' : 'DNS lookup failed');
    }).finally(function () { if (timer) clearTimeout(timer); });
    cache[key].catch(function () { delete cache[key]; });
    return cache[key];
  }
  function answers(j, typeNum) { return (j && j.Answer ? j.Answer : []).filter(function (a) { return a.type === typeNum; }); }
  function dnsOk(j) { return j && (j.Status === 0 || j.Status === 3); }
  async function txt(name, strict) {
    var j = await q(name, 'TXT');
    if (!dnsOk(j)) { if (strict) throw new Error('the DNS server could not answer for ' + name + ' (code ' + j.Status + ')'); return { status: j.Status, list: [], error: true }; }
    return { status: j.Status, list: answers(j, 16).map(function (a) { return txtData(a.data); }) };
  }
  var SUFFIX2 = ['com', 'net', 'org', 'edu', 'gov', 'co', 'per', 'ac', 'or', 'ne', 'go', 'mil', 'me', 'ltd', 'plc', 'sch', 'nhs', 'gob', 'nom'];
  function isPublicSuffix(d) {
    var p = d.split('.');
    return p.length === 1 || (p.length === 2 && p[1].length === 2 && SUFFIX2.indexOf(p[0]) > -1);
  }
  function orgDomain(d) {
    var p = d.split('.');
    if (p.length <= 2) return d;
    var n = (p[p.length - 1].length === 2 && SUFFIX2.indexOf(p[p.length - 2]) > -1) ? 3 : 2;
    return p.slice(-n).join('.');
  }
  function normalise(raw) {
    var s = String(raw || '').trim().toLowerCase();
    var bad = 'That does not look like a domain. Try something like yourcompany.com.sg.';
    if (!s) return { err: 'Enter your business domain or email address.' };
    if (s.indexOf('@') > -1) s = s.split('@').pop();
    s = s.replace(/^[a-z]+:\/\//, '').split(/[\/?#:\s]/)[0].replace(/\.$/, '');
    if (s.indexOf('www.') === 0) s = s.slice(4);
    var host;
    try { host = new URL('http://' + s).hostname; } catch (e) { return { err: bad }; }
    if (/^\d+(\.\d+){3}$/.test(host) || !/^(?=.{4,253}$)([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z0-9-]{2,63}$/.test(host) || isPublicSuffix(host)) return { err: bad };
    return { domain: host };
  }

  /* ---------- provider / host detection ---------- */
  var MXP = [
    [/(^|\.)(google\.com|googlemail\.com)$/, 'Google Workspace (Gmail)', 'google'],
    [/(^|\.)(protection\.outlook\.com|outlook\.com|mx\.microsoft)$/, 'Microsoft 365 (Outlook)', 'microsoft'],
    [/(^|\.)zoho(mail|cloud)?\.(com|eu|in|com\.au|jp|sa|ca|com\.cn|uk)$/, 'Zoho Mail', 'zoho'],
    [/(^|\.)secureserver\.net$/, 'GoDaddy email', 'other'],
    [/(^|\.)(privateemail\.com|registrar-servers\.com)$/, 'Namecheap Private Email', 'other'],
    [/(^|\.)pphosted\.com$/, 'Proofpoint (filtering service)', 'other'],
    [/(^|\.)mimecast\.com$/, 'Mimecast (filtering service)', 'other'],
    [/(^|\.)(larksuite\.com|feishu\.cn)$/, 'Lark Mail', 'other'],
    [/(^|\.)icloud\.com$/, 'iCloud Mail', 'other']
  ];
  var NSP = [
    [/(^|\.)cloudflare\.com$/, 'cloudflare', 'Cloudflare'], [/(^|\.)domaincontrol\.com$/, 'godaddy', 'GoDaddy'],
    [/(^|\.)registrar-servers\.com$/, 'namecheap', 'Namecheap'], [/(^|\.)porkbun\.com$/, 'porkbun', 'Porkbun'],
    [/(^|\.)vodien\.com(\.sg)?$/, 'cpanel', 'Vodien'], [/(^|\.)exabytes\.(com\.sg|com\.my|com|sg|net)$/, 'cpanel', 'Exabytes'], [/(^|\.)awsdns-\d+\.[a-z.]+$/, 'route53', 'Amazon Route 53'],
    [/(^|\.)googledomains\.com$/, 'gcloud', 'Google Cloud DNS (also used by Squarespace Domains)'], [/(^|\.)squarespacedns\.com$/, 'squarespace', 'Squarespace'],
    [/(^|\.)dns-parking\.com$/, 'hostinger', 'Hostinger'], [/(^|\.)wixdns\.net$/, 'wix', 'Wix'], [/(^|\.)azure-dns\.(com|net|org|info)$/, 'azure', 'Azure DNS']
  ];
  function mxProvider(host) {
    for (var i = 0; i < MXP.length; i++) if (MXP[i][0].test(host)) return { name: MXP[i][1], id: MXP[i][2], host: host };
    return { name: 'another provider (' + host + ')', id: 'other', host: host };
  }
  function dnsHost(nsList) {
    for (var i = 0; i < nsList.length; i++) for (var k = 0; k < NSP.length; k++) if (NSP[k][0].test(nsList[i])) return { id: NSP[k][1], name: NSP[k][2] };
    return { id: 'generic', name: nsList.length ? 'your DNS host (' + nsList[0] + ')' : 'your DNS host' };
  }
  function providerInclude(p) {
    if (!p) return '';
    if (p.id === 'google') return 'include:_spf.google.com';
    if (p.id === 'microsoft') return 'include:spf.protection.outlook.com';
    if (p.id === 'zoho' && /(^|\.)zoho(mail)?\.com$/.test(p.host)) return 'include:zohomail.com';
    return '';
  }

  /* ---------- SPF ---------- */
  var DOM = '[a-z0-9_%{}\\-]+(\\.[a-z0-9_%{}\\-]+)*\\.?';
  var TERM = [
    new RegExp('^[+\\-~?]?all$'), new RegExp('^[+\\-~?]?include:' + DOM + '$'), new RegExp('^[+\\-~?]?exists:' + DOM + '$'),
    new RegExp('^[+\\-~?]?(a|mx)(:' + DOM + ')?(\\/(3[0-2]|[12]?\\d))?(\\/\\/(12[0-8]|1[01]\\d|\\d?\\d))?$'),
    new RegExp('^[+\\-~?]?ptr(:' + DOM + ')?$'),
    /^[+\-~?]?ip4:((25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(25[0-5]|2[0-4]\d|1?\d?\d)(\/(3[0-2]|[12]?\d))?$/,
    /^[+\-~?]?ip6:[0-9a-f:.]+(\/(12[0-8]|1[01]\d|\d?\d))?$/,
    new RegExp('^(redirect|exp)=' + DOM + '$'), /^[a-z][a-z0-9_.\-]*=\S*$/
  ];
  function spfTerms(rec) { return rec.split(/\s+/).slice(1).filter(Boolean); }
  function badTerms(rec) { return spfTerms(rec).filter(function (t) { var x = t.toLowerCase(); return !TERM.some(function (re) { return re.test(x); }); }); }
  function allOf(rec) { var a = spfTerms(rec).filter(function (x) { return /^[+\-~?]?all$/i.test(x); })[0]; if (!a) return ''; a = a.toLowerCase(); return a === 'all' ? '+all' : a; }
  function redirectOf(rec) { var m = spfTerms(rec).filter(function (x) { return /^redirect=/i.test(x); })[0]; return m ? m.split('=')[1].toLowerCase() : ''; }
  async function spfRecordOf(domain) {
    var t = await txt(domain);
    if (t.error) return { error: true, recs: [] };
    return { recs: t.list.filter(function (s) { return /^v=spf1(\s|$)/i.test(s); }) };
  }
  // Counts DNS-querying terms of a record text, recursing into include/redirect (RFC 7208 4.6.4).
  // `path` holds the current chain only (loop detection); repeated includes are counted every time.
  async function countText(rec, depth, path, ctx) {
    var n = 0, terms = spfTerms(rec), hasAll = !!allOf(rec);
    for (var i = 0; i < terms.length; i++) {
      var term = terms[i].replace(/^[+\-~?]/, '').toLowerCase(), m;
      if ((m = term.match(/^include:(.+)$/))) { n += 1; n += await countDomain(m[1], depth + 1, path, ctx); }
      else if ((m = term.match(/^redirect=(.+)$/))) { if (!hasAll) { n += 1; n += await countDomain(m[1], depth + 1, path, ctx); } }
      else if (/^(a|mx|ptr)([:\/].*)?$/.test(term) || /^exists:/.test(term)) n += 1;
    }
    return n;
  }
  async function countDomain(d, depth, path, ctx) {
    ctx.tree[d] = 1;
    if (depth > 10) { ctx.notes.push('the include chain is deeper than 10 levels'); return 99; }
    if (path.indexOf(d) > -1) { ctx.notes.push('loop: ' + path.concat(d).join(' > ')); return 99; }
    var r = await spfRecordOf(d);
    if (r.error) { ctx.notes.push('could not look up ' + d + ' (DNS server error); the count may be incomplete'); return 0; }
    if (!r.recs.length) { ctx.voids = (ctx.voids || 0) + 1; ctx.notes.push(d + ' has no SPF record, which makes SPF fail with an error'); return 0; }
    if (r.recs.length > 1) ctx.notes.push(d + ' has more than one SPF record');
    return countText(r.recs[0], depth, path.concat(d), ctx);
  }
  function addNotes(r, notes) {
    var uniq = notes.filter(function (n, i) { return notes.indexOf(n) === i; });
    uniq.forEach(function (n) { r.findings.push({ id: 'spfn', s: /loop|deeper|no SPF record/.test(n) ? 'fail' : 'warn', t: 'SPF problem: ' + n, d: 'Check this part of your SPF record with the service it refers to.' }); });
  }

  // Follows a redirect= chain (records without "all") to its end; returns the collected terms and the final ending.
  async function chainEnd(d) {
    var terms = [], hops = [];
    for (var i = 0; i < 10 && d; i++) {
      if (hops.indexOf(d) > -1) return { terms: terms, all: '', loop: true };
      hops.push(d);
      var rr = await spfRecordOf(d);
      if (!rr.recs || !rr.recs.length) return { terms: terms, all: '', missing: d, hops: hops };
      var rec = rr.recs[0], a = allOf(rec);
      spfTerms(rec).forEach(function (x) { if (!/^[+\-~?]?all$/i.test(x) && !/^redirect=/i.test(x)) terms.push(x); });
      if (a) return { terms: terms, all: a, hops: hops };
      d = redirectOf(rec);
    }
    return { terms: terms, all: '', hops: hops };
  }
  /* ---------- DMARC ---------- */
  function isDmarc(s) { return /^v\s*=\s*dmarc1\s*(;|$)/i.test(s); }
  function dmarcTags(rec) {
    var tags = {};
    rec.split(';').forEach(function (p) { var i = p.indexOf('='); if (i > 0) tags[p.slice(0, i).trim().toLowerCase()] = p.slice(i + 1).trim(); });
    return tags;
  }

  /* ---------- main check ---------- */
  async function run(domain) {
    var r = { domain: domain, org: orgDomain(domain), at: new Date(), findings: [], sendVia: null };
    var ns = await q(domain, 'NS');
    if (ns.Status === 3) { r.nx = true; return r; }
    if (!dnsOk(ns)) throw new Error('the DNS server could not answer for ' + domain + ' (code ' + ns.Status + ')');
    var nsList = answers(ns, 2).map(function (a) { return a.data.replace(/\.$/, '').toLowerCase(); });
    r.ownZone = nsList.length > 0 || domain === r.org;
    if (!nsList.length && r.org !== domain) {
      var ns2 = await q(r.org, 'NS');
      nsList = answers(ns2, 2).map(function (a) { return a.data.replace(/\.$/, '').toLowerCase(); });
    }
    r.host = dnsHost(nsList); r.ns = nsList;
    r.zone = r.ownZone ? domain : r.org;
    r.rel = r.zone === domain ? '' : domain.slice(0, domain.length - r.zone.length - 1); // e.g. 'mail' for mail.acme.com.sg

    // MX
    var mx = await q(domain, 'MX');
    if (!dnsOk(mx)) throw new Error('the DNS server could not answer for ' + domain + ' (code ' + mx.Status + ')');
    var mxs = answers(mx, 15).map(function (a) { var p = a.data.split(/\s+/); return { pref: +p[0], host: (p[1] || '').replace(/\.$/, '').toLowerCase() }; })
      .sort(function (a, b) { return a.pref - b.pref; });
    r.mx = mxs;
    r.nullMx = mxs.length === 1 && mxs[0].host === '';
    r.provider = mxs.length && !r.nullMx ? mxProvider(mxs[0].host) : null;

    // DKIM on common selectors
    var sels = ['google', 'selector1', 'selector2', 'k1', 's1', 's2', 'zmail', 'default'];
    if (r.provider && r.provider.id === 'zoho') sels.unshift('zoho');
    var found = [], dkimErr = [];
    await Promise.all(sels.map(async function (s) {
      try {
        var d = await txt(s + '._domainkey.' + domain);
        if (d.error) dkimErr.push(s);
        if (d.list.some(function (x) { return /(^|;)\s*p=[A-Za-z0-9+\/=]{20,}/.test(x); })) found.push(s);
      } catch (e) { dkimErr.push(s); }
    }));
    r.dkim = found.sort();
    // SPF
    var t = await txt(domain, true);
    var spfs = t.list.filter(function (s) { return /^v=spf1(\s|$)/i.test(s); });
    r.spf = spfs;
    r.sends = spfs.some(function (s) { return spfTerms(s).some(function (x) { return !/^[+\-~?]?all$/i.test(x); }); }) || !!r.provider || found.length > 0;

    if (!mxs.length) r.findings.push({ id: 'mx', s: r.sends ? 'ok' : 'warn', t: 'No MX record: this domain does not receive email', d: r.sends ? 'Fine for a domain or subdomain that only sends (for example newsletters). If people should be able to reply, add MX records from your email provider.' : 'If you use this domain for email, add the MX records from your email provider. If you never use it for email, publish an SPF record of "v=spf1 -all" and a DMARC record so nobody can send email pretending to be you.' });
    else if (r.nullMx) r.findings.push({ id: 'mx', s: 'ok', t: 'This domain declares that it does not receive email (null MX)', d: 'If it also sends no email, SPF should be "v=spf1 -all" and DMARC p=reject.' });
    else r.findings.push({ id: 'mx', s: 'ok', t: 'Incoming email (MX) points to ' + r.provider.name, d: 'Mail servers: ' + mxs.map(function (m) { return m.host; }).join(', ') + '. MX shows where email is received; most businesses also send through the same provider.' });

    r.spfCount = 0; r.spfTree = {};
    if (!spfs.length) {
      r.findings.push({ id: 'spf', s: 'fail', t: 'No SPF record', d: 'SPF tells receiving mail servers which services may send email for your domain. Without it, your email is more likely to land in spam and others can impersonate you more easily.' });
    } else if (spfs.length > 1) {
      r.findings.push({ id: 'spf', s: 'fail', t: 'More than one SPF record (' + spfs.length + ')', d: 'A domain may have only one SPF record. With two or more, SPF fails with an error for every message. They need to be merged into one.' });
    } else {
      var rec = spfs[0], bad = badTerms(rec), ctx = { notes: [], tree: {} };
      var all = allOf(rec), red = redirectOf(rec);
      var count = await countText(rec, 0, [domain], ctx);
      r.spfCount = count; r.spfTree = ctx.tree; r.spfAll = all;
      var effAll = all, redTarget = '';
      if (!all && red) { var ce = await chainEnd(red); effAll = ce.all; redTarget = ce.hops && ce.hops.length ? ce.hops[ce.hops.length - 1] : red; }
      if (bad.length) r.findings.push({ id: 'spf', s: 'fail', t: 'SPF has ' + (bad.length === 1 ? 'a term' : bad.length + ' terms') + ' it cannot understand: ' + bad.join(' '), d: 'One invalid term makes SPF fail with an error for every message. Check the spelling (for example "include:" needs the colon).' });
      if (effAll === '+all') r.findings.push({ id: 'spfall', s: 'fail', t: 'SPF ends in "+all"' + (redTarget ? ' (in ' + redTarget + ')' : '') + ', which lets anyone send as you', d: 'Change the ending to "~all" (or "-all" once you are sure every sender is listed).' });
      if (bad.length || effAll === '+all') { /* reported above */ }
      else if (count > 10) r.findings.push({ id: 'spf', s: 'fail', t: 'SPF needs ' + (count >= 99 ? 'too many' : count) + ' DNS lookups (the limit is 10)', d: 'Above 10 lookups, SPF fails with an error, so receiving servers treat your mail as unauthenticated. Remove services you no longer use.' });
      else if (!effAll) r.findings.push({ id: 'spf', s: 'warn', t: 'SPF has no "all" ending', d: 'Add "~all" at the end so mail from unlisted servers is marked as suspicious.' });
      else if (effAll === '?all') r.findings.push({ id: 'spf', s: 'warn', t: 'SPF ends in "?all" (neutral): unlisted senders are not marked as failing', d: 'Use "~all". Move to "-all" only after every service that sends as you is listed and tested.' });
      else r.findings.push({ id: 'spf', s: 'ok', t: 'SPF record found (' + count + ' of 10 lookups used)', d: rec });
      if (/(^|\s)[+\-~?]?ptr(:|\s|$)/i.test(rec)) r.findings.push({ id: 'ptr', s: 'warn', t: 'SPF uses the "ptr" mechanism', d: 'The SPF standard says not to use ptr: it is slow and some receivers ignore it. Replace it with ip4:/include: entries.' });
      if ((ctx.voids || 0) > 2) r.findings.push({ id: 'spfvoid', s: 'fail', t: 'SPF points to ' + ctx.voids + ' domains that do not exist or have no SPF record (the limit is 2)', d: 'More than two such "void" lookups make SPF fail with an error (RFC 7208, section 4.6.4). Remove the entries for services you no longer use.' });
      addNotes(r, ctx.notes);
      var inc = providerInclude(r.provider);
      var listed = { google: /(^| )_spf\.google\.com( |$)/, microsoft: /(^| )spf\.protection\.outlook\.com( |$)/, zoho: /zoho|zcsend/ }[r.provider ? r.provider.id : ''];
      if (listed && !listed.test(Object.keys(ctx.tree).join(' '))) r.findings.push({ id: 'spfp', s: 'warn', t: 'SPF does not list ' + r.provider.name, d: 'Your MX points to ' + r.provider.name + ' but its sending servers are not in your SPF record. If you send email through ' + r.provider.name + ', that email may fail SPF.' });
    }

    // DMARC (falls back to the organisational domain; sp= applies there)
    var dm = await txt('_dmarc.' + domain, true), dmFrom = domain;
    var dmr = dm.list.filter(isDmarc);
    if (!dmr.length && r.org !== domain) {
      dm = await txt('_dmarc.' + r.org, true); dmFrom = r.org;
      dmr = dm.list.filter(isDmarc);
    }
    r.dmarc = dmr; r.dmarcFrom = dmFrom;
    if (!dmr.length) {
      r.findings.push({ id: 'dmarc', s: 'fail', t: 'No DMARC record', d: 'DMARC tells receiving servers what to do with email that fails SPF and DKIM checks, and sends you reports. Gmail and Yahoo require SPF, DKIM and DMARC from bulk senders, and many receivers trust mail more when DMARC is present.' });
    } else if (dmr.length > 1) {
      r.findings.push({ id: 'dmarc', s: 'fail', t: 'More than one DMARC record', d: 'Receivers ignore DMARC when there is more than one record. Keep exactly one.' });
    } else {
      var tags = dmarcTags(dmr[0]);
      r.dmarcTags = tags;
      var inherited = dmFrom !== domain;
      var pol = ((inherited && tags.sp) ? tags.sp : (tags.p || '')).toLowerCase();
      var pct = tags.pct == null ? 100 : (/^\d{1,3}$/.test(tags.pct) ? Math.min(100, parseInt(tags.pct, 10)) : NaN);
      var via = inherited ? ' (inherited from ' + dmFrom + (tags.sp ? ', sp=' + tags.sp : '') + ')' : '';
      if (isNaN(pct)) r.findings.push({ id: 'dmarc', s: 'warn', t: 'DMARC pct= value is not a number', d: dmr[0] });
      else if ((pol === 'reject' || pol === 'quarantine') && pct === 100) r.findings.push({ id: 'dmarc', s: 'ok', t: 'DMARC is enforced: p=' + pol + via, d: dmr[0] });
      else if (pol === 'reject' || pol === 'quarantine') r.findings.push({ id: 'dmarc', s: 'warn', t: 'DMARC p=' + pol + ' applies to only ' + pct + '% of failing mail' + via, d: dmr[0] });
      else if (pol === 'none') r.findings.push({ id: 'dmarc', s: 'warn', t: 'DMARC is in monitoring mode only (p=none)' + via, d: 'Good first step. It does not yet stop anyone sending email in your name. Move to p=quarantine once reports show all your real senders pass.' });
      else r.findings.push({ id: 'dmarc', s: 'fail', t: 'DMARC record has no valid policy (p=)', d: dmr[0] });
      if (!tags.rua) r.findings.push({ id: 'rua', s: 'warn', t: 'DMARC sends no reports (no rua= address)', d: 'Without reports you cannot see who sends email in your name, which you need before you tighten the policy.' });
      else if (ruaList(tags).some(function (u) { return !/^mailto:[^@\s]+@[^@\s]+\.[a-z]{2,}(!\d+[kmgt]?)?$/i.test(u); })) r.findings.push({ id: 'rua', s: 'warn', t: 'DMARC report address is not valid: ' + tags.rua, d: 'Each rua= address must look like mailto:name@yourdomain. Receivers will not send reports to an invalid address.' });
    }

    if (found.length) r.findings.push({ id: 'dkim', s: 'ok', t: 'DKIM key published (selector: ' + r.dkim.join(', ') + ')', d: 'Your provider can sign outgoing mail with this key.' });
    else if (dkimErr.length) r.findings.push({ id: 'dkim', s: 'warn', t: 'DKIM could not be fully checked', d: 'The DNS server did not answer for ' + dkimErr.join(', ') + '. Run the check again in a minute.' });
    else if (r.sends) r.findings.push({ id: 'dkim', s: 'warn', t: 'No DKIM key found on the common selectors', d: 'We checked ' + sels.join(', ') + '. Your provider may use a selector we do not check, so this is not proof. For Google Workspace and Microsoft 365 it often means DKIM signing has not been switched on: confirm in your admin console.' });
    else r.findings.push({ id: 'dkim', s: 'ok', t: 'No DKIM key found on the common selectors', d: 'Not needed if this domain never sends email.' });

    var fails = r.findings.filter(function (f) { return f.s === 'fail'; }).length;
    var warns = r.findings.filter(function (f) { return f.s === 'warn'; }).length;
    r.fails = fails; r.warns = warns;
    r.grade = fails >= 3 ? 'F' : fails === 2 ? 'D' : fails === 1 ? 'C' : warns >= 2 ? 'B' : warns === 1 ? 'A-' : 'A';
    return r;
  }

  /* ---------- rendering: free result ---------- */
  var ICON = { ok: 'Pass', warn: 'Check', fail: 'Fix' };
  function renderFree(r) {
    if (r.nx) return '<div class="ec-res"><p><strong>' + esc(r.domain) + ' does not exist in DNS.</strong> Check the spelling, or that the domain has not expired.</p></div>';
    var h = '<div class="ec-res"><div class="ec-head"><div class="ec-grade ec-g' + esc(r.grade.charAt(0)) + '" aria-label="Grade ' + esc(r.grade) + '">' + esc(r.grade) + '</div>'
      + '<div><p class="ec-dom">' + esc(r.domain) + '</p><p class="small">Checked ' + esc(r.at.toLocaleString('en-SG')) + ' &middot; DNS host: ' + esc(r.host.name) + '</p></div></div><ul class="ec-list">';
    r.findings.forEach(function (f) {
      h += '<li class="ec-' + f.s + '"><span class="ec-tag">' + ICON[f.s] + '</span><div><strong>' + esc(f.t) + '</strong><p>' + esc(f.d) + '</p></div></li>';
    });
    h += '</ul><p class="small">These are DNS configuration findings. They show what your domain publishes; they do not prove that every message you send passes authentication. Grades: A&nbsp;=&nbsp;nothing to fix, A-&nbsp;=&nbsp;one improvement, B&nbsp;=&nbsp;several improvements, C&ndash;F&nbsp;=&nbsp;one or more problems to fix.</p>';
    if (r.provider && r.provider.id !== 'google' && REF) {
      h += '<p class="ec-ref small">Thinking of moving this domain&rsquo;s email to Google Workspace? Our <a href="/2026/12/how-to-set-up-business-email-on-your.html">setup guide</a> covers the DNS records, or <a href="' + esc(REF) + '" rel="sponsored nofollow noopener" data-ev="ref_click" data-k="google-workspace" data-pos="emailcheck">start the 14-day trial</a> (referral link: Google pays Workspace SG a reward if you subscribe, at no extra cost to you).</p>';
    }
    return h + '</div>';
  }

  /* ---------- Fix Pack (unlocked) ---------- */
  var HOSTS = {
    cloudflare: { steps: 'Cloudflare dashboard &rarr; select the domain &rarr; DNS &rarr; Records &rarr; Add record.', apex: '@' },
    godaddy: { steps: 'GoDaddy &rarr; Domain Portfolio &rarr; select the domain &rarr; DNS &rarr; Add New Record.', apex: '@' },
    namecheap: { steps: 'Namecheap &rarr; Domain List &rarr; Manage &rarr; Advanced DNS &rarr; Add New Record.', apex: '@' },
    porkbun: { steps: 'Porkbun &rarr; Domain Management &rarr; DNS (on the domain) &rarr; add a record.', apex: '(leave the Host box empty)' },
    cpanel: { steps: 'Your provider&rsquo;s client area &rarr; the domain&rsquo;s DNS management (often cPanel &rarr; Zone Editor) &rarr; add a record. Some forms want the full name with a trailing dot, shown in brackets below.', apex: '@', full: true },
    route53: { steps: 'AWS console &rarr; Route 53 &rarr; Hosted zones &rarr; the domain &rarr; Create record. Route 53 wants TXT values inside double quotes.', apex: '(leave Record name empty)' },
    gcloud: { steps: 'Your domain provider&rsquo;s DNS settings (Google Cloud console &rarr; Network services &rarr; Cloud DNS, or Squarespace &rarr; Domains &rarr; DNS settings).', apex: '@ (or leave empty)' },
    squarespace: { steps: 'Squarespace &rarr; Domains &rarr; the domain &rarr; DNS &rarr; DNS settings &rarr; Add record.', apex: '@' },
    hostinger: { steps: 'Hostinger hPanel &rarr; Domains &rarr; the domain &rarr; DNS / Nameservers &rarr; Manage DNS records.', apex: '@' },
    wix: { steps: 'Wix &rarr; Domains &rarr; the domain &rarr; Manage DNS records.', apex: '(leave Host name empty)' },
    azure: { steps: 'Azure portal &rarr; DNS zones &rarr; the domain &rarr; + Record set.', apex: '@' },
    generic: { steps: 'Sign in where your domain&rsquo;s DNS is managed (the company shown as your DNS host) and open its DNS records page.', apex: '@ (or your domain name, if the form asks for it)' }
  };
  var DKIM = {
    google: 'Google Admin console &rarr; Apps &rarr; Google Workspace &rarr; Gmail &rarr; Authenticate email &rarr; Generate new record (2048-bit) &rarr; publish the TXT record it shows at <code>google._domainkey</code> &rarr; wait up to 48 hours &rarr; Start authentication.',
    microsoft: 'Microsoft Defender portal &rarr; Email &amp; collaboration &rarr; Policies &amp; rules &rarr; Threat policies &rarr; Email authentication settings &rarr; DKIM &rarr; select the domain. Publish the two CNAME records it shows (selector1._domainkey and selector2._domainkey), then switch signing on.',
    zoho: 'Zoho Mail Admin Console &rarr; Domains &rarr; the domain &rarr; Email Configuration &rarr; DKIM &rarr; add a selector, publish the TXT record shown, then Verify.',
    other: 'In your email provider&rsquo;s admin settings (and in each tool that sends as you), look for &ldquo;DKIM&rdquo; or &ldquo;Authenticate email&rdquo;. It will give you a record to publish and a switch to turn signing on.'
  };
  function nameFor(r, H, label) { // label '' = the domain itself, '_dmarc' = DMARC
    var rel = [label, r.rel].filter(Boolean).join('.');
    var full = [label, r.domain].filter(Boolean).join('.') + '.';
    if (!rel) return H.apex + (H.full ? ' (' + full + ')' : '');
    return rel + (H.full ? ' (' + full + ')' : '');
  }
  function addDays(d, n) { var x = new Date(d.getTime()); x.setDate(x.getDate() + n); return x.toLocaleDateString('en-SG', { day: 'numeric', month: 'long', year: 'numeric' }); }
  function normTerm(x) { return x.replace(/^\+/, '').toLowerCase(); }
  var TYPO = /^([+\-~?]?)(inlcude|incldue|inculde|incude|includ|inclde|icnlude):/i;
  async function recommendedSpf(r) {
    var inc = providerInclude(r.provider);
    var hasSenders = r.spf.some(function (s) { return spfTerms(s).some(function (x) { return !/^[+\-~?]?all$/i.test(x); }); });
    if (!r.provider && !hasSenders && !(r.dkim && r.dkim.length)) return { rec: 'v=spf1 -all', why: 'This ' + (r.rel ? 'subdomain' : 'domain') + ' has no mailboxes, no listed senders and no DKIM key, so it should say that nobody may send in its name. If it does send through a service, use that service&rsquo;s SPF include instead of this.' };
    var terms = [], seen = {}, allQ = '~all', red = '', changes = [];
    async function take(x, hasAll) {
      var n = normTerm(x);
      if (/^\+?all$/i.test(x)) { changes.push('removed "' + x + '", which let anyone send as you'); return; }
      if (/^[\-~?]?all$/.test(n)) { if (r.spf.length === 1 && n === '-all') allQ = '-all'; else if (n !== '~all') changes.push('ending changed from "' + x + '" to "~all"'); return; }
      if (n === 'all') { changes.push('removed "' + x + '", which let anyone send as you'); return; }
      if (/^redirect=/.test(n)) { if (hasAll) changes.push('removed "' + x + '" (receivers ignore redirect= when the record has an "all" ending)'); else red = x.split('=')[1].toLowerCase(); return; }
      if (/^[\-~?]?ptr(:|$)/.test(n)) { changes.push('removed "' + x + '" (ptr is deprecated)'); return; }
      if (TYPO.test(x)) { var fx = x.replace(TYPO, '$1include:'); changes.push('corrected "' + x + '" to "' + fx + '"'); x = fx; n = normTerm(x); }
      if (badTerms('v=spf1 ' + x).length) { changes.push('removed "' + x + '", which is not valid SPF'); return; }
      if (/^[a-z][a-z0-9_.\-]*=/i.test(x) && !/^exp=/i.test(x)) { changes.push('removed "' + x + '" (not an SPF instruction receivers use)'); return; }
      if (/^[+\-~?]?include:/.test(n)) {
        var c = { notes: [], tree: {} }; await countDomain(n.split(':')[1], 1, [r.domain], c);
        if (c.notes.some(function (m) { return /^loop/.test(m); })) { changes.push('removed "' + x + '", which loops back on itself'); return; }
        if (c.notes.some(function (m) { return /has no SPF record/.test(m) && m.indexOf(n.split(':')[1] + ' ') === 0; })) { changes.push('removed "' + x + '": that domain has no SPF record, which breaks SPF'); return; }
      }
      if (seen[n]) return; seen[n] = 1; terms.push(x.replace(/^\+/, ''));
    }
    for (var ri = 0; ri < r.spf.length; ri++) {
      var recT = r.spf[ri], hasAll = !!allOf(recT), list = spfTerms(recT);
      for (var i = 0; i < list.length; i++) await take(list[i], hasAll);
    }
    if (r.spf.length > 1) changes.unshift('merged your ' + r.spf.length + ' SPF records into one (delete the old ones after adding this)');
    var useRedirect = false;
    if (red) {
      var ce2 = await chainEnd(red);
      if (r.spf.length === 1 && (ce2.all === '-all' || ce2.all === '~all') && !ce2.loop) useRedirect = true;
      else if (ce2.terms.length) {
        var keepRed = red; for (var ci = 0; ci < ce2.terms.length; ci++) await take(ce2.terms[ci], true); red = keepRed;
        changes.push('copied the entries of ' + red + ' into this record instead of redirect=, because that chain ' + (ce2.all ? 'ends in "' + ce2.all + '"' : 'has no "all" ending') + (ce2.all === '+all' ? ', which lets anyone send as you. Fix that record too if you manage it' : ''));
      } else changes.push('removed "redirect=' + red + '": that domain has no usable SPF record');
    }
    var missing = !r.spf.length || r.findings.some(function (f) { return f.id === 'spfp'; }) || (r.spf.length > 1 && r.spf.join(' ').toLowerCase().indexOf(inc.split(':')[1] || '#') < 0);
    if (inc && missing && !seen[inc] && r.sendVia === null) return { ask: true, inc: inc };
    if (inc && missing && !seen[inc] && r.sendVia) { terms.unshift(inc); if (r.spf.length) changes.push('added the include for ' + r.provider.name + ' because your MX points there (leave it out if you do not send through ' + r.provider.name + ')'); }
    if (!terms.length && !useRedirect) {
      var w = 'We could not tell which service sends your email. Ask the provider you send through for its SPF include, then publish one record: v=spf1 include:&lt;provider&gt; ~all';
      if (r.spf.length) w += ' <strong>Your current SPF record has problems and should be replaced, not kept:</strong> ' + (changes.length ? changes.map(esc).join('; ') + '.' : 'it lists no usable sender.');
      return { rec: '', why: w };
    }
    var rec = useRedirect ? ['v=spf1'].concat(terms).concat(['redirect=' + red]).join(' ') : ['v=spf1'].concat(terms).concat([allQ]).join(' ');
    var why;
    if (!r.spf.length) why = 'You have no SPF record yet. This lists ' + esc(r.provider ? r.provider.name : 'your provider') + '; add the include of every other service that sends as you (invoicing, newsletters, website forms).';
    else if (changes.length) why = 'Your SPF record with these changes: ' + changes.map(esc).join('; ') + '.';
    if (r.spf.length) why += ' Every other entry is kept from your current record: remove any service you no longer use.';
    else why = 'Your current SPF record has no problems we can see; it is repeated here for your file.';
    if (useRedirect) why += ' It hands over to ' + esc(red) + ' (redirect=), so it has no &ldquo;all&rdquo; ending of its own.';
    var ctx = { notes: [], tree: {} };
    var cnt = await countText(rec, 0, [r.domain], ctx);
    var listedRe = { google: /(^| )_spf\.google\.com( |$)/, microsoft: /(^| )spf\.protection\.outlook\.com( |$)/, zoho: /zoho|zcsend/ }[r.provider ? r.provider.id : ''];
    if (inc && r.sendVia && listedRe && !listedRe.test(Object.keys(ctx.tree).join(' '))) {
      rec = rec.replace(/^v=spf1/, 'v=spf1 ' + inc); why += ' We also added the include for ' + esc(r.provider.name) + ', which the final record would otherwise miss.';
      ctx = { notes: [], tree: {} }; cnt = await countText(rec, 0, [r.domain], ctx);
    }
    if (rec.length > 255) why += ' The record is longer than 255 characters: most DNS panels split it automatically; if yours does not, enter it as two quoted strings.';
    return { rec: rec, why: why, count: cnt, notes: ctx.notes };
  }
  function ruaList(tags) {
    return String(tags && tags.rua || '').split(',').map(function (x) { return x.trim(); }).filter(Boolean);
  }
  function dmarcRec(base, pol) {
    var t = {}; Object.keys(base).forEach(function (k) { if (['v', 'p', 'pct'].indexOf(k) < 0) t[k] = base[k]; });
    var parts = ['v=DMARC1', 'p=' + pol];
    if (pol !== 'none') parts.push('pct=100');
    ['sp', 'rua', 'ruf', 'fo', 'adkim', 'aspf', 'ri', 'rf', 'np'].forEach(function (k) { if (t[k]) parts.push(k + '=' + t[k]); });
    Object.keys(t).forEach(function (k) { if (['sp', 'rua', 'ruf', 'fo', 'adkim', 'aspf', 'ri', 'rf', 'np'].indexOf(k) < 0) parts.push(k + '=' + t[k]); });
    return parts.join('; ');
  }
  async function renderFix(r) {
    var H = HOSTS[r.host.id] || HOSTS.generic, D = r.domain;
    var spf = await recommendedSpf(r);
    var own = r.dmarc && r.dmarc.length === 1 && r.dmarcFrom === D ? r.dmarcTags : {};
    var base = {}; Object.keys(own).forEach(function (k) { base[k] = own[k]; });
    if (!base.rua) base.rua = 'mailto:dmarc-reports@' + (r.rel ? r.zone : D);
    if (!base.adkim) base.adkim = 'r'; if (!base.aspf) base.aspf = 'r';
    var ruas = ruaList(base).map(function (x) { return x.replace(/^mailto:/i, '').replace(/!.*$/, ''); });
    var onDomain = ruas.filter(function (a) { var dd = a.split('@')[1] || ''; return dd === D || dd === r.zone || dd.slice(-(r.zone.length + 1)) === '.' + r.zone; });
    var cur = r.dmarcFrom === D && r.dmarcTags ? (r.dmarcTags.p || '').toLowerCase() : '';
    var start = cur === 'quarantine' ? 2 : cur === 'reject' ? 3 : 1;
    var h = '<section class="ec-fix" id="ec-fix" aria-labelledby="ec-fix-h"><h2 id="ec-fix-h" tabindex="-1">Your Fix Pack for ' + esc(D) + '</h2>'
      + '<p class="small">Prepared ' + esc(r.at.toLocaleString('en-SG')) + ' from public DNS. DNS host detected: <strong>' + esc(r.host.name) + '</strong>. Email provider: <strong>' + esc(r.provider ? r.provider.name : 'none detected') + '</strong>.</p>';
    if (r.rel) h += '<p class="ec-note"><strong>This is a subdomain.</strong> Every record below goes at a name ending in <code>' + esc(r.rel) + '</code>, inside the DNS zone for <code>' + esc(r.zone) + '</code>. Do not change the records of ' + esc(r.zone) + ' itself.</p>';
    h += '<h3>Where to make the changes</h3><p>' + H.steps + ' In the Host/Name box use: for SPF <code>' + esc(nameFor(r, H, '')) + '</code>, for DMARC <code>' + esc(nameFor(r, H, '_dmarc')) + '</code>. Menu names change from time to time; the record values below do not.</p>';
    h += '<h3 id="ec-spf-h" tabindex="-1">1. SPF (one TXT record at <code>' + esc(nameFor(r, H, '')) + '</code>)</h3>';
    if (spf.ask) {
      h += '<fieldset class="ec-ask"><legend>Do you send your outgoing email through ' + esc(r.provider.name) + '?</legend><p class="small">Your MX points there, but MX only shows where email is received. Your answer decides whether its SPF include goes in the record.</p>'
        + '<p><button type="button" class="btn" data-send="yes">Yes, we send through ' + esc(r.provider.name) + '</button> <button type="button" class="btn" data-send="no">No, or not sure</button></p></fieldset>';
    } else if (spf.rec) {
      h += '<pre class="ec-code">' + esc(spf.rec) + '</pre><p>' + spf.why + '</p>';
      if (r.spf.length && spf.rec !== r.spf[0]) h += '<p>Replace your current SPF record with this one; do not add a second one.</p>';
      else if (r.spf.length) h += '<p>No change needed: keep your current record.</p>';
      if (spf.count > 10) h += '<p class="ec-note"><strong>This record still needs ' + (spf.count >= 99 ? 'too many' : spf.count) + ' DNS lookups (limit 10).</strong> Remove the include: entries for services you no longer use before publishing it. Each include:, a, mx, exists: and redirect= costs at least one lookup, plus whatever the included record uses.</p>';
      (spf.notes || []).forEach(function (n) { h += '<p class="ec-note">Check: ' + esc(n) + '</p>'; });
    } else h += '<p>' + spf.why + '</p>';
    h += '<h3>2. DKIM (switched on at your email provider)</h3><p>' + (r.dkim && r.dkim.length ? 'A DKIM key is already published (selector: ' + esc(r.dkim.join(', ')) + '). Check in your provider that signing is switched on, and switch on DKIM in every other tool that sends as you.' : (DKIM[r.provider ? r.provider.id : 'other'] || DKIM.other)) + '</p>';
    if (!r.sends && !r.provider) {
      h += '<h3>3. DMARC (one TXT record at <code>' + esc(nameFor(r, H, '_dmarc')) + '</code>)</h3><p>A ' + (r.rel ? 'subdomain' : 'domain') + ' that sends no email can go straight to reject:</p><pre class="ec-code">' + esc(dmarcRec(base, 'reject')) + '</pre>';
    } else {
      h += '<h3>3. DMARC (one TXT record at <code>' + esc(nameFor(r, H, '_dmarc')) + '</code>), in three safe stages</h3><ol class="ec-stages">'
        + '<li' + (start > 1 ? ' class="ec-done"' : '') + '><strong>Now: monitor.</strong><pre class="ec-code">' + esc(dmarcRec(base, 'none')) + '</pre>'
        + (onDomain.length ? 'Create the mailbox or group ' + onDomain.map(function (a) { return '<code>' + esc(a) + '</code>'; }).join(' and ') + ' first, so reports have somewhere to go. ' : 'Reports go to the address already in your record. ')
        + 'Reports arrive daily from Google, Microsoft and others as machine-readable XML files (not alerts); a free DMARC report viewer makes them readable.</li>'
        + '<li' + (start > 2 ? ' class="ec-done"' : '') + '><strong>Quarantine: not before about ' + esc(addDays(r.at, 28)) + '</strong>, and only when the reports show every service that sends your email (accounting, newsletters, website forms, CRM) passing SPF or DKIM <em>aligned with your domain</em>. If they do not yet, stay on p=none: the date is a reminder, not a deadline.<pre class="ec-code">' + esc(dmarcRec(base, 'quarantine')) + '</pre></li>'
        + '<li><strong>Reject: not before about ' + esc(addDays(r.at, 56)) + '</strong>, and only once quarantine has run for a few weeks without real email being caught.<pre class="ec-code">' + esc(dmarcRec(base, 'reject')) + '</pre></li></ol>'
        + '<p>Never jump straight to p=reject: if a real sender is missing from SPF and not signing with DKIM, its email will bounce.</p>';
    }
    if (r.dmarcFrom !== D && r.dmarc && r.dmarc.length) h += '<p class="small">This subdomain currently follows the DMARC record of ' + esc(r.dmarcFrom) + '. Publishing its own record overrides that for this subdomain only.</p>';
    h += '<h3>4. Check again</h3><p>When changes show depends on each record&rsquo;s TTL and DNS caching; allow up to 48 hours. Run this check again and keep the printed report with your records.</p>'
      + '<h3>Cyber Essentials note</h3><p>CSA&rsquo;s Cyber Essentials mark (2025 edition, clause A.4.4(d)) says email authentication protocols such as SPF, DKIM and DMARC should be implemented where email is in scope. This report helps you prepare that evidence; certification is decided by a CSA-appointed certification body, and this report is not a certificate or an assessment.</p>'
      + '<h3>Your current records (for the file)</h3><pre class="ec-code">' + esc(['MX: ' + (r.mx.map(function (m) { return m.pref + ' ' + (m.host || '.'); }).join(', ') || 'none'), 'SPF: ' + ((r.spf || []).join(' | ') || 'none'), 'DMARC (' + r.dmarcFrom + '): ' + ((r.dmarc || []).join(' | ') || 'none'), 'DKIM selectors found: ' + ((r.dkim || []).join(', ') || 'none on common selectors'), 'Name servers: ' + (r.ns.join(', ') || 'unknown')].join('\n')) + '</pre>'
      + '<p class="ec-print-btn"><button type="button" class="btn btn-primary" id="ec-print">Print or save as PDF</button></p></section>';
    return h;
  }
  function renderBuy() {
    if (!BUY_URL) return '';
    return '<aside class="ec-buy" aria-labelledby="ec-buy-h"><h2 id="ec-buy-h">Get the exact fixes for this domain: S$19</h2>'
      + '<p>The Fix Pack turns these findings into the exact records to publish, where to click at your DNS host, a dated three-stage DMARC plan and a printable report for your files. Instant: Gumroad emails you a licence key and a PDF guide.</p>'
      + '<p><a class="btn btn-primary" href="' + esc(BUY_URL) + '" rel="noopener" data-ev="cta_click" data-k="email-fix-pack" data-pos="emailcheck">Buy the Fix Pack (S$19)</a></p>'
      + '<form id="ec-key-form" class="ec-key"><label for="ec-key">Already bought? Paste your licence key</label><div class="ec-row"><input id="ec-key" autocomplete="off" spellcheck="false" placeholder="XXXXXXXX-XXXXXXXX-XXXXXXXX-XXXXXXXX" value="' + esc(lastKey) + '"><button class="btn" type="submit">Unlock</button></div><p class="small" id="ec-key-msg" role="status"></p></form>'
      + '<p class="small">Sold by Workspace SG through Gumroad. A preparation report, not a certification or a guarantee of delivery. One key per business: the key is checked with Gumroad each time you unlock a domain and is not stored in your browser.</p></aside>';
  }
  function bindAfter() {
    var kf = document.getElementById('ec-key-form');
    if (kf) kf.addEventListener('submit', function (e) { e.preventDefault(); verify(document.getElementById('ec-key').value); });
    Array.prototype.forEach.call(document.querySelectorAll('[data-send]'), function (b) {
      b.addEventListener('click', async function () { state.sendVia = b.getAttribute('data-send') === 'yes'; await draw(); var hd = document.getElementById('ec-spf-h') || document.getElementById('ec-fix-h'); if (hd) hd.focus(); say(state.sendVia ? 'SPF record updated with ' + state.provider.name + '.' : 'SPF record shown without ' + state.provider.name + '.'); });
    });
    var pb = document.getElementById('ec-print');
    if (pb) pb.addEventListener('click', function () { window.print(); });
  }
  async function draw() {
    if (!state) return;
    var h = renderFree(state);
    if (!state.nx) h += unlockedFor === state.domain ? await renderFix(state) : renderBuy();
    out.innerHTML = h;
    bindAfter();
  }
  async function verify(key) {
    var msg = document.getElementById('ec-key-msg');
    key = String(key || '').trim();
    if (!key) { msg.textContent = 'Paste the licence key from your Gumroad receipt.'; return; }
    if (!PRODUCT_ID) { msg.textContent = 'Unlocking is not available yet.'; return; }
    msg.textContent = 'Checking your key with Gumroad...';
    try {
      var res = await fetch('https://api.gumroad.com/v2/licenses/verify', { method: 'POST', body: new URLSearchParams({ product_id: PRODUCT_ID, license_key: key, increment_uses_count: 'false' }) });
      var j = await res.json();
      var p = j.purchase || {};
      if (j.success && !p.refunded && !p.chargebacked && !p.disputed) {
        lastKey = key; unlockedFor = state.domain; ev('ec_unlock', {});
        await draw();
        var hd = document.getElementById('ec-fix-h'); if (hd) { hd.focus(); hd.scrollIntoView({ behavior: 'smooth', block: 'start' }); }
        say('Fix Pack unlocked for ' + state.domain + '.');
      } else msg.textContent = 'That key was not accepted. Check it against your Gumroad receipt (it looks like XXXXXXXX-XXXXXXXX-XXXXXXXX-XXXXXXXX).';
    } catch (e) { msg.textContent = 'Could not reach Gumroad. Check your connection and try again.'; }
  }

  form.addEventListener('submit', async function (e) {
    e.preventDefault();
    var n = normalise(input.value);
    if (n.err) { out.innerHTML = '<p class="ec-err">' + esc(n.err) + '</p>'; say(n.err); return; }
    var btn = form.querySelector('button'); btn.disabled = true;
    out.innerHTML = '<p class="ec-wait">Checking ' + esc(n.domain) + '...</p>'; say('Checking ' + n.domain);
    try {
      cache = {};
      if (n.domain !== unlockedFor) unlockedFor = '';
      state = await run(n.domain);
      ev('ec_check', { k: state.nx ? 'nx' : state.grade });
      await draw();
      say(state.nx ? n.domain + ' does not exist.' : 'Grade ' + state.grade + ' for ' + n.domain + ': ' + state.fails + ' to fix, ' + state.warns + ' to check.');
    } catch (err) {
      var m = 'The check did not complete: ' + err.message + '. Try again in a minute.';
      out.innerHTML = '<p class="ec-err">' + esc(m) + '</p>'; say(m);
    } finally { btn.disabled = false; }
  });
})();
