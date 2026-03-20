from typing import Any

from app.schemas import EvaluationResult, PitchStats


def _cents_label(delta: float) -> str:
    if delta > 30:
        return "noticeably sharp"
    if delta > 10:
        return "slightly sharp"
    if delta < -30:
        return "noticeably flat"
    if delta < -10:
        return "slightly flat"
    return "close to the target"


def build_feedback(
    segment_id: int,
    segment_label: str,
    _lyrics: str,
    comparison: dict[str, Any],
) -> EvaluationResult:
    score = comparison.get("score", 0.0)
    mac = comparison.get("mean_abs_cents")
    voiced = comparison.get("voiced_ratio", 0.0)
    u_m = comparison.get("user_midi_median")
    r_m = comparison.get("ref_midi_median")

    pitch_feedback: list[str] = []
    tone_feedback: list[str] = []
    practice: list[str] = [
        "Use a piano or tuner app to match the starting pitch, then sing the phrase on a light hum before adding words.",
        "Record yourself and compare waveforms or pitch curves in a DAW to see sustained notes vs. the reference.",
        "Practice on 'ng' or lip trills through the phrase to keep airflow steady without straining the throat.",
    ]

    delta = (u_m - r_m) * 100 if u_m is not None and r_m is not None else 0.0

    if mac is not None:
        pitch_feedback.append(
            f"Average pitch distance from the reference contour: about {mac:.0f} cents "
            f"(100 cents = one semitone)."
        )
        if mac < 25:
            pitch_feedback.append(
                "Your pitch tracking is fairly close—focus next on vowel shape and timing."
            )
        elif mac < 60:
            pitch_feedback.append(
                f"Overall tendency: {_cents_label(delta)} compared to the modeled line for this excerpt."
            )
        else:
            pitch_feedback.append(
                "Try slower, syllable-by-syllable matching with a keyboard before speeding up."
            )
    else:
        pitch_feedback.append(
            "Could not detect a stable pitch—try singing closer to the mic, reduce background noise, "
            "or hold vowels a bit longer."
        )

    if voiced < 0.35:
        tone_feedback.append(
            "A large part of the take looks unvoiced or very breathy; for evaluation, use a clearer, "
            "sustained tone on vowels."
        )
    else:
        tone_feedback.append(
            "For cadence, tap the beat lightly and aim to land consonants slightly ahead of the beat "
            "while sustaining vowels."
        )
        tone_feedback.append(
            "Bruno Mars lines in this era often use relaxed jaw and forward placement—keep the tongue "
            "tip relaxed and space in the back of the mouth for a similar brightness."
        )

    timing_notes = (
        "Timing was not scored from audio alone in this demo—focus on phrase shape and steady rhythm "
        "against a metronome or the original track."
    )

    summary = (
        f"Segment “{segment_label}”: estimated pitch match score {score:.0f}/100. "
        f"Use the tips below to tighten pitch, then revisit tone and pocket."
    )

    return EvaluationResult(
        segment_id=segment_id,
        pitch_match_score=score,
        timing_notes=timing_notes,
        pitch_feedback=pitch_feedback,
        tone_and_cadence_feedback=tone_feedback,
        practice_methods=practice,
        summary=summary,
        stats=PitchStats(
            mean_hz=None,
            median_hz=None,
            voiced_ratio=voiced,
        ),
    )
