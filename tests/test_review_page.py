"""1040f · public offline film and checked replies."""
import io
import json

import pytest

from fresing_render.core import review_page as page


def test_page_contains_only_explicit_data():
    film = io.BytesIO(b"film")
    dest = io.BytesIO()
    page.write(dest, film, "a" * 64)
    html = dest.getvalue().decode()
    assert "data:video/mp4;base64,ZmlsbQ==" in html
    assert "connect-src 'none'" in html and "innerHTML" not in html
    assert "Boom" not in html
    dest = io.BytesIO()
    page.write(dest, io.BytesIO(), "b" * 64, ["Boom </script><script>"])
    assert "Boom" in dest.getvalue().decode()
    assert dest.getvalue().count(b"</script>") == 1
