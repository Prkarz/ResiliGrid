"""Alert texts for the dashboard's message mock. Nothing is ever sent."""

CUT_START = 18.5  # 18:30, the same start time simulate_evening() uses

ALERT = ("Power will be low {start}–{end} pm today. "
         "Run pumps and chargers in the afternoon. "
         "Lights and fans stay on.")

# Sample wording from the deck, not a result of the simulation.
CREDIT_MESSAGE = "You shifted 3.2 kWh this week. ₹16 credit added to your bill."


def clock(hour):
    """18.5 -> '6:30' (12-hour clock)."""
    whole = int(hour)
    minutes = int(round((hour - whole) * 60))
    return f"{(whole - 1) % 12 + 1}:{minutes:02d}"


def alert_text(cut_hours):
    """The alert, with the time window for this cut length."""
    return ALERT.format(start=clock(CUT_START), end=clock(CUT_START + cut_hours))
