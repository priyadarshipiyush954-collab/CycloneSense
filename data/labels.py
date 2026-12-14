def category(kt: float) -> str:
    """Saffir-Simpson style class from 1-minute sustained wind in knots."""
    for limit, name in ((34, "TD"), (64, "TS"), (83, "C1"), (96, "C2"), (113, "C3"), (137, "C4")):
        if kt < limit:
            return name
    return "C5"
