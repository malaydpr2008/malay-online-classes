# Contract: answers to events (adds to 020's and 021's contracts/bot.md)

`allowed_updates` gains `callback_query`.

| Tap (`callback_data`) | When | Effect | Shown to the person (`answerCallbackQuery`) |
|---|---|---|---|
| `e:<id>:g` · `m` · `n` | announced, not started | The answer is stored or changed; the numbers follow | `answer_going` · `answer_maybe` · `answer_not_going` |
| | same, a visitor | as above, without who they are | the same + `answer_register`, once Telegram is open to members (D10) |
| | started or over | nothing | `answer_started` |
| | cancelled | nothing | `answer_cancelled` |
| | not announced yet ("Send to me only") | nothing | `answer_preview` |
| anything else | | nothing | empty, so that the button stops waiting |

| Key | English | हिन्दी |
|---|---|---|
| `going` | ✅ Going | ✅ आएँगे |
| `maybe` | 🤔 Maybe | 🤔 शायद |
| `not_going` | ❌ Can't | ❌ नहीं |
| `event_link` | Open the link | लिंक खोलें |
| `answer_going` | You're going. See you there! | आपका आना नोट हो गया। मिलते हैं! |
| `answer_maybe` | Noted: maybe. | नोट हो गया: शायद। |
| `answer_not_going` | Noted: you can't come. | नोट हो गया: आप नहीं आ सकते। |
| `answer_register` | Register on our website and connect Telegram to get a reminder. | याद दिलाने के लिए हमारी वेबसाइट पर पंजीकरण करें और Telegram जोड़ें। |
| `answer_started` | This event has already started. | यह कार्यक्रम शुरू हो चुका है। |
| `answer_cancelled` | This event was cancelled. | यह कार्यक्रम रद्द हो गया है। |
| `answer_preview` | This is only a preview. The buttons work once the event is announced. | यह केवल झलक है। कार्यक्रम की घोषणा के बाद बटन काम करेंगे। |
| `event_tomorrow` | Reminder: tomorrow | याद दिला दें: कल |
| `event_today` | Reminder: today | याद दिला दें: आज |
| `event_soon` | Starting in one hour | एक घंटे में शुरू |
| `event_changed` | Changed | बदलाव |
| `event_cancelled` | Cancelled | रद्द |

The announcement (its picture above it, if there is one):

```
<b>Title</b>
🗓 Sat 12 Dec 2026, 5:00 pm – 6:00 pm (India time)
📍 Place

Text

[✅ Going · 12] [🤔 Maybe · 3] [❌ Can't · 1]
[Open the link]
```
A cancelled one starts with "❌ Cancelled" and has no buttons. A number that is zero is left out ("🤔 Maybe").

The tap is answered in the webhook's own response (`{"method": "answerCallbackQuery", …}`): no separate call, no queue,
and the person sees it at once. A reminder sent to a member has only the link button: numbers there would go stale.
