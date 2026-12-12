from types import SimpleNamespace

import pytest

from helpers.validate import (
    has_role,
    is_development,
    validate_discord_id,
)


@pytest.mark.unit
class TestValidateDiscordId:
    def test_accepts_numeric_id(self):
        validate_discord_id("123456789", "Channel")

    def test_rejects_non_numeric_id_naming_its_type(self):
        with pytest.raises(ValueError, match="user ID must be a number"):
            validate_discord_id("@alice", "User")

    def test_rejects_non_ascii_digits(self):
        with pytest.raises(ValueError, match="channel ID must be a number"):
            validate_discord_id("²", "Channel")


@pytest.mark.unit
class TestIsDevelopment:
    def test_true_when_env_is_true(self, monkeypatch):
        monkeypatch.setenv("IS_DEV", "True")
        assert is_development() is True

    def test_false_when_env_missing_or_false(self, monkeypatch):
        monkeypatch.delenv("IS_DEV", raising=False)
        assert is_development() is False
        monkeypatch.setenv("IS_DEV", "false")
        assert is_development() is False


@pytest.mark.unit
class TestHasRole:
    def test_matches_role_name_case_insensitively(self):
        interaction = SimpleNamespace(
            user=SimpleNamespace(roles=[SimpleNamespace(id=1, name="Moderator")])
        )
        assert has_role(interaction, ["moderator"]) is True

    def test_matches_role_id(self):
        interaction = SimpleNamespace(
            user=SimpleNamespace(roles=[SimpleNamespace(id=99, name="Other")])
        )
        assert has_role(interaction, [99]) is True

    def test_returns_false_without_match(self):
        interaction = SimpleNamespace(
            user=SimpleNamespace(roles=[SimpleNamespace(id=1, name="Member")])
        )
        assert has_role(interaction, ["Admin"]) is False
        assert has_role(interaction, [2]) is False
