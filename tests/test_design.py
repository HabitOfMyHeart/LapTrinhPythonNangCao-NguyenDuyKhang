import pytest


@pytest.mark.parametrize("path", ["/", "/resources", "/posts", "/auth/login"])
def test_shared_design_has_accessible_navigation(client, path):
    response = client.get(path)
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert '/static/css/techhub.css' in html
    assert 'href="#content"' in html
    assert 'id="content" tabindex="-1"' in html
    assert 'aria-controls="navigation"' in html
    assert 'aria-label="Điều hướng chính"' in html
    assert 'class="site-footer"' in html
    assert 'href="/ai/assistant"' in html
    assert 'href="/auth/register"' in html


def test_home_collection_shows_only_public_resources(client, upload):
    published = upload(approved=True, title="Học liệu công khai cho thiết kế")
    upload(title="Nội dung riêng tư không được hiển thị")
    html = client.get("/").get_data(as_text=True)
    assert f'href="/resources/{published}"' in html
    assert "Học liệu công khai cho thiết kế" in html
    assert "Nội dung riêng tư không được hiển thị" not in html
    assert 'role="search"' in html and 'name="q"' in html
    assert 'class="hero-sheet"' in html


def test_empty_homepage_has_working_discovery_links(client):
    html = client.get("/").get_data(as_text=True)
    assert "Những kiến thức mới đang chờ được sẻ chia" in html
    assert 'href="/resources/new"' in html
    assert 'href="/resources?subject_id=1"' in html
    assert 'href="/resources?q=Python"' in html
    assert 'aria-current="page"' in html


def test_signed_in_shell_keeps_account_actions(client, login):
    login()
    html = client.get("/dashboard").get_data(as_text=True)
    assert 'method="post" action="/auth/logout"' in html
    assert 'aria-label="Không gian cá nhân"' in html
    assert 'href="/auth/profile"' in html
    assert 'href="/resources/bookmarks"' in html
    assert "Thành viên" in html
