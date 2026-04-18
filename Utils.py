from enum import Enum


class SheetError(Enum):
    EMPTY = 0
    TOOLONG = 1
    INVALID = 2
    WRONGTYPE = 3


def formatSheetItem(x) -> str:
    if x is None:
        return ""
    elif isinstance(x, int):
        return f"{x}.00"
    elif isinstance(x, float):
        return f"{x:.2f}"
    else:
        return x
