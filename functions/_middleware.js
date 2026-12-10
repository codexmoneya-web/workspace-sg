// Keep the site's canonical ".html" URLs exactly as they were on Blogger.
// Cloudflare Pages normally 308-redirects "/foo.html" to "/foo"; this middleware
// serves the asset at the ".html" URL instead, and sends the extension-less
// variant back to the canonical ".html" URL with a 301.
export async function onRequest({ request, env, next }) {
  const url = new URL(request.url);
  const path = url.pathname;

  if (path.endsWith('.html')) {
    const clean = path.replace(/index\.html$/, '').replace(/\.html$/, '') || '/';
    const assetUrl = new URL(url);
    assetUrl.pathname = clean;
    const res = await env.ASSETS.fetch(new Request(assetUrl.toString(), request));
    if (res.status === 200) {
      return new Response(res.body, res);
    }
    return next();
  }

  if (path === '/e') return next(); // anonymous event counter (functions/e.js)

  // Extension-less page URL (not "/", not a file with an extension): go to the canonical ".html".
  if (path !== '/' && !/\.[a-z0-9]+$/i.test(path)) {
    const canon = new URL(url);
    canon.pathname = path.replace(/\/+$/, '') + '.html';
    return Response.redirect(canon.toString(), 301);
  }

  return next();
}
