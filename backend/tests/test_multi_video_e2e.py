"""End-to-end tests for N-Video Upload, Reorder, Analysis, Connection, and Multilingual Narration."""

from pathlib import Path
import cv2
from fastapi.testclient import TestClient
import numpy as np
import pytest

from app.audio_processing.narrator_tts import tanglish_to_speech_text
from app.main import app


@pytest.fixture()
def client():
    with TestClient(app) as tc:
        yield tc


def _make_clip(path: Path, seconds: int, bgr_color: tuple[int, int, int], fps: int = 10) -> None:
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), float(fps), (320, 180))
    for i in range(seconds * fps):
        frame = np.zeros((180, 320, 3), dtype=np.uint8)
        frame[:, :] = bgr_color
        cv2.circle(frame, (40 + i * 3, 85), 20, (240, 240, 240), -1)
        writer.write(frame)
    writer.release()


def test_tanglish_phonetic_normalization() -> None:
    spoken = tanglish_to_speech_text("Vanakkam, namma story Video 1-la start aagudhu.")
    assert "வணக்கம்" in spoken
    assert "நம்ம" in spoken
    assert "ஆகுது" in spoken
    assert "1 ல" in spoken


def test_n_video_upload_reorder_analyze_and_multilingual_narration(client: TestClient, tmp_path: Path) -> None:
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "creator@storystudio.ai", "password": "creator123"},
    )
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # 1. Create session
    sess_resp = client.post(
        "/api/v1/multi-video/sessions",
        headers=headers,
        json={"title": "Four-Clip Journey"},
    )
    assert sess_resp.status_code == 201
    sid = sess_resp.json()["id"]

    # 2. Invalid format check
    bad_file = tmp_path / "notes.txt"
    bad_file.write_text("not a video", encoding="utf-8")
    with open(bad_file, "rb") as bf:
        bad_resp = client.post(
            f"/api/v1/multi-video/sessions/{sid}/videos",
            headers=headers,
            files=[("files", ("notes.txt", bf, "text/plain"))],
        )
    assert bad_resp.status_code == 400

    # 3. Upload 3 videos in one batch + add a 4th video later
    paths = []
    for idx, (secs, col) in enumerate(
        [(2, (180, 120, 40)), (3, (50, 140, 70)), (2, (40, 80, 200)), (2, (120, 120, 120))],
        start=1,
    ):
        p = tmp_path / f"clip_{idx}.mp4"
        _make_clip(p, seconds=secs, bgr_color=col)
        paths.append(p)

    with open(paths[0], "rb") as f1, open(paths[1], "rb") as f2, open(paths[2], "rb") as f3:
        up1 = client.post(
            f"/api/v1/multi-video/sessions/{sid}/videos",
            headers=headers,
            files=[
                ("files", ("clip_1.mp4", f1, "video/mp4")),
                ("files", ("clip_2.mp4", f2, "video/mp4")),
                ("files", ("clip_3.mp4", f3, "video/mp4")),
            ],
        )
    assert up1.status_code == 201
    assert len(up1.json()["clips"]) == 3

    # Add 4th video & verify thumbnail served
    with open(paths[3], "rb") as f4:
        up2 = client.post(
            f"/api/v1/multi-video/sessions/{sid}/videos",
            headers=headers,
            files=[("files", ("clip_4.mp4", f4, "video/mp4"))],
        )
    assert up2.status_code == 201
    assert len(up2.json()["clips"]) == 4
    assert client.get(up2.json()["clips"][0]["thumbnail_url"]).status_code == 200

    # Remove 4th video -> 3 remaining, then reorder 3 -> 1 -> 2
    clip4_id = up2.json()["clips"][3]["id"]
    rem = client.delete(f"/api/v1/multi-video/sessions/{sid}/videos/{clip4_id}", headers=headers)
    assert rem.status_code == 200
    assert len(rem.json()["clips"]) == 3

    ids = [c["id"] for c in rem.json()["clips"]]
    reordered_ids = [ids[2], ids[0], ids[1]]
    reord = client.put(
        f"/api/v1/multi-video/sessions/{sid}/reorder",
        headers=headers,
        json={"clip_ids": reordered_ids},
    )
    assert reord.status_code == 200
    assert [c["id"] for c in reord.json()["clips"]] == reordered_ids

    # 4. Analyze all 3 videos synchronously
    an_resp = client.post(f"/api/v1/multi-video/sessions/{sid}/analyze?sync=true", headers=headers)
    assert an_resp.status_code == 202
    an_data = an_resp.json()
    assert an_data["status"] == "analyzed"
    assert an_data["progress"] == 100
    assert len(an_data["clips"]) == 3
    assert all(c["analysis"] is not None for c in an_data["clips"])
    assert len(an_data["connection"]["bridges"]) == 2

    # 5. Generate stories in Tamil, English, and Tanglish — verify distinct formats + voice preview
    outputs = {}
    for lang, gender in [("tamil", "female"), ("english", "male"), ("tanglish", "female")]:
        prev_resp = client.post(
            "/api/v1/multi-video/voice-preview",
            headers=headers,
            json={"language": lang, "voice_gender": gender},
        )
        assert prev_resp.status_code == 200
        assert len(prev_resp.content) > 100

        gen_resp = client.post(
            f"/api/v1/multi-video/sessions/{sid}/generate-story",
            headers=headers,
            json={"language": lang, "voice_gender": gender, "synthesize_audio": True},
        )
        assert gen_resp.status_code == 200
        gdata = gen_resp.json()
        story = gdata["combined_story"]
        assert story["language"] == lang
        assert story["voice_gender"] == gender
        assert len(story["scenes"]) >= 3
        assert gdata["narration_audio_url"]
        assert client.get(gdata["narration_audio_url"]).status_code == 200
        outputs[lang] = story["full_story_text"]

    # Ensure Tamil, English, and Tanglish produce genuinely distinct scripts
    assert "காணொளி" in outputs["tamil"]
    assert "aagudhu" in outputs["tanglish"]
    assert outputs["tamil"] != outputs["tanglish"]
    assert outputs["english"] != outputs["tanglish"]

    # 6. Clean up session
    assert client.delete(f"/api/v1/multi-video/sessions/{sid}", headers=headers).status_code == 204
