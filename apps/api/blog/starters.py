"""Starting compositions for a new article (research R8). Nothing is stored: the create form copies
one into an empty body. Placeholder texts are in the article's language and meant to be replaced."""

from __future__ import annotations

from typing import Any

Raw = dict[str, Any]

CHOICES = [
    ("", "Empty article"),
    ("tutorial", "Tutorial / How-to"),
    ("news", "News"),
    ("story", "Story"),
    ("photo-essay", "Photo essay"),
    ("list", "List (“7 ways to…”)"),
]


def _text(html: str) -> Raw:
    return {"type": "rich_text", "value": {"body": html}}


def _callout(kind: str, title: str, html: str) -> Raw:
    return {"type": "callout", "value": {"kind": kind, "title": title, "body": html}}


def _quote(text: str) -> Raw:
    return {"type": "quote", "value": {"style": "pull", "text": text}}


def _divider() -> Raw:
    return {"type": "divider", "value": {"style": "dots"}}


TEXTS: dict[str, dict[str, str]] = {
    "en": {
        "intro": "<p>Start with one or two sentences that say what the reader will learn.</p>",
        "need": "What you need",
        "need_body": "<ul><li>First thing</li><li>Second thing</li></ul>",
        "step": "Step {n}",
        "step_body": "<p>Explain this step. Add an image or a code block if it helps.</p>",
        "tip": "Tip",
        "tip_body": "<p>A short tip that saves the reader time.</p>",
        "wrap": "<h2>What to try next</h2><p>Suggest a practice task or a related course.</p>",
        "news": "<p>What happened, when and where, in the first paragraph.</p>"
        "<h2>Why it matters</h2><p>Who it helps and what changes.</p>"
        "<h2>What comes next</h2><p>Dates, links or how to join.</p>",
        "story": "<p>Begin in the middle of a moment: a place, a person, a problem.</p>"
        "<h2>The turn</h2><p>What changed?</p>",
        "quote": "A line from the story that stays with the reader.",
        "story_end": "<h2>What we learned</h2><p>Close with the idea the reader should keep.</p>",
        "photos": "<p>A few words that set the scene. "
        "Add a gallery below and caption every photo.</p>",
        "photos_end": "<p>Who took the photos, where and when.</p>",
        "list_intro": "<p>Say why this list is worth reading in one sentence.</p>",
        "item": "<h2>{n}. A short, clear point</h2><p>Two or three sentences that explain it.</p>",
        "list_end": "<p>Which one will you try first? Tell us in the comments.</p>",
    },
    "hi": {
        "intro": "<p>एक-दो वाक्यों में बताइए कि पाठक इस लेख से क्या सीखेगा।</p>",
        "need": "आपको क्या चाहिए",
        "need_body": "<ul><li>पहली चीज़</li><li>दूसरी चीज़</li></ul>",
        "step": "चरण {n}",
        "step_body": "<p>इस चरण को समझाइए। ज़रूरत हो तो चित्र या कोड जोड़िए।</p>",
        "tip": "सुझाव",
        "tip_body": "<p>एक छोटा सुझाव जो पाठक का समय बचाए।</p>",
        "wrap": "<h2>आगे क्या करें</h2><p>कोई अभ्यास या संबंधित कोर्स सुझाइए।</p>",
        "news": "<p>पहले पैराग्राफ़ में: क्या हुआ, कब और कहाँ।</p>"
        "<h2>यह क्यों ज़रूरी है</h2><p>इससे किसे मदद मिलेगी और क्या बदलेगा।</p>"
        "<h2>आगे क्या</h2><p>तारीख़ें, लिंक या जुड़ने का तरीका।</p>",
        "story": "<p>किसी पल के बीच से शुरू कीजिए: एक जगह, एक व्यक्ति, एक मुश्किल।</p>"
        "<h2>मोड़</h2><p>क्या बदला?</p>",
        "quote": "कहानी की वह पंक्ति जो पाठक को याद रहे।",
        "story_end": "<h2>हमने क्या सीखा</h2><p>उस विचार के साथ ख़त्म कीजिए जो पाठक साथ ले जाए।</p>",
        "photos": "<p>कुछ शब्दों में माहौल बताइए। नीचे गैलरी जोड़िए और हर फ़ोटो का कैप्शन लिखिए।</p>",
        "photos_end": "<p>फ़ोटो किसने, कहाँ और कब लीं।</p>",
        "list_intro": "<p>एक वाक्य में बताइए कि यह सूची पढ़ने लायक क्यों है।</p>",
        "item": "<h2>{n}. एक छोटी, साफ़ बात</h2><p>दो-तीन वाक्यों में समझाइए।</p>",
        "list_end": "<p>आप सबसे पहले कौन-सा आज़माएँगे? कमेंट में बताइए।</p>",
    },
}


def body(template: str, language: str) -> list[Raw]:
    """The raw StreamField data of a template in `language` (English for unknown languages)."""
    t = TEXTS.get(language, TEXTS["en"])
    if template == "tutorial":
        steps = [_text(f"<h2>{t['step'].format(n=n)}</h2>{t['step_body']}") for n in (1, 2, 3)]
        return [
            _text(t["intro"]),
            _callout("note", t["need"], t["need_body"]),
            *steps,
            _callout("tip", t["tip"], t["tip_body"]),
            _text(t["wrap"]),
        ]
    if template == "news":
        return [_text(t["news"])]
    if template == "story":
        return [_text(t["story"]), _quote(t["quote"]), _text(t["story_end"])]
    if template == "photo-essay":
        return [_text(t["photos"]), _divider(), _text(t["photos_end"])]
    if template == "list":
        return [
            _text(t["list_intro"]),
            *(_text(t["item"].format(n=n)) for n in range(1, 6)),
            _text(t["list_end"]),
        ]
    return []
