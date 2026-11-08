# ADR-0012 · YouTube videos play in YouTube's own player
- **Status:** Accepted · 2026-11-08. Replaces the YouTube part of ADR-0009.

## Context
Our player hid YouTube's controls (`controls=0`), turned off its keyboard keys and fullscreen, drew captions over it and
covered it with an invisible button. YouTube's [Required Minimum Functionality](https://developers.google.com/youtube/terms/required-minimum-functionality)
says nothing may sit in front of an embedded player, and its [developer policies](https://developers.google.com/youtube/terms/developer-policies-guide)
allow overlays only for consent and playback controls, and don't allow removing standard features such as captions.
We rely on YouTube for public video, so the risk isn't worth a matching look.

## Decision
A YouTube video plays in `YouTubePlayer`: the IFrame API on the privacy-enhanced host, loaded after a press, with YouTube's
own controls, captions, keyboard keys and fullscreen, and nothing of ours in front. Markers and the transcript sit beside
the player and seek it through the API. Progress reads its time and state. A video that can't play shows our message
instead of the player. `Player` and its controls now serve only self-hosted video.

## Consequences
+ Follows YouTube's rules, and viewers get its speed, quality and caption menus.
+ Switching a video's provider still needs no lesson changes.
− The two providers look different, and the player's Hindi labels and keyboard map apply only to self-hosted video.
− Captions uploaded to a YouTube-provider video in our library don't show in the player. Add them on YouTube instead.
− Still to review: an editor can replace a YouTube video's poster, and the rules say a thumbnail must not be altered.
  For synced videos this is resolved by [ADR-0013](0013-youtube-playlist-sync.md): the poster is YouTube's thumbnail, read-only.
