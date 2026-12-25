from bookledger.ui.genre_colors import genre_label_colors


def _luminance(color):
    channels = [int(color[index : index + 2], 16) / 255 for index in (1, 3, 5)]
    linear = [value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4 for value in channels]
    return sum(value * weight for value, weight in zip(linear, (0.2126, 0.7152, 0.0722)))


def test_genre_colors_are_stable_distinct_and_contrast_in_all_supported_themes():
    genres = ("Science", "History", "Fiction", "Art", "Custom Field Notes")
    for theme in ("clam", "flatly", "bootstrap-light", "bootstrap-dark"):
        colors = [genre_label_colors(genre, theme) for genre in genres]
        assert len({background for background, _foreground in colors}) == len(genres)
        for genre, (background, foreground) in zip(genres, colors):
            assert genre_label_colors(genre, theme) == (background, foreground)
            ratio = (_luminance(background) + 0.05) / (_luminance(foreground) + 0.05)
            ratio = max(ratio, 1 / ratio)
            assert ratio >= 4.5


def test_custom_genres_get_repeatable_colors_without_a_known_genre_entry():
    assert genre_label_colors("My Unusual Shelf", "clam") == genre_label_colors(" my unusual shelf ", "flatly")
    assert genre_label_colors("My Unusual Shelf", "clam") != genre_label_colors("Different Shelf", "clam")
