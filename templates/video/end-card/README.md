# End card

A full-screen accent colour collapses into a small mark, the logo wipes in, and up to four lines of copy follow. Use it for the closing 3–6 seconds.

Checked with HyperFrames 0.9.104 and 0.10.63, at 1080 × 1920 and 1920 × 1080.

| Variable | Sets |
| --- | --- |
| `ecLogo` | Logo path in the composition's `assets/` |
| `ecTitle`, `ecSubtitle`, `ecOffer`, `ecMeta` | Copy. An empty subtitle, offer or meta line is hidden |
| `ecBackground`, `ecAccent`, `ecText`, `ecTagText` | Colours |
| `ecDuration` | Same value as the host's `data-duration`. Below 2.5 s the entrance speeds up to fit |
| `ecMarkX`, `ecMarkY`, `ecMarkW`, `ecMarkH` | Where the colour field lands, in canvas pixels. Aim it at a detail of the logo, such as a dot, if there is one |

Copy `scene.html` to `compositions/end-card.html` in the composition, then mount it:

```html
<div id="end-card" data-composition-id="end-card" data-composition-src="compositions/end-card.html"
  data-start="26" data-duration="4" data-track-index="1" data-track-kind="graphics" data-width="1080" data-height="1920"
  data-variable-values='{"ecLogo":"assets/logos/logo.png","ecTitle":"TITLE","ecSubtitle":"","ecOffer":"","ecMeta":"DETAILS","ecAccent":"#ffb000","ecDuration":4}'></div>
```

- For another canvas size, change `data-width` and `data-height` on the scene root and reposition the mark. At 1920 × 1080, `ecMarkX` 300 and `ecMarkY` 330 sit just above the logo.
- The logo has to read on `ecBackground`. The placeholder is white.
- Type is League Gothic and Space Mono, both bundled. For brand fonts, link the files and add `@font-face`.
- Long titles wrap. Check a snapshot of the final hold.
