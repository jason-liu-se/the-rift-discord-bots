import os
import inspect
import discord


def validate_discord_id(value: str, id_type: str) -> None:
    """Raises a ValueError naming `id_type` (e.g. "Channel") if `value` can't be a
    Discord ID."""
    if not (value.isascii() and value.isdigit()):
        raise ValueError(f"The {id_type.lower()} ID must be a number.")


def is_development() -> bool:
    is_dev = os.getenv("IS_DEV")

    return is_dev != None and is_dev.lower() == "true"


# returns whether interaction user has a role in allowed_roles or not
def has_role(interaction: discord.Interaction, allowed_roles: list) -> bool:
    allowed_roles_lower = []

    for role in allowed_roles:
        allowed_roles_lower.append(role if not type(role) is str else role.lower())

    return any(
        (role.id in allowed_roles_lower or role.name.lower() in allowed_roles_lower)
        for role in interaction.user.roles
    )
