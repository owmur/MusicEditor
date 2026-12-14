import numpy as np
import pytest

from examples.word_centers import centers_from_path


def test_repeated_letters_and_delimiter():
    # The two Ls are separated by a CTC blank. One L spans two frames of unequal weight.
    path = [1, 2, 2, 0, 2, 3, 1]
    scores = np.log([1, 0.25, 0.75, 1, 1, 1, 1])
    centers = centers_from_path(["ALL", "A"], [1, 2, 2, 3, 1], path, scores)
    assert centers == pytest.approx([0.0125 + (0 + 1.75 + 4) * 0.02 / 3, 0.1325])


def test_incomplete_alignment():
    with pytest.raises(ValueError, match="transcript"):
        centers_from_path(["IT"], [1, 2], [1, 0], np.zeros(2))
