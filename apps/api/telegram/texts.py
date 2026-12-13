"""Every bot message, in English and Hindi (contracts/bot.md). Plain text, no markup: a name can't
break the formatting. `tests/test_texts.py` keeps both languages in step.

A changed consent text (on the website: `me.telegram.consent`) raises CONSENT_VERSION.
"""

from __future__ import annotations

from django.conf import settings

CONSENT_VERSION = "1"

# (English, Hindi)
BUTTONS: dict[str, tuple[str, str]] = {
    "share_phone": ("Share my phone number", "मेरा फ़ोन नंबर साझा करें"),
    "not_mine": ("This is not my account", "यह मेरा खाता नहीं है"),
    # under an event (slice 022); short, because three share one line of a phone
    "going": ("✅ Going", "✅ आएँगे"),
    "maybe": ("🤔 Maybe", "🤔 शायद"),
    "not_going": ("❌ Can't", "❌ नहीं"),
    "event_link": ("Open the link", "लिंक खोलें"),
    # under an automatic post (slice 023)
    "auto_course": ("Open the course", "कोर्स खोलें"),
    "auto_masterclass": ("Watch it", "देखें"),
    "auto_article": ("Read the article", "लेख पढ़ें"),
    "auto_question": ("Watch the answer", "उत्तर देखें"),
    "auto_lessons": ("Open the course", "कोर्स खोलें"),
}

TEXTS: dict[str, tuple[str, str]] = {
    "connected": (
        "This Telegram is now connected to {account} on malayonlineclasses.in.\n\n"
        "Tap “Share my phone number” to verify your number. It's optional.\n\n"
        "Send /stop any time to stop updates.",
        "यह Telegram अब malayonlineclasses.in पर {account} से जुड़ गया है।\n\n"
        "अपना नंबर सत्यापित करने के लिए “मेरा फ़ोन नंबर साझा करें” दबाएँ। यह ज़रूरी नहीं है।\n\n"
        "अपडेट बंद करने के लिए कभी भी /stop भेजें।",
    ),
    "phone_verified": (
        "Thank you! Your phone number is verified.",
        "धन्यवाद! आपका फ़ोन नंबर सत्यापित हो गया है।",
    ),
    "phone_saved": (
        "Thank you! We saved this number to your profile and verified it.",
        "धन्यवाद! हमने यह नंबर आपकी प्रोफ़ाइल में जोड़कर सत्यापित कर दिया है।",
    ),
    "phone_mismatch": (
        "This number is different from the one on your profile, so it isn't verified. "
        "You can change it at {url} and share again.",
        "यह नंबर आपकी प्रोफ़ाइल के नंबर से अलग है, इसलिए सत्यापित नहीं हुआ। "
        "आप इसे {url} पर बदलकर दोबारा साझा कर सकते हैं।",
    ),
    "own_number_only": (
        "Please share your own number with the button below.",
        "कृपया नीचे दिए बटन से अपना ही नंबर साझा करें।",
    ),
    "updates_off": (
        "Updates are off. We won't message you. Send /start to turn them on again.",
        "अपडेट बंद हैं। अब हम आपको संदेश नहीं भेजेंगे। फिर से चालू करने के लिए /start भेजें।",
    ),
    "updates_on": (
        "Updates are on. Send /stop any time to stop them.",
        "अपडेट चालू हैं। बंद करने के लिए कभी भी /stop भेजें।",
    ),
    "disconnected": (
        "Disconnected. This Telegram is no longer linked to a website account.",
        "कनेक्शन हटा दिया गया है। यह Telegram अब वेबसाइट के किसी खाते से जुड़ा नहीं है।",
    ),
    "code_expired": (
        "This link has expired or was already used. Get a new one at {url}",
        "यह लिंक समाप्त हो गया है या पहले इस्तेमाल हो चुका है। नया लिंक यहाँ लें: {url}",
    ),
    "taken": (
        "This Telegram is already connected to another account. Send /disconnect first, then open "
        "the link again from the website.",
        "यह Telegram पहले से किसी दूसरे खाते से जुड़ा है। पहले /disconnect भेजें, फिर वेबसाइट से लिंक दोबारा खोलें।",
    ),
    "register_first": (
        "Welcome! Register at {url} first, then connect Telegram from your account.",
        "स्वागत है! पहले {url} पर पंजीकरण करें, फिर अपने खाते से Telegram जोड़ें।",
    ),
    "help": (
        "I send updates from Malay Online Classes. /stop turns them off, /start turns them on, "
        "/disconnect removes the connection.",
        "मैं मलय ऑनलाइन क्लासेस के अपडेट भेजता हूँ। /stop से अपडेट बंद, /start से चालू, और "
        "/disconnect से कनेक्शन हट जाता है।",
    ),
    # joining our groups (slice 021)
    "join_approved": ("You're in: {chat}.", "आप {chat} में जुड़ गए हैं।"),
    "join_waiting": (
        "Thank you! Our team will look at your request to join {chat}. "
        "Filling in your profile helps: {url}",
        "धन्यवाद! हमारी टीम {chat} में जुड़ने का आपका अनुरोध देखेगी। अपनी प्रोफ़ाइल भरने से मदद मिलती है: {url}",
    ),
    "join_register": (
        "This group is for registered members. Register at {url}, connect Telegram from your "
        "account, then tap the link again.",
        "यह समूह पंजीकृत सदस्यों के लिए है। {url} पर पंजीकरण करें, अपने खाते से Telegram जोड़ें, "
        "फिर लिंक दोबारा दबाएँ।",
    ),
    "groups": ("Your groups:\n\n{list}", "आपके समूह:\n\n{list}"),
    "groups_none": ("There are no groups for you yet.", "अभी आपके लिए कोई समूह नहीं है।"),
    # events (slice 022)
    "event_tomorrow": ("Reminder: tomorrow", "याद दिला दें: कल"),
    "event_today": ("Reminder: today", "याद दिला दें: आज"),
    "event_soon": ("Starting in one hour", "एक घंटे में शुरू"),
    "event_changed": ("Changed", "बदलाव"),
    "event_cancelled": ("Cancelled", "रद्द"),
    # what a tap says (up to 200 characters with `answer_register` behind it)
    "answer_going": ("You're going. See you there!", "आपका आना नोट हो गया। मिलते हैं!"),
    "answer_maybe": ("Noted: maybe.", "नोट हो गया: शायद।"),
    "answer_not_going": ("Noted: you can't come.", "नोट हो गया: आप नहीं आ सकते।"),
    "answer_register": (
        "Register on our website and connect Telegram to get a reminder.",
        "याद दिलाने के लिए हमारी वेबसाइट पर पंजीकरण करें और Telegram जोड़ें।",
    ),
    "answer_started": (
        "This event has already started.",
        "यह कार्यक्रम शुरू हो चुका है।",
    ),
    "answer_cancelled": ("This event was cancelled.", "यह कार्यक्रम रद्द हो गया है।"),
    "answer_preview": (
        "This is only a preview. The buttons work once the event is announced.",
        "यह केवल झलक है। कार्यक्रम की घोषणा के बाद बटन काम करेंगे।",
    ),
    # automatic posts (slice 023); an article and an Answer start with their own title
    "auto_course": ("🎓 New course: {title}", "🎓 नया कोर्स: {title}"),
    "auto_masterclass": ("🎓 New masterclass: {title}", "🎓 नई मास्टरक्लास: {title}"),
    "auto_answer": (
        "A new video answer is on our website.",
        "नया वीडियो उत्तर हमारी वेबसाइट पर है।",
    ),
    "auto_lesson": ("▶️ New lesson in {title}", "▶️ {title} में नया पाठ"),
    "auto_lessons": ("▶️ {number} new lessons in {title}", "▶️ {title} में {number} नए पाठ"),
    "auto_more": ("and {number} more", "और {number}"),
    # The institute service of Shreeji Tutorials, formerly Vidya Setu (slice 024; 026c);
    # `…_subject` is the email's
    "setu_code": (
        "{code} is your code for Shreeji Tutorials. It works for 10 minutes.\n\n"
        "Never give it to anybody, not even to us. If you didn't ask for it, change your password.",
        "{code} Shreeji Tutorials के लिए आपका कोड है। यह 10 मिनट तक चलेगा।\n\n"
        "यह कोड किसी को न बताएँ, हमें भी नहीं। अगर आपने यह नहीं माँगा, तो अपना पासवर्ड बदल लें।",
    ),
    "setu_applied_subject": (
        "New institute for Shreeji Tutorials: {name}",
        "Shreeji Tutorials के लिए नया संस्थान: {name}",
    ),
    "setu_applied": (
        "{name} ({city}) wants to open an institute with Shreeji "
        "Tutorials. Look at the application: {url}",
        "{name} ({city}) Shreeji Tutorials के साथ संस्थान खोलना चाहता है। आवेदन देखें: {url}",
    ),
    "setu_approved_subject": ("{name} is approved", "{name} को मंज़ूरी मिल गई"),
    "setu_approved": (
        "Welcome to Shreeji Tutorials! {name} is approved and you are its head. Open it: {url}",
        "Shreeji Tutorials में आपका स्वागत है! {name} को मंज़ूरी मिल गई "
        "है और आप इसके प्रमुख हैं। यहाँ खोलें: {url}",
    ),
    "setu_declined_subject": ("About your application: {name}", "आपके आवेदन के बारे में: {name}"),
    "setu_declined": (
        "We can't approve {name} yet. The reason: {reason}\n\n"
        "You can correct the application and send it again: {url}",
        "हम अभी {name} को मंज़ूरी नहीं दे सकते। कारण: {reason}\n\nआप आवेदन सुधारकर दोबारा भेज सकते हैं: {url}",
    ),
    "setu_paused_subject": ("{name} is paused", "{name} रोका गया है"),
    "setu_paused": (
        "{name} is paused in Shreeji Tutorials. The reason: {reason}\n\n"
        "You can still read everything, but change nothing: {url}",
        "Shreeji Tutorials में {name} को रोका गया है। कारण: {reason}\n\n"
        "आप सब कुछ पढ़ सकते हैं, पर बदल नहीं सकते: {url}",
    ),
    "setu_resumed_subject": ("{name} is open again", "{name} फिर से खुल गया है"),
    "setu_resumed": (
        "{name} is open again in Shreeji Tutorials. You can work as before: {url}",
        "Shreeji Tutorials में {name} फिर से खुल गया है। आप पहले की तरह काम कर सकते हैं: {url}",
    ),
    "setu_joined": (
        "{person} accepted an invitation to {name}: {roles}.\n\nNot the right person? {url}",
        "{person} ने {name} का निमंत्रण स्वीकार किया: {roles}।\n\nसही व्यक्ति नहीं है? {url}",
    ),
    "setu_page_sent_subject": (
        "A public page to check: {name}",
        "एक सार्वजनिक पेज जाँचना है: {name}",
    ),
    "setu_page_sent": (
        "{name} sent its public page for your check. Look at it and publish it: {url}",
        "{name} ने अपना सार्वजनिक पेज जाँच के लिए भेजा है। देखें और प्रकाशित करें: {url}",
    ),
    "setu_page_live_subject": ("The page of {name} is public", "{name} का पेज सार्वजनिक है"),
    "setu_page_live": (
        "The page of {name} is public now. Share it: {url}",
        "{name} का पेज अब सार्वजनिक है। इसे साझा करें: {url}",
    ),
    "setu_page_returned_subject": (
        "Please change the page of {name}",
        "{name} का पेज कृपया बदलें",
    ),
    "setu_page_returned": (
        "The page of {name} can't be public yet. The reason: {reason}\n\n"
        "Change it and send it again: {url}",
        "{name} का पेज अभी सार्वजनिक नहीं हो सकता। कारण: {reason}\n\nइसे बदलें और दोबारा भेजें: {url}",
    ),
    # slice 025: never the student's name, age or phone
    "setu_reg_new_subject": ("New registration at {name}", "{name} में नया पंजीकरण"),
    "setu_reg_new": (
        "A new registration came to {name}. Look at it and call: {url}",
        "{name} में एक नया पंजीकरण आया है। देखें और फ़ोन करें: {url}",
    ),
    "setu_reg_accepted_subject": (
        "{name} accepted the registration",
        "{name} ने पंजीकरण स्वीकार किया",
    ),
    "setu_reg_accepted": (
        "{name} accepted the registration. The course, batch and times are in your account: {url}",
        "{name} ने पंजीकरण स्वीकार कर लिया है। कोर्स, बैच और समय आपके खाते में हैं: {url}",
    ),
    "setu_reg_waiting": (
        "{name} put the registration on the waiting list. They tell you when a seat is free: {url}",
        "{name} ने पंजीकरण को प्रतीक्षा सूची में रखा है। सीट मिलने पर वे आपको बताएँगे: {url}",
    ),
    "setu_reg_declined_subject": (
        "About your registration at {name}",
        "{name} में आपके पंजीकरण के बारे में",
    ),
    "setu_reg_declined": (
        "{name} can't accept the registration. The reason: {reason}\n\n{url}",
        "{name} पंजीकरण स्वीकार नहीं कर सकता। कारण: {reason}\n\n{url}",
    ),
    "setu_batch": (
        "{name} changed the batch. The new times are in your account: {url}",
        "{name} ने बैच बदला है। नया समय आपके खाते में है: {url}",
    ),
    "test": (
        "Test message from Malay Online Classes. Telegram is working.",
        "मलय ऑनलाइन क्लासेस का परीक्षण संदेश। Telegram काम कर रहा है।",
    ),
}

# The menu Telegram shows beside the message box
COMMANDS: dict[str, tuple[str, str]] = {
    "groups": ("Your groups and how to join", "आपके समूह और उनमें जुड़ने के लिंक"),
    "start": ("Turn updates on", "अपडेट चालू करें"),
    "stop": ("Stop updates", "अपडेट बंद करें"),
    "disconnect": ("Disconnect from the website", "वेबसाइट से कनेक्शन हटाएँ"),
}


def _in(pair: tuple[str, str], language: str) -> str:
    return pair[1] if language == "hi" else pair[0]


def text(key: str, language: str, **params: str) -> str:
    return _in(TEXTS[key], language).format(**params)


def button(key: str, language: str) -> str:
    return _in(BUTTONS[key], language)


def commands(language: str) -> list[dict[str, str]]:
    return [
        {"command": name, "description": _in(pair, language)} for name, pair in COMMANDS.items()
    ]


def site_url(path: str, language: str) -> str:
    prefix = "/hi" if language == "hi" else ""
    return f"{settings.SITE_URL}{prefix}{path}"
