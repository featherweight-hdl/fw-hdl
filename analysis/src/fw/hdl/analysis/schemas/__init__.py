"""JSON Schemas (2020-12) for the four analysis interfaces.

See docs/design/analysis-interfaces.md.
"""

from __future__ import annotations

import json
from importlib import resources
from typing import Any

_SUFFIX = ".schema.json"


def list_schemas() -> list[str]:
    """Names of the shipped schemas (file name without `.schema.json`)."""
    return sorted(
        f.name[: -len(_SUFFIX)]
        for f in resources.files(__name__).iterdir()
        if f.name.endswith(_SUFFIX)
    )


def load_schema(name: str) -> dict[str, Any]:
    return json.loads(resources.files(__name__).joinpath(name + _SUFFIX).read_text())


def validate(name: str, instance: Any) -> None:
    """Raise jsonschema.ValidationError if `instance` doesn't match schema `name`."""
    import jsonschema

    schema = load_schema(name)
    jsonschema.Draft202012Validator(schema).validate(instance)
