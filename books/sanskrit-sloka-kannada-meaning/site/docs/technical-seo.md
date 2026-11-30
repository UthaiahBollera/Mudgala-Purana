# Technical SEO and production verification

The November 28 deployment runbook describes an earlier publication. The public
redesign runs as a post-build step; the legacy Next.js sitemap and its tests cover
an intermediate export, not the final URLs that Google receives.

- The final sitemap contains all nine public khandas and 428 chapters. The
  final-export tests reconcile the complete sitemap against the content API,
  then validate canonical URLs, page language, titles, descriptions, breadcrumb
  links and crawl directives.
- English and Kannada About and Mission pages are reciprocal language variants.
  No hreflang is emitted for future editions or for a Sanskrit script span.
- The Vercel rule set permanently redirects the old Kannada landing URL, the
  old preface and the 18 legacy chapter paths. Generated zero-delay HTML
  redirects remain as fallbacks on ordinary static hosts. Legacy whole-khanda
  pages retain their old fragments and remain readable, but carry noindex in
  the Vercel web export. The GitHub Pages compatibility export is unchanged.
- Do not use a generated build timestamp as sitemap lastmod. Emit a date only
  when it can represent a meaningful change to that URL.
- Preview pages must retain noindex. Leave PDF, EPUB, API data, published
  translations, analytics consent and all source material unchanged.

## After production release

1. Test the canonical homepage and Kannada edition, first/last chapter,
   one chapter from each khanda, nonexistent path (404), robots and sitemap.
   For the 20 legacy aliases, verify HTTP 308 and the intended Location, not
   merely the fallback HTML. Check the www TLS handshake separately. Vercel's
   managed www domain redirect runs before project routing; if it still sends
   307, change that domain setting to 308 with the owner's approval.
2. Reserve DNS ownership verification for the owner's Google account. Verify the
   Domain property before submitting https://mudgalapurana.com/sitemap.xml. In
   Search Console inspect the homepage, Kannada edition, and representative
   chapters. Request recrawling of key pages once, then track coverage and
   impressions. An indexed URL can still show an older snippet. Search Console,
   not a public site query, is the source for coverage. Paid ads are separate
   from organic ranking.
3. Check mobile Lighthouse on the homepage, edition, and a long chapter.
   Keep lab results separate from field Core Web Vitals. Audit the longest
   chapter with low bandwidth to catch typography or layout regressions.
4. Use consented page-view and download metrics with Search Console
   impressions and clicks to measure discovery. Do not change the default
   consent or send searches, account data, or referrers.

References: [Google redirects](https://developers.google.com/search/docs/crawling-indexing/301-redirects),
[canonical signals](https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls),
[sitemaps](https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap),
[language variants](https://developers.google.com/search/docs/specialty/international/localized-versions),
and [Vercel domain redirects](https://vercel.com/docs/domains/working-with-domains/redirecting-domains).
