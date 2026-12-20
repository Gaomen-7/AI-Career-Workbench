"""M1 date validation and order derivation (D01 v1.0 §10; D05 G06 §9).

Pure functions only: no current date/time, timezone or locale dependency.
"""

from __future__ import annotations

import calendar
import re
from dataclasses import dataclass
from datetime import date

DATE_PATTERN = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
PRECISION_VALUES = ("day", "month")


class DateValidationError(ValueError):
    """Carries the D05 error code (validation_error / date_year_out_of_range /
    date_order_invalid)."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def parse_date_input(value: str) -> date:
    """Validate a non-null date string: syntax (fullmatch, ASCII digits, no
    strip) -> year range 1000..9999 -> strict Gregorian calendar."""
    if not isinstance(value, str) or DATE_PATTERN.fullmatch(value) is None:
        raise DateValidationError("validation_error")
    year = int(value[0:4])
    month = int(value[5:7])
    day = int(value[8:10])
    if year < 1000 or year > 9999:
        raise DateValidationError("date_year_out_of_range")
    try:
        return date(year, month, day)
    except ValueError as exc:
        raise DateValidationError("validation_error") from exc


def validate_date_precision_pair(
    value: str | None, precision: str | None
) -> tuple[date | None, str | None]:
    """Validate one date + precision pair (date string form)."""
    parsed: date | None = None
    if value is not None:
        parsed = parse_date_input(value)
    if (value is None) != (precision is None):
        raise DateValidationError("validation_error")
    if precision is not None and precision not in PRECISION_VALUES:
        raise DateValidationError("validation_error")
    if parsed is not None and precision == "month" and parsed.day != 1:
        raise DateValidationError("validation_error")
    return parsed, precision


def interval(day: date, precision: str) -> tuple[date, date]:
    """Interval mapping: day -> [D, D]; month -> [first day, last day]."""
    if precision == "day":
        return day, day
    last = calendar.monthrange(day.year, day.month)[1]
    return day, date(day.year, day.month, last)


@dataclass(frozen=True)
class DateOrder:
    status: str
    reason: str | None


def derive_date_order(
    start: date | None,
    start_precision: str | None,
    end: date | None,
    end_precision: str | None,
    is_current: bool,
) -> DateOrder:
    """D05 §9.3 priority: missing/current/unknown first, then interval compare."""
    if start is None:
        return DateOrder("not_comparable", "missing_start")
    if is_current:
        return DateOrder("open_ended", "current_no_end")
    if end is None:
        return DateOrder("not_comparable", "end_unknown")
    assert start_precision is not None and end_precision is not None
    s_min, s_max = interval(start, start_precision)
    e_min, e_max = interval(end, end_precision)
    if s_min > e_max:
        return DateOrder("definite_invalid", None)
    if s_max <= e_min:
        return DateOrder("definite_valid", None)
    return DateOrder("indeterminate", "precision_overlap")


@dataclass(frozen=True)
class ValidatedRecordDates:
    start_date: date | None
    start_date_precision: str | None
    end_date: date | None
    end_date_precision: str | None
    is_current: bool
    date_order_status: str
    date_order_reason: str | None


def validate_record_dates(
    *,
    start_date: str | None,
    start_date_precision: str | None,
    end_date: str | None,
    end_date_precision: str | None,
    is_current: bool,
) -> ValidatedRecordDates:
    """D05 §9.2 exact step order for education/work records."""
    parsed_start = parse_date_input(start_date) if start_date is not None else None
    parsed_end = parse_date_input(end_date) if end_date is not None else None
    if (start_date is None) != (start_date_precision is None):
        raise DateValidationError("validation_error")
    if (end_date is None) != (end_date_precision is None):
        raise DateValidationError("validation_error")
    for precision in (start_date_precision, end_date_precision):
        if precision is not None and precision not in PRECISION_VALUES:
            raise DateValidationError("validation_error")
    if parsed_start is not None and start_date_precision == "month" and parsed_start.day != 1:
        raise DateValidationError("validation_error")
    if parsed_end is not None and end_date_precision == "month" and parsed_end.day != 1:
        raise DateValidationError("validation_error")
    if is_current and (parsed_end is not None or end_date_precision is not None):
        raise DateValidationError("validation_error")
    order = derive_date_order(
        parsed_start, start_date_precision, parsed_end, end_date_precision, is_current
    )
    if order.status == "definite_invalid":
        raise DateValidationError("date_order_invalid")
    return ValidatedRecordDates(
        start_date=parsed_start,
        start_date_precision=start_date_precision,
        end_date=parsed_end,
        end_date_precision=end_date_precision,
        is_current=is_current,
        date_order_status=order.status,
        date_order_reason=order.reason,
    )


def validate_target_date(
    target_date: str | None, target_date_precision: str | None
) -> tuple[date | None, str | None]:
    """Career goal target date: same syntax/year/calendar/pair/precision rules,
    no ordering derived."""
    parsed: date | None = None
    if target_date is not None:
        parsed = parse_date_input(target_date)
    if (target_date is None) != (target_date_precision is None):
        raise DateValidationError("validation_error")
    if target_date_precision is not None and target_date_precision not in PRECISION_VALUES:
        raise DateValidationError("validation_error")
    if parsed is not None and target_date_precision == "month" and parsed.day != 1:
        raise DateValidationError("validation_error")
    return parsed, target_date_precision
