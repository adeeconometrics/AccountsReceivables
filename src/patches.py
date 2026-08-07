"""Monkey-patches to make SQLAlchemy's Mapped[T] annotations work with SQLModel + Pydantic.

Adapted verbatim from the TiezAccountingWebApp ``src/patches.py``.

SQLModel fields annotated as ``Mapped[T]`` give mypy the correct type information:
- Class-level access → InstrumentedAttribute[T] (has .in_(), .ilike(), ==, etc.)
- Instance-level access → T (plain Python type)

However, SQLModel's metaclass processes annotations in two phases that don't understand
``Mapped[T]``:

1. **Pydantic schema generation** — Pydantic tries to generate a JSON schema for
   ``Mapped[str]`` and fails because ``Mapped`` is not a Pydantic type.
2. **SQLAlchemy column type resolution** — SQLModel's ``get_sa_type_from_type_annotation``
   tries to map ``Mapped[str]`` to a SQLAlchemy column type and fails.

These patches bridge the gap by unwrapping ``Mapped[T]`` → ``T`` at class-creation time.
They run once per model class at import time and add zero overhead to hot paths
(attribute access, queries).
"""

from typing import get_args, get_origin

from pydantic_core import core_schema
from sqlalchemy.orm import Mapped

# ---------------------------------------------------------------------------
# Patch 1: Pydantic — unwrap Mapped[T] → T for schema generation
# ---------------------------------------------------------------------------


@classmethod  # type: ignore[misc]
def _mapped_pydantic_schema(
    cls: type, source_type: type, handler: object
) -> core_schema.CoreSchema:
    """Tell Pydantic to use the inner type T from Mapped[T] for schema generation."""
    args = get_args(source_type)
    if args:
        return handler(args[0])  # type: ignore[operator,no-any-return]
    return core_schema.any_schema()


Mapped.__get_pydantic_core_schema__ = _mapped_pydantic_schema  # type: ignore[attr-defined]


# ---------------------------------------------------------------------------
# Patch 2: SQLModel — unwrap Mapped[T] → T for SQLAlchemy column types
# ---------------------------------------------------------------------------

import sqlmodel._compat as _compat  # noqa: E402
import sqlmodel.main as _main  # noqa: E402

_original_get_sa_type = _compat.get_sa_type_from_type_annotation


def _patched_get_sa_type(annotation: object) -> object:
    """Resolve Mapped[T] → T before passing to SQLModel's type resolver."""
    origin = get_origin(annotation)
    if origin is Mapped:
        args = get_args(annotation)
        if args:
            return _original_get_sa_type(args[0])
    return _original_get_sa_type(annotation)


_compat.get_sa_type_from_type_annotation = _patched_get_sa_type  # type: ignore[attr-defined,unused-ignore]
_main.get_sa_type_from_type_annotation = _patched_get_sa_type  # type: ignore[attr-defined,unused-ignore]


# ---------------------------------------------------------------------------
# Patch 3: SQLModel — unwrap Mapped[T] → T for nullable detection
# ---------------------------------------------------------------------------
# is_field_noneable checks if field.annotation is Optional[X] (a union type).
# With Mapped[Optional[X]], get_origin returns Mapped, not Union — so the
# Optional check fails and the column is created as NOT NULL.

_original_is_field_noneable = _compat.is_field_noneable


def _patched_is_field_noneable(field: object) -> bool:
    """Unwrap Mapped[T] before checking if the field is nullable."""
    annotation = getattr(field, "annotation", None)
    if annotation is not None and get_origin(annotation) is Mapped:
        args = get_args(annotation)
        if args:
            # Create a shallow copy with the unwrapped annotation so the
            # original logic can detect Optional[T] correctly.
            inner = args[0]
            try:
                orig_ann = field.annotation  # type: ignore[attr-defined]
                field.annotation = inner  # type: ignore[attr-defined]
                result = _original_is_field_noneable(field)  # type: ignore[arg-type]
            finally:
                field.annotation = orig_ann  # type: ignore[attr-defined]
            return result
    return _original_is_field_noneable(field)  # type: ignore[arg-type]


_compat.is_field_noneable = _patched_is_field_noneable  # type: ignore[attr-defined,unused-ignore]
_main.is_field_noneable = _patched_is_field_noneable  # type: ignore[attr-defined,unused-ignore]
