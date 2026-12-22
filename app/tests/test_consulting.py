import html
import json
import re

import pytest

from app import consulting, consulting_config
from app.tests.fixtures import client

APPROVED = {
    "public_listing_authorized": True,
    "commercial_review_confirmed": True,
    "inquiries_authorized": True,
    "payments_authorized": True,
}
BOOKING_URL = "https://cal.example.test/advisory"
INTRO_URL = "https://cal.example.test/intro"
REAL_ADVISORY_URL = "https://cal.com/eli-hickox-qmczo0/advisory-session"
REAL_INTRO_URL = "https://cal.com/eli-hickox-qmczo0/30min"


@pytest.fixture
def configure(monkeypatch):
    def apply(mode, approvals=None, booking=False, urls=False, terms=False, recs=None):
        monkeypatch.setattr(consulting_config, "MODE", mode)
        monkeypatch.setattr(consulting_config, "OWNER_APPROVALS", dict(approvals or {}))
        monkeypatch.setattr(consulting_config, "BOOKING_ENABLED", booking)
        offerings = [dict(item) for item in consulting_config.OFFERINGS]
        for item in offerings:
            if item["kind"] == "booking":
                item["booking_url"] = f"{BOOKING_URL}-{item['id']}" if urls else ""
        monkeypatch.setattr(consulting_config, "OFFERINGS", offerings)
        monkeypatch.setattr(
            consulting_config,
            "INTRO_CALL",
            dict(consulting_config.INTRO_CALL, booking_url=INTRO_URL if urls else ""),
        )
        monkeypatch.setattr(
            consulting_config,
            "TERMS_URL",
            "https://example.test/terms" if terms else None,
        )
        monkeypatch.setattr(
            consulting_config,
            "PRIVACY_URL",
            "https://example.test/privacy" if terms else None,
        )
        if recs is not None:
            monkeypatch.setattr(consulting_config, "RECOMMENDATIONS", recs)

    return apply


@pytest.fixture
def preview(monkeypatch):
    monkeypatch.setattr(consulting_config, "MODE", "preview")


@pytest.fixture
def listed(monkeypatch):
    """The earlier release: public and indexed, nothing commercial."""
    monkeypatch.setattr(consulting_config, "MODE", "listed")
    monkeypatch.setattr(
        consulting_config,
        "OWNER_APPROVALS",
        {
            "public_listing_authorized": True,
            "commercial_review_confirmed": False,
            "inquiries_authorized": False,
            "payments_authorized": False,
        },
    )
    monkeypatch.setattr(consulting_config, "BOOKING_ENABLED", False)


def page(client, path="/consulting"):
    response = client.get(path)
    return response, response.get_data(as_text=True)


def test_default_config_opens_inquiries_and_free_intro_call_only():
    current = consulting.state()

    assert consulting_config.MODE == "inquiry"
    assert current.mode == "inquiry"
    assert current.enabled and current.public
    assert current.inquiries and current.intro_calls
    assert not current.booking
    assert consulting_config.OWNER_APPROVALS == {
        "public_listing_authorized": True,
        "commercial_review_confirmed": False,
        "inquiries_authorized": True,
        "payments_authorized": False,
    }
    assert consulting_config.BOOKING_ENABLED is True
    assert consulting_config.CONTACT_EMAIL == "eli@elihickox.com"


def test_inquiries_do_not_need_commercial_review_but_paid_booking_does(configure):
    no_review = {**APPROVED, "commercial_review_confirmed": False}
    configure("active", no_review, booking=True, urls=True, terms=True)
    current = consulting.state()
    assert current.inquiries and current.intro_calls
    assert not current.booking

    configure("active", APPROVED, booking=True, urls=True, terms=True)
    assert consulting.state().booking

    configure("inquiry", {"inquiries_authorized": True}, booking=True, urls=True)
    assert consulting.state().mode == "preview"


def test_preview_page_renders_all_sections_in_order(client):
    response, body = page(client)

    assert response.status_code == 200
    headings = [
        "Build with confidence.",
        "Professional credentials",
        "Areas of expertise",
        "Services and pricing",
        "Selected writing and work",
        "How engagements work",
        "Frequently asked questions",
        "Make your next technical decision with confidence.",
    ]
    positions = [body.index(heading) for heading in headings]
    assert positions == sorted(positions)
    for name in (
        "Technical Advisory Session",
        "Fractional CTO",
        "Free introductory call",
    ):
        assert name in body
    assert (
        body.count("<h3>", body.index('id="expertise"'), body.index('id="services"'))
        == 6
    )
    assert consulting_config.FINAL_CTA["text"] in body
    assert "built-in method" not in body


def test_preview_is_not_indexed_linked_or_commercial(client, preview):
    response, body = page(client)

    assert response.headers["X-Robots-Tag"] == "noindex, nofollow"
    assert '<meta name="robots" content="NOINDEX, NOFOLLOW">' in body
    assert "Preview." in body
    assert "<form" not in body
    assert "mailto:eli@elihickox.com?" not in body
    assert "data-booking-link" not in body
    assert 'data-consulting-mode="preview"' in body
    assert "/consulting" not in client.get("/sitemap.xml").get_data(as_text=True)
    assert 'href="/consulting"' not in client.get("/").get_data(as_text=True)
    assert 'href="/consulting"' not in client.get("/about").get_data(as_text=True)
    paths = [
        p["path"]
        for p in client.get("/api/agent-profile").get_json()["canonical_pages"]
    ]
    assert "/consulting" not in paths


def test_preview_lists_owner_actions(client, preview):
    _, body = page(client)

    assert "Authorize paid booking." in body
    assert "Approve publication of the recommendation" not in body
    assert "Add the Cal.com booking link" not in body
    assert "Add the Cal.com link" not in body
    assert "Verify the paid Cal.com event" in body
    assert "review before paid booking." in body
    assert "Add the cancellation and rescheduling policy." not in body
    assert "Add consulting terms and privacy links before paid booking." in body


def test_preview_ignores_configured_booking_links(client, configure):
    configure("preview", APPROVED, booking=True, urls=True, terms=True)
    _, body = page(client)

    assert BOOKING_URL not in body and INTRO_URL not in body
    assert "data-booking-link" not in body


def test_off_mode_returns_404(client, configure):
    configure("off")

    assert client.get("/consulting").status_code == 404


def test_unknown_mode_falls_back_to_preview(configure):
    configure("launch-it", APPROVED, booking=True, urls=True, terms=True)

    current = consulting.state()
    assert current.mode == "preview" and not current.public and not current.booking


def test_public_modes_without_approvals_stay_preview(client, configure):
    for mode in ("inquiry", "active"):
        configure(
            mode, {"inquiries_authorized": True}, booking=True, urls=True, terms=True
        )
        response, body = page(client)

        assert consulting.state().mode == "preview"
        assert response.headers["X-Robots-Tag"] == "noindex, nofollow"
        assert "<form" not in body and BOOKING_URL not in body
        assert INTRO_URL not in body


def test_inquiry_mode_is_public_with_form_and_no_booking(client, configure):
    configure(
        "inquiry",
        APPROVED,
        booking=True,
        urls=True,
        terms=True,
    )
    response, body = page(client)

    assert response.status_code == 200
    assert "X-Robots-Tag" not in response.headers
    assert '<meta name="robots" content="INDEX, FOLLOW">' in body
    assert "Preview." not in body
    assert BOOKING_URL not in body
    assert 'id="inquiry-form"' in body
    for field_id, label in (
        ("inq-name", "Name (required)"),
        ("inq-email", "Business email (required)"),
        ("inq-company", "Company (required)"),
        ("inq-type", "Engagement type (required)"),
        ("inq-challenge", "Description of the challenge (required)"),
    ):
        assert f'<label for="{field_id}">{label}</label>' in body
        assert re.search(rf'id="{field_id}"[^>]*required', body)
    assert 'role="alert"' in body and 'role="status"' in body
    assert consulting_config.CONFIDENTIALITY_WARNING in body
    for option in consulting_config.BUDGET_OPTIONS + consulting_config.ENGAGEMENT_TYPES:
        assert f"<option>{option}</option>" in body
    assert "Paid booking is not open yet." in body
    assert 'href="/consulting"' in client.get("/").get_data(as_text=True)
    assert "<loc>https://elihickox.com/consulting</loc>" in client.get(
        "/sitemap.xml"
    ).get_data(as_text=True)


def test_active_mode_needs_payment_approval_switch_and_terms(client, configure):
    no_payment = {**APPROVED, "payments_authorized": False}
    cases = [
        (no_payment, True, True),
        (APPROVED, False, True),
        (APPROVED, True, False),
    ]
    for approvals, booking, terms in cases:
        configure("active", approvals, booking=booking, urls=True, terms=terms)
        _, body = page(client)

        assert consulting.state().public
        assert not consulting.state().booking
        assert BOOKING_URL not in body


def test_active_mode_links_booking_and_keeps_proposals_as_inquiries(client, configure):
    configure("active", APPROVED, booking=True, urls=True, terms=True)
    _, body = page(client)

    # Paid session: offering, hero and final CTA.
    assert body.count(f'href="{BOOKING_URL}-advisory-session"') == 3
    # Intro call: hero, final CTA, its own block and the proposal offering.
    assert body.count(f'href="{INTRO_URL}"') == 4
    assert body.count("data-booking-link") == 7
    assert "https://example.test/terms" in body
    for offering_id in ("fractional-cto",):
        proposal = body.split(f'id="{offering_id}"', 1)[1].split("</article>", 1)[0]
        assert 'href="#inquiry"' in proposal
        assert f'href="{INTRO_URL}"' in proposal and BOOKING_URL not in proposal


def test_offering_without_booking_url_is_not_linked(client, configure):
    configure("active", APPROVED, booking=True, urls=False, terms=True)
    _, body = page(client)

    assert "data-booking-link" not in body
    session = body.split('id="advisory-session"', 1)[1].split("</article>", 1)[0]
    assert 'href="#inquiry"' in session


def test_prices_come_from_config(client, configure, monkeypatch):
    configure("preview")
    offerings = [dict(item) for item in consulting_config.OFFERINGS]
    offerings[0]["price_usd"] = 425
    monkeypatch.setattr(consulting_config, "OFFERINGS", offerings)
    _, body = page(client)

    assert "$425" in body and "$500" not in body
    assert "From $5,000/month" in body


def test_unapproved_recommendations_are_never_published(client, configure):
    pending = dict(
        consulting_config.RECOMMENDATIONS[0], publication_permission="pending"
    )
    for mode, approvals in (("preview", {}), ("active", APPROVED)):
        configure(mode, approvals, booking=True, urls=True, terms=True, recs=[pending])
        _, body = page(client)

        assert "extremely dependable" not in body
        assert "What former colleagues say" not in body


def test_approved_recommendation_renders_as_one_attributed_quote(client, configure):
    rec = dict(consulting_config.RECOMMENDATIONS[0], publication_permission="approved")
    configure("inquiry", APPROVED, recs=[rec])
    _, body = page(client)

    section = body.split('id="recommendations"', 1)[1].split("</section>", 1)[0]
    assert section.count("<figure") == 1
    assert section.count("Zachary Collins") == 1
    assert "extremely dependable, analytical engineer." in section
    assert "far ahead of our projected schedule line." in section
    assert "Former colleague" in section and "LinkedIn recommendation" in section
    assert "(paraphrased)" in section
    assert "client" not in section.lower()
    assert "<img" not in section


def test_cancellation_block_hidden_until_configured(client, configure, monkeypatch):
    configure("preview")
    monkeypatch.setattr(consulting_config, "CANCELLATION_POLICY", None)
    _, body = page(client)

    assert 'id="policy-cancellation"' not in body
    assert "refund" not in body.lower()
    assert "Add the cancellation and rescheduling policy." in body


def test_featured_work_limited_and_hidden_when_empty(client, configure, monkeypatch):
    configure("preview")
    items = [
        {
            "title": f"Item {n}",
            "url": f"https://example.test/{n}",
            "kind": "Article",
            "description": "x",
        }
        for n in range(5)
    ]
    monkeypatch.setattr(consulting_config, "FEATURED_WORK", items)
    _, body = page(client)
    assert (
        body.count('data-analytics="featured_article_clicked" data-location="writing"')
        == 3
    )

    monkeypatch.setattr(consulting_config, "FEATURED_WORK", [])
    _, body = page(client)
    assert "Selected writing and work" not in body


def test_seo_metadata_and_structured_data(client):
    _, body = page(client)

    assert f"<title>{html.escape(consulting_config.SEO['title'])}</title>" in body
    assert f'content="{html.escape(consulting_config.SEO["description"])}"' in body
    assert '<link rel="canonical" href="https://elihickox.com/consulting">' in body
    assert 'property="og:title"' in body
    raw = body.split('<script type="application/ld+json">', 1)[1].split("</script>", 1)[
        0
    ]
    graph = json.loads(raw)["@graph"]
    types = [node["@type"] for node in graph]
    for expected in ("Person", "ProfilePage", "Service", "BreadcrumbList"):
        assert expected in types
    services = [node for node in graph if node["@type"] == "Service"]
    assert len(services) == 2
    assert all(
        s["provider"]["@id"] == "https://www.elihickox.com/#person" for s in services
    )
    assert all(s["offers"]["@type"] == "Offer" for s in services)
    offers = {s["@id"].split("#")[1]: s["offers"] for s in services}
    assert offers["advisory-session"]["priceSpecification"]["price"] == 500
    fractional = offers["fractional-cto"]["priceSpecification"]
    assert fractional["minPrice"] == 5000
    assert "750" not in raw and "deep-dive" not in raw
    assert "aggregateRating" not in raw and '"Review"' not in raw
    assert '"review"' not in raw


def test_analytics_events_are_differentiated(client, configure):
    configure("inquiry", APPROVED)
    _, body = page(client)

    events = set(re.findall(r'data-analytics="([a-z_]+)"', body))
    assert {
        "consultation_cta_clicked",
        "intro_call_cta_clicked",
        "engagement_inquiry_started",
        "linkedin_reference_clicked",
        "featured_article_clicked",
    } <= events
    script = client.get("/static/js/consulting.js").get_data(as_text=True)
    for name in (
        "consulting_page_view",
        "engagement_inquiry_draft_opened",
        "engagement_inquiry_failed",
    ):
        assert name in script
    # A mailto draft is not evidence of a sent inquiry.
    assert "engagement_inquiry_submitted" not in script
    assert "engagement_inquiry_submitted" not in body
    assert 'mode === "preview"' in script


def test_markdown_variant(client):
    response = client.get("/consulting", headers={"Accept": "text/markdown"})
    body = response.get_data(as_text=True)

    assert response.headers["Content-Type"].startswith("text/markdown")
    assert "# Build with confidence." in body
    assert "Technical Due Diligence" in body
    assert "Free introductory call (30 minutes)" in body
    assert "Deep Dive" not in body
    assert "- Email: [eli@elihickox.com](mailto:eli@elihickox.com)" in body
    assert "inquiries are not open yet" not in body
    assert "cal.com" not in body


def test_existing_navigation_unchanged_in_preview(client, preview):
    body = client.get("/about").get_data(as_text=True)

    for label in ("Home", "Projects", "Works", "Patents", "Blog", "API"):
        assert label in body
    assert "Consulting" not in body


def test_contact_email_matches_site_public_email(client, configure):
    from app.views import PUBLIC_EMAIL

    configure("inquiry", APPROVED)
    _, body = page(client)

    assert consulting_config.CONTACT_EMAIL == PUBLIC_EMAIL
    assert f'data-email="{PUBLIC_EMAIL}"' in body
    assert f'action="mailto:{PUBLIC_EMAIL}"' in body


def test_page_titles_owner_as_owner_requested(client):
    _, body = page(client)

    text = body.replace("Fractional CTO", "")
    assert "Chief Architect and Founding Engineer at AnySoft." in text
    assert text.count("Chief Architect") == 1
    assert "Software Architect and Staff Engineer" in body
    assert "work as a Software Architect and founding engineer" in body


def test_approved_zachary_collins_recommendation_is_published(client):
    _, body = page(client)

    section = body.split('id="recommendations"', 1)[1].split("</section>", 1)[0]
    assert "Eli is an extremely dependable, analytical engineer." in section
    assert section.count("<figure") == 1


def test_two_ways_to_engage_and_no_deep_dive(client):
    _, body = page(client)

    assert [item["id"] for item in consulting_config.OFFERINGS] == [
        "advisory-session",
        "fractional-cto",
    ]
    assert "Deep Dive" not in body and "$750" not in body
    assert "deep_dive" not in body
    assert "deep_dive" not in client.get("/static/js/consulting.js").get_data(
        as_text=True
    )


def test_advisory_session_scope_is_conservative(client):
    _, body = page(client)

    session = body.split('id="advisory-session"', 1)[1].split("</article>", 1)[0]
    assert (
        "<strong>$500</strong> · 60 minutes · Prepaid. No larger commitment" in session
    )
    assert (
        "<p>The session includes review of a brief of up to one page, a 60-minute "
        "discussion, and a short email recap. Detailed review of code, diagrams or "
        "documents, additional calls, and written reports require a separate "
        "agreement.</p>"
    ) in session


def test_proposal_offering_states_price_and_exclusions(client):
    _, body = page(client)

    fractional = body.split('id="fractional-cto"', 1)[1].split("</article>", 1)[0]
    assert "From $5,000/month" in fractional
    # The approved engagement policy states scope, minimum and exclusions once.
    engagements = body.split('id="policy-engagements"', 1)[1].split("</div>", 1)[0]
    assert consulting_config.ENGAGEMENT_POLICY in engagements
    assert "excluded unless separately agreed" in engagements


def test_free_intro_call_is_listed_before_paid_offerings(client):
    _, body = page(client)
    services = body.split('id="services"', 1)[1].split("</section>", 1)[0]
    intro_at = services.index('id="intro-call"')
    assert intro_at < services.index('id="advisory-session"')
    assert intro_at < services.index('id="fractional-cto"')

    markdown = client.get("/consulting", headers={"Accept": "text/markdown"}).get_data(
        as_text=True
    )
    assert markdown.index("Free introductory call") < markdown.index(
        "Technical Advisory Session"
    )


def test_intro_call_is_free_and_non_committal(client):
    _, body = page(client)

    intro = body.split('id="intro-call"', 1)[1].split("</article>", 1)[0]
    assert "<strong>Free</strong> · 30 minutes" in intro
    assert (
        "<p>A free 30-minute call is for discussing fit and scope. It does not commit "
        "either party to an engagement. Substantive technical review and advice are "
        "part of paid work.</p>"
    ) in intro
    assert f'href="{REAL_INTRO_URL}"' in intro
    assert ">Book a free introductory call</a>" in intro


def test_intro_call_link_needs_inquiry_approval_and_booking_switch(client, configure):
    # No payment approval or terms needed: the intro call is free.
    inquiry_only = {**APPROVED, "payments_authorized": False}
    configure("inquiry", inquiry_only, booking=True, urls=True)
    _, body = page(client)
    assert consulting.state().intro_calls
    assert f'href="{INTRO_URL}"' in body
    assert BOOKING_URL not in body

    configure("inquiry", inquiry_only, booking=False, urls=True)
    _, body = page(client)
    assert INTRO_URL not in body
    intro = body.split('id="intro-call"', 1)[1].split("</article>", 1)[0]
    assert 'href="#inquiry"' in intro
    assert "Request a free introductory call" in intro

    configure("inquiry", {"inquiries_authorized": True}, booking=True, urls=True)
    _, body = page(client)
    assert not consulting.state().intro_calls and INTRO_URL not in body


def test_intro_call_ignores_non_https_link(client, configure, monkeypatch):
    configure("inquiry", APPROVED, booking=True)
    monkeypatch.setattr(
        consulting_config,
        "INTRO_CALL",
        dict(consulting_config.INTRO_CALL, booking_url="http://cal.example.test/x"),
    )
    _, body = page(client)

    assert not consulting.state().intro_calls
    assert "cal.example.test" not in body


def test_owner_cal_com_links_are_configured():
    advisory = next(
        item for item in consulting_config.OFFERINGS if item["id"] == "advisory-session"
    )
    assert advisory["booking_url"] == REAL_ADVISORY_URL
    assert consulting_config.INTRO_CALL["booking_url"] == REAL_INTRO_URL


def _no_real_links(text):
    return "cal.com" not in text and "data-booking-link" not in text


def test_default_config_exposes_only_the_free_intro_cal_com_link(client):
    response, body = page(client)
    markdown = client.get("/consulting", headers={"Accept": "text/markdown"}).get_data(
        as_text=True
    )

    assert consulting.state().mode == "inquiry"
    assert REAL_ADVISORY_URL not in body
    assert set(re.findall(r"https://cal\.com/[^\"'<\s]+", body)) == {REAL_INTRO_URL}
    assert body.count("data-booking-link") == body.count(f'href="{REAL_INTRO_URL}"')
    assert "cal.com" not in markdown
    for path in ("/", "/about", "/sitemap.xml", "/api/agent-profile"):
        assert "cal.com" not in client.get(path).get_data(as_text=True)


def test_listed_release_never_exposes_cal_com_links(client, listed):
    response, body = page(client)
    markdown = client.get("/consulting", headers={"Accept": "text/markdown"}).get_data(
        as_text=True
    )

    assert consulting.state().mode == "listed"
    assert _no_real_links(body) and _no_real_links(markdown)


def test_preview_hides_cal_com_links_even_with_every_switch_on(
    monkeypatch, client, preview
):
    monkeypatch.setattr(consulting_config, "OWNER_APPROVALS", dict(APPROVED))
    monkeypatch.setattr(consulting_config, "BOOKING_ENABLED", True)
    monkeypatch.setattr(consulting_config, "TERMS_URL", "https://example.test/terms")
    monkeypatch.setattr(
        consulting_config, "PRIVACY_URL", "https://example.test/privacy"
    )
    _, body = page(client)

    assert consulting_config.MODE == "preview"
    assert not consulting.state().booking and not consulting.state().intro_calls
    assert _no_real_links(body)


def test_real_links_stay_hidden_until_owner_enables_them(monkeypatch, client):
    for mode in ("inquiry", "active"):
        monkeypatch.setattr(consulting_config, "MODE", mode)
        # Public mode without approvals behaves as preview.
        monkeypatch.setattr(consulting_config, "OWNER_APPROVALS", {})
        assert _no_real_links(page(client)[1])
        # Approved inquiries, but the booking switch is off.
        monkeypatch.setattr(
            consulting_config,
            "OWNER_APPROVALS",
            {**APPROVED, "payments_authorized": False},
        )
        monkeypatch.setattr(consulting_config, "BOOKING_ENABLED", False)
        assert _no_real_links(page(client)[1])


def test_real_paid_link_needs_payment_approval_and_terms(monkeypatch, client):
    monkeypatch.setattr(consulting_config, "MODE", "active")
    monkeypatch.setattr(
        consulting_config,
        "OWNER_APPROVALS",
        {**APPROVED, "payments_authorized": False},
    )
    monkeypatch.setattr(consulting_config, "BOOKING_ENABLED", True)
    _, body = page(client)

    assert REAL_INTRO_URL in body
    assert REAL_ADVISORY_URL not in body


def test_zachary_collins_recommendation_wording_matches_source(client):
    _, body = page(client)

    assert consulting.state().public
    section = body.split('id="recommendations"', 1)[1].split("</section>", 1)[0]
    quotes = re.findall(r"<blockquote><p>(.*?)</p></blockquote>", section)
    assert quotes == [
        "“Eli is an extremely dependable, analytical engineer.”",
        "“he did so brilliantly and far ahead of our projected schedule line.”",
    ]
    caption = re.sub(
        r"\s+", " ", section.split("<figcaption>", 1)[1].split("</figcaption>", 1)[0]
    ).strip()
    assert caption == (
        "Zachary Collins<br> Former colleague · "
        '<a href="https://www.linkedin.com/in/elihickox/" '
        'data-analytics="linkedin_reference_clicked" data-location="recommendations">'
        "LinkedIn recommendation</a>"
    )
    assert (
        "<p><em>Summary of the recommendation (paraphrased):</em> Describes "
        "Eli&#39;s leadership of a complex room allocation system, integration of "
        "ambiguous operational and technical requirements, cross-functional "
        "collaboration, and successful project delivery ahead of schedule.</p>"
    ) in section
    for invented in ("client", "endorse", "CEO", "<img", "★"):
        assert invented not in section


APPROVED_POLICIES = {
    "cancellation": (
        "You may cancel or reschedule an advisory session at least 24 hours before "
        "its scheduled start. For later changes or missed appointments, the session "
        "fee is nonrefundable, except where required by law or at my discretion."
    ),
    "owner_cancellation": (
        "If I cancel a session, you may choose to reschedule or receive a full refund."
    ),
    "advisory_scope": (
        "The session includes review of a brief of up to one page, a 60-minute "
        "discussion, and a short email recap. Detailed review of code, diagrams or "
        "documents, additional calls, and written reports require a separate "
        "agreement."
    ),
    "intro": (
        "A free 30-minute call is for discussing fit and scope. It does not commit "
        "either party to an engagement. Substantive technical review and advice are "
        "part of paid work."
    ),
    "confidentiality": (
        "Please do not submit passwords, credentials, trade secrets, customer data or "
        "other sensitive information through the booking form. We can discuss "
        "appropriate confidentiality arrangements before sensitive materials are "
        "shared."
    ),
    "engagements": (
        "Architecture reviews, due diligence and fractional work require a separate "
        "written scope and agreement. Projects have a four-hour minimum. On-call "
        "support and implementation are excluded unless separately agreed."
    ),
    "nature": (
        "Recommendations are based on the information available and professional "
        "judgment. They are not legal advice, a formal security audit or a compliance "
        "certification."
    ),
}


def test_config_holds_approved_policy_texts_verbatim():
    advisory = next(
        item for item in consulting_config.OFFERINGS if item["id"] == "advisory-session"
    )
    assert consulting_config.CANCELLATION_POLICY == APPROVED_POLICIES["cancellation"]
    assert (
        consulting_config.OWNER_CANCELLATION_POLICY
        == APPROVED_POLICIES["owner_cancellation"]
    )
    assert advisory["includes"] == APPROVED_POLICIES["advisory_scope"]
    assert consulting_config.INTRO_CALL["summary"] == APPROVED_POLICIES["intro"]
    assert (
        consulting_config.BOOKING_CONFIDENTIALITY
        == APPROVED_POLICIES["confidentiality"]
    )
    assert consulting_config.ENGAGEMENT_POLICY == APPROVED_POLICIES["engagements"]
    assert consulting_config.ADVICE_DISCLAIMER == APPROVED_POLICIES["nature"]


def test_each_approved_policy_renders_exactly_once(client):
    _, body = page(client)
    rendered = html.unescape(body)

    for key, text in APPROVED_POLICIES.items():
        assert rendered.count(text) == 1, key


def test_cancellation_and_owner_cancellation_render_together(client):
    _, body = page(client)

    block = body.split('id="policy-cancellation"', 1)[1].split("</div>", 1)[0]
    assert "<h4>Cancellation and rescheduling</h4>" in block
    customer = block.index(APPROVED_POLICIES["cancellation"])
    owner = block.index(APPROVED_POLICIES["owner_cancellation"])
    assert customer < owner
    between = block[customer + len(APPROVED_POLICIES["cancellation"]) : owner]
    assert between.strip() == "</p>\n            <p>"
    # Not repeated in the FAQ.
    assert "What is your cancellation policy?" not in body


def test_policies_block_is_in_services_section_in_order(client):
    _, body = page(client)

    services = body.split('id="services"', 1)[1].split("</section>", 1)[0]
    ids = re.findall(r'id="policy-([a-z]+)"', services)
    assert ids == ["cancellation", "engagements", "confidentiality", "nature"]
    assert "<h3>Session and engagement policies</h3>" in services


def test_policies_do_not_imply_published_terms_or_privacy_notice(client, configure):
    for mode, approvals in (("preview", {}), ("inquiry", APPROVED)):
        configure(mode, approvals)
        _, body = page(client)

        assert consulting_config.TERMS_URL is None
        assert consulting_config.PRIVACY_URL is None
        assert "Consulting terms</a>" not in body
        assert "Privacy</a>" not in body
        assert "terms of service" not in body.lower()
        assert "privacy policy" not in body.lower()
        assert not consulting.state().booking


def test_paid_booking_switches_stay_off():
    approvals = consulting_config.OWNER_APPROVALS
    assert approvals["commercial_review_confirmed"] is False
    assert approvals["payments_authorized"] is False
    assert consulting_config.MODE != "active"
    assert consulting_config.TERMS_URL is None and consulting_config.PRIVACY_URL is None


def test_markdown_variant_includes_policies(client):
    body = client.get("/consulting", headers={"Accept": "text/markdown"}).get_data(
        as_text=True
    )

    assert "## Policies" in body
    assert (
        "- **Cancellation and rescheduling**: "
        + APPROVED_POLICIES["cancellation"]
        + " "
        + APPROVED_POLICIES["owner_cancellation"]
    ) in body
    assert APPROVED_POLICIES["nature"] in body


def test_release_is_indexed_and_linked(client):
    response, body = page(client)

    assert response.status_code == 200
    assert "X-Robots-Tag" not in response.headers
    assert '<meta name="robots" content="INDEX, FOLLOW">' in body
    assert '<link rel="canonical" href="https://elihickox.com/consulting">' in body
    assert 'data-consulting-mode="inquiry"' in body
    assert "Preview." not in body and "Before launch:" not in body
    assert "<loc>https://elihickox.com/consulting</loc>" in client.get(
        "/sitemap.xml"
    ).get_data(as_text=True)
    assert 'href="/consulting"' in client.get("/").get_data(as_text=True)
    assert 'href="/consulting"' in client.get("/about").get_data(as_text=True)
    paths = [
        p["path"]
        for p in client.get("/api/agent-profile").get_json()["canonical_pages"]
    ]
    assert "/consulting" in paths


def test_release_takes_email_inquiries_and_free_calls_but_no_payments(client):
    _, body = page(client)
    markdown = client.get("/consulting", headers={"Accept": "text/markdown"}).get_data(
        as_text=True
    )

    form = body.split('id="inquiry-form"', 1)[1].split("</form>", 1)[0]
    assert 'action="mailto:eli@elihickox.com"' in body
    assert "Open email with this inquiry" in form
    notice = body.split('id="inquiry"', 1)[1].split("<form", 1)[0]
    assert "opens a draft email in your own email app" in notice
    assert "Nothing is sent until you send that email yourself." in notice
    assert "Eli uses the email address you send from to reply." in notice
    assert "retain" not in notice.lower() and "access" not in notice.lower()
    assert consulting_config.CONFIDENTIALITY_WARNING in body
    session = body.split('id="advisory-session"', 1)[1].split("</article>", 1)[0]
    assert 'href="#inquiry"' in session and "data-booking-link" not in session
    assert ">Inquire about an advisory session</a>" in session
    assert "Book an advisory session" not in body
    fractional = body.split('id="fractional-cto"', 1)[1].split("</article>", 1)[0]
    assert 'href="#inquiry"' in fractional
    assert f'href="{REAL_INTRO_URL}"' in fractional
    assert "Paid booking is not open yet. Use the inquiry form below" in body
    assert "Consulting terms</a>" not in body and "Privacy</a>" not in body
    assert "Card details" not in body and "card details" not in body
    assert "mailto:eli@elihickox.com" in markdown


def test_listed_release_takes_no_bookings_inquiries_or_payments(client, listed):
    _, body = page(client)
    markdown = client.get("/consulting", headers={"Accept": "text/markdown"}).get_data(
        as_text=True
    )

    assert "<form" not in body and 'id="inquiry-form"' not in body
    assert "data-booking-link" not in body and "cal.com" not in body
    assert 'href="#inquiry"' not in body
    assert "mailto:eli@elihickox.com?" not in body
    assert "Paid booking is not open yet." in body
    assert "Consulting inquiries are not open yet." in body
    assert "Consulting terms</a>" not in body and "Privacy</a>" not in body
    assert "inquiries are not open yet" in markdown and "cal.com" not in markdown


def test_listed_release_carries_user_approved_content(client):
    _, body = page(client)

    assert "Chief Architect and Founding Engineer at AnySoft." in body
    assert "Eli is an extremely dependable, analytical engineer." in body
    assert "Session and engagement policies" in body
    assert "Deep Dive" not in body and "$750" not in body


def test_listed_mode_without_listing_approval_falls_back_to_preview(
    client, monkeypatch
):
    monkeypatch.setattr(consulting_config, "MODE", "listed")
    monkeypatch.setattr(consulting_config, "OWNER_APPROVALS", {})
    response, body = page(client)

    assert consulting.state().mode == "preview"
    assert response.headers["X-Robots-Tag"] == "noindex, nofollow"
    assert "/consulting" not in client.get("/sitemap.xml").get_data(as_text=True)


def test_listed_mode_ignores_booking_and_inquiry_switches(client, configure):
    configure(
        "listed",
        {**APPROVED, "public_listing_authorized": True},
        booking=True,
        urls=True,
        terms=True,
    )
    _, body = page(client)

    current = consulting.state()
    assert current.public
    assert not current.inquiries and not current.booking and not current.intro_calls
    assert BOOKING_URL not in body and INTRO_URL not in body
    assert "<form" not in body


def test_primary_cta_does_not_offer_booking_while_booking_is_off(client, configure):
    hero = (
        page(client)[1].split('id="consulting-title"', 1)[1].split("</section>", 1)[0]
    )
    assert ">View services and pricing</a>" in hero
    assert "Book an advisory session" not in hero
    assert f'href="{REAL_INTRO_URL}"' in hero

    configure("listed", {"public_listing_authorized": True})
    _, body = page(client)
    hero = body.split('id="consulting-title"', 1)[1].split("</section>", 1)[0]
    assert '<a class="consulting__cta" href="#services"' in hero
    assert ">View services and pricing</a>" in hero
    assert "Book an advisory session" not in hero

    configure("active", APPROVED, booking=True, urls=True, terms=True)
    _, body = page(client)
    hero = body.split('id="consulting-title"', 1)[1].split("</section>", 1)[0]
    assert f'href="{BOOKING_URL}-advisory-session"' in hero
    assert ">Book an advisory session</a>" in hero


def test_canonical_discovery_uses_final_apex_host(client):
    _, body = page(client)
    url = "https://elihickox.com/consulting"

    assert consulting_config.CANONICAL_URL == url
    assert f'<link rel="canonical" href="{url}">' in body
    assert f'<meta property="og:url" content="{url}">' in body
    assert f"<loc>{url}</loc>" in client.get("/sitemap.xml").get_data(as_text=True)
    assert "www.elihickox.com/consulting" not in client.get("/sitemap.xml").get_data(
        as_text=True
    )
    pages = client.get("/api/agent-profile").get_json()["canonical_pages"]
    assert {"path": "/consulting", "canonical_url": url}.items() <= next(
        p for p in pages if p["path"] == "/consulting"
    ).items()
    raw = body.split('<script type="application/ld+json">', 1)[1].split("</script>", 1)[
        0
    ]
    graph = json.loads(raw)["@graph"]
    profile = next(node for node in graph if node["@type"] == "ProfilePage")
    assert profile["url"] == url and profile["@id"] == f"{url}#page"
    crumbs = next(node for node in graph if node["@type"] == "BreadcrumbList")
    assert [item["item"] for item in crumbs["itemListElement"]] == [
        "https://elihickox.com/",
        url,
    ]
    assert "www.elihickox.com/consulting" not in body


def test_google_analytics_not_loaded_on_consulting_page(client):
    _, body = page(client)

    assert consulting_config.ANALYTICS_ENABLED is False
    assert "googletagmanager.com" not in body
    assert "gtag(" not in body
    assert "G-6PTXW2PLTM" not in body


def test_google_analytics_unchanged_on_other_pages(client):
    for path in ("/", "/about", "/projects"):
        body = client.get(path).get_data(as_text=True)
        assert "googletagmanager.com/gtag/js?id=G-6PTXW2PLTM" in body, path


def test_google_analytics_can_be_reenabled_from_config(client, monkeypatch):
    monkeypatch.setattr(consulting_config, "ANALYTICS_ENABLED", True)
    _, body = page(client)

    assert "googletagmanager.com/gtag/js?id=G-6PTXW2PLTM" in body


def test_no_booking_language_while_booking_and_inquiries_are_off(client, listed):
    _, body = page(client)
    visible = re.sub(r"<script.*?</script>", "", body, flags=re.S)

    assert not consulting.state().booking and not consulting.state().inquiries
    assert not re.search(r"\bBook\b", visible)
    assert "Get in touch" not in visible
    assert "Request a proposal" not in visible
    assert "Booking is not open yet" in visible
    assert "Inquiries are not open yet" in visible
    assert "Introductory calls are not open yet" in visible
    assert "View services and pricing" in visible
    process = body.split('id="process"', 1)[1].split("</section>", 1)[0]
    assert "Choose a focused advisory session" in process
    assert "Book" not in process


def test_rendered_consulting_html_has_no_analytics_loader_config_or_events(
    client, configure
):
    listed = {"public_listing_authorized": True}
    for mode, approvals in (("listed", listed), ("inquiry", APPROVED)):
        configure(mode, approvals)
        _, body = page(client)

        assert consulting.state().public
        assert "googletagmanager.com" not in body
        assert "dataLayer" not in body
        assert "gtag(" not in body
        assert 'data-consulting-analytics="off"' in body
    script = client.get("/static/js/consulting.js").get_data(as_text=True)
    assert 'getAttribute("data-consulting-analytics") === "on"' in script
    assert "if (!analyticsOn" in script


def test_analytics_attribute_on_only_when_enabled(client, monkeypatch):
    monkeypatch.setattr(consulting_config, "ANALYTICS_ENABLED", True)
    _, body = page(client)

    assert 'data-consulting-analytics="on"' in body
