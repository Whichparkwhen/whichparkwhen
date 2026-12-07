You're right. He's asked for six specific decisions, and I have enough information to make them. Here is the specification and CSS for him to implement directly.

# WHICH PARK WHEN — FINAL CREATIVE DIRECTION

## 1. Aesthetic decision

Adopt a hybrid of the Heritage Almanac and Modern Cartographer aesthetics: classical editorial typography, warm parchment, restrained atlas geometry, authentic landscape photography and precise information design.

The result should resemble a contemporary American geographic institution, not a rustic outdoor brand or a generic SaaS product.

Preserve the existing information hierarchy, copy, functionality and scoring methodology. This is a visual transformation.

## 2. Wordmark

Use Fraunces throughout the wordmark.

- "Which Park": Fraunces Roman, weight 600.
- "When.": Fraunces Italic, weight 500.
- All lettering in Spruce.
- Include the terminal period.
- Letter spacing: -0.045em.
- No colored lettering within the wordmark.
- No mandatory compass, mountain or tree emblem.

Place a thin Clay rule beneath the wordmark, followed by:

THE AMERICAN PARK ALMANAC

Set the descriptor in Source Sans 3, uppercase, weight 600, tracking 0.18em.

Use the complete lockup on the homepage, About page, footer, editorial publications and marketing materials. Use the compact wordmark without the descriptor in interior navigation and constrained mobile layouts.

The tagline "Every place has its season." should appear in editorial and marketing contexts, not permanently attached to the navigation.

## 3. Production CSS design tokens

Use the following as the canonical design system. Adapt variable names to the existing architecture where necessary.

```
:root {
  /* Brand */
  --spruce: #263C36;
  --parchment: #F2EFE5;
  --clay: #B85C39;
  --slate: #788D98;
  --grass: #C5AD73;

  /* Semantic surfaces */
  --bg: #F2EFE5;
  --surface: #FAF8F1;
  --surface-muted: #E8E5DA;
  --surface-dark: #263C36;
  --nav-bg: #F2EFE5;

  /* Text */
  --text: #263C36;
  --text-secondary: #4F5B52;
  --text-muted: #626B61;
  --text-inverse: #FAF8F1;
  --link: #31594C;
  --link-hover: #963F26;

  /* Actions */
  --primary: #263C36;
  --primary-hover: #36554A;
  --primary-active: #192C26;
  --primary-text: #FAF8F1;
  --accent-text: #963F26;
  --focus: #963F26;

  /* Rules */
  --rule: #C9C6B9;
  --rule-strong: #8D9387;
  --rule-accent: #B85C39;
  --rule-width: 1px;

  /* Typography */
  --font-display: "Fraunces", Georgia, serif;
  --font-body: "Source Sans 3", Arial, sans-serif;

  --h1-size: 56px;
  --h1-weight: 500;
  --h1-line: 1.06;

  --h2-size: 36px;
  --h2-weight: 500;
  --h2-line: 1.15;

  --h3-size: 24px;
  --h3-weight: 600;
  --h3-line: 1.25;

  --body-size: 17px;
  --body-weight: 400;
  --body-line: 1.6;

  --caption-size: 13px;
  --caption-weight: 400;
  --caption-line: 1.4;

  --label-size: 13px;
  --label-weight: 600;
  --label-line: 1.3;

  --eyebrow-size: 11px;
  --eyebrow-tracking: 0.14em;

  /* Geometry */
  --space-unit: 4px;
  --space-1: 4px;
  --space-2: 8px;
  --space-3: 12px;
  --space-4: 16px;
  --space-5: 20px;
  --space-6: 24px;
  --space-8: 32px;
  --space-10: 40px;
  --space-12: 48px;
  --space-16: 64px;
  --space-20: 80px;

  --container: 1320px;
  --container-reading: 760px;
  --container-gutter: 32px;

  --radius-image: 2px;
  --radius-card: 4px;
  --radius-control: 4px;
  --radius-pill: 999px;

  --shadow-card: none;
  --shadow-floating: 0 4px 16px rgba(38,60,54,.12);

  /* Five-step score ramp: lowest to highest */
  --score-1-bg: #E8E3D9;
  --score-1-fg: #514D44;
  --score-2-bg: #E1C9AD;
  --score-2-fg: #513B29;
  --score-3-bg: #C5AD73;
  --score-3-fg: #382F1D;
  --score-4-bg: #708B80;
  --score-4-fg: #152A23;
  --score-5-bg: #263C36;
  --score-5-fg: #FAF8F1;

  /* Drive tiers: categorical, not quality scores */
  --drive-1-bg: #E1E9E1;
  --drive-1-fg: #263C36;
  --drive-2-bg: #DCE5EA;
  --drive-2-fg: #344C59;
  --drive-3-bg: #EDE3C8;
  --drive-3-fg: #59451D;
  --drive-4-bg: #EAD9D0;
  --drive-4-fg: #783D29;

  /* Sponsored content */
  --sponsored-bg: #EDE3C8;
  --sponsored-fg: #59451D;
  --sponsored-border: #C5AD73;

  /* Interaction */
  --transition: 150ms ease;
  --touch-target: 44px;
}

@media (max-width: 767px) {
  :root {
    --h1-size: 36px;
    --h2-size: 28px;
    --h3-size: 21px;
    --body-size: 16px;
    --caption-size: 12px;
    --label-size: 13px;
    --container-gutter: 16px;
  }
}
```

### Foundational styles

```
body {
  margin: 0;
  background: var(--bg);
  color: var(--text);
  font-family: var(--font-body);
  font-size: var(--body-size);
  line-height: var(--body-line);
}

h1, h2, h3 {
  font-family: var(--font-display);
  color: var(--text);
  margin-top: 0;
}

h1 {
  font-size: var(--h1-size);
  font-weight: var(--h1-weight);
  line-height: var(--h1-line);
  letter-spacing: -.035em;
}

h2 {
  font-size: var(--h2-size);
  font-weight: var(--h2-weight);
  line-height: var(--h2-line);
  letter-spacing: -.025em;
}

h3 {
  font-size: var(--h3-size);
  font-weight: var(--h3-weight);
  line-height: var(--h3-line);
  letter-spacing: -.015em;
}

a {
  color: var(--link);
  text-underline-offset: 3px;
}

a:hover {
  color: var(--link-hover);
}

:focus-visible {
  outline: 2px solid var(--focus);
  outline-offset: 4px;
}

.container {
  max-width: var(--container);
  margin-inline: auto;
  padding-inline: var(--container-gutter);
}

.eyebrow {
  font-family: var(--font-body);
  font-size: var(--eyebrow-size);
  font-weight: 600;
  letter-spacing: var(--eyebrow-tracking);
  text-transform: uppercase;
  color: var(--text-secondary);
}

.primary-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: var(--touch-target);
  padding: 10px 20px;
  border: 1px solid transparent;
  border-radius: var(--radius-control);
  background: var(--primary);
  color: var(--primary-text);
  font: 600 15px var(--font-body);
  text-decoration: none;
  cursor: pointer;
  transition: background var(--transition);
}

.primary-button:hover {
  background: var(--primary-hover);
  color: var(--primary-text);
}

.editorial-rule {
  border: 0;
  border-top: 1px solid var(--rule);
  margin-block: 24px;
}
```

### Wordmark implementation

```
<a class="brand-lockup" href="/">
  <span class="brand-wordmark">
    Which Park <em>When.</em>
  </span>
  <span class="brand-descriptor">
    The American Park Almanac
  </span>
</a>
```

```
.brand-lockup {
  display: inline-flex;
  flex-direction: column;
  align-items: center;
  color: var(--spruce);
  text-decoration: none;
  width: max-content;
  max-width: 100%;
}

.brand-wordmark {
  font-family: var(--font-display);
  font-size: clamp(26px, 4vw, 42px);
  font-weight: 600;
  line-height: 1.15;
  letter-spacing: -.045em;
  white-space: nowrap;
}

.brand-wordmark em {
  font-style: italic;
  font-weight: 500;
}

.brand-descriptor {
  width: 100%;
  margin-top: 8px;
  padding-top: 7px;
  border-top: 1px solid var(--clay);
  font-family: var(--font-body);
  font-size: 10px;
  font-weight: 600;
  letter-spacing: .18em;
  text-transform: uppercase;
  text-align: center;
}

.brand-lockup:hover {
  color: var(--spruce);
}

.brand-lockup--compact .brand-descriptor {
  display: none;
}

.brand-lockup--compact .brand-wordmark {
  font-size: 26px;
}
```

### Rules and geometry

Use single-pixel hairlines for section divisions, cards, tables and editorial boundaries.

Double rules are reserved for major editorial mastheads and institutional report covers. Do not use them throughout the interface.

Cards should be nearly square, with a maximum 4px radius. Avoid floating white cards, heavy shadows, gradients and excessive pill-shaped elements.

Pills are acceptable for compact categorical metadata and existing interactive filter chips.

Use tabular numerals for scores, distances and quantitative comparisons.

## 4. Three principal components

### A. Park card — homepage and list

Visual anatomy:

1. Authentic landscape photograph, 16:10 ratio.
2. Existing score positioned in the upper-right corner of the photograph.
3. Existing geographic or park-type metadata in small uppercase sans-serif.
4. Park name in Fraunces, 24px desktop and 21px mobile.
5. Existing recommendation explanation in Source Sans 3.
6. Existing drive time, activities and other metadata below a fine horizontal rule.
7. Existing save and interaction controls preserved.

Use a parchment-adjacent surface with a 1px border. No permanent shadow. Hover should darken the border rather than dramatically elevate the card.

```
.park-card {
  position: relative;
  overflow: hidden;
  background: var(--surface);
  border: 1px solid var(--rule);
  border-radius: var(--radius-card);
  box-shadow: none;
  transition: border-color var(--transition);
}

.park-card:hover {
  border-color: var(--rule-strong);
}

.park-card__media {
  position: relative;
  aspect-ratio: 16 / 10;
  overflow: hidden;
  background: var(--surface-muted);
}

.park-card__media img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.park-card__body {
  padding: 16px;
}

.park-card__title {
  margin: 6px 0 8px;
  font-family: var(--font-display);
  font-size: var(--h3-size);
  font-weight: 600;
  line-height: 1.2;
}

.park-card__description {
  font-size: 15px;
  line-height: 1.5;
  color: var(--text-secondary);
}

.park-card__meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 16px;
  margin-top: 16px;
  padding-top: 12px;
  border-top: 1px solid var(--rule);
  font-size: 13px;
}

.park-card__score {
  position: absolute;
  top: 12px;
  right: 12px;
  min-width: 54px;
  padding: 6px 10px;
  background: var(--score-bg, var(--spruce));
  color: var(--score-fg, var(--text-inverse));
  border: 1px solid rgba(255,255,255,.7);
  border-radius: 3px;
  font-size: 18px;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  text-align: center;
}
```

### B. Park page hero

The park page should resemble the opening of an editorial atlas entry.

Use the existing content and hierarchy. Do not rewrite headings or recommendation copy.

Desktop treatment:

- Landscape photograph occupying approximately 58% of the available width.
- Existing title, geographic metadata, score and recommendation summary occupying the remaining 42%.
- Image and information aligned within the same editorial grid.
- Park title in Fraunces, 48–56px depending on available width.
- Existing score presented as a prominent numerical value, not an oversized decorative badge.
- Existing actions styled as restrained solid or outlined buttons.
- Fine Clay rule beneath the principal heading.
- No text over photographs.
- No gradients or dark photographic overlays.

Mobile treatment:

- Single-column layout.
- Photograph at approximately 16:10.
- Title at 36px.
- Existing essential information and controls remain readily accessible.

If the existing layout requires a different content order, preserve that order and apply these visual treatments without restructuring the application.

```
.park-hero {
  display: grid;
  grid-template-columns: 1.15fr 1fr;
  align-items: center;
  gap: 40px;
  padding-block: 32px;
  border-bottom: 1px solid var(--rule);
}

.park-hero__image {
  aspect-ratio: 4 / 3;
  overflow: hidden;
  border-radius: var(--radius-image);
  background: var(--surface-muted);
}

.park-hero__image img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.park-hero__title {
  font-family: var(--font-display);
  font-size: clamp(36px, 4vw, 56px);
  font-weight: 500;
  line-height: 1.06;
  letter-spacing: -.035em;
  margin: 12px 0 16px;
}

.park-hero__title::after {
  content: "";
  display: block;
  width: 64px;
  height: 1px;
  background: var(--clay);
  margin-top: 20px;
}

.park-hero__score {
  font-family: var(--font-display);
  font-size: 40px;
  font-weight: 600;
  line-height: 1;
  font-variant-numeric: tabular-nums;
}

.park-hero__summary {
  color: var(--text-secondary);
  font-size: var(--body-size);
  line-height: 1.6;
}

@media (max-width: 767px) {
  .park-hero {
    grid-template-columns: 1fr;
    gap: 20px;
    padding-block: 16px 24px;
  }

  .park-hero__image {
    aspect-ratio: 16 / 10;
  }

  .park-hero__title {
    font-size: 36px;
  }

  .park-hero__score {
    font-size: 32px;
  }
}
```

### C. Map marker — month mode

Use compact circular markers resembling cartographic survey points.

- Standard marker diameter: 32px.
- Selected marker diameter: 38px.
- Numerical score centered within the marker.
- Score shown to one decimal place.
- Fill drawn from the five-step score ramp.
- Foreground drawn from the corresponding foreground token.
- Parchment outer border.
- Selected marker receives an additional dark outline.
- Hover and keyboard focus must remain visually distinguishable.
- Preserve existing clustering and map interaction behavior.

Never communicate suitability exclusively through color. The numerical score is mandatory. Preserve existing score thresholds rather than inventing new scoring categories.

```
.map-score-marker {
  display: grid;
  place-items: center;
  box-sizing: border-box;
  width: 32px;
  height: 32px;
  border: 2px solid var(--surface);
  border-radius: 50%;
  background: var(--score-bg);
  color: var(--score-fg);
  font-family: var(--font-body);
  font-size: 12px;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  line-height: 1;
  box-shadow: 0 1px 3px rgba(0,0,0,.25);
  cursor: pointer;
}

.map-score-marker:hover,
.map-score-marker:focus-visible {
  outline: 2px solid var(--spruce);
  outline-offset: 2px;
}

.map-score-marker.is-selected {
  width: 38px;
  height: 38px;
  font-size: 14px;
  outline: 2px solid var(--spruce);
  outline-offset: 2px;
  z-index: 1000;
}

[data-score-band="1"] {
  --score-bg: var(--score-1-bg);
  --score-fg: var(--score-1-fg);
}

[data-score-band="2"] {
  --score-bg: var(--score-2-bg);
  --score-fg: var(--score-2-fg);
}

[data-score-band="3"] {
  --score-bg: var(--score-3-bg);
  --score-fg: var(--score-3-fg);
}

[data-score-band="4"] {
  --score-bg: var(--score-4-bg);
  --score-fg: var(--score-4-fg);
}

[data-score-band="5"] {
  --score-bg: var(--score-5-bg);
  --score-fg: var(--score-5-fg);
}
```

Example marker markup:

```
<button
  class="map-score-marker"
  data-score-band="5"
  aria-label="Kissimmee Prairie Preserve,
  December suitability 4.6 out of 5">
  4.6
</button>
```

Retain the existing mapping library's marker anchoring and event handling.

Drive-tier labels must always retain their existing descriptive text. Their colors are categorical and must not imply that longer drives are inherently inferior.

Sponsored placements must be explicitly labeled "Sponsored" using the dedicated sponsored tokens. Do not visually confuse sponsorship with suitability scores.

## 5. Imagery policy

Use a deliberate mixture of authentic photography, historical natural history engravings and restrained cartographic linework.

**Photography**

Primary imagery for park cards, park pages, regional guides and seasonal discovery content.

Prioritize:

- National Park Service photographs with verified public-domain status.
- Wikimedia Commons photographs with verified compatible licenses.
- Original photography.
- Properly licensed state park and tourism photography.

Federal government hosting does not automatically establish public-domain status. Verify each asset.

Maintain attribution, license, original source URL and photographer metadata.

Use authentic photographs of the actual destination wherever possible. Never substitute an unrelated landscape without explicit identification.

Favor natural light, restrained saturation, authentic landscape colors and geographic specificity. Avoid heavy filters and artificial cinematic grading.

**Engravings**

Use sparingly in editorial guides, seasonal features, wildlife articles, passport illustrations and institutional publications.

Potential sources:

- Biodiversity Heritage Library.
- Smithsonian Open Access.
- Library of Congress.
- New York Public Library Digital Collections.

Verify public-domain or compatible commercial-use status individually.

Engravings should not replace informative park photographs or interfere with functional interfaces.

**Cartographic linework**

Use original or appropriately licensed contour lines, compass motifs and geographic diagrams for editorial backgrounds, section dividers and institutional reports.

Keep decorative linework low contrast and away from important text.

Do not introduce ornamental elements merely to fill empty space.

## 6. Non-negotiable implementation constraints

Do not change the information hierarchy or copy.

Specifically preserve:

- Existing decision form.
- Existing park scores.
- Existing recommendation explanations.
- Existing drive times.
- Existing scoring thresholds.
- Existing filters.
- Existing map functionality.
- Existing URLs and SEO architecture.
- Existing database and application logic.

Implement this as a cohesive visual skin using reusable design tokens and components.

Do not introduce new functionality as part of this implementation.

Verify WCAG AA contrast in actual rendered components, keyboard navigation, mobile readability and color-independent score interpretation.

Before production deployment, provide rendered previews of:

1. Homepage.
2. Park listing.
3. Individual park page.
4. Interactive map in month mode.
5. Mobile equivalents.

The desired result is sophisticated, approachable, immediately recognizable and visually consistent.

**Every place has its season.**

## **Visual target**

This is what the specification is intended to produce.

01 / PARK CARD

[Kissimmee Prairie Preserve State Park | Florida State Parks](https://images.openai.com/static-rsc-4/NpryTV4sgYu2Q9_52fjCYbMQKVjVGbh48R1bJTvmw3bo4czUDQlv-nPeUDrZA2MiLlAq0Db552-kygJePjmuii85iVF7Be9JIDA-jhFwXjbL5B-TXA8riyP7K8BqNvR9LdkYq5XuTWVqXOH84DhVVu9mK2TBMc8dJ5_HRpAm0kI?purpose=inline)

[floridastateparks.org](https://www.floridastateparks.org/parks-and-trails/kissimmee-prairie-preserve-state-park?utm_source=chatgpt.com)

FLORIDA · STATE PRESERVE

## **4.6**

Comfortable temperatures, excellent stargazing and low insect activity make December an ideal time to visit.

1 hr 40 min

02 / PARK HERO

[Myakka River State Park | Florida State Parks](https://images.openai.com/static-rsc-4/mKihKpiQLk3S9BwMvQiClcWaTbtGFVbwerOmuq-EPSjpI_N15uGf_MGHDrBe7xtx8g62I9i-Xgvs6gW24Q51Blr7rDb8XgkepXshj8r3U_zyFAR-s93pIxu7NjukerumB7ew-mFWJxDd8nOivNzNvXEgDN_3ophZ8ersTnY9_Rg?purpose=inline)

[floridastateparks.org](https://www.floridastateparks.org/parks-and-trails/myakka-river-state-park?utm_source=chatgpt.com)

FLORIDA · SARASOTA COUNTY

# **4.5**

December suitability

Excellent seasonal conditions

Explore this park

03 / MAP MARKERS & SCORE RAMP

**1.2**

**2.1**

**3.3**

**4.0**

**4.8**

Spruce

Parchment

Clay

Slate

Grass

**Copy the entire specification block and send it to Claude.** It contains the actual CSS, markup, component specifications and design decisions he requested.

I selected the aesthetic independently because I haven't seen his A/B/C concepts. The code is framework-independent and hasn't been tested against your repository. The visual preview uses Georgia as a stand-in for Fraunces, and the example park content is illustrative. Claude should retain your actual content and verify the rendered implementation.

No further conceptual work is required before he can begin implementing this direction.