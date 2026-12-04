"""Vehicle Performance Tracker: log trips, view MPG, and estimate trip costs.

ADVANCED TECHNIQUES USED (not all covered in class):
* Generator expressions inside sum(), e.g. sum(t.distance for t in trips).
  This is a loop written inside the call: it feeds each trip's distance to
  sum() one at a time, without building a separate list first.
* List comprehension with a filter, e.g. [t for t in trips if t.x == y],
  builds a new list holding only the items whose condition is True.
* enumerate(items) gives (position, item) pairs so that a loop can know
  both the index and the item at the same time.
* str.split(" ") breaks "Trip 3" into ["Trip", "3"] so the number can be
  read back out of a SelectBox choice.
* dict.items() lets a loop receive each key and value of a dictionary.
* Format specs inside f-strings, e.g. f"{value:.2f}" rounds to 2 decimals.
* Least-squares linear regression (see regression_gallons) is done by hand.
* add_website_css(selector, css) from Drafter injects CSS rules into the
  page. A loop with tuple unpacking (for selector, rules in PAGE_STYLES)
  applies every rule in the PAGE_STYLES constant, which is a list of
  (CSS selector, CSS declarations) pairs.
"""
from dataclasses import dataclass

from drafter import (Button, CheckBox, Header, LineBreak, Page, SelectBox,
                     Table, TextBox, add_website_css, assert_equal,
                     hide_debug_information, route, set_site_information,
                     set_website_title, start_server)

set_site_information(
    author="YOUR NAME",
    description="Track vehicle trips, calculate MPG, and estimate trip costs.",
    sources=["Drafter documentation", "Least-squares regression formulas"],
    planning=["planning.pdf"],
    links=["https://github.com/YOUR-USERNAME/YOUR-REPO"],
)

DEFAULT_GAS_PRICE = 3.50  # global constants are allowed
TRIP_TYPES = ["City", "Highway", "Mixed"]  # global constant (never changed)

# Global constant: (CSS selector, CSS declarations) pairs for the site theme.
PAGE_STYLES = [
    ("body", "font-family: 'Segoe UI', Arial, sans-serif; "
             "background: #f4f6fb; color: #1f2937; line-height: 1.5;"),
    ("h1", "color: #1d4ed8; border-bottom: 3px solid #1d4ed8; "
           "padding-bottom: 8px;"),
    ("h3", "color: #334155; margin-top: 22px;"),
    ("button", "background: #2563eb; color: white; border: none; "
               "padding: 10px 18px; margin: 6px 8px 6px 0; "
               "border-radius: 8px; font-weight: 600; cursor: pointer;"),
    ("button:hover", "background: #1e40af;"),
    ("input[type=text], select",
     "padding: 8px; margin: 4px 0 12px 0; min-width: 220px; "
     "border: 1px solid #cbd5e1; border-radius: 6px;"),
    ("table", "border-collapse: collapse; width: 100%; background: white; "
              "border-radius: 8px; overflow: hidden; "
              "box-shadow: 0 2px 6px rgba(0, 0, 0, 0.12);"),
    ("th", "background: #1d4ed8; color: white; padding: 10px; "
           "text-align: left;"),
    ("td", "padding: 10px; border-bottom: 1px solid #e2e8f0;"),
    ("tr:nth-child(even)", "background: #f1f5f9;"),
]

set_website_title("Vehicle Performance Tracker")
hide_debug_information()
for selector, rules in PAGE_STYLES:  #
