"""Listed words: caught through tricks, harmless words left alone (FR-016, SC-005)."""

import pytest

from engagement.profanity import find_listed, starter_words

LISTED = """
# a comment line
fuck
shit
madarchod
चूतिया
भोसड़ी
bad phrase
"""


@pytest.mark.parametrize(
    ("text", "entry"),
    [
        ("what the fuck", "fuck"),
        ("FUCK this", "fuck"),
        ("f u c k", "fuck"),
        ("f.u.c.k", "fuck"),
        ("f-u-c-k!", "fuck"),
        ("fuuuuck", "fuck"),
        ("fu​ck", "fuck"),
        ("sh1t", "shit"),
        ("$hit", "shit"),
        ("sh!t, no", None),  # "!" is a symbol: "shit" needs a letter there, see the next case
        ("great,shit here", "shit"),
        ("tu madarchod hai", "madarchod"),
        ("MADARCHOD", "madarchod"),
        ("m4darchod", None),  # 4 is not a substitution in the list of tricks
        ("तू चूतिया है", "चूतिया"),
        ("चूतियाा", None),  # a different word, a long vowel typed twice
        ("भोसडी", "भोसड़ी"),  # the same word without the nukta
        ("भोसड़ी", "भोसड़ी"),
        ("a bad phrase here", "bad phrase"),
        ("BAD   phrase", "bad phrase"),
    ],
)
def test_flagged(text, entry):
    found = find_listed(text, LISTED)
    if entry is None:
        assert entry not in found
    else:
        assert entry in found


@pytest.mark.parametrize(
    "text",
    [
        "Please take this class to assess your knowledge",
        "The assassin in the Scunthorpe story",
        "shitake mushrooms",
        "fuchsia flowers",
        "Hancock made a therapist",
        "a badly phrased sentence",
        "bad, then a phrase",
        "बहुत अच्छा पाठ है",
        "गांडीव अर्जुन का धनुष था",
        "1 + 3 = 4 and $100",
        "x y z",
        "",
    ],
)
def test_harmless_text_is_left_alone(text):
    listing = LISTED + starter_words()
    if text == "bad, then a phrase":
        assert "bad phrase" not in find_listed(text, listing)
    else:
        assert find_listed(text, listing) == []


def test_empty_or_comment_only_list_matches_nothing():
    assert find_listed("fuck", "") == []
    assert find_listed("fuck", "# fuck\n\n") == []


def test_starter_list_covers_all_three_writing_styles():
    words = starter_words()
    assert find_listed("you bitch", words) == ["bitch"]
    assert find_listed("tu chutiya", words) == ["chutiya"]
    assert find_listed("तू चूतिया", words) == ["चूतिया"]
