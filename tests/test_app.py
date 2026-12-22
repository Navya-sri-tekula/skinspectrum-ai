import base64
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import cv2
import numpy as np
import pytest

import app as app_module


class FakeCascade:
    def __init__(self, faces):
        self.faces = faces

    def empty(self):
        return False

    def detectMultiScale(self, *_args, **_kwargs):
        return self.faces


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(app_module, "UPLOAD_DIR", tmp_path)
    app_module.app.config.update(TESTING=True)
    with app_module.app.test_client() as test_client:
        yield test_client


def jpeg_bytes():
    image = np.full((300, 300, 3), (120, 150, 190), dtype=np.uint8)
    ok, encoded = cv2.imencode(".jpg", image)
    assert ok
    return encoded.tobytes()


def test_home_page_loads(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"SkinSpectrum AI" in response.data


def test_missing_image_returns_helpful_error(client):
    response = client.post("/", data={})
    assert response.status_code == 400
    assert b"Choose an image" in response.data


def test_unsupported_extension_is_rejected(client):
    response = client.post(
        "/", data={"image": (io.BytesIO(b"not an image"), "photo.gif")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 400
    assert b"JPG, PNG, or WEBP" in response.data


def test_corrupt_image_is_rejected(client):
    response = client.post(
        "/", data={"image": (io.BytesIO(b"not an image"), "photo.jpg")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 400
    assert b"invalid or unsupported" in response.data


def test_invalid_camera_data_is_rejected(client):
    response = client.post("/", data={"image_data": "not-a-data-url"})
    assert response.status_code == 400
    assert b"Choose an image" in response.data


def test_no_face_error_removes_temporary_upload(client, monkeypatch, tmp_path):
    monkeypatch.setattr(app_module, "cascade", FakeCascade([]))
    response = client.post(
        "/", data={"image": (io.BytesIO(jpeg_bytes()), "photo.jpg")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 400
    assert b"No face detected" in response.data
    assert list(tmp_path.iterdir()) == []


def test_successful_analysis_returns_recommendations(client, monkeypatch, tmp_path):
    monkeypatch.setattr(app_module, "cascade", FakeCascade([(30, 30, 220, 220)]))
    camera_data = "data:image/jpeg;base64," + base64.b64encode(jpeg_bytes()).decode()
    response = client.post(
        "/",
        data={"image_data": camera_data, "occasion": "party", "skin_type": "oily"},
    )
    assert response.status_code == 200
    assert b"undertone" in response.data
    assert b"Foundation" in response.data
    assert b"Bold Red" in response.data
    assert len(list(tmp_path.iterdir())) == 1


def test_invalid_form_options_are_rejected(client):
    response = client.post("/", data={"occasion": "unknown", "skin_type": "normal"})
    assert response.status_code == 400
    assert b"valid occasion" in response.data
