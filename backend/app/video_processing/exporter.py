"""Export timeline edits to industry-standard CMX 3600 EDL and Final Cut Pro XML."""

from xml.sax.saxutils import escape


def _seconds_to_smpte(seconds: float, fps: int = 24) -> str:
    """Convert seconds to HH:MM:SS:FF SMPTE timecode."""
    total_frames = max(0, int(round(seconds * fps)))
    ff = total_frames % fps
    total_secs = total_frames // fps
    ss = total_secs % 60
    mm = (total_secs // 60) % 60
    hh = (total_secs // 3600) + 1  # Standard 01:00:00:00 timeline start
    return f"{hh:02d}:{mm:02d}:{ss:02d}:{ff:02d}"


def export_cmx3600_edl(project_title: str, clips: list[dict], fps: int = 24) -> str:
    """Generate a CMX 3600 Edit Decision List (.edl) compatible with Premiere/Resolve."""
    lines = [
        f"TITLE: {project_title.upper()}",
        "FCM: NON-DROP FRAME",
        "",
    ]

    rec_cursor = 0.0
    edit_num = 1
    for clip in clips:
        if not clip.get("included", True):
            continue

        src_in = _seconds_to_smpte(clip["start_time"], fps)
        src_out = _seconds_to_smpte(clip["end_time"], fps)
        dur = max(0.5, float(clip.get("recommended_duration", clip["duration_sec"])))
        rec_in = _seconds_to_smpte(rec_cursor, fps)
        rec_out = _seconds_to_smpte(rec_cursor + dur, fps)
        rec_cursor += dur

        trans = clip.get("transition_in", "cut").lower()
        trans_code = "D    012" if trans in {"dissolve", "fade"} else "C       "
        reel = f"AX{edit_num:03d}"

        lines.append(f"{edit_num:03d}  {reel:<8} V     {trans_code} {src_in} {src_out} {rec_in} {rec_out}")
        lines.append(f"* FROM CLIP NAME: {clip['filename']}")
        lines.append(f"* COMMENT: ROLE={clip['story_role']} | TRANSITION={trans}")
        lines.append("")
        edit_num += 1

    return "\n".join(lines)


def export_fcpxml_xmeml(project_title: str, clips: list[dict], fps: int = 24) -> str:
    """Generate Final Cut Pro / Premiere Pro xmeml v5 XML."""
    included = [c for c in clips if c.get("included", True)]
    total_frames = sum(
        max(1, int(round(float(c.get("recommended_duration", c["duration_sec"])) * fps)))
        for c in included
    )

    clip_xml: list[str] = []
    rec_frame = 0
    for idx, clip in enumerate(included, start=1):
        dur_frames = max(1, int(round(float(clip.get("recommended_duration", clip["duration_sec"])) * fps)))
        in_frame = max(0, int(round(clip["start_time"] * fps)))
        out_frame = max(in_frame + 1, int(round(clip["end_time"] * fps)))
        clip_name = escape(clip["filename"])
        role = escape(clip["story_role"])
        trans = escape(clip.get("transition_in", "cut"))

        clip_xml.append(
            f"""          <clipitem id="clipitem-{idx}">
            <name>{clip_name} ({role})</name>
            <duration>{dur_frames}</duration>
            <rate><timebase>{fps}</timebase><ntsc>FALSE</ntsc></rate>
            <start>{rec_frame}</start>
            <end>{rec_frame + dur_frames}</end>
            <in>{in_frame}</in>
            <out>{out_frame}</out>
            <comments><mastercomment1>{trans}</mastercomment1></comments>
          </clipitem>"""
        )
        rec_frame += dur_frames

    clips_block = "\n".join(clip_xml)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE xmeml>
<xmeml version="5">
  <sequence>
    <name>{escape(project_title)}</name>
    <duration>{total_frames}</duration>
    <rate><timebase>{fps}</timebase><ntsc>FALSE</ntsc></rate>
    <media>
      <video>
        <track>
{clips_block}
        </track>
      </video>
    </media>
  </sequence>
</xmeml>
"""
