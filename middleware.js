// Locale detection for the static build.
// "/" is the Arabic default; "/en/" is English. A visitor with no choice goes to the
// language their browser leads with, and the choice is remembered so nobody bounces twice.
export const config = { matcher: ["/", "/en/"] };

export function middleware(req) {
  const url = new URL(req.url);
  const cookie = (req.headers.get("cookie") || "").match(/ayar_locale=([^;]+)/);
  const chosen = cookie ? cookie[1] : null;

  if (url.pathname === "/" && chosen) return;
  if (url.pathname === "/en/" && chosen === "ar") {
    return new Response(null, {
      status: 307,
      headers: { Location: "/" },
    });
  }
  if (url.pathname === "/en/") return;

  const al = (req.headers.get("accept-language") || "").toLowerCase();
  const top = al.split(",")[0].split("-")[0].trim();
  if (top !== "en") return;

  return new Response(null, {
    status: 307,
    headers: {
      Location: "/en/",
      "Set-Cookie": "ayar_locale=en; Path=/; Max-Age=31536000; SameSite=Lax",
    },
  });
}
