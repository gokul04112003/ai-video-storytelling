"""Storyboard PDF report generator using Matplotlib PdfPages and Pillow."""

from pathlib import Path
import textwrap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from PIL import Image


def generate_storyboard_pdf(
    output_path: Path,
    project_title: str,
    template: str,
    overall_score: float,
    score_breakdown: dict[str, float],
    ordered_shots: list[dict],
) -> Path:
    """Render a multi-page storyboard PDF with keyframes, captions, and suggested order."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with PdfPages(str(output_path)) as pdf:
        # Cover / Summary page
        fig = plt.figure(figsize=(8.5, 11))
        fig.patch.set_facecolor("#0f172a")
        ax = fig.add_axes([0.08, 0.08, 0.84, 0.84])
        ax.set_facecolor("#0f172a")
        ax.axis("off")

        ax.text(0.0, 0.92, "AI Video Storytelling Storyboard", fontsize=22, fontweight="bold", color="#f8fafc")
        ax.text(0.0, 0.86, f"Project: {project_title}", fontsize=15, color="#cbd5e1")
        ax.text(0.0, 0.81, f"Template: {template}", fontsize=12, color="#94a3b8")
        ax.text(0.0, 0.75, f"Storytelling Score: {overall_score:.1f} / 100", fontsize=16, fontweight="bold", color="#38bdf8")

        y = 0.66
        ax.text(0.0, y, "Score Breakdown:", fontsize=13, fontweight="bold", color="#e2e8f0")
        for key, val in score_breakdown.items():
            y -= 0.045
            ax.text(0.03, y, f"• {key.replace('_', ' ').title()}: {val:.1f} / 100", fontsize=11, color="#cbd5e1")

        ax.text(0.0, 0.34, f"Included Shots: {sum(1 for s in ordered_shots if s.get('included', True))} / {len(ordered_shots)}", fontsize=12, color="#94a3b8")
        pdf.savefig(fig, facecolor=fig.get_facecolor())
        plt.close(fig)

        # Storyboard shot pages (3 shots per page)
        per_page = 3
        for page_start in range(0, len(ordered_shots), per_page):
            chunk = ordered_shots[page_start : page_start + per_page]
            fig = plt.figure(figsize=(8.5, 11))
            fig.patch.set_facecolor("#ffffff")

            for row_idx, shot in enumerate(chunk):
                top = 0.68 - row_idx * 0.31
                # Thumbnail axis
                img_ax = fig.add_axes([0.06, top, 0.34, 0.24])
                img_ax.axis("off")
                kf_path = Path(shot.get("keyframe_path", ""))
                if kf_path.exists():
                    with Image.open(kf_path) as im:
                        img_ax.imshow(im.convert("RGB"))
                else:
                    img_ax.text(0.5, 0.5, "No Keyframe", ha="center", va="center")

                # Text metadata axis
                txt_ax = fig.add_axes([0.43, top, 0.52, 0.24])
                txt_ax.axis("off")
                status_tag = "INCLUDED" if shot.get("included", True) else "EXCLUDED"
                header = f"#{shot['order_index']} [{shot['story_role']}] ({shot['recommended_duration']}s) - {status_tag}"
                txt_ax.text(0.0, 0.90, header, fontsize=10.5, fontweight="bold", color="#0f172a")
                meta = (
                    f"Shot: {shot['shot_type']} | Camera: {shot['camera_movement']} | "
                    f"Emotion: {shot['emotion']} | Quality: {shot['quality_score']}/100"
                )
                txt_ax.text(0.0, 0.74, meta, fontsize=8.5, color="#334155")
                txt_ax.text(0.0, 0.60, f"Transition In: {shot['transition_in'].upper()}", fontsize=8.5, color="#0369a1")
                narration_text = shot.get("narration_line") or shot.get("caption") or ""
                wrapped_narration = "\n".join(textwrap.wrap(f"Narration: {narration_text}", width=58)[:3])
                txt_ax.text(0.0, 0.46, wrapped_narration, fontsize=8.5, va="top", color="#0f172a")
                wrapped_caption = "\n".join(textwrap.wrap(f"Visual: {shot['caption']}", width=58)[:2])
                txt_ax.text(0.0, 0.20, wrapped_caption, fontsize=8.0, va="top", color="#475569")

            pdf.savefig(fig)
            plt.close(fig)

    return output_path
