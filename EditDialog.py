from enum import Enum


class SheetErrors(Enum):
    EMPTY = 0
    TOOLONG = 1
    INVALID = 2
    WRONGTYPE = 3
