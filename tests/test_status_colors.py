from bookledger.ui.status_colors import (
    ERROR_COLOR,
    INVENTORY_STATUS_COLORS,
    NEUTRAL_COLOR,
    SUCCESS_COLOR,
    status_message_color,
    status_color_for_theme,
    WARNING_COLOR,
)


def test_inventory_status_colors_match_the_approved_mapping():
    assert INVENTORY_STATUS_COLORS == {
        "Available": SUCCESS_COLOR,
        "Sold": ERROR_COLOR,
        "Listed": NEUTRAL_COLOR,
        "Not for Sale": NEUTRAL_COLOR,
    }


def test_status_messages_classify_success_failure_and_neutral_information():
    assert status_message_color("Connected — Ready") == SUCCESS_COLOR
    assert status_message_color("Metadata retrieved · Open Library") == SUCCESS_COLOR
    assert status_message_color("Could not save provider settings") == ERROR_COLOR
    assert status_message_color("Scan Failed") == ERROR_COLOR
    assert status_message_color("Not attempted") == NEUTRAL_COLOR
    assert status_message_color("No matching ISBN record") == NEUTRAL_COLOR
    assert status_message_color("Testing a sample lookup…") == NEUTRAL_COLOR


def test_shell_status_colors_keep_readable_contrast_in_dark_theme():
    def luminance(color):
        values = [int(color[index:index + 2], 16) / 255 for index in (1, 3, 5)]
        channels = [value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4 for value in values]
        return sum(channel * weight for channel, weight in zip(channels, (0.2126, 0.7152, 0.0722)))

    for color in (SUCCESS_COLOR, ERROR_COLOR, WARNING_COLOR, NEUTRAL_COLOR):
        for theme in ("clam", "flatly", "bootstrap-light"):
            assert status_color_for_theme(color, theme) == color
        dark_color = status_color_for_theme(color, "bootstrap-dark")
        for background in ("#18212c", "#202c3a"):
            assert (luminance(dark_color) + 0.05) / (luminance(background) + 0.05) >= 4.5
    assert status_color_for_theme("#abcdef", "bootstrap-dark") == "#abcdef"
