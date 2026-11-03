"""`just video-status`: the video library at a glance (title, provider, status, progress, error)."""

from __future__ import annotations

from typing import Any

from django.core.management.base import BaseCommand

from videos.models import VideoAsset


class Command(BaseCommand):
    help = "List video assets with their processing status."

    def handle(self, *args: Any, **options: Any) -> None:
        rows = VideoAsset.objects.order_by("-created_at")[:50]
        if not rows:
            self.stdout.write("No videos yet.")
            return
        for video in rows:
            progress = f" {video.progress}%" if video.status == "processing" else ""
            error = f"  ⚠ {video.error[:80]}" if video.error else ""
            qualities = ",".join(f"{r['height']}p" for r in video.renditions)
            self.stdout.write(
                f"#{video.pk:<4} {video.status:<10}{progress:<5} {video.provider:<8} "
                f"{qualities:<22} {video.title[:50]}{error}"
            )
