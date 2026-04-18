from enum import Enum
import re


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


text_regex = re.compile(r"[a-zA-Z0-9 ]+")
tin_regex = re.compile(r"\d\d\d-\d\d\d-\d\d\d")


def errorCheckColumns(reg_name, tin, gross_tax, addr_1, addr_2):
    errors = []

    def true_i(x):
        if x is reg_name:
            return 0
        if x is tin:
            return 1
        if x is gross_tax:
            return 2
        if x is addr_1:
            return 3
        if x is addr_2:
            return 4

    def validateText(text, maxlen=26, regex=text_regex):
        column = true_i(text)
        if text is None:
            errors.append((SheetError.EMPTY, column))
        if not isinstance(text, str):
            errors.append((SheetError.WRONGTYPE, column))
        if len(text) == 0:
            errors.append((SheetError.EMPTY, column))
        if len(text) > maxlen:
            errors.append((SheetError.TOOLONG, column))
        if regex.match(text) is None:
            errors.append((SheetError.INVALID, column))

    validateText(reg_name, maxlen=40)
    validateText(addr_1)
    validateText(addr_2)
    validateText(tin, regex=tin_regex)

    if gross_tax is None:
        errors.append((SheetError.EMPTY, true_i(gross_tax)))
    if not (isinstance(gross_tax, int) or isinstance(gross_tax, float)):
        errors.append((SheetError.WRONGTYPE, true_i(gross_tax)))

    return errors
