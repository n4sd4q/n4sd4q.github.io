"""Bench (banco chiaro). The night layout in daylight: the opening is a field in the colour of the package with the result on a white sheet, and the bench
is white with its tabs in the tint. Same content, same page; only the colours change (the class "day" at the end of night.css).

Good for: the same cases as the night layout, when a black page would be too heavy, for instance for printing or for long reading."""
import night


def build(page):
    return night.build(page, tone="light", classes="day")
