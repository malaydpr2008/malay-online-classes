# Contract: Telegram → Automatic posts (permission `telegram.run_telegram`, hidden without a token)

Order in the menu: Posts · Messages to members · Events · Saved texts · **Automatic posts** · Chats · Join requests.

| Address (`/cms-admin/`) | What |
|---|---|
| `telegram/automatic/` | For each kind: Nothing / Make a draft, I press send / Send it by itself, and the chats. POST `action=rules`. Below: the language of each chat, POST `action=languages` |
| `snippets/telegram/post/?status=auto` | The automatic drafts waiting; "Needs your attention" → "Automatic Telegram posts to check" leads here |
| `telegram/posts/<id>/` (exists) | For an automatic post: why it was made with a button to the page, both languages as Telegram shows them, the language of each chat |
| `snippets/telegram/post/edit/<id>/` (exists) | For an automatic post: the chats, the text, the Hindi text, silent, pin |

## What the bot writes

| Kind | English | हिन्दी | Button |
|---|---|---|---|
| Course | 🎓 **New course: {title}** + short description | 🎓 **नया कोर्स: {title}** | Open the course · कोर्स खोलें |
| Masterclass | 🎓 **New masterclass: {title}** + short description | 🎓 **नई मास्टरक्लास: {title}** | Watch it · देखें |
| Article | 📝 **{title}** + the sentence under the title | 📝 **{title}** | Read the article · लेख पढ़ें |
| Answer | ❓ **{title}** + "A new video answer is on our website." | ❓ **{title}** + "नया वीडियो उत्तर हमारी वेबसाइट पर है।" | Watch the answer · उत्तर देखें |
| Lessons | ▶️ **3 new lessons in {course}** + up to 10 titles, "and 5 more" | ▶️ **{course} में 3 नए पाठ** … "और 5" | Open the course · कोर्स खोलें |
