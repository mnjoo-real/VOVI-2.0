"""ASL marker scope: head shake from the negator on, wh-furrow at the end of long questions.

    .venv/bin/python -m tests.test_asl_scope
"""
from vovi_hud.sign import grammar as G
from vovi_hud.sign.gloss import GlossToken
from vovi_hud.sign.grammar_en import classify
from vovi_hud.sign.player import SignPlayer


def run(text, words):
    g = classify(text)
    toks = [GlossToken("text", w.upper(), None, w, text.lower().find(w)) for w in words]
    p = SignPlayer()
    p.enqueue(toks, 1, g)
    out = []
    for i in p.queue:
        u = (i.offset + i.duration / 2) / i.part_total
        ch, _, cue = G.overlay(g, u, 0.1, i.part, i.kind_from, i.neg_from)
        brow = max((v for k, v in ch.items() if k.startswith("browDown")), default=0.0)
        out.append((i.token.label if i.token else i.part, cue == "shake", brow > 0.2))
    return out


def main():
    r = run("We are not meeting today.", ["today", "we", "not", "meeting"])
    assert [s for _, s, _ in r] == [False, False, True, True], r          # TODAY WE unshaken
    assert not any(i.part == "lead" for i in SignPlayer().queue)

    r = run("If you don't understand, please ask me.", ["if", "you", "not", "understand", "please", "ask", "me"])
    shake = {lab: s for lab, s, _ in r}
    assert shake["NOT"] and shake["UNDERSTAND"] and not shake["ASK"], r   # only the if-clause

    r = run("Where did you go after the meeting yesterday?", ["yesterday", "you", "go", "after", "meeting", "where"])
    assert [b for _, _, b in r] == [False] * 4 + [True, True], r          # furrow on the end

    r = run("Where is the meeting?", ["meeting", "where"])
    assert all(b for _, _, b in r), r                                     # short: throughout
    print("ok")


if __name__ == "__main__":
    main()
