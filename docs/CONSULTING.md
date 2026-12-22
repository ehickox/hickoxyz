# Consulting page (`/consulting`)

All settings live in `app/consulting_config.py`. It is plain, non-secret Python data,
and the page needs no environment variables, no database and no credentials: the
free introductory call and the paid advisory session are external Cal.com links, and
inquiries open the visitor's own email app
addressed to `CONTACT_EMAIL`. Changing a setting means editing that file and
deploying it the usual way.

Logic is in `app/consulting.py`, the template is `app/templates/consulting.html`, and
the small page script is `app/static/js/consulting.js`. Tests are in
`app/tests/test_consulting.py`.

## Modes

| `MODE` | Reachable | Indexed, nav, sitemap | Inquiry form | Free intro call link | Paid booking links |
|---|---|---|---|---|---|
| `off` | no (404) | no | no | no | no |
| `preview` | by URL | no (`noindex` meta + `X-Robots-Tag`) | no | no | no |
| `listed` | yes | yes | no | no | no |
| `inquiry` (current) | yes | yes | yes | yes, when the conditions below hold | no |
| `active` | yes | yes | yes | yes, when the conditions below hold | yes, when the conditions below hold |

Safety rules, enforced in `consulting.state()` and covered by tests:

- **Listed mode:** `listed` needs `OWNER_APPROVALS["public_listing_authorized"]`; without it the page behaves as `preview`. It never shows the inquiry form or any booking link, whatever the other switches say. Buttons are inert text.
- **Approvals for inquiry and active modes:** `inquiry` and `active` need `OWNER_APPROVALS["public_listing_authorized"]` and `["inquiries_authorized"]`. Without them the page behaves as `preview`. Inquiries only open the visitor's own email app and the intro call is free, so neither waits for `commercial_review_confirmed`.
- **Booking links:** these appear only when all of the following hold:
  - `MODE = "active"`;
  - `BOOKING_ENABLED = True`;
  - `OWNER_APPROVALS["commercial_review_confirmed"]` and `["payments_authorized"]` are set;
  - `TERMS_URL` and `PRIVACY_URL` are both `https://` links;
  - the offering's own `booking_url` is an `https://` link.

  Otherwise that offering's button points to the inquiry form (in public modes), or is inert text (in preview).
- **Free intro call link:** this appears when the page is public with inquiries approved, `BOOKING_ENABLED = True`, and `INTRO_CALL["booking_url"]` is an `https://` link. It takes no payment, so it doesn't need `payments_authorized` or the terms links. Otherwise its buttons read "Request a free introductory call" and point to the inquiry form (in public modes), or are inert text (in preview).
- **Suspending booking:** set `BOOKING_ENABLED = False`. This suspends every Cal.com link on the page. The page stays up, and the buttons fall back to the inquiry form.
- **Unknown modes:** any unknown `MODE` value is treated as `preview`.

The preview page shows a box listing the owner actions still outstanding. It's computed from the config.

## What to edit

- **Offerings, prices, durations:** `OFFERINGS` holds the two ways to engage:
  - **Technical Advisory Session:** $500, prepaid, 60 minutes, no larger commitment. Preparation is limited to reading a brief of up to one page, and follow-up to a short email recap.
  - **Fractional CTO:** from $5,000 a month by proposal. It excludes on-call support and implementation work.

  Change `price_usd`; mark a starting price with `price_prefix = "from"`. Hide an offering with `visible = False`.
- **Free introductory call:** `INTRO_CALL` (30 minutes). It covers fit and scope for potential engagements with a four-hour minimum. It does not commit either side, and substantive review and advice are kept for paid work.
- **Booking links (two, from Cal.com):** `INTRO_CALL["booking_url"]` for the free call, and the advisory offering's `booking_url` for the paid session. Both are set to the owner's links (`https://cal.com/eli-hickox-qmczo0/30min` and `https://cal.com/eli-hickox-qmczo0/advisory-session`). They are hidden in preview and appear only under the gating above. The site does not check their Cal.com price, payment, availability or calendar settings; the preview owner actions keep a reminder to verify them.
- **Recommendations:** `RECOMMENDATIONS`. A recommendation is published only with `publication_permission = "approved"` and `visible = True`.
  - Excerpts are verbatim parts of one recommendation and render as one attributed quote.
  - No paraphrased summary is shown; only the verbatim excerpts and attribution.
  - Use `source_type = "client_testimonial"` only for people who bought consulting.
  - Never scrape LinkedIn text or photos.
- **Featured items:** `FEATURED_WORK`, up to three. Give a `date` only when the source shows it. The section hides when the list is empty.
- **Policies (owner-approved 2026-12-21):** `CANCELLATION_POLICY`, `OWNER_CANCELLATION_POLICY`, `ENGAGEMENT_POLICY`, `BOOKING_CONFIDENTIALITY` and `ADVICE_DISCLAIMER`.
  - They render once, in the "Session and engagement policies" block at the end of the services section and in the markdown variant.
  - The two cancellation texts always render together; the block is hidden while `CANCELLATION_POLICY` is `None`. An entry set to `None` is hidden.
  - The approved advisory-session scope is the advisory offering's `includes`, and the approved intro-call text is `INTRO_CALL["summary"]`.
  - These are not the complete consulting terms or a privacy notice. Those are not drafted or approved yet; `TERMS_URL` and `PRIVACY_URL` stay `None`, and paid booking cannot turn on without them.
  - Don't change the wording or add refund, privacy or contract terms without owner approval.
- **Availability message:** `AVAILABILITY_MESSAGE`. Don't promise a response time that hasn't been approved.
- **Copy:** `HERO`, `CREDENTIALS`, `EXPERTISE`, `PROCESS`, `FAQ`, `FINAL_CTA`, `SEO`.

## Analytics

**Currently off:** `ANALYTICS_ENABLED = False` keeps the site-wide Google Analytics tag out of `/consulting` until a privacy notice covering it is published (Google Analytics Terms, section 7). Other pages are unchanged. With the tag absent, the page script sends nothing.

The page also renders `data-consulting-analytics="off"`, and `consulting.js` sends nothing unless that attribute is `on`.

When `ANALYTICS_ENABLED = True`, the page loads the site's existing Google Analytics tag (`gtag` in `base.html`), and the page script sends:

- **Visits and clicks:** `consulting_page_view`, `consultation_cta_clicked` (paid session), `intro_call_cta_clicked` (free call), `linkedin_reference_clicked`, `featured_article_clicked`.
- **Inquiries:** `engagement_inquiry_started`, `engagement_inquiry_draft_opened` and `engagement_inquiry_failed`.

Event parameters are limited to the offering id, page location and mode. No form contents or personal details are ever sent. Preview mode sends no events.

- **No submission event:** with the email fallback, the site cannot know whether the visitor actually sent the email, so it never reports `engagement_inquiry_submitted`. `engagement_inquiry_draft_opened` only means the form passed validation and the email draft was handed to the visitor's email app. Count real inquiries from the owner's inbox.
- **"Failed":** `engagement_inquiry_failed` fires on validation errors.
- **Bookings:** booking clicks are not bookings. Confirmed bookings must come from Cal.com's own reporting.
- **UTM attribution:** `utm_*` parameters on the page URL are copied onto booking links and into the email draft.

## Inquiry delivery and its limits

The site has no mail-sending infrastructure, and the owner chose no new environment variables or storage. So the inquiry form validates in the browser and opens a pre-filled email to `CONTACT_EMAIL`.

- **Not covered:** there is no server-side endpoint, so server-side spam filtering and rate limiting from the PRD are not applicable. The visitor's email provider and the owner's inbox filtering cover spam.
- **Data kept on error:** entered data stays in the form if the email app doesn't open.
- **Without JavaScript:** the form falls back to a plain `mailto:` form post.

## Going live (owner actions, in order)

1. **Listed release (live since PR #48):** on 2026-12-21 the owner directed going live with booking disabled so search engines can index the page (`MODE = "listed"`, `public_listing_authorized = True`). To withdraw the page, set `MODE = "preview"` (unindexed) or `"off"` (404) and deploy.
2. **Wording (decided):** the AnySoft credential reads "Chief Architect and Founding Engineer at AnySoft". Elsewhere on the page (hero, SEO description, structured data) Eli is a Software Architect or Staff Engineer. The service name is "Fractional CTO" (owner direction on 2026-12-21; it replaced "Fractional Chief Architect", and the "Architecture Review & Technical Due Diligence" offering was removed).
3. **Zachary Collins excerpts:** approved by the owner on 2026-12-21, so `publication_permission = "approved"`.
4. **Inquiries and free introductory call (prepared):** on 2026-12-21 the owner asked to open inquiries to `eli@elihickox.com` and the free intro call. `MODE = "inquiry"`, `inquiries_authorized = True` and `BOOKING_ENABLED = True`. The Cal.com `/30min` event was checked read-only on 2026-12-21: 30 minutes, no payment, Google Meet, hosted by Eli, weekdays 9 a.m. to 5 p.m. Pacific, with conflict checking against his Google Calendar. The paid session stays an inquiry, and its Cal.com link is not shown.
5. Confirm the business, tax, contractual and benefits review (PRD section 19): `commercial_review_confirmed = True`. Required before paid booking; not yet confirmed.
6. **Paid booking:**
   - The paid Cal.com event type link is set but not shown. Verify it is 60 minutes, charges $500 through Stripe, and uses the intended calendar and video settings. On 2026-12-21 its public page showed several durations and no price.
   - Draft and approve the complete consulting terms and privacy notice, then set `TERMS_URL` and `PRIVACY_URL`. The cancellation policy is already approved and set.
   - Then set `payments_authorized = True`, `BOOKING_ENABLED = True` and `MODE = "active"`.
7. **Optional:** add a social sharing image (`og_image`). There is no suitable existing card, so none is set.

**Canonical URL:** `CANONICAL_URL` is `https://elihickox.com/consulting`, because `www.elihickox.com` permanently redirects to the apex host. It's used for the page's canonical link, `og:url`, sitemap entry, `/api/agent-profile` entry and structured data. The rest of the site still uses `SITE_URL` (default `https://www.elihickox.com`; `fly.toml` sets no override); that is unchanged here. Cloudflare performs the www-to-apex redirect, outside this repository. `robots.txt` points at `https://www.elihickox.com/sitemap.xml`, which redirects to the apex sitemap that lists this page's apex URL. Moving the whole site to the apex host (or dropping the redirect) is a separate decision. After deployment, check that `https://elihickox.com/consulting` returns 200 and isn't redirected.

**Wording while closed:** when booking and inquiries are off, the page uses no booking language. The primary button reads "View services and pricing", and offering buttons read "Booking is not open yet" or "Inquiries are not open yet". The intro call reads "Introductory calls are not open yet", and its other buttons are hidden.

When the page is public, it appears in the navigation, the homepage "On this site" list, `sitemap.xml` and `/api/agent-profile` `canonical_pages`.
