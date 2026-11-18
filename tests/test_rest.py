"""After every sentence the avatar returns to the same rest pose; English lemma fixes.

    .venv/bin/python -m tests.test_rest
"""
import time

from vovi_hud.lang import _en
from vovi_hud.sign import player as P
from vovi_hud.sign.dictionary import SignDictionary


def main():
    prof = _en()
    tr = prof.make_translator(SignDictionary(prof.sign_dir).load())
    labels = lambda s: [t.label for t in tr.translate(s)]  # noqa: E731
    assert "RAIN" in labels("Today is a rainy day.")
    assert "HAPPY" in labels("I'm glad to see you.")
    assert labels("What is your name?")[-1] == "WHAT"            # no ASL Citizen variant number
    assert labels("I like it.")[-1] == "IX" and "IX" in labels("She is my friend.")   # pointing
    assert "IX" not in labels("It is hot today.") and "IX" not in labels("It's late.")  # dummy it
    assert labels("Look at this.")[-1] == "IX-HERE"
    pl = P.SignPlayer(speed=20)
    for k, s in enumerate(["Where is the meeting?", "We are not meeting today."]):
        pl.enqueue(tr.translate(s), k, prof.classify(s))
        t0 = time.monotonic()
        while time.monotonic() - t0 < 5:
            f, _, _ = pl.tick()
            if f is P.REST:
                break
            time.sleep(0.01)
        assert f is P.REST, s
    print("ok")


if __name__ == "__main__":
    main()
