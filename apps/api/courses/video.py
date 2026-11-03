"""The playable video of a lesson (004 contracts/videos-api.md, research R11/R12).

Markers come from the served (translated) lesson; captions and transcripts are synchronised from the
English source. Transcript order: this language's transcript, then its captions, then English
(flagged as a fallback).
"""

from __future__ import annotations

from typing import Any

from videos.playable import Caption, playable

from .models import LessonCaption, LessonPage, LessonTranscript

LANGUAGE_NAMES = {
    "en": {"en": "English", "hi": "Hindi"},
    "hi": {"en": "अंग्रेज़ी", "hi": "हिन्दी"},
}


def _caption_cues(caption: LessonCaption) -> list[dict[str, Any]]:
    from videos.vtt import VttError, parse_vtt

    try:
        caption.file.open("rb")
        try:
            cues: list[Any] = parse_vtt(caption.file.read())[1]
            return cues
        finally:
            caption.file.close()
    except (OSError, VttError):
        return []


def transcript_for(
    language: str, transcripts: dict[str, LessonTranscript], captions: dict[str, LessonCaption]
) -> dict[str, Any] | None:
    for candidate in dict.fromkeys([language, "en"]):
        fallback = candidate != language
        transcript = transcripts.get(candidate)
        if transcript is not None:
            return {"language": candidate, "fallback": fallback, "kind": transcript.kind,
                    "cues": transcript.cues, "text": transcript.text if transcript.kind == "plain"
                    else None}  # fmt: skip
        caption = captions.get(candidate)
        if caption is not None and (cues := _caption_cues(caption)):
            return {"language": candidate, "fallback": fallback, "kind": "timed", "cues": cues,
                    "text": None}  # fmt: skip
    return None


def lesson_video(source: LessonPage, served: LessonPage, language: str) -> dict[str, Any] | None:
    if source.kind != "video":
        return None
    captions = {c.language: c for c in LessonCaption.objects.filter(page=source)}
    transcripts = {t.language: t for t in LessonTranscript.objects.filter(page=source)}
    names = LANGUAGE_NAMES.get(language, LANGUAGE_NAMES["en"])
    tracks: list[Caption] = [
        {"language": code, "label": names.get(code, code), "src": captions[code].file.url}
        for code in ("en", "hi")
        if code in captions
    ]
    return playable(
        source.video,
        title=served.title,
        markers=served.marker_list,  # type: ignore[arg-type]
        captions=tracks,
        transcript=transcript_for(language, transcripts, captions),
    )
