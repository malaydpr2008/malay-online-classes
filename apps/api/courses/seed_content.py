"""Demo course content for development and CI (FR-032). Honest sample teaching text."""

from __future__ import annotations

from typing import Any

Raw = dict[str, Any]

OPTIONS = {
    "theme": "default",
    "spacing": "md",
    "width": "default",
    "anchor_id": "",
    "visible_on": "all",
}


def rich(html: str) -> Raw:
    return {"type": "rich_text", "value": {"body": html, "options": OPTIONS}}


def callout(kind: str, title: str, body: str) -> Raw:
    return {
        "type": "callout",
        "value": {"kind": kind, "title": title, "body": body, "options": OPTIONS},
    }


def code(language: str, source: str, filename: str = "") -> Raw:
    value = {"language": language, "filename": filename, "code": source, "highlight_lines": ""}
    return {"type": "code", "value": {**value, "options": OPTIONS}}


def math(latex: str, caption: str = "") -> Raw:
    return {"type": "math", "value": {"latex": latex, "caption": caption, "options": OPTIONS}}


def items(name: str, texts: list[str]) -> list[Raw]:
    return [{"type": name, "value": text} for text in texts]


SUBJECTS: list[Raw] = [
    {
        "slug": "mathematics",
        "colour": "navy",
        "icon": "calculator",
        "sort_order": 10,
        "en": {
            "name": "Mathematics",
            "short_description": "Numbers, algebra and geometry, step by step.",
        },
        "hi": {"name": "गणित", "short_description": "संख्याएँ, बीजगणित और ज्यामिति, क़दम-दर-क़दम।"},
    },
    {
        "slug": "computer",
        "colour": "emerald",
        "icon": "code",
        "sort_order": 20,
        "en": {
            "name": "Computer",
            "short_description": "Programming and everyday computer skills.",
        },
        "hi": {"name": "कंप्यूटर", "short_description": "प्रोग्रामिंग और रोज़मर्रा के कंप्यूटर कौशल।"},
    },
]

TAGS: list[Raw] = [
    {"slug": "beginner-friendly", "en": "Beginner friendly", "hi": "शुरुआती के लिए"},
    {"slug": "board-exam", "en": "Board exam", "hi": "बोर्ड परीक्षा"},
    {"slug": "practice", "en": "Practice", "hi": "अभ्यास"},
]

INSTRUCTOR: Raw = {
    "name": "Malay Online Classes team",
    "en": {
        "title": "Teachers at Malay Online Classes",
        "bio": "Our teachers write and review every lesson.",
    },
    "hi": {"title": "मलय ऑनलाइन क्लासेज़ के शिक्षक", "bio": "हमारे शिक्षक हर पाठ लिखते और जाँचते हैं।"},
}


def lesson(slug: str, en: tuple[str, list[Raw]], hi: tuple[str, list[Raw]]) -> Raw:
    return {
        "slug": slug,
        "en": {"title": en[0], "body": en[1]},
        "hi": {"title": hi[0], "body": hi[1]},
    }


ALGEBRA: Raw = {
    "slug": "algebra-basics",
    "format": "text",
    "subject": "mathematics",
    "tags": ["beginner-friendly", "board-exam"],
    "level": "beginner",
    "content_language": "bilingual",
    "colour": (11, 27, 63),
    "featured": True,
    "sort_priority": 10,
    "en": {
        "title": "Algebra basics",
        "subtitle": "Variables, expressions and simple equations",
        "short_description": "Learn what variables are, simplify expressions and solve simple equations.",
        "cover_alt": "Navy cover for the Algebra basics course",
        "outcomes": [
            "Explain what a variable stands for",
            "Simplify expressions by combining like terms",
            "Solve one-step and two-step equations",
            "Check a solution by substituting it back",
        ],
        "prerequisites": ["Comfortable with addition, subtraction, multiplication and division"],
        "audience": ["Students in classes 6 to 8", "Anyone restarting maths"],
        "about": [rich("<p>A short written course that builds algebra from the ground up.</p>")],
    },
    "hi": {
        "title": "बीजगणित की बुनियाद",
        "subtitle": "चर, व्यंजक और सरल समीकरण",
        "short_description": "चर क्या होते हैं, व्यंजकों को सरल करना और सरल समीकरण हल करना सीखें।",
        "cover_alt": "बीजगणित की बुनियाद कोर्स का नीला कवर",
        "outcomes": [
            "बताना कि चर किसका प्रतीक है",
            "समान पदों को जोड़कर व्यंजक सरल करना",
            "एक और दो चरण वाले समीकरण हल करना",
            "हल को वापस रखकर जाँचना",
        ],
        "prerequisites": ["जोड़, घटाना, गुणा और भाग की समझ"],
        "audience": ["कक्षा 6 से 8 के छात्र", "जो गणित फिर से शुरू कर रहे हैं"],
        "about": [rich("<p>एक छोटा लिखित कोर्स जो बीजगणित को शुरुआत से समझाता है।</p>")],
    },
    "chapters": [
        {
            "slug": "variables",
            "en": "Variables",
            "hi": "चर",
            "lessons": [
                lesson(
                    "what-is-a-variable",
                    (
                        "What is a variable?",
                        [
                            rich(
                                "<h2>A name for a number</h2><p>A variable is a letter, such as x, that stands for a number we do not know yet.</p><h2>Why letters?</h2><p>Letters let us write rules that work for every number.</p>"
                            )
                        ],
                    ),
                    (
                        "चर क्या है?",
                        [
                            rich(
                                "<h2>संख्या का एक नाम</h2><p>चर एक अक्षर है, जैसे x, जो ऐसी संख्या को दर्शाता है जिसे हम अभी नहीं जानते।</p><h2>अक्षर क्यों?</h2><p>अक्षरों से हम ऐसे नियम लिख सकते हैं जो हर संख्या पर लागू हों।</p>"
                            )
                        ],
                    ),
                ),
                lesson(
                    "writing-expressions",
                    (
                        "Writing expressions",
                        [
                            rich(
                                "<h2>From words to symbols</h2><p>“Five more than a number” is written x + 5.</p>"
                            ),
                            callout(
                                "tip",
                                "Tip",
                                "<p>Read the sentence slowly and replace each phrase.</p>",
                            ),
                        ],
                    ),
                    (
                        "व्यंजक लिखना",
                        [
                            rich(
                                "<h2>शब्दों से प्रतीकों तक</h2><p>“किसी संख्या से पाँच अधिक” को x + 5 लिखते हैं।</p>"
                            ),
                            callout("tip", "सुझाव", "<p>वाक्य धीरे पढ़ें और हर हिस्से को बदलें।</p>"),
                        ],
                    ),
                ),
            ],
        },
        {
            "slug": "expressions",
            "en": "Simplifying expressions",
            "hi": "व्यंजकों को सरल करना",
            "lessons": [
                lesson(
                    "like-terms",
                    (
                        "Like terms",
                        [
                            rich(
                                "<h2>What makes terms alike</h2><p>3x and 5x are like terms because they have the same variable. 3x + 5x = 8x.</p>"
                            )
                        ],
                    ),
                    (
                        "समान पद",
                        [
                            rich(
                                "<h2>पद समान कब होते हैं</h2><p>3x और 5x समान पद हैं क्योंकि उनमें एक ही चर है। 3x + 5x = 8x।</p>"
                            )
                        ],
                    ),
                ),
                lesson(
                    "brackets",
                    (
                        "Removing brackets",
                        [
                            rich(
                                "<h2>Multiply everything inside</h2><p>2(x + 3) = 2x + 6: the number outside multiplies each term inside.</p>"
                            )
                        ],
                    ),
                    (
                        "कोष्ठक हटाना",
                        [
                            rich(
                                "<h2>अंदर के हर पद से गुणा</h2><p>2(x + 3) = 2x + 6: बाहर की संख्या अंदर के हर पद से गुणा होती है।</p>"
                            )
                        ],
                    ),
                ),
            ],
        },
        {
            "slug": "equations",
            "en": "Simple equations",
            "hi": "सरल समीकरण",
            "lessons": [
                lesson(
                    "one-step-equations",
                    (
                        "One-step equations",
                        [
                            rich(
                                "<h2>Keep both sides balanced</h2><p>To solve x + 4 = 9, subtract 4 from both sides: x = 5.</p>"
                            )
                        ],
                    ),
                    (
                        "एक चरण वाले समीकरण",
                        [
                            rich(
                                "<h2>दोनों पक्ष संतुलित रखें</h2><p>x + 4 = 9 हल करने के लिए दोनों पक्षों से 4 घटाएँ: x = 5।</p>"
                            )
                        ],
                    ),
                ),
                lesson(
                    "two-step-equations",
                    (
                        "Two-step equations",
                        [
                            rich(
                                "<h2>Undo in reverse order</h2><p>For 2x + 1 = 7, subtract 1, then divide by 2: x = 3.</p><h2>Check your answer</h2><p>2 × 3 + 1 = 7, so x = 3 is correct.</p>"
                            ),
                            math(r"2x + 1 = 7 \;\Rightarrow\; x = \frac{7 - 1}{2} = 3"),
                        ],
                    ),
                    (
                        "दो चरण वाले समीकरण",
                        [
                            rich(
                                "<h2>उल्टे क्रम में हटाएँ</h2><p>2x + 1 = 7 के लिए 1 घटाएँ, फिर 2 से भाग दें: x = 3।</p><h2>उत्तर जाँचें</h2><p>2 × 3 + 1 = 7, इसलिए x = 3 सही है।</p>"
                            ),
                            math(r"2x + 1 = 7 \;\Rightarrow\; x = \frac{7 - 1}{2} = 3"),
                        ],
                    ),
                ),
            ],
        },
    ],
}

PYTHON: Raw = {
    "slug": "python-for-beginners",
    "format": "series",
    "subject": "computer",
    "tags": ["beginner-friendly", "practice"],
    "level": "beginner",
    "content_language": "en",
    "colour": (6, 95, 70),
    "featured": False,
    "sort_priority": 20,
    "en": {
        "title": "Python for beginners",
        "subtitle": "Your first programs",
        "short_description": "Write your first Python programs: printing, variables and simple decisions.",
        "cover_alt": "Green cover for the Python for beginners course",
        "outcomes": [
            "Run a Python program",
            "Store values in variables",
            "Make decisions with if",
            "Repeat steps with loops",
        ],
        "prerequisites": ["A computer with Python installed"],
        "audience": ["Complete beginners"],
        "about": [rich("<p>A gentle start to programming with Python.</p>")],
    },
    "hi": {
        "title": "शुरुआती लोगों के लिए पायथन",
        "subtitle": "आपके पहले प्रोग्राम",
        "short_description": "अपने पहले पायथन प्रोग्राम लिखें: प्रिंट करना, चर और सरल निर्णय।",
        "cover_alt": "शुरुआती लोगों के लिए पायथन कोर्स का हरा कवर",
        "outcomes": [
            "पायथन प्रोग्राम चलाना",
            "चरों में मान रखना",
            "if से निर्णय लेना",
            "लूप से चरण दोहराना",
        ],
        "prerequisites": ["पायथन इंस्टॉल किया हुआ कंप्यूटर"],
        "audience": ["बिल्कुल नए सीखने वाले"],
        "about": [rich("<p>पायथन के साथ प्रोग्रामिंग की आसान शुरुआत।</p>")],
    },
    "chapters": [
        {
            "slug": "getting-started",
            "en": "Getting started",
            "hi": "शुरुआत",
            "lessons": [
                lesson(
                    "hello-world",
                    (
                        "Hello, world",
                        [
                            rich(
                                '<h2>Your first line</h2><p>print("Hello, world") shows text on the screen.</p>'
                            ),
                            code("python", 'print("Hello, world")', "hello.py"),
                        ],
                    ),
                    (
                        "हैलो, वर्ल्ड",
                        [
                            rich(
                                '<h2>आपकी पहली पंक्ति</h2><p>print("Hello, world") स्क्रीन पर लिखा हुआ दिखाता है।</p>'
                            ),
                            code("python", 'print("Hello, world")', "hello.py"),
                        ],
                    ),
                ),
                lesson(
                    "variables",
                    (
                        "Variables",
                        [
                            rich(
                                "<h2>Naming values</h2><p>age = 14 stores the number 14 under the name age.</p>"
                            )
                        ],
                    ),
                    (
                        "चर",
                        [
                            rich(
                                "<h2>मानों को नाम देना</h2><p>age = 14 संख्या 14 को age नाम से रखता है।</p>"
                            )
                        ],
                    ),
                ),
            ],
        },
        {
            "slug": "decisions-and-loops",
            "en": "Decisions and loops",
            "hi": "निर्णय और लूप",
            "lessons": [
                lesson(
                    "if-statements",
                    (
                        "Making decisions",
                        [
                            rich(
                                '<h2>if and else</h2><p>if age >= 18: print("Adult") runs the print only when the condition is true.</p>'
                            )
                        ],
                    ),
                    (
                        "निर्णय लेना",
                        [
                            rich(
                                '<h2>if और else</h2><p>if age >= 18: print("Adult") तभी चलता है जब शर्त सही हो।</p>'
                            )
                        ],
                    ),
                ),
                lesson(
                    "loops",
                    (
                        "Repeating with loops",
                        [
                            rich(
                                "<h2>for loops</h2><p>for i in range(3): print(i) prints 0, 1 and 2.</p>"
                            )
                        ],
                    ),
                    (
                        "लूप से दोहराना",
                        [
                            rich(
                                "<h2>for लूप</h2><p>for i in range(3): print(i) 0, 1 और 2 छापता है।</p>"
                            )
                        ],
                    ),
                ),
            ],
        },
    ],
}

COURSES: list[Raw] = [ALGEBRA, PYTHON]

PATH: Raw = {
    "slug": "first-steps",
    "level": "beginner",
    "featured": True,
    "colour": (180, 83, 9),
    "courses": [("algebra-basics", "en", "hi"), ("python-for-beginners", "en", "hi")],
    "notes": {
        "en": ["Start here", "Do this after Algebra basics"],
        "hi": ["यहाँ से शुरू करें", "बीजगणित की बुनियाद के बाद करें"],
    },
    "en": {
        "title": "First steps",
        "description": "Two short courses to start learning maths and coding.",
        "cover_alt": "Saffron cover for the First steps path",
    },
    "hi": {
        "title": "पहले क़दम",
        "description": "गणित और कोडिंग सीखना शुरू करने के लिए दो छोटे कोर्स।",
        "cover_alt": "पहले क़दम पाथ का केसरिया कवर",
    },
}
