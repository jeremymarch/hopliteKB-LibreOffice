# hoplite_accent is added to sys.path in pyproject.toml
from hoplite_accent import Diacritic, UnicodeMode, accent_letter


def test_diacritics():
    letter = accent_letter("α", Diacritic.ACUTE, UnicodeMode.PRECOMPOSED, True)
    assert letter == "ά"

    # pass diacritic parameter as int
    letter = accent_letter("α", 5, UnicodeMode.PRECOMPOSED, True)
    assert letter == "ά"

    # pass diacritic parameter as str
    letter = accent_letter("α", "5", UnicodeMode.PRECOMPOSED, True)
    assert letter == "ά"

    # pass diacritic parameter out of range
    letter = accent_letter("α", 1000, UnicodeMode.PRECOMPOSED, True)
    assert letter is None

    letter = accent_letter("ά", Diacritic.SMOOTH_BREATHING, UnicodeMode.PRECOMPOSED, True)
    assert letter == "ἄ"

    letter = accent_letter("ἄ", Diacritic.MACRON, UnicodeMode.PRECOMPOSED, True)
    assert letter == "\u1FB1\u0313\u0301"  # NFC: precomposed alpha with macron + combining

    letter = accent_letter("\u1FB1\u0313\u0301", Diacritic.IOTA_SUBSCRIPT, UnicodeMode.PRECOMPOSED, True)
    assert letter == "\u1FB1\u0313\u0301\u0345"

    # turn off iota subscript with toggle_off == True
    letter = accent_letter("\u1FB1\u0313\u0301\u0345", Diacritic.IOTA_SUBSCRIPT, UnicodeMode.PRECOMPOSED, True)
    assert letter == "\u1FB1\u0313\u0301"

    # still recognize decomposed input from earlier versions, but output NFC
    letter = accent_letter("α\u0304\u0313\u0301", Diacritic.IOTA_SUBSCRIPT, UnicodeMode.PRECOMPOSED, True)
    assert letter == "\u1FB1\u0313\u0301\u0345"

    letter = accent_letter("ρ", Diacritic.ROUGH_BREATHING, UnicodeMode.PRECOMPOSED, True)
    assert letter == "ῥ"

    # illegal diacritic
    letter = accent_letter("ρ", Diacritic.BREVE, UnicodeMode.PRECOMPOSED, True)
    assert letter is None

    # illegal diacritic
    letter = accent_letter("ε", Diacritic.MACRON, UnicodeMode.PRECOMPOSED, True)
    assert letter is None

    # illegal diacritic
    letter = accent_letter("ε", Diacritic.CIRCUMFLEX, UnicodeMode.PRECOMPOSED, True)
    assert letter is None

    letter = accent_letter("ε", Diacritic.GRAVE, UnicodeMode.PRECOMPOSED, True)
    assert letter == "ὲ"

    letter = accent_letter("ι", Diacritic.DIAERESIS, UnicodeMode.PRECOMPOSED, True)
    assert letter == "ϊ"

    letter = accent_letter("υ", Diacritic.DIAERESIS, UnicodeMode.PRECOMPOSED, True)
    assert letter == "ϋ"

    # illegal diacritic
    letter = accent_letter("α", Diacritic.DIAERESIS, UnicodeMode.PRECOMPOSED, True)
    assert letter is None

    letter = accent_letter("ι", Diacritic.BREVE, UnicodeMode.PRECOMPOSED, True)
    assert letter == "\u1FD0"  # NFC: precomposed iota with vrachy

    letter = accent_letter("ι", Diacritic.ROUGH_BREATHING, UnicodeMode.PRECOMPOSED, True)
    assert letter == "ἱ"

    letter = accent_letter("ω", Diacritic.CIRCUMFLEX, UnicodeMode.PRECOMPOSED, True)
    assert letter == "ῶ"

    letter = accent_letter("α", Diacritic.MACRON, UnicodeMode.PRECOMPOSED, True)
    assert letter == "ᾱ"

    letter = accent_letter("α", Diacritic.IOTA_SUBSCRIPT, UnicodeMode.PRECOMPOSED, True)
    assert letter == "ᾳ"

    # capital omega with tonos is the last indexed character in the precomposed_codepoints list
    letter = accent_letter("Ω", Diacritic.ACUTE, UnicodeMode.PRECOMPOSED, True)
    assert letter == "\u038F"


def test_nfc_precomposed():
    import unicodedata
    from itertools import combinations

    # every reachable output in PRECOMPOSED mode must be NFC normalized
    for letter in "αεηιουωΑΕΗΙΟΥΩρΡ":
        for r in range(len(Diacritic) + 1):
            for combo in combinations(list(Diacritic), r):
                cur = letter
                for d in combo:
                    cur = accent_letter(cur, d, UnicodeMode.PRECOMPOSED, False)
                    if cur is None:
                        break
                if cur is not None:
                    assert unicodedata.normalize("NFC", cur) == cur, [hex(ord(c)) for c in cur]

    # diaeresis + acute uses tonos form (NFC), not oxia
    assert accent_letter("ϊ", Diacritic.ACUTE, UnicodeMode.PRECOMPOSED, True) == "\u0390"
    assert accent_letter("ϋ", Diacritic.ACUTE, UnicodeMode.PRECOMPOSED, True) == "\u03B0"

    # legacy oxia forms are still recognized
    assert accent_letter("\u1FD3", Diacritic.ACUTE, UnicodeMode.PRECOMPOSED, True) == "ϊ"
    assert accent_letter("\u1FE3", Diacritic.GRAVE, UnicodeMode.PRECOMPOSED, True) == "\u1FE2"

    # breve: precomposed base letter, recognized as input and toggles off
    assert accent_letter("α", Diacritic.BREVE, UnicodeMode.PRECOMPOSED, True) == "\u1FB0"
    assert accent_letter("\u1FB0", Diacritic.SMOOTH_BREATHING, UnicodeMode.PRECOMPOSED, True) == "\u1FB0\u0313"
    assert accent_letter("\u1FB0\u0313", Diacritic.BREVE, UnicodeMode.PRECOMPOSED, True) == "\u1F00"
    assert accent_letter("\u1FB0", Diacritic.MACRON, UnicodeMode.PRECOMPOSED, True) == "\u1FB1"

    # combining only mode is unaffected
    assert accent_letter("α", Diacritic.BREVE, UnicodeMode.COMBINING_ONLY, True) == "α\u0306"


def test_pua_diacritics():
    # turn on iota subscript in PUA mode
    letter = accent_letter("α\u0304\u0313\u0301", Diacritic.IOTA_SUBSCRIPT, UnicodeMode.PRECOMPOSED_WITH_PUA, True)
    assert letter == "\ueb07\u0345"

    # toggle_off is False: do nothing, if diacritic is present
    letter = accent_letter("\ueb07\u0345", Diacritic.IOTA_SUBSCRIPT, UnicodeMode.PRECOMPOSED_WITH_PUA, False)
    assert letter == "\ueb07\u0345"


def test_combining_diacritics():
    # combining mode
    letter = accent_letter("α", Diacritic.ACUTE, UnicodeMode.COMBINING_ONLY, True)
    assert letter == "α\u0301"

    # combining mode
    letter = accent_letter("α\u0301", Diacritic.ROUGH_BREATHING, UnicodeMode.COMBINING_ONLY, True)
    assert letter == "α\u0314\u0301"

    # combining mode
    letter = accent_letter("α\u0314\u0301", Diacritic.IOTA_SUBSCRIPT, UnicodeMode.COMBINING_ONLY, True)
    assert letter == "α\u0314\u0301\u0345"

    # combining mode
    letter = accent_letter("α\u0314\u0301\u0345", Diacritic.MACRON, UnicodeMode.COMBINING_ONLY, True)
    assert letter == "α\u0304\u0314\u0301\u0345"

    # combining mode
    letter = accent_letter("α\u0304\u0314\u0301\u0345", Diacritic.ACUTE, UnicodeMode.COMBINING_ONLY, True)
    assert letter == "α\u0304\u0314\u0345"


def test_nfd_combining():
    import unicodedata

    # every reachable output in COMBINING_ONLY mode must be NFD normalized
    for toggle_off in (True, False):
        seen = set()
        frontier = list("αεηιουωΑΕΗΙΟΥΩρΡ")
        while frontier:
            cur = frontier.pop()
            if cur in seen:
                continue
            seen.add(cur)
            assert unicodedata.normalize("NFD", cur) == cur, [hex(ord(c)) for c in cur]
            for d in Diacritic:
                out = accent_letter(cur, d, UnicodeMode.COMBINING_ONLY, toggle_off)
                if out is not None:
                    frontier.append(out)

    # rho: combining breathings in combining mode
    assert accent_letter("ρ", Diacritic.ROUGH_BREATHING, UnicodeMode.COMBINING_ONLY, True) == "ῥ"
    assert accent_letter("ρ", Diacritic.SMOOTH_BREATHING, UnicodeMode.COMBINING_ONLY, True) == "ῤ"
    assert accent_letter("Ρ", Diacritic.ROUGH_BREATHING, UnicodeMode.COMBINING_ONLY, True) == "Ῥ"
    assert accent_letter("ῥ", Diacritic.ROUGH_BREATHING, UnicodeMode.COMBINING_ONLY, True) == "ρ"
    assert accent_letter("ῥ", Diacritic.SMOOTH_BREATHING, UnicodeMode.COMBINING_ONLY, True) == "ῤ"
    assert accent_letter("Ρ", Diacritic.SMOOTH_BREATHING, UnicodeMode.COMBINING_ONLY, True) is None
    # precomposed rho is converted to combining
    assert accent_letter("ῤ", Diacritic.ROUGH_BREATHING, UnicodeMode.COMBINING_ONLY, True) == "ῥ"
    # combining rho is converted to precomposed in precomposed mode
    assert accent_letter("ῤ", Diacritic.ROUGH_BREATHING, UnicodeMode.PRECOMPOSED, True) == "ῥ"
    assert accent_letter("Ῥ", Diacritic.ROUGH_BREATHING, UnicodeMode.PRECOMPOSED, True) == "Ρ"


def test_tonos_oxia():
    # recognize alpha with acute (oxia)
    letter = accent_letter("\u1F71", Diacritic.ACUTE, UnicodeMode.PRECOMPOSED, True)
    assert letter == "α"

    # recognize alpha with acute (tonos)
    letter = accent_letter("\u03AC", Diacritic.ACUTE, UnicodeMode.PRECOMPOSED, True)
    assert letter == "α"

    # alpha with acute (oxia): change to tonos when rewriting
    letter = accent_letter("\u1F71", Diacritic.ACUTE, UnicodeMode.PRECOMPOSED, False)
    assert letter == "\u03AC"

    # recognize epsilon with acute (oxia)
    letter = accent_letter("\u1F73", Diacritic.ACUTE, UnicodeMode.PRECOMPOSED, True)
    assert letter == "ε"

    # recognize epsilon with acute (tonos)
    letter = accent_letter("\u03AD", Diacritic.ACUTE, UnicodeMode.PRECOMPOSED, True)
    assert letter == "ε"

    # epsilon with acute (oxia): change to tonos when rewriting
    letter = accent_letter("\u1F73", Diacritic.ACUTE, UnicodeMode.PRECOMPOSED, False)
    assert letter == "\u03AD"

    # recognize eta with acute (oxia)
    letter = accent_letter("\u1F75", Diacritic.ACUTE, UnicodeMode.PRECOMPOSED, True)
    assert letter == "η"

    # recognize eta with acute (tonos)
    letter = accent_letter("\u03AE", Diacritic.ACUTE, UnicodeMode.PRECOMPOSED, True)
    assert letter == "η"

    # eta with acute (oxia): change to tonos when rewriting
    letter = accent_letter("\u1F75", Diacritic.ACUTE, UnicodeMode.PRECOMPOSED, False)
    assert letter == "\u03AE"

    # recognize iota with acute (oxia)
    letter = accent_letter("\u1F77", Diacritic.ACUTE, UnicodeMode.PRECOMPOSED, True)
    assert letter == "ι"

    # recognize iota with acute (tonos)
    letter = accent_letter("\u03AF", Diacritic.ACUTE, UnicodeMode.PRECOMPOSED, True)
    assert letter == "ι"

    # iota with acute (oxia): change to tonos when rewriting
    letter = accent_letter("\u1F77", Diacritic.ACUTE, UnicodeMode.PRECOMPOSED, False)
    assert letter == "\u03AF"

    # recognize omicron with acute (oxia)
    letter = accent_letter("\u1F79", Diacritic.ACUTE, UnicodeMode.PRECOMPOSED, True)
    assert letter == "ο"

    # recognize omicron with acute (tonos)
    letter = accent_letter("\u03CC", Diacritic.ACUTE, UnicodeMode.PRECOMPOSED, True)
    assert letter == "ο"

    # omicron with acute (oxia): change to tonos when rewriting
    letter = accent_letter("\u1F79", Diacritic.ACUTE, UnicodeMode.PRECOMPOSED, False)
    assert letter == "\u03CC"

    # recognize upsilon with acute (oxia)
    letter = accent_letter("\u1F7B", Diacritic.ACUTE, UnicodeMode.PRECOMPOSED, True)
    assert letter == "υ"

    # recognize upsilon with acute (tonos)
    letter = accent_letter("\u03CD", Diacritic.ACUTE, UnicodeMode.PRECOMPOSED, True)
    assert letter == "υ"

    # upsilon with acute (oxia): change to tonos when rewriting
    letter = accent_letter("\u1F7B", Diacritic.ACUTE, UnicodeMode.PRECOMPOSED, False)
    assert letter == "\u03CD"

    # recognize omega with acute (oxia)
    letter = accent_letter("\u1F7D", Diacritic.ACUTE, UnicodeMode.PRECOMPOSED, True)
    assert letter == "ω"

    # recognize omega with acute (tonos)
    letter = accent_letter("\u03CE", Diacritic.ACUTE, UnicodeMode.PRECOMPOSED, True)
    assert letter == "ω"

    # omega with acute (oxia): change to tonos when rewriting
    letter = accent_letter("\u1F7D", Diacritic.ACUTE, UnicodeMode.PRECOMPOSED, False)
    assert letter == "\u03CE"


def test_no_nul_character():
    from itertools import product

    # no key sequence may produce a NUL character ('\u0000' marks missing entries in precomposed_codepoints)
    for mode in (UnicodeMode.PRECOMPOSED, UnicodeMode.PRECOMPOSED_WITH_PUA, UnicodeMode.COMBINING_ONLY):
        for letter in "αεηιουωΑΕΗΙΟΥΩρΡ":
            for n in range(1, 4):
                for keys in product(list(Diacritic), repeat=n):
                    cur = letter
                    for d in keys:
                        new_letter = accent_letter(cur, d, mode, True)
                        if new_letter is not None:  # the extension leaves the letter unchanged on None
                            cur = new_letter
                    assert "\u0000" not in cur, (mode, letter, keys)


def test_no_precomposed_falls_back_to_combining():
    # combinations without a precomposed character use combining diacritics, NFC normalized
    assert accent_letter("Ά", Diacritic.IOTA_SUBSCRIPT, UnicodeMode.PRECOMPOSED, True) == "\u0386\u0345"
    assert accent_letter("Ή", Diacritic.IOTA_SUBSCRIPT, UnicodeMode.PRECOMPOSED, True) == "\u0389\u0345"
    assert accent_letter("Ώ", Diacritic.IOTA_SUBSCRIPT, UnicodeMode.PRECOMPOSED, True) == "\u038F\u0345"
    assert accent_letter("ᾼ", Diacritic.GRAVE, UnicodeMode.PRECOMPOSED, True) == "\u1FBA\u0345"
    assert accent_letter("Ϊ", Diacritic.ACUTE, UnicodeMode.PRECOMPOSED, True) == "\u03AA\u0301"
    assert accent_letter("Υ", Diacritic.SMOOTH_BREATHING, UnicodeMode.PRECOMPOSED, True) == "\u03A5\u0313"

    # PUA mode has no capital letters with macron + another diacritic
    assert accent_letter("Ᾱ", Diacritic.ACUTE, UnicodeMode.PRECOMPOSED_WITH_PUA, True) == "\u1FB9\u0301"
    assert accent_letter("Ἀ", Diacritic.MACRON, UnicodeMode.PRECOMPOSED_WITH_PUA, True) == "\u1FB9\u0313"

    # the fallback output is recognized as input: toggle off, or add a diacritic to reach a precomposed letter
    assert accent_letter("\u0386\u0345", Diacritic.IOTA_SUBSCRIPT, UnicodeMode.PRECOMPOSED, True) == "Ά"
    assert accent_letter("\u0386\u0345", Diacritic.SMOOTH_BREATHING, UnicodeMode.PRECOMPOSED, True) == "\u1F8C"
    assert accent_letter("\u03AA\u0301", Diacritic.ACUTE, UnicodeMode.PRECOMPOSED, True) == "Ϊ"


def test_capital_upsilon_keeps_accents():
    # adding a diacritic other than diaeresis to capital upsilon must not remove its accent or macron
    assert accent_letter("Ύ", Diacritic.ROUGH_BREATHING, UnicodeMode.PRECOMPOSED, True) == "\u1F5D"
    assert accent_letter("Ὺ", Diacritic.ROUGH_BREATHING, UnicodeMode.PRECOMPOSED, True) == "\u1F5B"
    assert accent_letter("Ύ", Diacritic.BREVE, UnicodeMode.PRECOMPOSED, True) == "\u1FE8\u0301"
    assert accent_letter("Ύ", Diacritic.MACRON, UnicodeMode.PRECOMPOSED, True) == "\u1FE9\u0301"
    assert accent_letter("Ύ", Diacritic.ROUGH_BREATHING, UnicodeMode.COMBINING_ONLY, True) == "Υ\u0314\u0301"

    # adding diaeresis to capital iota or upsilon still removes the accent
    assert accent_letter("Ύ", Diacritic.DIAERESIS, UnicodeMode.PRECOMPOSED, True) == "\u03AB"
    assert accent_letter("Ί", Diacritic.DIAERESIS, UnicodeMode.PRECOMPOSED, True) == "\u03AA"


def test_existing_marks_are_not_lost():
    from itertools import combinations

    import hoplite_accent

    # text typed by other means can have combinations this keyboard does not produce:
    # adding a diacritic must keep the other diacritics, and must not produce a NUL character
    for mode in (UnicodeMode.PRECOMPOSED, UnicodeMode.PRECOMPOSED_WITH_PUA, UnicodeMode.COMBINING_ONLY):
        for letter in "αεηιουωΑΕΗΙΟΥΩ":
            for n in range(5):
                for marks in combinations(hoplite_accent.combining_diacritics, n):
                    text = letter + "".join(marks)
                    (letter_idx, bits) = hoplite_accent.analyze_letter(text)
                    for d in Diacritic:
                        result = accent_letter(text, d, mode, True)
                        if result is not None:
                            expected = (letter_idx, hoplite_accent.update_diacritics(letter_idx, bits, d, True))
                            assert "\u0000" not in result, (mode, ascii(text), d)
                            assert hoplite_accent.analyze_letter(result) == expected, (mode, ascii(text), d)

    # alpha with macron and circumflex
    assert accent_letter("\u1FB1\u0342", Diacritic.SMOOTH_BREATHING, UnicodeMode.PRECOMPOSED_WITH_PUA, True) == "\u1FB1\u0313\u0342"
    # epsilon with macron
    assert accent_letter("ε\u0304", Diacritic.ACUTE, UnicodeMode.PRECOMPOSED, True) == "ε\u0304\u0301"


def test_capital_circumflex():
    def press(letter, diacritic, mode=UnicodeMode.PRECOMPOSED):
        return accent_letter(letter, diacritic, mode, True)

    # only together with a breathing
    assert press("Η", Diacritic.CIRCUMFLEX) is None
    assert press("Ή", Diacritic.CIRCUMFLEX) is None
    assert press("Ἐ", Diacritic.CIRCUMFLEX) is None
    assert press("Ἠ", Diacritic.CIRCUMFLEX) == "\u1F2E"
    assert press("Ἄ", Diacritic.CIRCUMFLEX) == "\u1F0E"
    assert press("ᾩ", Diacritic.CIRCUMFLEX) == "\u1FAF"
    assert press("Ὠ", Diacritic.CIRCUMFLEX, UnicodeMode.COMBINING_ONLY) == "Ω\u0313\u0342"

    assert press("Ἦ", Diacritic.CIRCUMFLEX) == "\u1F28"  # toggle off
    assert press("Ἦ", Diacritic.ROUGH_BREATHING) == "\u1F2F"  # change breathing
    assert press("Ἦ", Diacritic.SMOOTH_BREATHING) == "Η"  # removing the breathing removes both
    assert press("Η\u0342", Diacritic.CIRCUMFLEX) == "Η"  # existing text

    # lower case is not affected
    assert press("η", Diacritic.CIRCUMFLEX) == "ῆ"
    assert press("ἦ", Diacritic.SMOOTH_BREATHING) == "ῆ"


def test_breve_and_iota_subscript_cancel():
    for mode in (UnicodeMode.PRECOMPOSED, UnicodeMode.PRECOMPOSED_WITH_PUA):
        assert accent_letter("\u1FB0", Diacritic.IOTA_SUBSCRIPT, mode, True) == "ᾳ"
        assert accent_letter("ᾳ", Diacritic.BREVE, mode, True) == "\u1FB0"
    # macron can still be combined with iota subscript
    assert accent_letter("ᾳ", Diacritic.MACRON, UnicodeMode.PRECOMPOSED, True) == "\u1FB1\u0345"


def test_pua_breve():
    PUA = UnicodeMode.PRECOMPOSED_WITH_PUA
    expected = {
        "α": "\uEAF9\uEB0C\uEAFA\uEB0B\uEAFB\uEAFC\uEB0A\uEAF8",
        "ι": "\uEB41\uEB42\uEB45\uEB43\uEB47\uEB48\uEB40\uEB44",
        "υ": "\uEB84\uEB85\uEB88\uEB82\uEB89\uEB8A\uEB81\uEB83",
    }
    combinations = [
        (Diacritic.SMOOTH_BREATHING,), (Diacritic.SMOOTH_BREATHING, Diacritic.ACUTE), (Diacritic.SMOOTH_BREATHING, Diacritic.GRAVE),
        (Diacritic.ROUGH_BREATHING,), (Diacritic.ROUGH_BREATHING, Diacritic.ACUTE), (Diacritic.ROUGH_BREATHING, Diacritic.GRAVE),
        (Diacritic.ACUTE,), (Diacritic.GRAVE,),
    ]
    for letter, characters in expected.items():
        for combination, character in zip(combinations, characters):
            # breve typed first or last
            for keys in ((Diacritic.BREVE,) + combination, combination + (Diacritic.BREVE,)):
                cur = letter
                for d in keys:
                    cur = accent_letter(cur, d, PUA, True)
                assert cur == character, (letter, keys)
            # recognized as input in every mode: toggling breve off leaves the other diacritics
            for mode in (UnicodeMode.PRECOMPOSED, PUA, UnicodeMode.COMBINING_ONLY):
                without_breve = letter
                for d in combination:
                    without_breve = accent_letter(without_breve, d, mode, True)
                assert accent_letter(character, Diacritic.BREVE, mode, True) == without_breve

    # only breve, and capitals, have no private use character
    assert accent_letter("α", Diacritic.BREVE, PUA, True) == "\u1FB0"
    assert accent_letter("\u1FB8", Diacritic.ACUTE, PUA, True) == "\u1FB8\u0301"
    # the other modes do not produce private use characters
    assert accent_letter("\u1FB0", Diacritic.ACUTE, UnicodeMode.PRECOMPOSED, True) == "\u1FB0\u0301"
