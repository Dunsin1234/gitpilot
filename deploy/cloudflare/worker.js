const securityHeaders = {
  "Content-Type": "text/plain; charset=utf-8",
  "Cache-Control": "no-store",
  "X-Content-Type-Options": "nosniff",
  "X-Frame-Options": "DENY",
  "Referrer-Policy": "no-referrer",
  "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
  "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
};

function notFound() {
  return new Response("Not Found", {
    status: 404,
    headers: securityHeaders
  });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const path = url.pathname;

    if (path === "/healthz") {
      return new Response("ok\n", {
        status: 200,
        headers: securityHeaders
      });
    }

    // Reject private backend routes.
    if (/^\/(api|backend)(\/|$)/i.test(path)) {
      return notFound();
    }

    // Reject hidden files and directories.
    if (path.split("/").some(part => part.startsWith("."))) {
      return notFound();
    }

    // Missing compiled assets must return 404.
    if (/^\/assets(\/|$)/i.test(path)) {
      const response = await env.ASSETS.fetch(request);

      return response.status === 404
        ? notFound()
        : response;
    }

    // Public application is read-only.
    if (!["GET", "HEAD"].includes(request.method)) {
      return notFound();
    }

    // Preserve React navigation and deep-link refreshes.
    return env.ASSETS.fetch(
      new Request(new URL("/", request.url), request)
    );
  }
};
