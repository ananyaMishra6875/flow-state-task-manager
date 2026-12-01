import pytest

import app as webapp


@pytest.fixture(autouse=True)
def restore_app_config():
    """Undo any app.config changes a test makes, so they do not affect later tests."""
    saved = dict(webapp.app.config)
    yield
    webapp.app.config.clear()
    webapp.app.config.update(saved)
