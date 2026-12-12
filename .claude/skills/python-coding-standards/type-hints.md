# Type Hints

The project doesn't run a type checker, so hints are documentation for readers
and editors. Keep them accurate: a wrong hint is worse than none.

## Signatures

Hint every parameter and the return value of new or changed functions, with the
built-in generics and `|` (Python 3.10+):

```python
async def get_user_objects(user_ids: list[int]) -> dict[int, dict]:
    ...


def parse_id(raw_id: str) -> int | ObjectId:
    ...
```

Return `-> None` explicitly for functions that return nothing.

## Optionals

Say when a value may be missing, and check before use:

```python
# BAD - find_in_collection_by_id returns None for a missing document
user = await get_user_object(user_id)
balance = user["tickets"]

# GOOD
user = await get_user_object(user_id)
if user is None:
    raise ValueError("That user isn't registered.")
balance = user.get("tickets", 0)
```

Stored documents written by older code may lack newer fields: read them with
`.get(field, default)`.

## Fixed Value Domains

A closed set of strings is a `Literal`, or an `Enum` when the values are used
across modules or iterated:

```python
SortDirection = Literal["ASC", "DESC"]


class TradeAction(str, Enum):
    SEND = "send"
    REQUEST = "request"
```

## Document Shapes

When a dict travels between several functions, describe it once:

```python
class Reward(TypedDict):
    name: str
    desc: str
    cost: int
    stock: int  # negative means unlimited
    image: NotRequired[str]
```

Don't retrofit `TypedDict`s across the codebase in an unrelated change; add one
where you're already working with that document.

## discord.py

- Type `interaction: discord.Interaction`, members as `discord.Member`, and
  slash-command parameters with the types Discord should enforce
  (`app_commands.Range[int, 1, 1000]`, `discord.Member`,
  `discord.TextChannel`): discord.py turns hints into option types.
- A parameter with a default is optional in Discord.

## References

- [typing — Support for type hints](https://docs.python.org/3/library/typing.html)
- [discord.py: app_commands](https://discordpy.readthedocs.io/en/stable/interactions/api.html)
