import pytest
from django_scopes import scopes_disabled

from pretalx.event.models import Event, Organiser
from pretalx.person.models import User


@pytest.fixture
def superuser(db):
    user = User.objects.create_superuser(password="x", email="admin@example.com", name="Admin")
    user.is_superuser = True
    user.save()
    return user


def test_admin_is_at_django_admin_and_needs_login(client, db):
    response = client.get("/django-admin/")

    assert response.status_code == 302
    assert "/django-admin/login/" in response["Location"]


def test_plain_admin_path_is_not_the_django_admin(client, db):
    assert client.get("/admin/").status_code == 404


def test_superuser_can_browse_scoped_pretalx_models(client, superuser):
    with scopes_disabled():
        organiser = Organiser.objects.create(name="DEFNA", slug="defna")
        Event.objects.create(
            organiser=organiser,
            name="DjangoCon US 2027",
            slug="djangocon-us-2027",
            date_from="2027-09-13",
            date_to="2027-09-17",
        )
    client.force_login(superuser)

    for url in (
        "/django-admin/",
        "/django-admin/event/event/",
        "/django-admin/submission/submission/",
        "/django-admin/person/user/",
        f"/django-admin/person/user/{superuser.pk}/change/",
    ):
        response = client.get(url)
        assert response.status_code == 200, url

    assert b"pbkdf2" not in response.content and b"argon2" not in response.content


def test_staff_without_superuser_sees_nothing(client, db):
    user = User.objects.create_superuser(password="x", email="staff@example.com", name="Staff")
    client.force_login(user)  # pretalx administrator + is_staff, not is_superuser

    assert client.get("/django-admin/event/event/").status_code == 403
