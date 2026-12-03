import math


def pm25_to_aqi(concentration: float) -> int:
    """Estimate the CPCB PM2.5 AQI sub-index."""

    if not math.isfinite(concentration) or concentration < 0:
        raise ValueError("Invalid PM2.5 concentration")

    c = math.floor(concentration + 0.5)

    breakpoints = [
        (0, 30, 0, 50),
        (31, 60, 51, 100),
        (61, 90, 101, 200),
        (91, 120, 201, 300),
        (121, 250, 301, 400),
    ]

    for c_low, c_high, i_low, i_high in breakpoints:
        if c_low <= c <= c_high:
            index = (
                (i_high - i_low)
                / (c_high - c_low)
                * (c - c_low)
                + i_low
            )
            return math.floor(index + 0.5)

    # Project approximation for the open-ended severe band.
    return min(
        500,
        max(401, math.floor(400 + (c - 250) * 100 / 130 + 0.5))
    )


def forecast_aqi(observed, predicted):
    """Calculate rolling 24-hour PM2.5 AQI estimates."""

    observed = list(map(float, observed))
    predicted = list(map(float, predicted))

    if len(observed) != 24:
        raise ValueError("Exactly 24 observations required")

    combined = observed + predicted

    if any(not math.isfinite(v) or v < 0 for v in combined):
        raise ValueError("Invalid PM2.5 values")

    result = []

    for i in range(24, len(combined)):
        window = combined[i - 23:i + 1]
        average = sum(window) / 24
        result.append(pm25_to_aqi(average))

    return result
