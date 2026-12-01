import pytest
from flask import render_template
from app import app


@pytest.mark.parametrize("template", ["index.html", "calendar.html"])
def test_shared_stylesheet(template):
    with app.test_request_context():
        html = render_template(template)
        assert 'href="/static/style.css"' in html


@pytest.mark.parametrize("template", ["index.html", "calendar.html"])
def test_responsive_viewport(template):
    with app.test_request_context():
        html = render_template(template)
        assert 'name="viewport"' in html


def test_stylesheet_available():
    with app.test_client() as client:
        response = client.get("/static/style.css")
        assert response.status_code == 200
        assert response.mimetype == "text/css"
