"""SLT sentence step: KSL gloss order -> Korean sentence, and the sentence builder's pause logic."""
from vovi_recog.sentence import SentenceBuilder, translate

KSL = [
    (["안녕하세요"], "안녕하세요."),
    (["나", "회사", "가다"], "저는 회사에 가요."),
    (["회사", "가다", "안"], "회사에 안 가요."),                       # negation after the verb in KSL
    (["오늘", "회사", "가다", "아니다"], "오늘 회사에 안 가요."),
    (["나", "가다", "못"], "저는 못 가요."),
    (["점심", "먹다", "끝"], "점심을 먹었어요."),                      # 끝 / 완료 after the verb: past
    (["나", "보고서", "준비", "완료"], "저는 보고서를 준비했어요."),
    (["보고서", "준비", "안"], "보고서를 준비 안 해요."),
    (["너", "이름", "무엇"], "당신 이름이 뭐예요?"),
    (["회의", "어디"], "회의는 어디예요?"),
    (["너", "가다", "언제"], "당신은 언제 가요?"),                      # wh-sign moved before the verb
    (["회의", "시작", "언제"], "회의를 언제 시작해요?"),
    (["질문", "있다"], "질문이 있어요."),
    (["나", "너", "도와주다"], "저는 당신을 도와줘요."),
    (["어제", "회사", "가다"], "어제 회사에 갔어요."),
    (["안녕하세요", "나", "이민주"], "안녕하세요. 저는 이민주예요."),
    (["왜"], "왜요?"),
    (["가다", "가다"], "가요."),                                        # a sign read twice
]


def main():
    for gl, want in KSL:
        got = translate(gl, "KSL")
        assert got == want, (gl, got, want)
    assert translate(["YOU", "NAME", "WHAT"], "ASL") == "What you name?"
    sb = SentenceBuilder("KSL", end_s=2.0)
    assert sb.add("나", 0.0) == "저 …"                 # no predicate yet: words so far
    assert sb.add("회사", 0.8) == "저 회사 …"
    assert sb.add("가다", 1.6) == "저는 회사에 가요."
    assert sb.poll(3.0) is None                       # 1.4 s pause: same sentence
    assert sb.poll(3.7) == "저는 회사에 가요."         # 2.1 s pause: finished
    assert not sb.open and sb.poll(5.0) is None
    assert sb.add("질문", 6.0) == "질문 …" and sb.add("있다", 6.5) == "질문이 있어요."
    sb.add("회의", 10.0)
    sb.add("어디", 10.5)
    assert sb.text == "회의는 어디예요?"                 # wh-sign: a question already
    sb.add("나", 20.0)
    sb.add("이민주", 20.6)
    assert sb.poll(23.0) == "저는 이민주예요."          # no predicate: copula once the pause ends
    print("ok")


if __name__ == "__main__":
    main()
