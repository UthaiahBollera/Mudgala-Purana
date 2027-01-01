# Shared reading API
## Architecture plan
1. Use the nine pinned public-edition sources after existing source-integrity and editorial-data filtering. Do not import manuscript scans, private review, the legacy search index, or machine-generated translations.
2. Compile a versioned, public, read-only UTF-8 JSON API under `/api/v1/`. Serve small catalog/khanda indexes and one chapter at a time as static files on the existing host. No database, account, server, or runtime origin fetch is required. The independent GitHub Pages export is not changed.
3. Use a stable canonical reference (e.g. `5.41.35`) and preserve the web anchor. Language and script are explicit and separate. Only the Kannada translation and Kannada-script Sanskrit are available through v1. Do not claim other editions are ready. Keep the attested numbering gap and other placeholders distinct from actual verse text.
4. The Next.js publishing pipeline renders the existing crawlable web routes and creates the EPUB from the same chapter response files at build time. Its faithful HTML representation is provided alongside the native, plain-text fields for now; apps use the structured data, not DOM scraping. The original PDF and its checksum stay unchanged.
5. Verify all nine khandas against the pinned edition, exercise HTTP URLs, and guard against accidental publication of review content. Validate first in an isolated checkout; no production or GitHub Pages changes as part of this work.

## Contract
All URLs and links are origin-relative. Clients should resolve them against the chosen API host rather than hard-code a preview or production domain. No credentials are needed on the public deployment.

| GET endpoint | What it returns |
| --- | --- |
| `/api/v1/catalog.json` | Available editions, supported translation languages and Sanskrit scripts |
| `/api/v1/editions/kn.json` | Nine khandas, chapter and verse totals, PDF and EPUB links |
| `/api/v1/editions/kn/khandas/1.json` | Chapter list and identifiers for Khanda 1 |
| `/api/v1/editions/kn/khandas/1/chapters/1.json` | A chapter's slokas, translations, display order and navigation |
| `/api/v1/openapi.json` | Machine-readable API description |

### Consumption
Start with the catalog and follow its links. The chapter's `verses` contains entries indexed by a document-wide ID such as `1.1.1`; render in `blocks` order to preserve grouping, invocations, colophons and public source notes. Sloka text is in `sanskrit["sa-Knda"]` and Kannada meaning is in `translations.kn`. Use the separate metadata to display any source-reading uncertainty. Do not substitute a translation for Sanskrit or use a note as a translation. A `sourceGap` entry is a documented numbering omission (5.41.35); `textUnavailable` does not make that claim. An empty translation map is not an empty translation. Unsupported edition and chapter paths return HTTP 404; v1 has no implicit fallback to another language. The source provides Kannada-script Sanskrit only through this API; do not generate an “original Devanagari” representation client-side. `readerHtml` is the allowlisted, source-aligned compatibility representation for the website and EPUB; native apps should ignore it.

```js
const getJson = async (baseUrl, path) => {
  const response = await fetch(new URL(path, baseUrl));
  if (!response.ok) throw new Error(`Content request failed: ${response.status}`);
  return response.json();
};
const catalog = await getJson(baseUrl, "/api/v1/catalog.json");
const edition = await getJson(baseUrl, catalog.editions.find(e => e.code === "kn").apiUrl);
const khanda = await getJson(baseUrl, edition.khandas[0].apiUrl);
const chapter = await getJson(baseUrl, khanda.chapters[0].apiUrl);
```

For offline reading, stage a khanda or chapters in local app storage and only commit the staged copy if every response has the same `contentRevision` as the catalog. Keep an existing complete snapshot until its replacement is fully downloaded. The URLs are mutable across releases, not historical revision URLs. This API does not yet include authentication, search, saved reading position, synchronized bookmarks, or a mobile UI.

### Local verification
Run `npm ci`, then `VERCEL_ENV=production npm run build` from this site directory. Serve `out/` to test the exact static files (for example, `python3 -m http.server 4175 --bind 127.0.0.1 --directory out`). The API is part of the Vercel/static publishing build, not the Next dev server or the separate GitHub Pages build. Vercel's configuration supplies CORS for public JSON, cache headers, and existing preview indexing protection.

### Sanskrit audio
A verse can include an optional `audio` object with an origin-relative MP3 `url`, `mediaType`, `language`, `durationSeconds`, audio `sha256`, Sanskrit `sourceSha256`, `kind` and `generator`. Resolve the URL against the chapter API host. The pilot publishes only Khanda 1, chapter 1 (58 clips); 1.1.29 is held for meter review. The same object is supported for all nine khandas without a schema change. If the object is absent, do not render a play control. Fetch on user interaction, never autoplay, and distinguish the Vāgdhenu synthetic chant from a human recording. URLs are immutable; use the clip SHA as the offline audio cache key and check the source SHA before reusing a clip after a text update. To refresh the availability of new audio, revalidate chapter metadata independently of the text-only contentRevision. GitHub release ZIPs are backups, not clients' streaming endpoints.


### Complete Sanskrit text edition

The Sanskrit edition at `/api/v1/editions/sa.json` contains all nine Khandas,
428 chapters, and 23,143 actual numbered occurrences transcribed from the
pinned Devanagari PDF. Declared original numbering anomalies, including
repeated printed numbers, are preserved through unique occurrence IDs and
anchors such as `9.10.42.r2` / `kh09-ch010-v042-r2`. Do not synthesize a missing
printed verse or substitute another occurrence. Each chapter includes
`canonicalSanskritSource` metadata. Each verse retains `translations.sa` as a
string (सरलार्थः) and additionally exposes `translationDetails.sa` with ordered
`padartha` rows (`padam`, `artha`), `bhavartha` paragraphs and `uncertainty`
notes. The Devanagari source is in `sanskrit["sa-Deva"]`. Pronunciation audio
is intentionally deferred for this edition; do not select an old audio clip
by printed number. Other editions retain their existing text and audio contract.
