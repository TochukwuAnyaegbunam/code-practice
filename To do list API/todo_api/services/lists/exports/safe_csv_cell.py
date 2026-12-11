def safe_csv_cell(value: object) -> object:
    if value is None:
        return ""

    if not isinstance(value, str):
        return value

    stripped = value.lstrip()

    if (
        stripped.startswith(("=", "+", "-", "@"))
        or value.startswith(("\t", "\r", "\n"))
    ):
        return "'" + value

    return value