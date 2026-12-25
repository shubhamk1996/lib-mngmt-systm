from urllib.parse import quote, urlencode


def upi_link(upi_id: str, name: str, amount: float, note: str) -> str:
    """Standard UPI deep link, understood by UPI apps."""
    params = {"pa": upi_id, "pn": name, "am": f"{amount:.2f}", "cu": "INR", "tn": f"Fine {note}"}
    return "upi://pay?" + urlencode(params, quote_via=quote, safe="@")
