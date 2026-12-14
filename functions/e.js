// POST /e  — anonymous event counter. No cookies, no IP or user-agent stored, no identifiers.
// Storage: Workers Analytics Engine dataset bound as EVENTS (optional; without the binding the event is dropped).
// Fields kept: event name, page path, a short key (provider / CTA / calculator bucket), position on the page, country.
const ALLOWED = new Set(['ref_click', 'cta_click', 'calc_use', 'calc_result', 'compare_view', 'finder_use', 'finder_click', 'ec_check', 'ec_unlock']);
const clean = (v, n) => String(v == null ? '' : v).replace(/[^\w\-./|+ ]/g, '').slice(0, n);

export async function onRequestPost({ request, env }) {
  try {
    const text = await request.text();
    if (text.length > 600) return new Response(null, { status: 204 });
    const d = JSON.parse(text);
    if (!ALLOWED.has(d.e)) return new Response(null, { status: 204 });
    const ua = request.headers.get('user-agent') || '';
    if (/bot|crawl|spider|headless|lighthouse/i.test(ua)) return new Response(null, { status: 204 });
    if (env.EVENTS) {
      env.EVENTS.writeDataPoint({
        indexes: [d.e],
        blobs: [d.e, clean(d.p, 120), clean(d.k, 40), clean(d.pos, 20), clean(request.cf && request.cf.country, 2)],
        doubles: [1]
      });
    }
  } catch (err) { /* never fail the page for a counter */ }
  return new Response(null, { status: 204, headers: { 'cache-control': 'no-store' } });
}
export async function onRequest() { return new Response(null, { status: 405 }); }
