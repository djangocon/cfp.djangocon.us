import pytest

from config import __version__


@pytest.mark.django_db
def test_pretalx_healthcheck_reports_ok(client):
    """pretalx's /healthcheck/ queries the database and round-trips the cache."""
    response = client.get("/healthcheck/")

    assert response.status_code == 200


def test_version_txt(client):
    """Plain-text version that `just check-versions` reads on live sites."""
    response = client.get("/version.txt")

    assert response.status_code == 200
    assert response["Content-Type"].startswith("text/plain")
    assert response.content.decode() == __version__


@pytest.mark.django_db
def test_media_is_served_when_debug_is_off(client, settings, tmp_path):
    """Without nginx in front, uploads (speaker photos, logos) must come from Django."""
    (tmp_path / "logo.txt").write_text("hello")
    settings.MEDIA_ROOT = tmp_path

    response = client.get("/media/logo.txt")

    assert response.status_code == 200
    assert b"".join(response.streaming_content) == b"hello"


@pytest.mark.django_db
def test_media_does_not_escape_media_root(client, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"
    settings.MEDIA_ROOT.mkdir()
    (tmp_path / "secret.txt").write_text("nope")

    response = client.get("/media/../secret.txt")

    assert response.status_code in (400, 404)
    assert b"nope" not in response.content
