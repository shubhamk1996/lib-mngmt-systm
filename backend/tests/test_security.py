from app.core import security


def test_password_hash_round_trip():
    stored = security.hash_password("s3cret-pass")
    assert stored != "s3cret-pass"
    assert security.verify_password("s3cret-pass", stored)
    assert not security.verify_password("wrong", stored)


def test_old_plain_text_passwords_still_work():
    assert security.verify_password("lib123", "lib123")
    assert not security.verify_password("nope", "lib123")


def test_tampered_token_is_rejected():
    secret = "x" * 40
    token = security.create_token({"id": "1"}, secret, 14)
    assert security.decode_token(token, secret)["id"] == "1"
    assert security.decode_token(token, "y" * 40) is None
