// Which Park When — edge worker. Serves the static site and a few small API routes.
import { EmailMessage } from "cloudflare:email";

const FROM = "forms@whichparkwhen.com";

function json(data, status = 200) {
  return new Response(JSON.stringify(data), { status, headers: { "content-type": "application/json", "cache-control": "no-store" } });
}
function clean(v, max = 500) { return String(v ?? "").replace(/[\r\n]+/g, " ").trim().slice(0, max); }
function mime(to, subject, text, replyTo) {
  const b = (s) => btoa(unescape(encodeURIComponent(s)));
  return [
    `From: Which Park When <${FROM}>`, `To: ${to}`, replyTo ? `Reply-To: ${replyTo}` : null,
    `Subject: =?UTF-8?B?${b(subject)}?=`, `MIME-Version: 1.0`, `Content-Type: text/plain; charset=UTF-8`, `Content-Transfer-Encoding: base64`, ``, b(text).replace(/(.{76})/g, "$1\r\n"),
  ].filter((l) => l !== null).join("\r\n");
}

async function partnerApply(request, env) {
  let d;
  const ct = request.headers.get("content-type") || "";
  if (ct.includes("application/json")) d = await request.json();
  else d = Object.fromEntries((await request.formData()).entries());
  if (d.website_url) return json({ ok: true }); // honeypot
  const business = clean(d.business, 120), email = clean(d.email, 200), contact = clean(d.contact, 120);
  if (!business || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) return json({ ok: false, error: "Business name and a valid email are required." }, 400);
  const fields = ["contact", "phone", "site", "category", "parks", "pitch", "state", "tier", "ref", "message", "source"];
  const lines = [`Business: ${business}`, `Contact: ${contact}`, `Email: ${email}`, ...fields.filter((k) => k !== "contact").map((k) => `${k[0].toUpperCase() + k.slice(1)}: ${clean(d[k], k === "message" ? 2000 : 300)}`),
    ``, `IP country: ${request.headers.get("cf-ipcountry") || "?"}`, `Time: ${new Date().toISOString()}`];
  const subject = `${String(d.tier||"").startsWith("PAID") ? "PAID partner — listing details" : "Partner application"}${d.ref ? " [rep: " + clean(d.ref, 24) + "]" : ""}: ${business}${d.parks ? " — " + clean(d.parks, 80) : ""}`;
  const to = env.MAIL_TO || "hello@whichparkwhen.com";
  try {
    await env.EMAIL.send(new EmailMessage(FROM, to, mime(to, subject, lines.join("\n"), email)));
  } catch (e) {
    return json({ ok: false, error: "Could not send right now. Email hello@whichparkwhen.com directly." }, 500);
  }
  return json({ ok: true });
}

async function contact(request, env) {
  let d;
  const ct = request.headers.get("content-type") || "";
  if (ct.includes("application/json")) d = await request.json();
  else d = Object.fromEntries((await request.formData()).entries());
  if (d.website_url) return json({ ok: true });
  const email = clean(d.email, 200), msg = clean(d.message, 3000), page = clean(d.page, 300);
  if (!msg) return json({ ok: false, error: "Message is empty." }, 400);
  const to = env.MAIL_TO || "hello@whichparkwhen.com";
  try {
    await env.EMAIL.send(new EmailMessage(FROM, to, mime(to, `Site message${page ? ": " + page : ""}`, `From: ${email || "(no email)"}\nPage: ${page}\n\n${msg}`, email || undefined)));
  } catch (e) { return json({ ok: false, error: "Could not send right now." }, 500); }
  return json({ ok: true });
}

const EVENTS = new Set(["search","month","filter","view","directions","partner_click","visit_mark","weights","noresults","pageview"]);
async function track(request, env) {
  if (!env.EVENTS) return json({ ok: false, error: "no sink" }, 503);
  let body;
  try { body = await request.json(); } catch (e) { return json({ ok: false }, 400); }
  const evs = Array.isArray(body) ? body.slice(0, 20) : [body];
  const cf = request.cf || {};
  const region = `${cf.country || ""}/${cf.regionCode || cf.region || ""}`;
  let n = 0;
  for (const e of evs) {
    if (!e || !EVENTS.has(e.t)) continue;
    const b = (k) => clean(e[k], 80);
    const d = (k) => (typeof e[k] === "number" && isFinite(e[k]) ? e[k] : -1);
    // coarse origin only: home base rounded to 0.1 degree
    const hl = typeof e.home_lat === "number" ? Math.round(e.home_lat * 10) / 10 : -1;
    const ho = typeof e.home_lon === "number" ? Math.round(e.home_lon * 10) / 10 : -1;
    env.EVENTS.writeDataPoint({
      indexes: [b("state") || "none"],
      blobs: [e.t, b("state"), b("park"), b("mood"), b("tier"), b("kind"), b("value"), b("partner"), b("source"), b("page"), b("consent"), region, b("q"), String(e.v || 1)],
      doubles: [d("month"), hl, ho, d("on"), d("drive_min"), d("drive_miles"), d("comfort"), d("bugs"), d("activity"), d("crowds"), d("pos")],
    });
    n++;
  }
  return json({ ok: true, n });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname.startsWith("/api/")) {
      if (request.method === "OPTIONS") return new Response(null, { status: 204 });
      if (url.pathname === "/api/health") return json({ ok: true, t: Date.now() });
      if (request.method !== "POST") return json({ ok: false, error: "POST only" }, 405);
      if (url.pathname === "/api/partner-apply") return partnerApply(request, env);
      if (url.pathname === "/api/contact") return contact(request, env);
      if (url.pathname === "/api/e") return track(request, env);
      return json({ ok: false, error: "Not found" }, 404);
    }
    if (url.hostname === "www.whichparkwhen.com") return Response.redirect("https://whichparkwhen.com" + url.pathname + url.search, 301);
    return env.ASSETS.fetch(request);
  },
};
