/**
 * POST /api/meta-events — server-side Meta Conversions API (CAPI) proxy.
 * Cloudflare Pages Function. Auto-deployed from this file's path.
 *
 * Same role as the Next.js route at ai.esim.win/api/meta-events: each
 * browser pixel event fires from a static page with a unique event_id;
 * this route mirrors the event server-side with the SAME id so Meta
 * dedupes them into one canonical event. Survives ad-blockers, ITP,
 * and aggressive mobile Safari throttling.
 *
 * Required env vars (set in Cloudflare Pages → Settings → Environment
 * variables, with the build flag "encrypted" for the token):
 *   META_PIXEL_ID            — same value used in fbq('init') on the page
 *   META_CAPI_ACCESS_TOKEN   — generated in Meta Events Manager → Settings
 * Optional:
 *   META_TEST_EVENT_CODE     — when set, events route to Events Manager
 *                              → Test Events. Leave EMPTY in production.
 *
 * PII policy (must match ai.esim.win route):
 *   - The client body cannot inject email/phone/name. The allowlist
 *     below drops anything outside content_ids / content_type /
 *     content_name / currency / value.
 *   - client_ip_address + client_user_agent come from the request
 *     itself, never from the body.
 *
 * No rate limiter here. Justification:
 *   - Cloudflare's edge already rate-limits + DDoS-protects every
 *     request before our function runs.
 *   - Analytics endpoints fail open by design; a missing rate-limiter
 *     never blocks the UI.
 *   - Adding Upstash would be the same complexity as on ai.esim.win
 *     but with no offsetting benefit here (the static site has no
 *     authenticated surface).
 */

const GRAPH_API_VERSION = 'v21.0';

// MUST stay in sync with the events generate.py fires:
//   PageView, ViewContent, AddToCart, InitiateCheckout
// Anything not on this list is dropped at this route.
const ALLOWED_EVENT_NAMES = new Set([
  'PageView',
  'ViewContent',
  'AddToCart',
  'InitiateCheckout',
]);

const CUSTOM_DATA_ALLOWLIST = new Set([
  'content_ids',
  'content_type',
  'content_name',
  'currency',
  'value',
  'num_items',
]);

function sanitizeCustomData(input) {
  if (!input || typeof input !== 'object') return undefined;
  const out = {};
  for (const [k, v] of Object.entries(input)) {
    if (!CUSTOM_DATA_ALLOWLIST.has(k)) continue;
    if (k === 'content_ids') {
      if (Array.isArray(v) && v.every((x) => typeof x === 'string')) {
        out[k] = v.slice(0, 10);
      }
      continue;
    }
    if (k === 'value' || k === 'num_items') {
      if (typeof v === 'number' && Number.isFinite(v) && v >= 0 && v < 1e7) {
        out[k] = v;
      }
      continue;
    }
    if (typeof v === 'string' && v.length > 0 && v.length < 200) {
      out[k] = v;
    }
  }
  return Object.keys(out).length > 0 ? out : undefined;
}

function readMetaCookies(request) {
  const raw = request.headers.get('cookie');
  if (!raw) return {};
  const out = {};
  for (const pair of raw.split(/;\s*/)) {
    const eq = pair.indexOf('=');
    if (eq === -1) continue;
    const k = pair.slice(0, eq).trim();
    const v = pair.slice(eq + 1).trim();
    if (k === '_fbp' && v) out.fbp = v;
    else if (k === '_fbc' && v) out.fbc = v;
  }
  return out;
}

function jsonError(status, message) {
  return new Response(JSON.stringify({ error: message }), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

/**
 * Cloudflare Pages Functions entrypoint. Only the POST method is
 * supported; everything else (including OPTIONS for preflight) is
 * handled below.
 */
export async function onRequestPost(context) {
  const { request, env } = context;

  // Fast-fail when not configured. 204 so the client doesn't retry —
  // analytics must never be a hard dependency on the static site.
  const pixelId = env.META_PIXEL_ID;
  const accessToken = env.META_CAPI_ACCESS_TOKEN;
  if (!pixelId || !accessToken) {
    return new Response(null, { status: 204 });
  }

  // Parse + validate body
  let body;
  try {
    body = await request.json();
  } catch {
    return jsonError(400, 'Invalid JSON.');
  }
  if (!body || typeof body !== 'object') {
    return jsonError(400, 'Body must be a JSON object.');
  }
  const { event_name, event_id, event_source_url, custom_data } = body;

  if (
    typeof event_name !== 'string' ||
    !ALLOWED_EVENT_NAMES.has(event_name)
  ) {
    return jsonError(400, 'Invalid or unsupported event_name.');
  }
  if (
    typeof event_id !== 'string' ||
    event_id.length < 8 ||
    event_id.length > 128
  ) {
    return jsonError(400, 'Invalid event_id.');
  }
  if (
    typeof event_source_url !== 'string' ||
    !/^https?:\/\//i.test(event_source_url) ||
    event_source_url.length > 2048
  ) {
    return jsonError(400, 'Invalid event_source_url.');
  }

  // Enrich from request — never trust client-supplied IP/UA.
  // Cloudflare sets CF-Connecting-IP for the true client; x-forwarded-for
  // is a fallback for unusual setups.
  const ip =
    request.headers.get('cf-connecting-ip') ||
    (request.headers.get('x-forwarded-for') || '').split(',')[0].trim() ||
    '';
  const userAgent = request.headers.get('user-agent') || '';
  const { fbp, fbc } = readMetaCookies(request);
  const eventTime = Math.floor(Date.now() / 1000);

  const event = {
    event_name,
    event_time: eventTime,
    event_id,
    event_source_url,
    action_source: 'website',
    user_data: {
      client_ip_address: ip,
      client_user_agent: userAgent,
      ...(fbp ? { fbp } : {}),
      ...(fbc ? { fbc } : {}),
    },
  };
  const cleanCustom = sanitizeCustomData(custom_data);
  if (cleanCustom) event.custom_data = cleanCustom;

  const url = `https://graph.facebook.com/${GRAPH_API_VERSION}/${pixelId}/events`;
  const payload = {
    data: [event],
    access_token: accessToken,
  };
  if (env.META_TEST_EVENT_CODE) {
    payload.test_event_code = env.META_TEST_EVENT_CODE;
  }

  try {
    const res = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      // Log status only — body may echo the access token back in error
      // responses, which we never want in CF logs.
      console.warn(
        '[meta-capi] non-2xx from Meta:',
        res.status,
        res.statusText,
      );
    }
  } catch (err) {
    console.warn('[meta-capi] fetch failed:', err);
  }

  return new Response(null, {
    status: 204,
    headers: { 'Cache-Control': 'no-store' },
  });
}

/** CORS preflight — same-origin only, but some browsers ask anyway. */
export async function onRequestOptions() {
  return new Response(null, {
    status: 204,
    headers: {
      'Access-Control-Allow-Origin': 'https://esim.win',
      'Access-Control-Allow-Methods': 'POST, OPTIONS',
      'Access-Control-Allow-Headers': 'Content-Type',
      'Access-Control-Max-Age': '86400',
    },
  });
}

/** Reject other methods cleanly so misuse doesn't 500. */
export async function onRequest({ request }) {
  if (request.method === 'POST') return onRequestPost(arguments[0]);
  if (request.method === 'OPTIONS') return onRequestOptions();
  return new Response(null, { status: 405, headers: { Allow: 'POST, OPTIONS' } });
}
