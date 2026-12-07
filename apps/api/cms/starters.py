"""Starting compositions for a new standard page (slice 018c, research R1, R2).

Nothing is stored: the create form copies one into an empty body. Placeholder texts are in the
page's language and say what to write. Every template passes the page body's full validation
unchanged, so blocks that would need a choice or a photo start in a form that needs none (R2).
"""

from __future__ import annotations

from typing import Any

Raw = dict[str, Any]

CHOICES = [
    ("", "Empty page"),
    ("about", "About"),
    ("contact", "Contact"),
    ("subject", "Subject landing"),
    ("campaign", "Campaign / landing"),
]

TEXTS: dict[str, dict[str, str]] = {
    "en": {
        "about_title": "About us",
        "about_sub": "One sentence that says who you are and who you teach.",
        "story": "<h2>Our story</h2><p>How it started, who started it and why. "
        "Two or three short paragraphs are enough.</p>",
        "values": "What we believe",
        "value": "A value in a few words",
        "value_body": "One sentence that explains it with an example.",
        "teachers": "Meet the teachers",
        "goals": "Our goals",
        "goal": "A goal",
        "goal_body": "What it is and when you hope to reach it.",
        "voices": "What learners say",
        "closing": "Start learning today",
        "closing_body": "Every course is free. Pick one and begin.",
        "contact_title": "Contact us",
        "contact_sub": "When to call, how fast you answer and the best way to reach you.",
        "faq": "Questions people ask",
        "question": "A question people often ask",
        "answer": "<p>A short, clear answer.</p>",
        "subject_title": "Subject name",
        "subject_sub": "One sentence on what learners of this subject will be able to do.",
        "courses": "Courses (open this block and choose the subject)",
        "paths": "Learning paths",
        "answers": "Questions answered",
        "campaign_title": "The campaign's promise in one line",
        "campaign_sub": "Who it is for and what they get.",
        "problem": "<h2>The problem</h2><p>What is hard today, in the reader's words.</p>",
        "solution": "<h2>What we do</h2><p>How this campaign helps. Add a picture beside it.</p>",
        "benefits": "What you get",
        "benefit": "A benefit",
        "benefit_body": "One sentence that makes it concrete.",
        "numbers": "In numbers",
        "stat": "Learners so far",
        "button": "Explore courses",
    },
    "hi": {
        "about_title": "हमारे बारे में",
        "about_sub": "एक वाक्य में बताइए कि आप कौन हैं और किसे पढ़ाते हैं।",
        "story": "<h2>हमारी कहानी</h2><p>शुरुआत कैसे हुई, किसने की और क्यों। "
        "दो-तीन छोटे पैराग्राफ़ काफ़ी हैं।</p>",
        "values": "हम क्या मानते हैं",
        "value": "कुछ शब्दों में एक मूल्य",
        "value_body": "एक वाक्य जो उदाहरण के साथ इसे समझाए।",
        "teachers": "हमारे शिक्षक",
        "goals": "हमारे लक्ष्य",
        "goal": "एक लक्ष्य",
        "goal_body": "यह क्या है और कब तक पूरा करने की उम्मीद है।",
        "voices": "सीखने वाले क्या कहते हैं",
        "closing": "आज ही सीखना शुरू करें",
        "closing_body": "हर कोर्स मुफ़्त है। एक चुनिए और शुरू कीजिए।",
        "contact_title": "संपर्क करें",
        "contact_sub": "कब फ़ोन करें, आप कितनी जल्दी जवाब देते हैं और संपर्क का सबसे अच्छा तरीका।",
        "faq": "अक्सर पूछे जाने वाले सवाल",
        "question": "एक सवाल जो लोग अक्सर पूछते हैं",
        "answer": "<p>एक छोटा, साफ़ जवाब।</p>",
        "subject_title": "विषय का नाम",
        "subject_sub": "एक वाक्य में बताइए कि इस विषय को सीखकर विद्यार्थी क्या कर पाएँगे।",
        "courses": "कोर्स (यह ब्लॉक खोलकर विषय चुनिए)",
        "paths": "सीखने के रास्ते",
        "answers": "जवाब दिए गए सवाल",
        "campaign_title": "अभियान का वादा एक पंक्ति में",
        "campaign_sub": "यह किसके लिए है और उन्हें क्या मिलेगा।",
        "problem": "<h2>मुश्किल</h2><p>आज क्या कठिन है, पाठक के अपने शब्दों में।</p>",
        "solution": "<h2>हम क्या करते हैं</h2><p>यह अभियान कैसे मदद करता है। साथ में एक चित्र जोड़िए।</p>",
        "benefits": "आपको क्या मिलेगा",
        "benefit": "एक फ़ायदा",
        "benefit_body": "एक वाक्य जो इसे ठोस बनाए।",
        "numbers": "आँकड़ों में",
        "stat": "अब तक के विद्यार्थी",
        "button": "कोर्स देखें",
    },
}


def _block(kind: str, **value: Any) -> Raw:
    return {"type": kind, "value": value}


def _hero(title: str, subtitle: str) -> Raw:
    return _block("hero", variant="centered", title=title, subtitle=subtitle)


def _text(html: str) -> Raw:
    return _block("rich_text", body=html)


def _faq(t: dict[str, str]) -> Raw:
    item = {"question": t["question"], "answer": t["answer"]}
    return _block("faq", heading=t["faq"], items=[dict(item) for _ in range(3)])


def _closing(t: dict[str, str]) -> Raw:
    return _block("cta_banner", title=t["closing"], body=t["closing_body"], buttons=[])


def _grid(heading: str, title: str, body: str) -> Raw:
    item = {"title": title, "body": body}
    return _block(
        "feature_grid", heading=heading, columns="3", items=[dict(item) for _ in range(3)]
    )


def _testimonials(t: dict[str, str]) -> Raw:
    return _block("testimonials", heading=t["voices"], source="latest")


def _about(t: dict[str, str]) -> list[Raw]:
    goal = {"title": t["goal"], "body": t["goal_body"], "status": "planned"}
    return [
        _hero(t["about_title"], t["about_sub"]),
        _text(t["story"]),
        _grid(t["values"], t["value"], t["value_body"]),
        _block("instructor_spotlight", heading=t["teachers"], variant="grid", source="all"),
        _block("timeline", heading=t["goals"], items=[dict(goal) for _ in range(3)]),
        _testimonials(t),
        _closing(t),
    ]


def _contact(t: dict[str, str]) -> list[Raw]:
    return [
        _block("heading", title=t["contact_title"], subtitle=t["contact_sub"]),
        _block("contact_map"),
        _faq(t),
        _closing(t),
    ]


def _subject(t: dict[str, str]) -> list[Raw]:
    return [
        _hero(t["subject_title"], t["subject_sub"]),
        # "newest" needs no choice; the heading asks the editor to switch to the subject (R2)
        _block("course_carousel", heading=t["courses"], source="newest"),
        _block("path_showcase", heading=t["paths"], paths=[]),
        _block("qa_highlights", heading=t["answers"], source="latest"),
        _faq(t),
        _closing(t),
    ]


def _campaign(t: dict[str, str]) -> list[Raw]:
    column = [{"blocks": [_text(t["problem"])]}, {"blocks": [_text(t["solution"])]}]
    stat = {"value": 100, "suffix": "+", "label": t["stat"]}
    button = {"link": {"label": t["button"], "url": "/courses"}, "style": "solid", "size": "lg"}
    return [
        _hero(t["campaign_title"], t["campaign_sub"]),
        _block("section", layout="1-1", columns=column),
        _grid(t["benefits"], t["benefit"], t["benefit_body"]),
        _block("stats", heading=t["numbers"], items=[dict(stat) for _ in range(3)]),
        _testimonials(t),
        _faq(t),
        _block("button_row", buttons=[button], align="center"),
    ]


BUILDERS = {"about": _about, "contact": _contact, "subject": _subject, "campaign": _campaign}


def body(template: str, language: str) -> list[Raw]:
    """The raw StreamField data of a template in `language` (English for unknown languages)."""
    build = BUILDERS.get(template)
    return build(TEXTS.get(language, TEXTS["en"])) if build else []
