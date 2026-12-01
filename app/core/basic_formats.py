from yt_dlp.postprocessor.ffmpeg import (
    FFmpegExtractAudioPP,
    FFmpegPostProcessor,
    FFmpegVideoRemuxerPP,
)
from yt_dlp.utils import DownloadError, PostProcessingError

BASIC_VIDEO = "basic_video"
BASIC_AUDIO = "basic_audio"

_MP4_VIDEO = {
    "av1", "av01", "avc1", "avc3", "h264", "h265", "hev1", "hevc", "hvc1", "mp4v", "mpeg4"
}
_MP4_AUDIO = {"aac", "ac3", "ac-3", "ec-3", "eac3", "mp3", "mp4a"}


def _resolution(format_info: dict) -> int:
    height = format_info.get("height") or 0
    return min(format_info.get("width") or height, height)


def _mp4_compatible(format_info: dict) -> bool:
    if format_info.get("ext") in ("mp4", "m4a"):
        return True
    video = (format_info.get("vcodec") or "").lower().split(".", 1)[0]
    audio = (format_info.get("acodec") or "").lower().split(".", 1)[0]
    return (video in _MP4_VIDEO or video == "none") and (audio in _MP4_AUDIO or audio == "none")


def video_selector(ydl, choose_original):
    mp4 = ydl.build_format_selector("bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]")
    original = ydl.build_format_selector("bv*+ba/b")
    silent_mp4 = ydl.build_format_selector("bv[ext=mp4]")
    silent_original = ydl.build_format_selector("bv")

    def select(context):
        mp4_format = next(iter(mp4(context)), None)
        original_format = next(iter(original(context)), None)
        silent = original_format is None and all(
            f.get("acodec") == "none" for f in context["formats"]
        )
        if silent:
            mp4_format = next(iter(silent_mp4(context)), None)
            original_format = next(iter(silent_original(context)), None)
        if original_format is None:
            raise DownloadError("No video format is available. Choose Audio for an audio link.")

        compatible = [f for f in context["formats"] if _mp4_compatible(f)]
        select_compatible = silent_original if silent else original
        remux = next(iter(select_compatible({**context, "formats": compatible})), None)
        if remux and (mp4_format is None or _resolution(remux) > _resolution(mp4_format)):
            mp4_format = remux

        if mp4_format is None or _resolution(original_format) > _resolution(mp4_format):
            original_label = (
                f"{ydl.format_resolution(original_format)} · {original_format['ext'].upper()}"
            )
            mp4_label = ydl.format_resolution(mp4_format) if mp4_format is not None else None
            if choose_original(mp4_label, original_label):
                selected = original_format
            else:
                selected = mp4_format
        else:
            selected = mp4_format

        if selected is None:
            raise DownloadError("This video does not have an MP4 format.")
        remux_to_mp4 = selected is mp4_format and selected.get("ext") != "mp4"
        merge_parts = bool(selected.get("requested_formats"))
        if (merge_parts or remux_to_mp4) and not FFmpegPostProcessor(ydl).available:
            raise DownloadError("FFmpeg not found. Use Setup to install it and retry.")
        if remux_to_mp4:
            if merge_parts:
                selected = {**selected, "ext": "mp4"}
            else:
                ydl.add_post_processor(FFmpegVideoRemuxerPP(ydl, preferedformat="mp4"))
        yield selected

    return select


class OriginalAudioPP(FFmpegExtractAudioPP):
    def run(self, information):
        if information.get("vcodec") == "none":
            return [], information
        if not self.available:
            raise PostProcessingError("FFmpeg not found. Use Setup to install it and retry.")
        files, result = super().run(information)
        # yt-dlp can reuse a file that already exists. It still belongs to the user.
        return (files if information.get("__real_download") else []), result

    def run_ffmpeg(self, path, out_path, codec, more_opts):
        if codec != "copy":
            raise PostProcessingError(
                "This audio cannot be copied in its original format. "
                "Choose an audio conversion in Advanced options."
            )
        super().run_ffmpeg(path, out_path, codec, more_opts)
