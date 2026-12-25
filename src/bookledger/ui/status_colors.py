"""Shared semantic colors for concise status indicators."""

SUCCESS_COLOR = "#18723a"
ERROR_COLOR = "#b42318"
WARNING_COLOR = "#a15c00"
NEUTRAL_COLOR = "#64748b"

def status_color_for_theme(color: str, theme: str) -> str:
    """Keep the shell's semantic status colors readable on dark surfaces."""
    if theme == "bootstrap-dark":
        return {
            SUCCESS_COLOR: "#82d9a0", ERROR_COLOR: "#ffaaa3",
            WARNING_COLOR: "#f0c779", NEUTRAL_COLOR: "#b3c4d6",
        }.get(color, color)
    return color


INVENTORY_STATUS_COLORS = {
    "Available": SUCCESS_COLOR,
    "Sold": ERROR_COLOR,
    "Listed": NEUTRAL_COLOR,
    "Not for Sale": NEUTRAL_COLOR,
}


def status_message_color(message: str) -> str:
    """Return a semantic color for a status message, defaulting to neutral."""
    text = str(message or "").strip().casefold()
    if any(term in text for term in (
        "failed", "error", "could not", "unable to", "unavailable", "timeout", "timed out",
    )):
        return ERROR_COLOR
    if any(term in text for term in (
        "connected", " ready", "retrieved", "success", "saved", " removed", " added",
        "enabled", "photo received", "completed", "cleared", "restored", "exported",
    )):
        return SUCCESS_COLOR
    return NEUTRAL_COLOR
