# Derived reading editions

Each edition stores one UTF-8 JSON file at `<edition>/<khanda>/<chapter>.json`.
Each chapter contains a `sourceSha256` digest over the ordered Kannada source
verse IDs, shlokas, meanings and uncertainty markers, and a `meanings` object
keyed by canonical verse ID. Put prose meanings here, not transliterations of
Kannada. Keep source uncertainties, gaps, and omitted text explicit.

The export derives Devanagari shlokas from the existing Kannada-script Sanskrit,
not from the prose. Chapter links and availability reflect only complete
translation files. No source files, Kannada URLs, or full-book downloads change.


Translated editions use the same already-verified Sanskrit recordings as the Kannada reader. The explicit per-edition chapter allowlist is `redesign/translated-audio.json` (chapter IDs such as `1.1`). A missing entry disables playback for that edition/chapter. It cannot publish new recording files or enable a verse that has no recording in the verified source manifest. URLs and cache hashes stay the same across editions.
