"""Uploaded images: validation, quotas, previews and bundling into exports."""
import base64
import io
import json
import struct
import zipfile
import zlib

import httpx
import pytest

from devfolio_api.config import get_settings
from devfolio_api.services import assets as asset_service

from .test_portfolios import FakeGitHub, make_portfolio


def png(width: int = 2, height: int = 2, seed: int = 0) -> bytes:
    """A real, tiny PNG. `seed` changes the pixels so the hash changes."""
    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + bytes([seed % 256, 0, 0]) * width for _ in range(height))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def upload(client, data: bytes, name: str = "me.png", content_type: str = "image/png"):
    return client.post("/api/assets", files={"file": (name, data, content_type)})


def test_upload_returns_a_reference_and_serves_the_image(client, user):
    res = upload(client, png())
    assert res.status_code == 201, res.text
    asset = res.json()
    assert asset["ref"] == f"asset://{asset['id']}" and asset["content_type"] == "image/png"
    img = client.get(f"/api/assets/{asset['id']}")
    assert img.status_code == 200 and img.content == png()
    assert img.headers["content-type"] == "image/png"
    assert "immutable" in img.headers["cache-control"]
    assert "sandbox" in img.headers["content-security-policy"]
    assert [a["id"] for a in client.get("/api/assets").json()] == [asset["id"]]


def test_same_file_twice_is_stored_once(client, user):
    first, second = upload(client, png()).json(), upload(client, png(), name="again.png").json()
    assert first["id"] == second["id"]


@pytest.mark.parametrize("data", [
    b"<svg xmlns='http://www.w3.org/2000/svg'><script>alert(1)</script></svg>",
    b"<html><script>alert(1)</script></html>",
    b"just text",
])
def test_only_raster_images_are_accepted_whatever_the_client_claims(client, user, data):
    assert upload(client, data, name="x.png", content_type="image/png").status_code == 415


def test_size_and_quota_limits(client, user, monkeypatch):
    monkeypatch.setattr(get_settings(), "max_asset_bytes", len(png()) - 1)
    assert upload(client, png()).status_code == 413
    monkeypatch.setattr(get_settings(), "max_asset_bytes", 2_000_000)
    monkeypatch.setattr(get_settings(), "max_asset_bytes_per_user", len(png()) + 10)
    assert upload(client, png(seed=1)).status_code == 201
    assert upload(client, png(seed=2)).status_code == 413


def test_upload_needs_sign_in_and_delete_is_owner_only(client, user, other_client):
    asset = upload(client, png()).json()
    anon = httpx.Client(transport=client._transport, base_url=str(client.base_url))
    assert anon.post("/api/assets", files={"file": ("a.png", png(), "image/png")}).status_code == 401
    assert other_client.delete(f"/api/assets/{asset['id']}").status_code == 404
    assert client.delete(f"/api/assets/{asset['id']}").status_code == 204
    assert client.get(f"/api/assets/{asset['id']}").status_code == 404


def _with_photo(client, ref: str, **profile_extra):
    from .conftest import SAMPLE_PROFILE
    data = json.loads(json.dumps(SAMPLE_PROFILE))
    data["basics"]["image"] = ref
    data["basics"].update(profile_extra)
    p = make_portfolio(client)
    client.put("/api/profile", json={"data": data})
    return p


def test_preview_points_images_at_the_api(client, user):
    asset = upload(client, png()).json()
    p = _with_photo(client, asset["ref"])
    content = client.get(f"/api/portfolios/{p['id']}/preview").json()["files"]["src/content.json"]
    assert f"http://testserver/api/assets/{asset['id']}" in content
    assert "asset://" not in content


@pytest.mark.parametrize("target", ["react-vite", "nextjs", "vue-vite"])
def test_export_bundles_the_image_into_public(client, user, target):
    data = png()
    asset = upload(client, data).json()
    p = _with_photo(client, asset["ref"])
    zf = zipfile.ZipFile(io.BytesIO(client.get(f"/api/portfolios/{p['id']}/export?target={target}").content))
    name = f"media/{asset_service.sha256(data)[:16]}.png"
    media = [n for n in zf.namelist() if n.endswith(f"public/{name}")]
    assert len(media) == 1 and zf.read(media[0]) == data
    text = "".join(zf.read(n).decode() for n in zf.namelist() if n.endswith((".json", ".html", ".tsx", ".jsx", ".vue")))
    assert name in text and "asset://" not in text and "/api/assets/" not in text


def test_social_image_becomes_absolute_or_is_dropped(client, user):
    asset = upload(client, png()).json()
    p = _with_photo(client, asset["ref"])
    files = zipfile.ZipFile(io.BytesIO(client.get(f"/api/portfolios/{p['id']}/export").content))
    index = next(files.read(n).decode() for n in files.namelist() if n.endswith("/index.html"))
    assert "og:image" not in index  # no site URL yet, and a relative og:image is useless


def test_deleted_image_still_exports_with_a_warning(client, user):
    asset = upload(client, png()).json()
    p = _with_photo(client, asset["ref"])
    release = client.post(f"/api/portfolios/{p['id']}/releases", json={"notes": "v1"}).json()
    client.delete(f"/api/assets/{asset['id']}")
    res = client.get(f"/api/portfolios/{p['id']}/releases/{release['number']}/export")
    assert res.status_code == 200
    assert not [n for n in zipfile.ZipFile(io.BytesIO(res.content)).namelist() if "/media/" in n]


def test_publish_sends_images_as_base64_blobs(client, user, monkeypatch):
    fake = FakeGitHub()
    from devfolio_api.services import github_publish

    real_init = github_publish.GitHubPublisher.__init__
    monkeypatch.setattr(github_publish.GitHubPublisher, "__init__",
                        lambda self, token, api_url="", transport=None: real_init(self, token, api_url="https://api.github.com",
                                                                                  transport=httpx.MockTransport(fake)))
    data = png()
    asset = upload(client, data).json()
    p = _with_photo(client, asset["ref"])
    client.put(f"/api/portfolios/{p['id']}/deploy-target",
               json={"repo_owner": "ada", "repo_name": "portfolio", "token": "github_pat_" + "a" * 40})
    release = client.post(f"/api/portfolios/{p['id']}/releases", json={"notes": "photo"}).json()
    assert release["deploy_status"] == "pushed"
    assert fake.blobs == [base64.b64encode(data).decode()]
    entry = next(e for e in fake.tree if e["path"].startswith("public/media/"))
    assert entry["sha"] == "blob-1" and "content" not in entry


def test_reference_helpers():
    ref = "asset://3f0c2a4e-1b2c-4d5e-8f90-123456789abc"
    value = {"a": [ref, "asset://not-an-id", {"b": ref}], "c": "text asset://3f0c2a4e-1b2c-4d5e-8f90-123456789abc"}
    assert len(asset_service.collect_ids(value)) == 1
    out = asset_service.for_preview(value, "https://api.example.com/")
    assert out["a"][0] == "https://api.example.com/api/assets/3f0c2a4e-1b2c-4d5e-8f90-123456789abc"
    assert out["a"][1] == "asset://not-an-id" and out["c"].startswith("text ")  # only whole values are references
    assert asset_service.sniff(png()) == "image/png"
    assert asset_service.sniff(b"RIFF\x00\x00\x00\x00WEBPVP8 ") == "image/webp"
    assert asset_service.sniff(b"<svg") is None
