# Contract: the bot

## Webhook: `POST /api/v1/telegram/webhook/`
No session, no CSRF, not in the OpenAPI schema. Header `X-Telegram-Bot-Api-Secret-Token` must match, else 403 (404 when
no token is set). Answers 200 with an empty body for every update it accepted, repeated, ignored or failed to handle;
500 only when the database is unavailable.

## What it understands (private chats only; everything else is `ignored`)
| Update | From | Effect | Answer |
|---|---|---|---|
| `/start <code>` | anyone | Connects (code valid, Telegram account free) | `connected` + keyboard |
| | | Expired, used or unknown code | `code_expired` |
| | connected | The same link pressed again: nothing changes | `help` |
| | | This Telegram is connected to another account | `taken` |
| `/start` | connected | Updates on (consent `given` if they were off) | `updates_on` |
| | stranger | | `register_first` |
| contact, own (`user_id` = sender) | connected | Same as profile, or profile empty → verified | `phone_verified` / `phone_saved` |
| | | Different | `phone_mismatch` |
| contact, not own | connected | | `own_number_only` |
| `/stop` | connected | Updates off (consent `withdrawn`) | `updates_off` |
| `/disconnect`, "This is not my account" (en or hi) | connected | Connection removed | `disconnected` |
| any other message | connected / stranger | | `help` / `register_first` |
| `my_chat_member` → `kicked` | connected | `blocked_at` set | none |
| `my_chat_member` → `member` | connected | `blocked_at` cleared | none |

At most 20 answers a minute to one chat; beyond that updates are handled without an answer.

## Texts (draft, for the owner's and the lawyer's check)
| Key | English | हिन्दी |
|---|---|---|
| `connected` | This Telegram is now connected to {account} on malayonlineclasses.in. Tap "Share my phone number" to verify your number. It's optional. Send /stop any time to stop updates. | यह Telegram अब malayonlineclasses.in पर {account} से जुड़ गया है। अपना नंबर सत्यापित करने के लिए "मेरा फ़ोन नंबर साझा करें" दबाएँ। यह ज़रूरी नहीं है। अपडेट बंद करने के लिए कभी भी /stop भेजें। |
| `phone_verified` | Thank you! Your phone number is verified. | धन्यवाद! आपका फ़ोन नंबर सत्यापित हो गया है। |
| `phone_saved` | Thank you! We saved this number to your profile and verified it. | धन्यवाद! हमने यह नंबर आपकी प्रोफ़ाइल में जोड़कर सत्यापित कर दिया है। |
| `phone_mismatch` | This number is different from the one on your profile, so it isn't verified. You can change it at {url} and share again. | यह नंबर आपकी प्रोफ़ाइल के नंबर से अलग है, इसलिए सत्यापित नहीं हुआ। आप इसे {url} पर बदलकर दोबारा साझा कर सकते हैं। |
| `own_number_only` | Please share your own number with the button below. | कृपया नीचे दिए बटन से अपना ही नंबर साझा करें। |
| `updates_off` | Updates are off. We won't message you. Send /start to turn them on again. | अपडेट बंद हैं। अब हम आपको संदेश नहीं भेजेंगे। फिर से चालू करने के लिए /start भेजें। |
| `updates_on` | Updates are on. Send /stop any time to stop them. | अपडेट चालू हैं। बंद करने के लिए कभी भी /stop भेजें। |
| `disconnected` | Disconnected. This Telegram is no longer linked to a website account. | कनेक्शन हटा दिया गया है। यह Telegram अब वेबसाइट के किसी खाते से जुड़ा नहीं है। |
| `code_expired` | This link has expired or was already used. Get a new one at {url} | यह लिंक समाप्त हो गया है या पहले इस्तेमाल हो चुका है। नया लिंक यहाँ लें: {url} |
| `taken` | This Telegram is already connected to another account. Send /disconnect first, then open the link again from the website. | यह Telegram पहले से किसी दूसरे खाते से जुड़ा है। पहले /disconnect भेजें, फिर वेबसाइट से लिंक दोबारा खोलें। |
| `register_first` | Welcome! Register at {url} first, then connect Telegram from your account. | स्वागत है! पहले {url} पर पंजीकरण करें, फिर अपने खाते से Telegram जोड़ें। |
| `help` | I send updates from Malay Online Classes. /stop turns them off, /start turns them on, /disconnect removes the connection. | मैं मलय ऑनलाइन क्लासेस के अपडेट भेजता हूँ। /stop से अपडेट बंद, /start से चालू, और /disconnect से कनेक्शन हट जाता है। |
| `test` | Test message from Malay Online Classes. Telegram is working. | मलय ऑनलाइन क्लासेस का परीक्षण संदेश। Telegram काम कर रहा है। |

`{account}`: "Priya S. (p***@example.com)", or the partly hidden email alone without a name.

Website consent (`me.telegram.consent` + `consentHint`; changing it raises `CONSENT_VERSION`): "Send me updates on
Telegram" with "New classes, lessons and announcements from Malay Online Classes. You can stop any time, here or by
sending /stop to our bot." / "मुझे Telegram पर अपडेट भेजें" with "Malay Online Classes की नई कक्षाएँ, पाठ और सूचनाएँ। आप इन्हें
कभी भी बंद कर सकते हैं: यहाँ से, या हमारे बॉट को /stop भेजकर।"

## Sending: task `telegram.send` (default queue)
403 → `blocked_at` set, stop. 429 → wait `retry_after`, not counted as a failure, at most 5 times. Network or 5xx → 3
retries (5, 20, 60 s). Other 4xx → logged with the method and Telegram's error code. Logs never hold the token, chat id,
name, phone or text.
