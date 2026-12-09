# Slice 019 (member profiles): the starting questions (spec FR-012, research R8), all optional, in English and
# Hindi, and the Admin role's right to edit them (FR-018). Re-running changes nothing: questions and choices are
# found by key, and wording an Admin has changed since is kept.

from django.db import migrations

STATES = [
    ("andhra-pradesh", "Andhra Pradesh", "आंध्र प्रदेश"),
    ("arunachal-pradesh", "Arunachal Pradesh", "अरुणाचल प्रदेश"),
    ("assam", "Assam", "असम"),
    ("bihar", "Bihar", "बिहार"),
    ("chhattisgarh", "Chhattisgarh", "छत्तीसगढ़"),
    ("goa", "Goa", "गोवा"),
    ("gujarat", "Gujarat", "गुजरात"),
    ("haryana", "Haryana", "हरियाणा"),
    ("himachal-pradesh", "Himachal Pradesh", "हिमाचल प्रदेश"),
    ("jharkhand", "Jharkhand", "झारखंड"),
    ("karnataka", "Karnataka", "कर्नाटक"),
    ("kerala", "Kerala", "केरल"),
    ("madhya-pradesh", "Madhya Pradesh", "मध्य प्रदेश"),
    ("maharashtra", "Maharashtra", "महाराष्ट्र"),
    ("manipur", "Manipur", "मणिपुर"),
    ("meghalaya", "Meghalaya", "मेघालय"),
    ("mizoram", "Mizoram", "मिज़ोरम"),
    ("nagaland", "Nagaland", "नागालैंड"),
    ("odisha", "Odisha", "ओडिशा"),
    ("punjab", "Punjab", "पंजाब"),
    ("rajasthan", "Rajasthan", "राजस्थान"),
    ("sikkim", "Sikkim", "सिक्किम"),
    ("tamil-nadu", "Tamil Nadu", "तमिलनाडु"),
    ("telangana", "Telangana", "तेलंगाना"),
    ("tripura", "Tripura", "त्रिपुरा"),
    ("uttar-pradesh", "Uttar Pradesh", "उत्तर प्रदेश"),
    ("uttarakhand", "Uttarakhand", "उत्तराखंड"),
    ("west-bengal", "West Bengal", "पश्चिम बंगाल"),
    ("andaman-nicobar", "Andaman and Nicobar Islands", "अंडमान और निकोबार द्वीपसमूह"),
    ("chandigarh", "Chandigarh", "चंडीगढ़"),
    ("dadra-nagar-haveli-daman-diu", "Dadra and Nagar Haveli and Daman and Diu", "दादरा और नगर हवेली और दमन और दीव"),
    ("delhi", "Delhi", "दिल्ली"),
    ("jammu-kashmir", "Jammu and Kashmir", "जम्मू और कश्मीर"),
    ("ladakh", "Ladakh", "लद्दाख"),
    ("lakshadweep", "Lakshadweep", "लक्षद्वीप"),
    ("puducherry", "Puducherry", "पुडुचेरी"),
    ("outside-india", "Outside India", "भारत से बाहर"),
]

CLASSES = [(f"class-{n}", f"Class {n}", f"कक्षा {n}") for n in range(1, 13)] + [
    ("undergraduate", "College (undergraduate)", "कॉलेज (स्नातक)"),
    ("postgraduate", "Postgraduate", "स्नातकोत्तर"),
    ("competitive-exam", "Competitive exam preparation", "प्रतियोगी परीक्षा की तैयारी"),
    ("other", "Other", "अन्य"),
]

# key, kind, English, Hindi, hint English, hint Hindi, longest text, choices
QUESTIONS = [
    ("city", "text", "City / town", "शहर / कस्बा", "For example: Dungarpur", "जैसे: डूंगरपुर", 80, []),
    ("state", "choice", "State", "राज्य", "", "", 120, STATES),
    (
        "i-am",
        "choice",
        "I am a",
        "मैं हूँ",
        "",
        "",
        120,
        [
            ("student", "Student", "विद्यार्थी"),
            ("parent", "Parent", "अभिभावक"),
            ("teacher", "Teacher", "शिक्षक"),
            ("professional", "Working professional", "कामकाजी"),
            ("other", "Other", "अन्य"),
        ],
    ),
    ("class", "choice", "Class / course / exam", "कक्षा / कोर्स / परीक्षा", "", "", 120, CLASSES),
    (
        "school",
        "text",
        "School / college / institute",
        "स्कूल / कॉलेज / संस्थान",
        "For example: Shreeji Tutorials",
        "जैसे: श्रीजी ट्यूटोरियल्स",
        120,
        [],
    ),
    ("subjects", "subjects", "Subjects you like", "पसंद के विषय", "", "", 120, []),
    ("want-to-learn", "text", "What do you want to learn?", "आप क्या सीखना चाहते हैं?", "", "", 200, []),
    (
        "heard-from",
        "choice",
        "How did you hear about us?",
        "आपको हमारे बारे में कैसे पता चला?",
        "",
        "",
        120,
        [
            ("friend-family", "Friends or family", "दोस्त या परिवार"),
            ("youtube", "YouTube", "यूट्यूब"),
            ("whatsapp", "WhatsApp", "व्हाट्सऐप"),
            ("facebook-instagram", "Facebook or Instagram", "फ़ेसबुक या इंस्टाग्राम"),
            ("google", "Google search", "गूगल सर्च"),
            ("shreeji-tutorials", "Shreeji Tutorials", "श्रीजी ट्यूटोरियल्स"),
            ("other", "Other", "अन्य"),
        ],
    ),
]

EDITORS = ("Super Admin", "Admin")
PERMISSIONS = ("view_profilequestion", "add_profilequestion", "change_profilequestion")


def create_questions(apps, schema_editor):
    Question = apps.get_model("profiles", "ProfileQuestion")
    Choice = apps.get_model("profiles", "ProfileChoice")
    for order, (key, kind, en, hi, hint_en, hint_hi, longest, choices) in enumerate(QUESTIONS, start=1):
        question, _ = Question.objects.get_or_create(
            key=key,
            defaults={
                "kind": kind,
                "label_en": en,
                "label_hi": hi,
                "hint_en": hint_en,
                "hint_hi": hint_hi,
                "max_length": longest,
                "sort_order": order * 10,
            },
        )
        for position, (choice_key, choice_en, choice_hi) in enumerate(choices):
            Choice.objects.get_or_create(
                question=question,
                key=choice_key,
                defaults={"label_en": choice_en, "label_hi": choice_hi, "sort_order": position},
            )
    student = Choice.objects.get(question__key="i-am", key="student")
    Question.objects.filter(key="class", shown_if__isnull=True).update(shown_if=student)


def grant(apps, schema_editor):
    ContentType = apps.get_model("contenttypes", "ContentType")
    Permission = apps.get_model("auth", "Permission")
    Group = apps.get_model("auth", "Group")
    content_type, _ = ContentType.objects.get_or_create(app_label="profiles", model="profilequestion")
    permissions = [
        Permission.objects.get_or_create(
            content_type=content_type,
            codename=codename,
            defaults={"name": f"Can {codename.split('_')[0]} profile question"},
        )[0]
        for codename in PERMISSIONS
    ]
    for group in Group.objects.filter(name__in=EDITORS):
        group.permissions.add(*permissions)


def revoke(apps, schema_editor):
    Permission = apps.get_model("auth", "Permission")
    Group = apps.get_model("auth", "Group")
    permissions = Permission.objects.filter(
        content_type__app_label="profiles", codename__in=PERMISSIONS
    )
    for group in Group.objects.filter(name__in=EDITORS):
        group.permissions.remove(*permissions)


class Migration(migrations.Migration):
    dependencies = [
        ("profiles", "0001_initial"),
        ("accounts", "0006_profile_fields"),
    ]

    operations = [
        migrations.RunPython(create_questions, migrations.RunPython.noop),
        migrations.RunPython(grant, revoke),
    ]
