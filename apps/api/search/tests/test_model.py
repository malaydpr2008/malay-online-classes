"""The real model (research R13): skipped without model files; CI sets REQUIRE_SEARCH_MODEL."""

import numpy as np
import pytest

pytestmark = pytest.mark.model


def test_hindi_query_is_nearer_its_english_lesson(onnx):
    query = np.array(onnx.embed_query("पायथन में लूप कैसे लिखें", use_cache=False))
    lesson, unrelated = onnx.embed_passages(
        ["Python for loops and while loops explained", "Cooking rice in a pressure cooker"]
    )
    assert float(query @ lesson) > float(query @ unrelated) + 0.05


def test_paraphrased_questions_are_close(onnx):
    a, b, c = onnx.embed_passages(
        [
            "What is the difference between speed and velocity?",
            "How is velocity different from speed?",
            "How do I add two fractions?",
        ]
    )
    assert float(a @ b) > float(a @ c)
