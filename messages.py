"""Alert texts for the dashboard's message mock. Nothing is ever sent."""

CUT_START = 18.5  # 18:30, the same start time simulate_evening() uses

# {start} and {end} are filled in with the time window of the cut.
# The Bengali text is the wording on slide 8 of the deck.
# The Hindi text is a draft: please have a native speaker check it.
ALERTS = {
    "English": ("Power will be low {start}–{end} pm today. "
                "Run pumps and chargers in the afternoon. "
                "Lights and fans stay on."),
    "বাংলা (Bengali)": ("আজ সন্ধ্যা {start}–{end} বিদ্যুৎ কম থাকবে। "
                        "পাম্প আর চার্জার বিকেলে চালান। "
                        "আলো-পাখা চালু থাকবে।"),
    "हिन्दी (Hindi, draft)": ("आज शाम {start}–{end} बजे बिजली कम रहेगी। "
                              "पंप और चार्जर दोपहर में चलाएँ। "
                              "लाइट-पंखा चालू रहेगा।"),
}
LANGUAGES = list(ALERTS)

# Sample wording from the deck, not a result of the simulation.
CREDIT_MESSAGE = "You shifted 3.2 kWh this week. ₹16 credit added to your bill."

_BENGALI_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


def clock(hour):
    """18.5 -> '6:30' (12-hour clock)."""
    whole = int(hour)
    minutes = int(round((hour - whole) * 60))
    return f"{(whole - 1) % 12 + 1}:{minutes:02d}"


def alert_text(cut_hours, language="English"):
    """The alert in the chosen language, with the time window for this cut."""
    start, end = clock(CUT_START), clock(CUT_START + cut_hours)
    if language.startswith("বাংলা"):
        start, end = start.translate(_BENGALI_DIGITS), end.translate(_BENGALI_DIGITS)
    return ALERTS[language].format(start=start, end=end)