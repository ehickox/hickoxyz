"""Consulting page configuration.

Everything the owner edits for /consulting lives here: operating mode, owner
approvals, offerings, prices, booking links, recommendations, featured items and
policy text. Nothing in this file is secret. Do not put credentials here; the page
needs none, because booking is an external link and inquiries open the visitor's
own email app.

See docs/CONSULTING.md for what each mode does and the steps that must happen
before inquiries or paid booking are switched on.
"""

# "off"      /consulting returns 404.
# "preview"  Reachable by URL for owner review only: not indexed, not in the
#            navigation or sitemap, no booking links, no inquiry form.
# "listed"   Public and indexed, in the navigation and sitemap, but no booking
#            links and no inquiry form.
# "inquiry"  Public, engagement inquiries on, paid booking off.
# "active"   Public, inquiries and paid booking on.
# Unknown values are treated as "preview".
MODE = "listed"

# Public modes also need the matching approvals below; without them the page
# stays in preview behaviour. Payment acceptance needs every one of them.
OWNER_APPROVALS = {
    # The page may be public and indexed with booking and inquiries off ("listed").
    # Owner direction on 2026-12-21: go live with booking disabled for indexing.
    "public_listing_authorized": True,
    # Business, tax, contractual and benefits-related requirements reviewed (PRD 19).
    "commercial_review_confirmed": False,
    # Public engagement inquiries may be accepted.
    "inquiries_authorized": False,
    # Paid booking may be offered (Cal.com with Stripe).
    "payments_authorized": False,
}

# Master switch for both Cal.com links (free intro call and paid session). Set to
# False to suspend booking without hiding the page.
BOOKING_ENABLED = False

# Final public URL of the page, used for its canonical link, sitemap entry and
# structured data. www.elihickox.com permanently redirects to this apex host.
CANONICAL_URL = "https://elihickox.com/consulting"

# The site-wide Google Analytics tag stays off on this page until a privacy notice
# covering it is published (Google Analytics Terms, section 7).
ANALYTICS_ENABLED = False

# Same address as PUBLIC_EMAIL in app/views.py and the site footer.
CONTACT_EMAIL = "eli@elihickox.com"

# Shown near the contact section; None hides it. Must not promise a response time
# the owner has not approved.
AVAILABILITY_MESSAGE = None

# Owner-approved policy texts (approved 2026-12-21), shown together in the
# policies block of the services section. None hides an entry. Do not add refund,
# privacy or contract terms the owner has not approved. These are not the complete
# consulting terms or a privacy notice; those are TERMS_URL and PRIVACY_URL below.
CANCELLATION_POLICY = (
    "You may cancel or reschedule an advisory session at least 24 hours before its "
    "scheduled start. For later changes or missed appointments, the session fee is "
    "nonrefundable, except where required by law or at my discretion."
)
OWNER_CANCELLATION_POLICY = (
    "If I cancel a session, you may choose to reschedule or receive a full refund."
)
ENGAGEMENT_POLICY = (
    "Architecture reviews, due diligence and fractional work require a separate "
    "written scope and agreement. Projects have a four-hour minimum. On-call support "
    "and implementation are excluded unless separately agreed."
)
BOOKING_CONFIDENTIALITY = (
    "Please do not submit passwords, credentials, trade secrets, customer data or "
    "other sensitive information through the booking form. We can discuss "
    "appropriate confidentiality arrangements before sensitive materials are shared."
)
ADVICE_DISCLAIMER = (
    "Recommendations are based on the information available and professional "
    "judgment. They are not legal advice, a formal security audit or a compliance "
    "certification."
)

# Links to privacy and consulting terms, required before paid booking is offered.
TERMS_URL = None
PRIVACY_URL = None

DESIGNATION = "Independent Software Architect & Technology Advisor"
POSITIONING = (
    "Independent technical expertise for organizations building complex software "
    "systems."
)

HERO = {
    "eyebrow": "Independent technology advisory",
    "headline": "Build with confidence.",
    "paragraphs": [
        (
            "Independent technical guidance for founders, engineering leaders, and "
            "investors navigating complex software, artificial intelligence, and "
            "infrastructure decisions."
        ),
        (
            "I bring over a decade of software engineering experience, including "
            "work as a Software Architect and founding engineer, to help "
            "organizations make informed technical decisions and build systems that "
            "scale."
        ),
    ],
    "metadata": [
        "San Francisco Bay Area",
        "Remote engagements",
        "Over a decade of engineering experience",
    ],
}

# Plain-text company names only. The owner is described as a Software Architect
# or Staff Engineer on this page, except for the AnySoft role title below.
CREDENTIALS = [
    {"text": "Chief Architect and Founding Engineer at AnySoft."},
    {"text": "Former Senior Data Engineer at Chainalysis."},
    {"text": "Previous engineering experience at Eaze."},
    {
        "text": "Named inventor on two United States patents.",
        "link": "/patents",
        "link_label": "Patents",
    },
    {"text": "Over a decade of professional software engineering experience."},
    {"text": "Experience building and operating enterprise AI platforms."},
]

EXPERTISE = [
    {
        "title": "Agentic AI & LLM Systems",
        "description": (
            "Architecture and evaluation of production AI agents, orchestration, "
            "persistent memory, tool integrations, retrieval systems, model selection, "
            "and enterprise AI deployment."
        ),
    },
    {
        "title": "Cloud & Platform Architecture",
        "description": (
            "Cloud-native infrastructure, Kubernetes, multi-tenant SaaS platforms, "
            "deployment architecture, scalability, operational reliability, and "
            "infrastructure economics."
        ),
    },
    {
        "title": "Distributed Systems & Data Engineering",
        "description": (
            "Large-scale data processing, event-driven architecture, streaming "
            "pipelines, distributed computation, data modeling, and system performance."
        ),
    },
    {
        "title": "Technical Strategy & Architecture Reviews",
        "description": (
            "Independent evaluation of architectural decisions, technical debt, "
            "technology selection, modernization opportunities, and engineering "
            "roadmaps."
        ),
    },
    {
        "title": "Technical Due Diligence",
        "description": (
            "Assessment of technology platforms, engineering practices, architectural "
            "risks, scalability, maintainability, and technical maturity for "
            "investment or acquisition decisions."
        ),
    },
    {
        "title": "Enterprise Security & Engineering Readiness",
        "description": (
            "Engineering controls, infrastructure security, operational governance, "
            "and technical readiness for compliance frameworks such as SOC 2 and "
            "ISO 27001. This is advisory work, not formal certification, legal "
            "advice, or compliance auditing."
        ),
    },
]

# kind "booking": prepaid, booked through booking_url when booking is on.
# kind "proposal": inquiry first, then a separately agreed proposal.
# price_usd is a whole number, or None for "By proposal"; price_prefix "from"
# marks a starting price. minimum_hours is the smallest engagement accepted.
OFFERINGS = [
    {
        "id": "advisory-session",
        "name": "Technical Advisory Session",
        "kind": "booking",
        "price_usd": 350,
        "price_prefix": "",
        "price_suffix": "",
        "duration": "60 minutes",
        "booking_note": "Prepaid. No larger commitment required.",
        "summary": (
            "A focused one-on-one video consultation on a specific technical or "
            "strategic question. A single session stands on its own; it does not "
            "commit you to further work."
        ),
        "list_label": "Suitable for",
        "items": [
            "Architectural second opinions.",
            "AI product strategy.",
            "Infrastructure decisions.",
            "Technology selection.",
            "Engineering trade-offs.",
            "Technical troubleshooting.",
        ],
        "includes": (
            "The session includes review of a brief of up to one page, a 60-minute "
            "discussion, and a short email recap. Detailed review of code, diagrams "
            "or documents, additional calls, and written reports require a separate "
            "agreement."
        ),
        "cta": "Book an advisory session",
        "analytics_event": "consultation_cta_clicked",
        "engagement_type": "AI and infrastructure advisory",
        "booking_url": "https://cal.com/eli-hickox-qmczo0/advisory-session",
        "visible": True,
    },
    {
        "id": "architecture-review",
        "name": "Architecture Review & Technical Due Diligence",
        "kind": "proposal",
        "price_usd": None,
        "price_prefix": "",
        "price_suffix": "",
        "minimum_hours": 4,
        "duration": "Four-hour minimum",
        "booking_note": "Inquiry and proposal.",
        "summary": (
            "A scoped project to review an existing or planned architecture, or to "
            "assess a software company, product, or technology platform for an "
            "investment or acquisition decision."
        ),
        "list_label": "Potential deliverables",
        "items": [
            "Architecture assessment.",
            "Technical risk identification.",
            "Scalability and maintainability evaluation.",
            "Engineering maturity assessment.",
            "Written findings and recommendations.",
        ],
        "includes": "",
        "cta": "Request a proposal",
        "analytics_event": "engagement_inquiry_started",
        "engagement_type": "Architecture review",
        "booking_url": "",
        "visible": True,
    },
    {
        "id": "fractional-chief-architect",
        "name": "Fractional Chief Architect",
        "kind": "proposal",
        "price_usd": 5000,
        "price_prefix": "from",
        "price_suffix": "/month",
        "duration": "Indicative allocation: up to 16 hours per month",
        "booking_note": "Inquiry and proposal.",
        "summary": (
            "Ongoing architectural and strategic guidance for organizations that need "
            "experienced technical leadership without hiring a full-time executive."
        ),
        "list_label": "Potential responsibilities",
        "items": [
            "Architecture governance.",
            "Technical roadmap development.",
            "Design reviews.",
            "Engineering leadership advisory.",
            "Infrastructure strategy.",
            "Technical risk management.",
        ],
        "includes": "",
        "cta": "Discuss a fractional engagement",
        "analytics_event": "engagement_inquiry_started",
        "engagement_type": "Fractional Chief Architect",
        "booking_url": "",
        "visible": True,
    },
]

# Free Cal.com call for scoping proposal engagements. The paid session link is the
# advisory offering's booking_url above. Both links follow the same gating and stay
# hidden in preview; see docs/CONSULTING.md. Their Cal.com price, payment,
# availability and calendar settings are not verified by this site.
INTRO_CALL = {
    "id": "intro-call",
    "name": "Free introductory call",
    "duration": "30 minutes",
    "summary": (
        "A free 30-minute call is for discussing fit and scope. It does not commit "
        "either party to an engagement. Substantive technical review and advice are "
        "part of paid work."
    ),
    "cta": "Book a free introductory call",
    "analytics_event": "intro_call_cta_clicked",
    "booking_url": "https://cal.com/eli-hickox-qmczo0/30min",
}

# publication_permission: "approved" publishes it; anything else keeps it off the
# page in every mode. source_type "linkedin_recommendation" marks a professional
# recommendation; use "client_testimonial" only for people who bought consulting.
# excerpts are verbatim parts of ONE recommendation; summary is a paraphrase.
RECOMMENDATIONS = [
    {
        "id": "zachary-collins-linkedin",
        "author_name": "Zachary Collins",
        "relationship": "Former colleague",
        "organization": None,
        "excerpts": [
            "Eli is an extremely dependable, analytical engineer.",
            "he did so brilliantly and far ahead of our projected schedule line.",
        ],
        "summary": (
            "Describes Eli's leadership of a complex room allocation system, "
            "integration of ambiguous operational and technical requirements, "
            "cross-functional collaboration, and successful project delivery ahead "
            "of schedule."
        ),
        "source_url": "https://www.linkedin.com/in/elihickox/",
        "source_type": "linkedin_recommendation",
        "source_label": "LinkedIn recommendation",
        "publication_permission": "approved",
        "visible": True,
        "photo_url": None,
    },
]

# Up to three items; "date" only when it is known from the original source.
FEATURED_WORK = [
    {
        "title": (
            "From Memory to Judgment: The Missing Layer of the Personal Agent "
            "Revolution"
        ),
        "url": "https://www.ehlabs.net/blog/260",
        "date": "2026-11-17",
        "kind": "Article",
        "description": (
            "On personal agents and why memory alone is not enough without judgment."
        ),
    },
    {
        "title": "US Patents 10,686,741 and 10,719,811",
        "url": "https://patents.justia.com/inventor/eli-spencer-hickox",
        "date": "2020",
        "kind": "Patents",
        "description": (
            "Real-time and retroactive content control on organization activity "
            "timelines."
        ),
    },
]
WRITING_URL = "/blog"

PROCESS = [
    (
        "Define the challenge",
        "Share your technical questions, organizational context, and desired outcomes.",
    ),
    (
        "Select an engagement",
        "Choose a focused advisory session for a specific question, or a scoped "
        "project or fractional engagement for larger work.",
    ),
    (
        "Work together",
        "Receive independent technical guidance based on practical software "
        "architecture and engineering experience.",
    ),
    (
        "Establish next steps",
        "Leave with a clearer understanding of technical trade-offs, risks, and "
        "actionable recommendations.",
    ),
]

FAQ = [
    (
        "Who are these services intended for?",
        "Founders, engineering leaders, investors, and organizations seeking "
        "independent guidance on complex software and technology decisions.",
    ),
    (
        "Do you offer hands-on implementation?",
        "Implementation work may be considered on a selective, separately scoped "
        "basis. The primary focus is technical advisory, architecture, and "
        "engineering strategy.",
    ),
    (
        "Can you review an existing architecture?",
        "Yes. Architecture reviews can include system diagrams, technical "
        "documentation, infrastructure designs, and other appropriately shared "
        "materials.",
    ),
    (
        "Do you work with international clients?",
        "Remote international engagements may be considered, subject to availability "
        "and applicable legal, contractual, and payment requirements.",
    ),
    (
        "Can you sign an NDA?",
        "Appropriate confidentiality agreements may be considered before an "
        "engagement involving sensitive information.",
    ),
    (
        "Do you offer ongoing support?",
        "Fractional Chief Architect arrangements may be agreed by proposal, with a "
        "defined scope and monthly allocation.",
    ),
    (
        "Do you provide formal compliance certifications?",
        "No. Advisory services may address technical readiness and engineering "
        "controls, but do not constitute formal certification or compliance auditing.",
    ),
]

FINAL_CTA = {
    "headline": "Make your next technical decision with confidence.",
    "text": (
        "Whether you are building a new AI product, evaluating an existing platform, "
        "or navigating a complex engineering challenge, independent technical "
        "guidance can help clarify the path forward."
    ),
}

ENGAGEMENT_TYPES = [
    "Architecture review",
    "Technical due diligence",
    "Fractional Chief Architect",
    "AI and infrastructure advisory",
    "Other",
]

BUDGET_OPTIONS = [
    "Under $3,000",
    "$3,000–$5,000",
    "$5,000–$10,000",
    "$10,000–$25,000",
    "$25,000+",
    "Not yet determined",
]

CONFIDENTIALITY_WARNING = (
    "Please do not send passwords, credentials, trade secrets, personal customer "
    "data, or confidential information without an appropriate agreement in place."
)

SEO = {
    "title": "Technology Consulting & AI Architecture Advisory | Eli Hickox",
    "description": (
        "Independent software architecture, agentic AI, cloud infrastructure, and "
        "technical due diligence consulting with Eli Hickox, Software Architect and "
        "Staff Engineer in San Francisco."
    ),
}
