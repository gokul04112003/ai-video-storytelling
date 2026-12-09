"""End-to-end integration tests for Auth, Upload, Analysis, Rescore, Proxy Render, Exports, and Admin."""

from pathlib import Path
import struct
import wave
import cv2
from fastapi.testclient import TestClient
import numpy as np
import pytest

from app.main import app


@pytest.fixture()
def client():
    with TestClient(app) as tc:
        yield tc


def _make_sample_video(path: Path, fps: int = 12) -> None:
    """Create a synthetic 2-scene MP4 video (calm blue sky -> warm active motion)."""
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), float(fps), (320, 180))
    # Scene 1: 2 seconds calm blue/green landscape
    for i in range(fps * 2):
        frame = np.zeros((180, 320, 3), dtype=np.uint8)
        frame[:, :] = (180, 130, 50)
        cv2.circle(frame, (80 + i * 2, 70), 22, (220, 220, 240), -1)
        cv2.rectangle(frame, (0, 130), (320, 180), (60, 150, 70), -1)
        writer.write(frame)
    # Scene 2: 2 seconds high-contrast warm action
    for i in range(fps * 2):
        frame = np.zeros((180, 320, 3), dtype=np.uint8)
        frame[:, :] = (40, 80, 210)
        cv2.rectangle(frame, (40 + i * 6, 40), (110 + i * 6, 120), (240, 240, 240), -1)
        writer.write(frame)
    writer.release()


def _make_sample_wav(path: Path, duration_sec: float = 3.0, sr: int = 16000) -> None:
    """Create a synthetic rhythmic WAV track at ~120 BPM."""
    t = np.linspace(0, duration_sec, int(sr * duration_sec), endpoint=False)
    envelope = (np.sin(2 * np.pi * 2.0 * t) > 0.7).astype(np.float32)
    signal = 0.4 * envelope * np.sin(2 * np.pi * 440.0 * t)
    pcm = (signal * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(struct.pack(f"<{len(pcm)}h", *pcm))


def test_full_storytelling_workflow(client: TestClient, tmp_path: Path) -> None:
    # 1. Health, templates & styles check
    assert client.get("/api/v1/health").status_code == 200
    tpl_resp = client.get("/api/v1/projects/templates")
    assert tpl_resp.status_code == 200
    assert len(tpl_resp.json()) >= 8
    styles_resp = client.get("/api/v1/projects/styles")
    assert styles_resp.status_code == 200
    assert len(styles_resp.json()) >= 5

    # 2. Register & login creator
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "testcreator@example.com",
            "full_name": "Test Creator",
            "password": "password123",
            "role": "creator",
        },
    )
    assert reg.status_code in {201, 409}
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "testcreator@example.com", "password": "password123"},
    )
    assert login.status_code == 200
    creator_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # Creator should be blocked from admin analytics
    assert client.get("/api/v1/admin/analytics", headers=creator_headers).status_code == 403

    # 3. Create project
    proj_resp = client.post(
        "/api/v1/projects",
        headers=creator_headers,
        json={
            "title": "Mountain Trip Story",
            "description": "Raw clips from weekend trip",
            "template": "travel",
        },
    )
    assert proj_resp.status_code == 201
    project_id = proj_resp.json()["id"]

    # 4. Batch upload synthetic MP4 + WAV
    vid_path = tmp_path / "trip_clip.mp4"
    wav_path = tmp_path / "beat_track.wav"
    _make_sample_video(vid_path)
    _make_sample_wav(wav_path)

    with open(vid_path, "rb") as vf, open(wav_path, "rb") as af:
        up_resp = client.post(
            f"/api/v1/projects/{project_id}/upload",
            headers=creator_headers,
            files=[
                ("files", ("trip_clip.mp4", vf, "video/mp4")),
                ("files", ("beat_track.wav", af, "audio/wav")),
            ],
        )
    assert up_resp.status_code == 201
    assert len(up_resp.json()) == 2

    # 5. Run analysis synchronously
    job_resp = client.post(
        f"/api/v1/projects/{project_id}/analyze?sync=true",
        headers=creator_headers,
    )
    assert job_resp.status_code == 202
    assert job_resp.json()["status"] == "completed"
    assert job_resp.json()["progress"] == 100

    # 6. Fetch full project details & verify automatic story narration + WAV voiceover
    detail_resp = client.get(f"/api/v1/projects/{project_id}", headers=creator_headers)
    assert detail_resp.status_code == 200
    detail = detail_resp.json()
    assert detail["status"] == "ready"
    assert len(detail["shots"]) >= 2
    assert len(detail["timeline_versions"]) == 3
    assert detail["shots"][0]["narration_line"]
    primary_ver = detail["timeline_versions"][-1] if detail["timeline_versions"][-1]["version_number"] == 1 else detail["timeline_versions"][0]
    assert "Mountain Trip Story" in primary_ver["narration_script"]
    assert primary_ver["narration_audio_url"]
    wav_fetch = client.get(primary_ver["narration_audio_url"])
    assert wav_fetch.status_code == 200
    assert wav_fetch.content.startswith(b"RIFF")

    # Regenerate narration in documentary tone + verify SRT and script exports
    narrate_resp = client.post(
        f"/api/v1/projects/{project_id}/narrate",
        headers=creator_headers,
        json={"version_id": primary_ver["id"], "tone": "documentary", "synthesize_audio": True},
    )
    assert narrate_resp.status_code == 200
    assert narrate_resp.json()["narration_tone"] == "documentary"
    assert client.get(narrate_resp.json()["narration_audio_url"]).status_code == 200

    srt_resp = client.get(f"/api/v1/projects/{project_id}/export/srt", headers=creator_headers)
    assert srt_resp.status_code == 200
    assert "-->" in srt_resp.text

    script_resp = client.get(f"/api/v1/projects/{project_id}/export/script", headers=creator_headers)
    assert script_resp.status_code == 200
    assert "Mountain Trip Story" in script_resp.text

    # Verify keyframe image is served
    first_kf = detail["shots"][0]["keyframe_url"]
    assert client.get(first_kf).status_code == 200

    # 7. Reorder timeline & instant re-score + save version
    items = list(reversed(detail["timeline_versions"][0]["items"]))
    rescore_resp = client.post(
        f"/api/v1/projects/{project_id}/rescore",
        headers=creator_headers,
        json={"label": "Creator Manual Cut", "items": items, "save_version": True},
    )
    assert rescore_resp.status_code == 200
    assert "overall_score" in rescore_resp.json()
    assert rescore_resp.json()["saved_version"]["version_number"] == 4

    # 8. Proxy render with color grade style + EDL + XML + PDF export
    proxy_resp = client.post(
        f"/api/v1/projects/{project_id}/proxy-render?visual_style=teal_orange",
        headers=creator_headers,
    )
    assert proxy_resp.status_code == 200
    assert proxy_resp.json()["visual_style"] == "teal_orange"
    assert client.get(proxy_resp.json()["proxy_video_url"]).status_code == 200

    edl_resp = client.get(f"/api/v1/projects/{project_id}/export/edl", headers=creator_headers)
    assert edl_resp.status_code == 200
    assert "TITLE: MOUNTAIN TRIP STORY" in edl_resp.text

    xml_resp = client.get(f"/api/v1/projects/{project_id}/export/xml", headers=creator_headers)
    assert xml_resp.status_code == 200
    assert "<xmeml version=\"5\">" in xml_resp.text

    pdf_resp = client.get(f"/api/v1/projects/{project_id}/export/pdf", headers=creator_headers)
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF")

    # 9. Admin analytics check using seeded admin account
    admin_login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@storystudio.ai", "password": "admin123"},
    )
    assert admin_login.status_code == 200
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}
    analytics = client.get("/api/v1/admin/analytics", headers=admin_headers)
    assert analytics.status_code == 200
    assert analytics.json()["total_projects"] >= 1
    assert analytics.json()["total_shots"] >= 2

    # Clean up test project
    del_resp = client.delete(f"/api/v1/projects/{project_id}", headers=creator_headers)
    assert del_resp.status_code == 204
