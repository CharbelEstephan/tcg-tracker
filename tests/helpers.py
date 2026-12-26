"""Small helpers shared by the test modules."""


def flashes(client):
    with client.session_transaction() as s:
        return s.get("_flashes", [])


def pull(**fields):
    """Form data for the pull form. Shared fields are keyword args; set
    lines are lines=[{...}, ...] using the per-line field names."""
    lines = fields.pop("lines", [])
    data = {"acquired_on": "2026-12-20", "product": "Single Pack", **fields}
    for n, line in enumerate(lines):
        for key, value in line.items():
            data[f"lines-{n}-{key}"] = value
    return data
