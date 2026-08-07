"""Reusable field-level validator helpers for DTO models.

Adapted from the TiezAccountingWebApp ``src/dto/validators.py``.
"""

from enum import Enum
from typing import Annotated

from pydantic import AfterValidator


def require_non_empty_str(value: str, message: str) -> str:
    """Return a stripped non-empty string or raise ValueError with message."""
    if not value or len(value.strip()) == 0:
        raise ValueError(message)
    return value.strip()


def optional_non_empty_str(value: str | None, message: str) -> str | None:
    """Validate optional text where blank/whitespace is rejected when provided."""
    if value is not None and len(value.strip()) == 0:
        raise ValueError(message)
    return value.strip() if value else None


def strip_or_none(value: str | None) -> str | None:
    """Normalize optional string values to a stripped string or None."""
    if value is not None and len(value.strip()) == 0:
        return None
    return value.strip() if value else None


def positive_number(value: float, message: str = "Amount must be greater than 0") -> float:
    """Validate a number is strictly positive."""
    if value <= 0:
        raise ValueError(message)
    return value


def non_negative_number(value: float, message: str = "Amount cannot be negative") -> float:
    """Validate a number is non-negative."""
    if value < 0:
        raise ValueError(message)
    return value


def parse_enum[EnumT: Enum](
    value: str | EnumT | None,
    enum_cls: type[EnumT],
    field_name: str,
    *,
    allow_none: bool = False,
) -> EnumT | None:
    """Parse a string into enum_cls, preserving informative ValueError messages."""
    if value is None:
        if allow_none:
            return None
        raise ValueError(f"{field_name} must not be None")

    if isinstance(value, enum_cls):
        return value

    if isinstance(value, str):
        try:
            return enum_cls(value.lower())
        except ValueError as exc:
            allowed_values = [member.value for member in enum_cls]
            raise ValueError(
                f"Invalid {field_name} '{value}'. Allowed values: {', '.join(allowed_values)}"
            ) from exc

    if allow_none:
        raise ValueError(
            f"{field_name} must be a string, {enum_cls.__name__}, or None, "
            f"not {type(value).__name__}"
        )

    raise ValueError(
        f"{field_name} must be a string or {enum_cls.__name__}, not {type(value).__name__}"
    )


RequiredNonEmptyStr = Annotated[
    str,
    AfterValidator(lambda v: require_non_empty_str(v, "Value cannot be empty")),
]
OptionalNonEmptyStr = Annotated[
    str | None,
    AfterValidator(lambda v: optional_non_empty_str(v, "Value cannot be empty when provided")),
]
OptionalStrippedStr = Annotated[str | None, AfterValidator(strip_or_none)]

RequiredDescriptionStr = Annotated[
    str,
    AfterValidator(lambda v: require_non_empty_str(v, "Description cannot be empty")),
]
OptionalNonEmptyDescriptionStr = Annotated[
    str | None,
    AfterValidator(lambda v: optional_non_empty_str(v, "Description cannot be empty")),
]

PositiveAmount = Annotated[float, AfterValidator(positive_number)]
NonNegativeAmount = Annotated[float, AfterValidator(non_negative_number)]
