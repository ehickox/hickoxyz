"""State and view data for /consulting, derived from app.consulting_config."""

from dataclasses import dataclass
from urllib.parse import urlparse

from app import consulting_config as default_config

MODES = ("off", "preview", "listed", "inquiry", "active")
MAX_FEATURED = 3


@dataclass(frozen=True)
class ConsultingState:
    mode: str
    enabled: bool
    public: bool
    inquiries: bool
    booking: bool
    intro_calls: bool = False


def _approved(config, *keys) -> bool:
    approvals = getattr(config, "OWNER_APPROVALS", {}) or {}
    return all(approvals.get(key) is True for key in keys)


def _https(url) -> bool:
    if not isinstance(url, str) or not url:
        return False
    parsed = urlparse(url)
    return parsed.scheme == "https" and bool(parsed.netloc)


def state(config=default_config) -> ConsultingState:
    """Effective behaviour. Public modes without the matching owner approvals fall
    back to preview, so a config slip cannot open inquiries or payments."""
    mode = config.MODE if config.MODE in MODES else "preview"
    if mode == "off":
        return ConsultingState(mode, False, False, False, False)
    if mode == "listed":
        if _approved(config, "public_listing_authorized"):
            return ConsultingState("listed", True, True, False, False)
        return ConsultingState("preview", True, False, False, False)
    # Inquiries open the visitor's own email app and the free intro call takes no
    # payment, so neither waits for the commercial review; paid booking does.
    inquiries = mode in ("inquiry", "active") and _approved(
        config, "public_listing_authorized", "inquiries_authorized"
    )
    if not inquiries:
        return ConsultingState("preview", True, False, False, False)
    booking = (
        mode == "active"
        and config.BOOKING_ENABLED is True
        and _approved(config, "commercial_review_confirmed", "payments_authorized")
        and _https(config.TERMS_URL)
        and _https(config.PRIVACY_URL)
    )
    intro_calls = config.BOOKING_ENABLED is True and _https(
        config.INTRO_CALL.get("booking_url")
    )
    return ConsultingState(mode, True, True, True, booking, intro_calls)


def format_price(offering) -> str:
    if offering.get("price_usd") is None:
        return "By proposal"
    amount = f"${offering['price_usd']:,}"
    prefix = "From " if offering.get("price_prefix") == "from" else ""
    return f"{prefix}{amount}{offering.get('price_suffix') or ''}"


def offerings(current: ConsultingState, config=default_config) -> list[dict]:
    """Visible offerings with the action each CTA takes in the current state:
    "book" (external booking link), "inquire" (inquiry form) or "none"."""
    items = []
    for offering in config.OFFERINGS:
        if not offering.get("visible"):
            continue
        item = dict(offering, price=format_price(offering))
        if (
            offering["kind"] == "booking"
            and current.booking
            and _https(offering.get("booking_url"))
        ):
            item["action"], item["href"] = "book", offering["booking_url"]
        elif current.inquiries:
            item["action"], item["href"] = "inquire", "#inquiry"
            item["cta"] = offering.get("inquiry_cta") or offering["cta"]
        else:
            item["action"], item["href"] = "none", None
            item["cta"] = (
                "Booking is not open yet"
                if offering["kind"] == "booking"
                else "Inquiries are not open yet"
            )
        items.append(item)
    return items


def intro_call(current: ConsultingState, config=default_config) -> dict:
    item = dict(config.INTRO_CALL)
    if current.intro_calls:
        item["action"], item["href"] = "book", config.INTRO_CALL["booking_url"]
    elif current.inquiries:
        item["action"], item["href"] = "inquire", "#inquiry"
        item["cta"] = "Request a free introductory call"
    else:
        item["action"], item["href"] = "none", None
        item["cta"] = "Introductory calls are not open yet"
    return item


def recommendations(config=default_config) -> list[dict]:
    return [
        item
        for item in config.RECOMMENDATIONS
        if item.get("visible") is True
        and item.get("publication_permission") == "approved"
        and item.get("excerpts")
    ]


def pending_recommendations(config=default_config) -> list[dict]:
    return [
        item
        for item in config.RECOMMENDATIONS
        if item.get("publication_permission") != "approved"
    ]


def featured_work(config=default_config) -> list[dict]:
    return [item for item in config.FEATURED_WORK if item.get("url")][:MAX_FEATURED]


def faq(config=default_config) -> list[tuple[str, str]]:
    return list(config.FAQ)


def policies(config=default_config) -> list[dict]:
    """Owner-approved policy entries in display order; unset ones are skipped.
    Cancellation and owner cancellation always render together in one entry."""
    entries = []
    cancellation = [
        text
        for text in (config.CANCELLATION_POLICY, config.OWNER_CANCELLATION_POLICY)
        if text
    ]
    if config.CANCELLATION_POLICY:
        entries.append(
            {
                "id": "cancellation",
                "title": "Cancellation and rescheduling",
                "paragraphs": cancellation,
            }
        )
    for key, title, text in (
        ("engagements", "Larger engagements", config.ENGAGEMENT_POLICY),
        ("confidentiality", "Confidentiality", config.BOOKING_CONFIDENTIALITY),
        ("nature", "Nature of advice", config.ADVICE_DISCLAIMER),
    ):
        if text:
            entries.append({"id": key, "title": title, "paragraphs": [text]})
    return entries


def owner_actions(current: ConsultingState, config=default_config) -> list[str]:
    """Outstanding owner decisions, shown only in preview."""
    actions = []
    approvals = getattr(config, "OWNER_APPROVALS", {}) or {}
    labels = {
        "public_listing_authorized": "Authorize the public listing.",
        "commercial_review_confirmed": (
            "Confirm business, tax, contractual and benefits review before paid "
            "booking."
        ),
        "inquiries_authorized": "Authorize public engagement inquiries.",
        "payments_authorized": "Authorize paid booking.",
    }
    for key, label in labels.items():
        if approvals.get(key) is not True:
            actions.append(label)
    for item in pending_recommendations(config):
        actions.append(
            f"Approve publication of the recommendation from {item['author_name']}."
        )
    if not config.CANCELLATION_POLICY:
        actions.append("Add the cancellation and rescheduling policy.")
    if not (_https(config.TERMS_URL) and _https(config.PRIVACY_URL)):
        actions.append("Add consulting terms and privacy links before paid booking.")
    if not _https(config.INTRO_CALL.get("booking_url")):
        actions.append("Add the Cal.com link for the free introductory call.")
    for offering in config.OFFERINGS:
        if offering["kind"] == "booking" and not _https(offering.get("booking_url")):
            actions.append(f"Add the Cal.com booking link for {offering['name']}.")
    actions.append(
        "Verify the paid Cal.com event (price, payment, availability, calendar "
        "and video settings) before enabling paid booking."
    )
    return actions


PERSON_FIELDS = (
    "@type",
    "@id",
    "name",
    "url",
    "email",
    "jobTitle",
    "sameAs",
    "knowsAbout",
)


def json_ld(
    person_graph: list, page_url: str, home_url: str, config=default_config
) -> dict:
    # The owner is described here only as a Software Architect, so the Person node
    # drops the site-wide current-role fields (description, occupation, employer).
    person_graph = [
        (
            {key: node[key] for key in PERSON_FIELDS if key in node}
            if node.get("@type") == "Person"
            else node
        )
        for node in person_graph
    ]
    person_id = next(
        node["@id"] for node in person_graph if node.get("@type") == "Person"
    )
    services = []
    for offering in config.OFFERINGS:
        if not offering.get("visible"):
            continue
        offer = {"@type": "Offer", "url": f"{page_url}#services"}
        if offering.get("price_usd") is not None:
            price = {
                "@type": "PriceSpecification",
                "price": offering["price_usd"],
                "priceCurrency": "USD",
            }
            if offering.get("price_prefix") == "from":
                price["minPrice"] = offering["price_usd"]
            offer["priceSpecification"] = price
        if offering.get("minimum_hours"):
            offer["eligibleQuantity"] = {
                "@type": "QuantitativeValue",
                "minValue": offering["minimum_hours"],
                "unitCode": "HUR",
            }
        services.append(
            {
                "@type": "Service",
                "@id": f"{page_url}#{offering['id']}",
                "name": offering["name"],
                "description": offering["summary"],
                "serviceType": offering["name"],
                "areaServed": "Remote",
                "provider": {"@id": person_id},
                "offers": offer,
            }
        )
    return {
        "@context": "https://schema.org",
        "@graph": [
            *person_graph,
            {
                "@type": "ProfilePage",
                "@id": f"{page_url}#page",
                "url": page_url,
                "name": config.SEO["title"],
                "description": config.SEO["description"],
                "mainEntity": {"@id": person_id},
            },
            *services,
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": 1,
                        "name": "Home",
                        "item": home_url,
                    },
                    {
                        "@type": "ListItem",
                        "position": 2,
                        "name": "Consulting",
                        "item": page_url,
                    },
                ],
            },
        ],
    }


def markdown(
    current: ConsultingState, contact_email: str, config=default_config
) -> str:
    lines = [
        f"# {config.HERO['headline']}",
        "",
        config.DESIGNATION,
        "",
        *config.HERO["paragraphs"],
        "",
        "## Services",
        "",
    ]
    intro = config.INTRO_CALL
    lines += [f"{intro['name']} ({intro['duration']}): {intro['summary']}", ""]
    for item in offerings(current, config):
        detail = f" ({item['duration']})" if item.get("duration") else ""
        lines.append(
            f"- **{item['name']}**: {item['price']}{detail}. {item['summary']}"
        )
    lines += ["", "## Policies", ""]
    for entry in policies(config):
        lines.append(f"- **{entry['title']}**: {' '.join(entry['paragraphs'])}")
    lines += ["", "## Areas of expertise", ""]
    lines += [
        f"- **{area['title']}**: {area['description']}" for area in config.EXPERTISE
    ]
    lines += ["", "## Contact", ""]
    if current.inquiries:
        lines.append(f"- Email: [{contact_email}](mailto:{contact_email})")
    else:
        lines.append("- Consulting inquiries are not open yet.")
    return "\n".join(lines) + "\n"
