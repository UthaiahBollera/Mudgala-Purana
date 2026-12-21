# Opt-in reader analytics
The static public release only shows the Analytics settings control in production when `MUDGALA_GA4_API_SECRET` is configured. Configure the Measurement Protocol secret as a sensitive Production-only Vercel variable, never in the source or development/preview configurations. Before activation, stage the reviewed deployment and confirm its public routes, function, and analytics consent; verify actual collection with synthetic events in GA4, not just a successful HTTP response. Never reuse a visitor's identity or disclose the credential in a screenshot, URL shared with another service, log, or test artifact.

The browser sends a same-origin POST only after opt-in. The function requires the production host, a versioned consent cookie and same-origin Fetch Metadata. It constructs a fresh GA4 payload for a canonical public page view or the two exact public download targets. It does not forward request headers, raw URLs, raw IPs, cities, full referring URLs, advertising parameters or search terms, and explicitly denies advertising uses. There is no Google script in the browser, nor any GA4 event in preview. Revocation clears opt-in and the random first-party browser identifier, not past events.

Run `npm test`, `npm run build`, and `node scripts/analytics-browser.mjs` (Chrome + OpenSSL, loopback HTTPS). Tests simulate the collector and send no events to Google. Google's Measurement Protocol-only setup may offer partial reporting; verify event counts directly.

Attribution is opt-in and prospective. The older rejection is respected, but previous acceptance does not authorize these new fields. The browser classifies only the referring hostname locally, sends a fixed category (search, social, referral, internal, or no referrer), and does not send the hostname itself. No referrer does not imply a deliberately typed URL. The collector sends only Vercel's country code as GA4 \`user_location.country_id\` when available. Country is approximate. Create the event-scoped GA4 custom dimension “Arrival source” for \`mp_arrival_source\`; use page_view in that report to inspect page arrivals. This is not GA4's built-in session channel. Preview deployments still send no events to Google.

## V3: opt-in usage events

The browser ID is random, first-party, and expires 180 days after creation.
It is created only after the current opt-in and deleted immediately on
rejection; a new opt-in does not restore the former ID. A 30-minute inactivity
window generates a new session ID. These are browser and session identifiers,
not person identities. No fingerprint, IP override, name, search query,
raw referrer, or verse identifier is forwarded. Reporting sees a canonical
chapter URL, never its query or verse fragment.

In addition to page views, the site records chapter opens, scroll milestones
at 25%, 50%, 75%, and the bottom; recent foreground reading intervals;
reader navigation and layout controls; language selection and language-filter
outcome; audio requested, started, paused, ended or failed; PDF views, PDF
downloads and EPUB clicks (full-book vs. khanda when present). A scroll
milestone means reached, not read. File events are clicks, not downloads
confirmed at the device. Browser class (new/returning), pointer class and
approximate country are coarse measurements.

Use the existing Arrival source dimension; register event-scoped dimensions
for `mp_action`, `mp_edition`, `mp_khanda`, `mp_file_scope`,
`mp_browser_type` and `mp_device` selectively in GA4 before making
Explorations. Use built-in page path, file extension and country. These
additional dimensions do not populate historical data retroactively.
Full-text search, bookmarks or app-only events require those experiences
to be enabled and are not part of V3 website tracking. Reports only include
consenting browsers. No synthetic events should be sent to live GA4.

## V4: multilingual, opt-in usage and quality

V4 requires a fresh explicit accept; V1–V3 accepts do not carry forward, and older
declines remain respected. Declining clears browser/session IDs and stops sending.
The collector accepts shaped book/khanda/chapter routes for the published locale
vocabulary, derives the edition from the route, and rejects query strings and
fragments. It does not claim a shaped URL is currently published; only generated
canonical pages mount the consent and analytics script. Preview stays inert.

Report PDF preview clicks under `pdf_view`; report PDF/EPUB download clicks under
`file_download`. Historical V3 download events still mixed the two and can only
be split where the action field was already reportable. No claim of file completion.

Page views include `mp_viewport` (compact, medium, wide), not exact dimensions and
not hardware category. `page_load_timing` and `client_error` carry only the
allowlisted `mp_metric` bucket. At most one load event and one of each error kind
are sent per page after opt-in. No error messages, URLs, stacks, exact timings or
screen dimensions are sent. Use the event names immediately; register event-scoped
dimensions for `mp_viewport` and `mp_metric` separately for reporting after launch.
No historical backfill. Test against the loopback sink, not production GA4.
