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

# Apply each (selector, rules) pair in PAGE_STYLES to the whole site.
for selector, rules in PAGE_STYLES:
    add_website_css(selector, rules)


@dataclass
class VehicleTrip:
    """One recorded trip: miles driven, gallons used, price, and type."""
    distance: float
    fuel_used: float
    gas_price: float
    trip_type: str


@dataclass
class State:
    """Data that persists across the whole website."""
    trips: list[VehicleTrip]
    current_gas_price: float
    target_distance: float
    prediction_result: float
    message: str


# ---------------------------------------------------------------- helpers
def parse_positive_number(text: str) -> float:
    """Convert text to a float; return -1.0 if invalid or not positive."""
    try:
        value = float(text)
    except ValueError:
        return -1.0
    if value <= 0:
        return -1.0
    return value


def calculate_mpg(distance: float, fuel_used: float) -> float:
    """Return miles per gallon, or 0.0 when no fuel was used."""
    if fuel_used > 0:  # prevents division by zero
        return distance / fuel_used
    return 0.0


def trip_cost(trip: VehicleTrip) -> float:
    """Return the dollar cost of fuel for one trip."""
    return trip.fuel_used * trip.gas_price


def average_mpg(trips: list[VehicleTrip]) -> float:
    """Return overall MPG: total miles divided by total gallons."""
    total_distance = 0.0
    total_fuel = 0.0
    for trip in trips:
        total_distance += trip.distance
        total_fuel += trip.fuel_used
    return calculate_mpg(total_distance, total_fuel)


def average_mpg_by_type(trips: list[VehicleTrip]) -> dict[str, float]:
    """Return a dictionary of trip type -> average MPG for types in use."""
    result = {}
    for trip_type in TRIP_TYPES:
        matching = [trip for trip in trips if trip.trip_type == trip_type]
        if len(matching) > 0:
            result[trip_type] = average_mpg(matching)
    return result


def best_trip_index(trips: list[VehicleTrip]) -> int:
    """Return the 0-based index of the highest-MPG trip, or -1 if none."""
    best_index = -1
    best_mpg = 0.0
    for position, trip in enumerate(trips):
        mpg = calculate_mpg(trip.distance, trip.fuel_used)
        if mpg > best_mpg:
            best_mpg = mpg
            best_index = position
    return best_index


def regression_gallons(trips: list[VehicleTrip], distance: float) -> float:
    """Predict gallons with a least-squares line; return 0.0 if impossible.

    slope = covariance / variance, intercept = mean_fuel - slope * mean_dist.
    Needs at least 2 trips that do not all share the same distance.
    """
    count = len(trips)
    if count < 2:
        return 0.0
    mean_distance = sum(trip.distance for trip in trips) / count
    mean_fuel = sum(trip.fuel_used for trip in trips) / count
    spread = sum((trip.distance - mean_distance) ** 2 for trip in trips)
    if spread == 0:
        return 0.0
    covariance = sum((trip.distance - mean_distance)
                     * (trip.fuel_used - mean_fuel) for trip in trips)
    slope = covariance / spread
    intercept = mean_fuel - slope * mean_distance
    return max(slope * distance + intercept, 0.0)


def estimate_gallons(trips: list[VehicleTrip], distance: float) -> float:
    """Estimate gallons for a future trip (regression, else average MPG)."""
    predicted = regression_gallons(trips, distance)
    if predicted > 0:
        return predicted
    mpg = average_mpg(trips)
    if mpg > 0:
        return distance / mpg
    return 0.0


def trip_label(index: int) -> str:
    """Return the dropdown label for the trip at a 0-based index."""
    return f"Trip {index + 1}"


def label_to_index(label: str) -> int:
    """Convert a label like 'Trip 3' back to the 0-based index 2."""
    return int(label.split(" ")[1]) - 1


def take_message(state: State) -> str:
    """Return the stored message and clear it so it only shows once."""
    message = state.message
    state.message = ""
    return message


def dashboard_rows(trips: list[VehicleTrip]) -> list[list[str]]:
    """Return the table rows (with header) for the home dashboard."""
    total_miles = sum(trip.distance for trip in trips)
    total_cost = sum(trip_cost(trip) for trip in trips)
    return [["Metric", "Value"],
            ["Trips logged", str(len(trips))],
            ["Total miles", f"{total_miles:.1f}"],
            ["Average MPG", f"{average_mpg(trips):.2f}"],
            ["Total fuel spending", f"${total_cost:.2f}"]]


def details_rows(trip: VehicleTrip) -> list[list[str]]:
    """Return the table rows (with header) describing one trip."""
    return [["Detail", "Value"],
            ["Type", trip.trip_type],
            ["Distance", f"{trip.distance:.1f} miles"],
            ["Fuel used", f"{trip.fuel_used:.2f} gallons"],
            ["Gas price", f"${trip.gas_price:.2f} per gallon"],
            ["MPG", f"{calculate_mpg(trip.distance, trip.fuel_used):.2f}"],
            ["Total cost", f"${trip_cost(trip):.2f}"],
            ["Cost per mile", f"${trip_cost(trip) / trip.distance:.3f}"]]


def summary_rows(trips: list[VehicleTrip]) -> list[list[str]]:
    """Return the overview rows (with header) for the statistics page."""
    best = best_trip_index(trips)
    best_trip = trips[best]
    best_mpg = calculate_mpg(best_trip.distance, best_trip.fuel_used)
    return [["Metric", "Value"],
            ["Overall average MPG", f"{average_mpg(trips):.2f}"],
            ["Best trip", f"{trip_label(best)} ({best_mpg:.2f} MPG)"]]


# ----------------------------------------------------------------- routes
@route
def index(state: State) -> Page:
    """Home dashboard with summary statistics and quick links."""
    content = [Header("Vehicle Performance Tracker"), take_message(state)]
    if len(state.trips) == 0:
        content.append("No trips logged yet. Log your first trip!")
    else:
        content.append(Header("Your Dashboard", 3))
        content.append(Table(dashboard_rows(state.trips)))
    content += [LineBreak(),
                Button("Log a Trip", log_trip_page),
                Button("View History", view_history_page),
                Button("Statistics", stats_page),
                Button("Cost Calculator", cost_calculator_page)]
    return Page(state, content)


@route
def log_trip_page(state: State) -> Page:
    """Form page for entering a new trip."""
    return Page(state, [
        Header("Log New Trip"), take_message(state),
        "Distance (miles):", TextBox("distance_input", ""),
        "Fuel used (gallons):", TextBox("fuel_input", ""),
        "Gas price ($/gallon):",
        TextBox("gas_price_input", str(state.current_gas_price)),
        "Trip type:", SelectBox("trip_type_input", TRIP_TYPES, "Mixed"),
        Button("Save Trip", add_trip),
        Button("Back", index),
    ])


@route
def add_trip(state: State, distance_input: str, fuel_input: str,
             gas_price_input: str, trip_type_input: str) -> Page:
    """Validate form values and append a new VehicleTrip to the state."""
    distance = parse_positive_number(distance_input)
    fuel_used = parse_positive_number(fuel_input)
    gas_price = parse_positive_number(gas_price_input)
    if distance < 0 or fuel_used < 0 or gas_price < 0:
        state.message = "Please enter positive numbers in every box."
        return log_trip_page(state)
    state.trips.append(
        VehicleTrip(distance, fuel_used, gas_price, trip_type_input))
    state.current_gas_price = gas_price
    state.message = (f"Saved! That trip got "
                     f"{calculate_mpg(distance, fuel_used):.2f} MPG.")
    return index(state)


@route
def view_history_page(state: State) -> Page:
    """Table of every recorded trip plus a selector for details/delete."""
    content = [Header("Trip History"), take_message(state)]
    if len(state.trips) == 0:
        content.append("No trips to show yet.")
    else:
        rows = [["Trip", "Type", "Miles", "Gallons", "MPG", "Cost"]]
        labels = []
        for position, trip in enumerate(state.trips):  # loop over instances
            labels.append(trip_label(position))
            rows.append([trip_label(position), trip.trip_type,
                         f"{trip.distance:.1f}", f"{trip.fuel_used:.2f}",
                         f"{calculate_mpg(trip.distance, trip.fuel_used):.2f}",
                         f"${trip_cost(trip):.2f}"])
        content += [Table(rows), LineBreak(), "Choose a trip:",
                    SelectBox("selected_trip", labels, labels[0]),
                    Button("View Details", trip_details_page),
                    Button("Delete Trip", delete_trip)]
    content.append(Button("Back", index))
    return Page(state, content)


@route
def trip_details_page(state: State, selected_trip: str) -> Page:
    """Detailed metrics for the trip chosen in the history page."""
    position = label_to_index(selected_trip)
    if position < 0 or position >= len(state.trips):
        state.message = "That trip no longer exists."
        return view_history_page(state)
    trip = state.trips[position]
    return Page(state, [
        Header(selected_trip),
        Table(details_rows(trip)),
        LineBreak(),
        Button("Back to History", view_history_page),
    ])


@route
def delete_trip(state: State, selected_trip: str) -> Page:
    """Remove the trip chosen in the history page from the state."""
    position = label_to_index(selected_trip)
    if 0 <= position < len(state.trips):
        state.trips.pop(position)
        state.message = f"Deleted {selected_trip}."
    else:
        state.message = "That trip no longer exists."
    return view_history_page(state)


@route
def stats_page(state: State) -> Page:
    """Overall statistics, best trip, and average MPG per trip type."""
    content = [Header("Trip Statistics")]
    if len(state.trips) == 0:
        content.append("Log a trip to see statistics.")
    else:
        type_rows = [["Trip type", "Average MPG"]]
        for trip_type, mpg in average_mpg_by_type(state.trips).items():
            type_rows.append([trip_type, f"{mpg:.2f}"])
        content += [Header("Overview", 3),
                    Table(summary_rows(state.trips)),
                    Header("Average MPG by trip type", 3),
                    Table(type_rows),
                    LineBreak()]
    content.append(Button("Back", index))
    return Page(state, content)


@route
def cost_calculator_page(state: State) -> Page:
    """Form page for estimating the cost of an upcoming trip."""
    content = [Header("Trip Cost Calculator"), take_message(state)]
    if len(state.trips) == 0:
        content.append("Log at least one trip first to unlock estimates.")
    else:
        content += ["Planned distance (miles):",
                    TextBox("target_input", str(state.target_distance)),
                    "Current gas price ($/gallon):",
                    TextBox("price_input", str(state.current_gas_price)),
                    "Round trip (doubles the distance)?",
                    CheckBox("round_trip", False),
                    Button("Estimate Cost", run_calculation)]
        if state.prediction_result > 0:
            content.append(Header(
                f"Estimated cost: ${state.prediction_result:.2f}", 3))
    content.append(Button("Back", index))
    return Page(state, content)


@route
def run_calculation(state: State, target_input: str, price_input: str,
                    round_trip: bool) -> Page:
    """Estimate the cost of a planned trip and store it in the state."""
    distance = parse_positive_number(target_input)
    price = parse_positive_number(price_input)
    if distance <= 0 or price <= 0:
        state.message = "Distance and gas price must be positive numbers."
        state.prediction_result = 0.0
        return cost_calculator_page(state)
    state.target_distance = distance
    state.current_gas_price = price
    effective_distance = distance * 2 if round_trip else distance
    gallons = estimate_gallons(state.trips, effective_distance)
    state.prediction_result = gallons * price
    state.message = (f"You'd need about {gallons:.2f} gallons "
                     f"for {effective_distance:.1f} miles.")
    return cost_calculator_page(state)


# ------------------------------------------------------------------ tests
def make_state(with_trips: bool) -> State:
    """Build a fresh State for tests (test helper, not a route)."""
    trips = []
    if with_trips:
        trips = [VehicleTrip(100.0, 4.0, 3.0, "Highway"),
                 VehicleTrip(200.0, 10.0, 4.0, "City")]
    return State(trips, DEFAULT_GAS_PRICE, 0.0, 0.0, "")


# helper functions
assert_equal(parse_positive_number("5"), 5.0)
assert_equal(parse_positive_number("abc"), -1.0)
assert_equal(parse_positive_number("-2"), -1.0)
assert_equal(parse_positive_number("0"), -1.0)
assert_equal(calculate_mpg(100.0, 4.0), 25.0)
assert_equal(calculate_mpg(100.0, 0.0), 0.0)
assert_equal(trip_cost(VehicleTrip(100.0, 4.0, 3.0, "Mixed")), 12.0)
assert_equal(round(average_mpg(make_state(True).trips), 2), 21.43)
assert_equal(average_mpg([]), 0.0)
assert_equal(average_mpg_by_type(make_state(True).trips),
             {"Highway": 25.0, "City": 20.0})
assert_equal(best_trip_index(make_state(True).trips), 0)
assert_equal(best_trip_index([]), -1)
assert_equal(round(estimate_gallons(make_state(True).trips, 150.0), 2), 7.0)
assert_equal(estimate_gallons(make_state(True).trips[:1], 50.0), 2.0)
assert_equal(estimate_gallons([], 50.0), 0.0)
assert_equal(trip_label(0), "Trip 1")
assert_equal(label_to_index("Trip 3"), 2)
assert_equal(dashboard_rows(make_state(True).trips),
             [["Metric", "Value"], ["Trips logged", "2"],
              ["Total miles", "300.0"], ["Average MPG", "21.43"],
              ["Total fuel spending", "$52.00"]])
assert_equal(details_rows(make_state(True).trips[0])[5], ["MPG", "25.00"])
assert_equal(details_rows(make_state(True).trips[0])[7],
             ["Cost per mile", "$0.120"])
assert_equal(summary_rows(make_state(True).trips),
             [["Metric", "Value"], ["Overall average MPG", "21.43"],
              ["Best trip", "Trip 1 (25.00 MPG)"]])

# take_message
test_state = make_state(False)
test_state.message = "hello"
assert_equal(take_message(test_state), "hello")
assert_equal(test_state.message, "")

# index
assert_equal(index(make_state(False)).content[2],
             "No trips logged yet. Log your first trip!")
assert_equal(index(make_state(True)).content[2], Header("Your Dashboard", 3))

# log_trip_page
assert_equal(log_trip_page(make_state(False)).content[0],
             Header("Log New Trip"))

# add_trip (valid and invalid input)
test_state = make_state(False)
test_page = add_trip(test_state, "100", "4", "3.0", "Highway")
assert_equal(test_page.state.trips,
             [VehicleTrip(100.0, 4.0, 3.0, "Highway")])
assert_equal(test_page.content[1], "Saved! That trip got 25.00 MPG.")
test_page = add_trip(make_state(False), "abc", "4", "3.0", "City")
assert_equal(len(test_page.state.trips), 0)
assert_equal(test_page.content[1],
             "Please enter positive numbers in every box.")

# view_history_page
assert_equal(view_history_page(make_state(False)).content[2],
             "No trips to show yet.")
assert_equal(len(view_history_page(make_state(True)).content), 9)

# trip_details_page
test_page = trip_details_page(make_state(True), "Trip 1")
assert_equal(test_page.content[0], Header("Trip 1"))
assert_equal(trip_details_page(make_state(True), "Trip 9").content[1],
             "That trip no longer exists.")

# delete_trip
test_page = delete_trip(make_state(True), "Trip 1")
assert_equal(test_page.state.trips, [VehicleTrip(200.0, 10.0, 4.0, "City")])
assert_equal(test_page.content[1], "Deleted Trip 1.")

# stats_page
assert_equal(stats_page(make_state(False)).content[1],
             "Log a trip to see statistics.")
assert_equal(stats_page(make_state(True)).content[1], Header("Overview", 3))

# cost_calculator_page
assert_equal(cost_calculator_page(make_state(False)).content[2],
             "Log at least one trip first to unlock estimates.")
assert_equal(len(cost_calculator_page(make_state(True)).content), 10)

# run_calculation (valid, round trip, invalid)
test_page = run_calculation(make_state(True), "150", "3.0", False)
assert_equal(round(test_page.state.prediction_result, 2), 21.0)
assert_equal(test_page.content[1],
             "You'd need about 7.00 gallons for 150.0 miles.")
test_page = run_calculation(make_state(True), "150", "3.0", True)
assert_equal(round(test_page.state.prediction_result, 2), 48.0)
test_page = run_calculation(make_state(True), "abc", "3.0", False)
assert_equal(test_page.state.prediction_result, 0.0)
assert_equal(test_page.content[1],
             "Distance and gas price must be positive numbers.")


if __name__ == "__main__":
    start_server(State([], DEFAULT_GAS_PRICE, 0.0, 0.0, ""))
