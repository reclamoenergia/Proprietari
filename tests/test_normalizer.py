from proprietari.normalizer import normalize_text


def test_normalize_text_preserves_meaningful_lines() -> None:
    normalized = normalize_text("Comune: Roma\r\n\r\n  Foglio:   12  \nParticella:  34\t\t")
    assert normalized.lines == ["Comune: Roma", "Foglio: 12", "Particella: 34"]
