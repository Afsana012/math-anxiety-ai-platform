"""Rule-based scoring. Django-r upor depend kore na, tai alada test kora jay."""

MIN_EVIDENCE = 2  # REQ-65: ekta answer dekhe topic-ke weak bola jabe na


def topic_status(correct, total):
    if total < MIN_EVIDENCE:
        return "Not enough evidence"
    ratio = correct / total
    # Threshold-gulo placeholder; supervisor/teacher diye validate korte hobe
    if ratio >= 0.8:
        return "Strong"
    if ratio >= 0.6:
        return "Moderate"
    if ratio >= 0.4:
        return "Needs Practice"
    return "Weak"


def anxiety_score(ratings):
    """1-5 Likert rating-er jogfol. Level/cut-off validate na hoya porjonto deya hocche na."""
    if not ratings or any(r not in (1, 2, 3, 4, 5) for r in ratings):
        raise ValueError("Every item needs a rating from 1 to 5")
    return sum(ratings)
