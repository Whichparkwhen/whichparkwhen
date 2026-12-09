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

const EVENTS = new Set(["search","month","filter","view","directions","partner_click","visit_mark","weights","noresults","pageview","outbound","vendor","vital"]);

// Where a visit came from, classified at the edge from the referring host (+ utm tags).
const SEARCH = /(^|\.)(google\.[a-z.]+|bing\.com|duckduckgo\.com|search\.yahoo\.com|yahoo\.com|ecosia\.org|search\.brave\.com|yandex\.[a-z]+|baidu\.com|startpage\.com|qwant\.com|kagi\.com)$/;
const SOCIAL = /(^|\.)(facebook\.com|fb\.com|instagram\.com|t\.co|twitter\.com|x\.com|reddit\.com|pinterest\.[a-z.]+|linkedin\.com|lnkd\.in|youtube\.com|tiktok\.com|threads\.net|nextdoor\.com|bsky\.app|mastodon\.[a-z]+)$/;
const AI = /(^|\.)(chatgpt\.com|openai\.com|perplexity\.ai|claude\.ai|gemini\.google\.com|copilot\.microsoft\.com|you\.com|phind\.com)$/;
const MAIL = /(^|\.)(mail\.google\.com|outlook\.(live|office)\.com|mail\.yahoo\.com|mail\.aol\.com)$/;
function sourceOf(ref, utm) {
  const m = (utm || "").toLowerCase().split("|");
  if (m[1] && /e-?mail|newsletter/.test(m[1])) return "email";
  if (m[1] && /cpc|ppc|paid/.test(m[1])) return "paid";
  if (m[0] === "ref") return "rep";
  if (!ref) return m[0] ? "campaign" : "direct";
  if (SEARCH.test(ref)) return "search";
  if (AI.test(ref)) return "ai";
  if (SOCIAL.test(ref)) return "social";
  if (MAIL.test(ref)) return "email";
  return "referral";
}
// Unique visitors without cookies: a one-way hash of IP + browser + today's date + a secret salt.
// Rotates daily, so a visitor can't be followed across days; the IP itself is never stored.
async function visitorId(request, env) {
  const ip = request.headers.get("cf-connecting-ip") || "";
  const ua = request.headers.get("user-agent") || "";
  const day = new Date().toISOString().slice(0, 10);
  const salt = env.VISITOR_SALT || env.ADMIN_KEY || "wpw-default-salt";
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(`${salt}|${day}|${ip}|${ua}`));
  return [...new Uint8Array(buf).slice(0, 8)].map((b) => b.toString(16).padStart(2, "0")).join("");
}
const BOT = /bot|crawl|spider|slurp|headless|lighthouse|pagespeed|preview|monitor|curl|wget|python|node-fetch/i;

async function track(request, env) {
  if (!env.EVENTS) return json({ ok: false, error: "no sink" }, 503);
  let body;
  try { body = await request.json(); } catch (e) { return json({ ok: false }, 400); }
  const evs = Array.isArray(body) ? body.slice(0, 20) : [body];
  const cf = request.cf || {};
  const region = `${cf.country || ""}/${cf.regionCode || cf.region || ""}`;
  const ua = request.headers.get("user-agent") || "";
  const bot = BOT.test(ua) || (cf.botManagement && cf.botManagement.verifiedBot) ? "bot" : "";
  const vid = bot ? "bot" : await visitorId(request, env);
  let n = 0;
  for (const e of evs) {
    if (!e || !EVENTS.has(e.t)) continue;
    const b = (k) => clean(e[k], 80);
    const d = (k) => (typeof e[k] === "number" && isFinite(e[k]) ? e[k] : -1);
    // coarse origin only: home base rounded to 0.1 degree
    const hl = typeof e.home_lat === "number" ? Math.round(e.home_lat * 10) / 10 : -1;
    const ho = typeof e.home_lon === "number" ? Math.round(e.home_lon * 10) / 10 : -1;
    const ref = clean(e.ref, 80).toLowerCase().replace(/^www\./, "");
    const utm = clean(e.utm, 100);
    const landing = e.landing === 1 ? 1 : 0;
    const dev = bot || (["mobile", "tablet", "desktop"].includes(e.dev) ? e.dev : "");
    env.EVENTS.writeDataPoint({
      indexes: [b("state") || "none"],
      // blob1-14 unchanged from v1; 15 session, 16 daily visitor hash, 17 source class, 18 referring host, 19 device, 20 utm
      blobs: [e.t, b("state"), b("park"), b("mood"), b("tier"), b("kind"), b("value"), b("partner"), b("source"), b("page"), b("consent"), region, b("q"), String(e.v || 1),
              clean(e.sid, 12), vid, landing ? sourceOf(ref, utm) : "", landing ? ref : "", dev, landing ? utm : ""],
      // double1-11 unchanged; 12 landing (first page of a session), 13 metric value (web vitals, ms; CLS unitless)
      doubles: [d("month"), hl, ho, d("on"), d("drive_min"), d("drive_miles"), d("comfort"), d("bugs"), d("activity"), d("crowds"), d("pos"), landing, d("metric")],
    });
    n++;
  }
  return json({ ok: true, n });
}

// ---------------- private analytics dashboard (/admin/) ----------------
// Access: the ADMIN_KEY secret (set in the Cloudflare dashboard). Data: Workers Analytics Engine via the
// Analytics SQL binding (no API token). Nothing here is cached or indexable.
const DS = 'events.analyticsEngine."wpw_events"';
async function sha(s) { const b = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s)); return [...new Uint8Array(b)].map((x) => x.toString(16).padStart(2, "0")).join(""); }
async function authed(request, env) {
  if (!env.ADMIN_KEY) return false;
  const k = request.headers.get("x-admin-key") || "";
  return (await sha(k)) === (await sha(env.ADMIN_KEY));
}
function adminJson(data, status = 200) {
  return new Response(JSON.stringify(data), { status, headers: { "content-type": "application/json", "cache-control": "no-store", "x-robots-tag": "noindex, nofollow" } });
}
const W = "sampleInterval"; // sample weight column (adaptive sampling)
function panels(days) {
  const since = `timestamp >= NOW() - INTERVAL '${days}' DAY`;
  const pv = `blob1 = 'pageview' AND blob19 != 'bot'`;
  const human = `blob19 != 'bot'`;
  return {
    totals: `SELECT countIf(${pv}) AS pageviews, countIf(${pv} AND double12 = 1) AS sessions, COUNT(DISTINCT blob15) AS session_ids, COUNT(DISTINCT blob16) AS visitor_days, countIf(blob1 = 'view') AS park_views, countIf(blob1 = 'outbound') AS outbound, countIf(blob1 = 'partner_click' OR blob1 = 'vendor') AS vendor FROM ${DS} WHERE ${since} AND ${human}`,
    daily: `SELECT toStartOfDay(timestamp) AS day, countIf(${pv}) AS pageviews, countIf(${pv} AND double12 = 1) AS sessions, COUNT(DISTINCT blob16) AS visitors FROM ${DS} WHERE ${since} AND ${human} GROUP BY day ORDER BY day LIMIT 400`,
    sources: `SELECT blob17 AS source, COUNT(*) AS sessions FROM ${DS} WHERE ${since} AND ${pv} AND double12 = 1 GROUP BY source ORDER BY sessions DESC LIMIT 20`,
    referrers: `SELECT blob18 AS host, blob17 AS source, COUNT(*) AS sessions FROM ${DS} WHERE ${since} AND ${pv} AND double12 = 1 AND blob18 != '' GROUP BY host, source ORDER BY sessions DESC LIMIT 25`,
    campaigns: `SELECT blob20 AS utm, COUNT(*) AS sessions FROM ${DS} WHERE ${since} AND ${pv} AND double12 = 1 AND blob20 != '' GROUP BY utm ORDER BY sessions DESC LIMIT 20`,
    landing: `SELECT blob10 AS page, COUNT(*) AS sessions FROM ${DS} WHERE ${since} AND ${pv} AND double12 = 1 GROUP BY page ORDER BY sessions DESC LIMIT 30`,
    pages: `SELECT blob10 AS page, COUNT(*) AS pageviews FROM ${DS} WHERE ${since} AND ${pv} GROUP BY page ORDER BY pageviews DESC LIMIT 30`,
    geo: `SELECT blob12 AS region, COUNT(*) AS pageviews, countIf(double12 = 1) AS sessions FROM ${DS} WHERE ${since} AND ${pv} GROUP BY region ORDER BY pageviews DESC LIMIT 40`,
    devices: `SELECT blob19 AS device, COUNT(*) AS pageviews FROM ${DS} WHERE ${since} AND ${pv} GROUP BY device ORDER BY pageviews DESC LIMIT 5`,
    planner: `SELECT blob2 AS state, countIf(blob1 = 'pageview') AS opens, countIf(blob1 = 'search') AS home_set, countIf(blob1 = 'month') AS month_picks, countIf(blob1 = 'filter') AS filters, countIf(blob1 = 'view') AS park_views, countIf(blob1 = 'directions') AS directions, countIf(blob1 = 'noresults') AS no_results FROM ${DS} WHERE ${since} AND ${human} AND endsWith(blob10, '/map/') = 1 GROUP BY state ORDER BY opens DESC LIMIT 60`,
    planner_events: `SELECT blob1 AS event, COUNT(*) AS n FROM ${DS} WHERE ${since} AND ${human} AND endsWith(blob10, '/map/') = 1 GROUP BY event ORDER BY n DESC LIMIT 20`,
    filters: `SELECT blob6 AS filter, blob7 AS value, COUNT(*) AS n FROM ${DS} WHERE ${since} AND ${human} AND blob1 = 'filter' AND double4 = 1 GROUP BY filter, value ORDER BY n DESC LIMIT 40`,
    months: `SELECT double1 AS mo, COUNT(*) AS n FROM ${DS} WHERE ${since} AND ${human} AND blob1 = 'month' GROUP BY double1 ORDER BY double1 LIMIT 13`,
    moods: `SELECT blob4 AS mood, blob5 AS tier, COUNT(*) AS n FROM ${DS} WHERE ${since} AND ${human} AND blob1 = 'search' AND blob10 = '/' GROUP BY mood, tier ORDER BY n DESC LIMIT 20`,
    parks: `SELECT blob2 AS state, blob3 AS park, COUNT(*) AS n FROM ${DS} WHERE ${since} AND ${human} AND (blob1 = 'view' OR blob1 = 'directions') GROUP BY state, park ORDER BY n DESC LIMIT 40`,
    homes: `SELECT blob13 AS place, COUNT(*) AS n FROM ${DS} WHERE ${since} AND ${human} AND blob1 = 'search' AND blob13 != '' GROUP BY place ORDER BY n DESC LIMIT 25`,
    outbound: `SELECT blob6 AS kind, blob7 AS host, COUNT(*) AS n FROM ${DS} WHERE ${since} AND ${human} AND blob1 = 'outbound' GROUP BY kind, host ORDER BY n DESC LIMIT 40`,
    vendor: `SELECT blob1 AS event, blob6 AS kind, blob8 AS partner, blob3 AS park, COUNT(*) AS n FROM ${DS} WHERE ${since} AND ${human} AND (blob1 = 'partner_click' OR blob1 = 'vendor') GROUP BY event, kind, partner, park ORDER BY n DESC LIMIT 40`,
    partner_pages: `SELECT blob10 AS page, COUNT(*) AS pageviews FROM ${DS} WHERE ${since} AND ${pv} AND startsWith(blob10, '/partners') = 1 GROUP BY page ORDER BY pageviews DESC LIMIT 20`,
    vitals: `SELECT blob6 AS vital, blob19 AS device, COUNT(*) AS samples, quantileWeighted(0.75, double13, ${W}) AS p75, quantileWeighted(0.5, double13, ${W}) AS p50 FROM ${DS} WHERE ${since} AND ${human} AND blob1 = 'vital' AND double13 >= 0 GROUP BY blob6, blob19 ORDER BY blob6 LIMIT 40`,
  };
}
async function runSQL(env, sql) {
  if (env.ANALYTICS_SQL) return (await env.ANALYTICS_SQL.query({ query: sql })).data;
  throw new Error("No analytics query binding configured");
}
async function adminApi(request, env, url) {
  if (!env.ADMIN_KEY) return adminJson({ ok: false, setup: true, error: "ADMIN_KEY secret is not set on the Worker yet." }, 503);
  if (!(await authed(request, env))) return adminJson({ ok: false, error: "Wrong key." }, 401);
  const days = Math.max(1, Math.min(90, parseInt(url.searchParams.get("days") || "7", 10) || 7));
  const want = (url.searchParams.get("p") || "").split(",").filter(Boolean);
  const all = panels(days);
  const names = want.length ? want.filter((k) => all[k]) : Object.keys(all);
  const out = { ok: true, days, generated: new Date().toISOString(), panels: {} };
  await Promise.all(names.map(async (k) => {
    try { out.panels[k] = { rows: await runSQL(env, all[k]) }; }
    catch (e) { out.panels[k] = { error: String(e && e.message || e).slice(0, 500) }; }
  }));
  return adminJson(out);
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname.startsWith("/api/")) {
      if (request.method === "OPTIONS") return new Response(null, { status: 204 });
      if (url.pathname === "/api/health") {
        // reports whether the dashboard's query path works (success/failure only, no numbers)
        let sql = env.ANALYTICS_SQL ? "binding" : "missing";
        if (env.ANALYTICS_SQL && url.searchParams.has("sql")) {
          if (url.searchParams.get("sql") === "try" && url.searchParams.get("q")) {
            try { const r = await runSQL(env, url.searchParams.get("q").replaceAll("$DS", DS)); sql = "ok rows=" + r.length + " cols=" + Object.keys(r[0] || {}).join(","); } catch (e) { sql = String(e && e.message || e).slice(0, 300); }
          } else if (url.searchParams.get("sql") === "panels") {
            const all = panels(1); sql = {};
            await Promise.all(Object.keys(all).map(async (k) => { try { await runSQL(env, all[k]); sql[k] = "ok"; } catch (e) { sql[k] = String(e && e.message || e).slice(0, 200); } }));
          } else {
            try { await runSQL(env, `SELECT COUNT(*) AS n FROM ${DS} WHERE timestamp >= NOW() - INTERVAL '1' HOUR`); sql = "ok"; }
            catch (e) { sql = "error: " + String(e && e.message || e).slice(0, 300); }
          }
        }
        return json({ ok: true, t: Date.now(), sql, admin: !!env.ADMIN_KEY });
      }
      if (request.method !== "POST") return json({ ok: false, error: "POST only" }, 405);
      if (url.pathname === "/api/partner-apply") return partnerApply(request, env);
      if (url.pathname === "/api/contact") return contact(request, env);
      if (url.pathname === "/api/e") return track(request, env);
      return json({ ok: false, error: "Not found" }, 404);
    }
    if (url.hostname === "www.whichparkwhen.com" || url.protocol === "http:") return Response.redirect("https://whichparkwhen.com" + url.pathname + url.search, 301);
    if (url.pathname === "/admin" ) return Response.redirect("https://whichparkwhen.com/admin/", 301);
    if (url.pathname === "/admin/api") return adminApi(request, env, url);
    if (url.pathname === "/admin/") {
      const r = await env.ASSETS.fetch(request);
      const h = new Headers(r.headers); h.set("x-robots-tag", "noindex, nofollow"); h.set("cache-control", "no-store");
      return new Response(r.body, { status: r.status, headers: h });
    }
    return env.ASSETS.fetch(request);
  },
};
