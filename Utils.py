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


def validateText(text, maxlen=26, regex=text_regex):
    errors = set()
    if text is None:
        errors.add(SheetError.EMPTY)
        return errors
    if not isinstance(text, str):
        errors.add(SheetError.WRONGTYPE)
        return errors
    if len(text) == 0:
        errors.add(SheetError.EMPTY)
    if len(text) > maxlen:
        errors.add(SheetError.TOOLONG)
    if regex.match(text) is None:
        errors.add(SheetError.INVALID)
    return errors


def validateRegName(reg_name):
    return validateText(reg_name, maxlen=40)


def validateAddress(addr):
    return validateText(addr)


def validateTin(tin):
    return validateText(tin, regex=tin_regex)


def validateGrossTax(gross_tax):
    errors = set()

    if gross_tax is None:
        errors.add(SheetError.EMPTY)
        return errors

    try:
        gross_tax = float(gross_tax)
    except ValueError:
        errors.add(SheetError.INVALID)

    return errors


def errorCheckColumns(reg_name, tin, gross_tax, addr_1, addr_2):
    errors = {}

    def add_err(i, x):
        if len(x) != 0:
            errors[i] = x

    add_err(0, validateRegName(reg_name))
    add_err(1, validateTin(tin))
    add_err(2, validateGrossTax(gross_tax))
    add_err(3, validateAddress(addr_1))
    add_err(4, validateAddress(addr_2))

    return errors


def toColNum(col: int) -> str:
    out = ""

    while col > 0:
        rem = col % 26
        out = chr(rem + ord("A") - 1) + out
        col = col // 26
    return out
