from seva.utils.text import slugify


def test_slugify():
    assert slugify("Google Inc") == "google_inc"
    assert slugify("  Hello World  ") == "hello_world"