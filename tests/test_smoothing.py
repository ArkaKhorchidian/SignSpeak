"""Host tests for firmware/src/smoothing.cpp (majority vote, recency tie-break)."""

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "firmware" / "src"

pytestmark = pytest.mark.skipif(shutil.which("g++") is None, reason="needs g++")


@pytest.fixture(scope="module")
def smoother(tmp_path_factory):
    exe = tmp_path_factory.mktemp("bin") / "smoothing"
    subprocess.run(
        ["g++", "-std=c++17", "-Wall", "-I", str(SRC),
         str(SRC / "smoothing.cpp"), str(Path(__file__).with_name("smoothing_harness.cpp")),
         "-o", str(exe)],
        check=True,
    )

    def run(*preds):
        out = subprocess.run([str(exe), *map(str, preds)], check=True,
                             capture_output=True, text=True).stdout
        return [int(x) for x in out.split()]

    return run


def test_majority_wins(smoother):
    assert smoother(3, 3, 3, 7, 7)[-1] == 3


def test_tie_goes_to_most_recent_prediction(smoother):
    # A then B: one vote each -> the most recent (B) wins, as documented.
    assert smoother(0, 1) == [0, 1]


def test_tie_between_older_classes_goes_to_more_recent_one(smoother):
    # Window [2, 2, 5, 5, 9]: 2 and 5 tie; 5 was seen more recently.
    assert smoother(2, 2, 5, 5, 9)[-1] == 5


def test_transition_is_not_biased_to_low_indices(smoother):
    # Switching from Z (25) to A (0): at the 2-2 tie the newer sign must win
    # regardless of its class index, and vice versa.
    assert smoother(25, 25, 0, 0)[-1] == 0
    assert smoother(0, 0, 25, 25)[-1] == 25
