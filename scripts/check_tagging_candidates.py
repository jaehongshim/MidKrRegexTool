# scripts/check_tagging_candidates.py

import argparse
from pathlib import Path

from midkrregextool.annotation import extract_allowed_suffixes_by_pos
from midkrregextool.tagger import (
    extract_lemma_lexicon,
    extract_suffix_lexicon,
    generate_tagging_candidates,
    tag_segmentation,
)

# 길이 n인 토큰은 분절이 2^(n-1)개라서, 긴 토큰은 후보가 수백만 개가 된다.
MAX_LENGTH = 14


def run_small_example() -> None:
    """골드 없이 작은 사전으로 2단계 파싱의 규칙을 확인한다."""
    lemma_lexicon = {"moyngko": {"moyngko/V"}, "kwot": {"kwot/N", "kwot/ADV"}}
    suffix_lexicon = {"nwo": {"nwo/PRS/WO"}, "ni": {"ni/CONN", "ni/ASS"}}

    def tag(*segmentation: str) -> list[str]:
        return tag_segmentation(segmentation, lemma_lexicon, suffix_lexicon)

    # 렘마와 접미사가 모두 골드에 있다. ni의 태그가 둘이라 후보도 둘
    assert tag("moyngko", "nwo", "ni") == [
        "moyngko/V/LEM-nwo/PRS/WO-ni/ASS",
        "moyngko/V/LEM-nwo/PRS/WO-ni/CONN",
    ]
    # 렘마가 골드에 없으면 /UNK
    assert tag("xyzq", "ni") == ["xyzq/UNK/LEM-ni/ASS", "xyzq/UNK/LEM-ni/CONN"]
    # 접미사 자리의 조각이 골드에 없으면 후보가 없다
    assert tag("moyngko", "zzz") == []
    # 조각이 하나뿐이면 렘마만 남는다
    assert tag("moyngkonwoni") == ["moyngkonwoni/UNK/LEM"]
    # 렘마의 품사가 여럿이면 후보도 여럿 (알파벳 순)
    assert tag("kwot") == ["kwot/ADV/LEM", "kwot/N/LEM"]
    print("작은 예시 통과")


def run_gold(yale: str, target: str | None, limit: int, period: int) -> None:
    """실제 골드로 한 토큰의 후보를 만들어 보여 준다."""
    annotation_dir = Path(__file__).resolve().parents[1] / "data" / "annotation"
    lemma_lexicon = extract_lemma_lexicon(period, annotation_dir=annotation_dir)
    allowed = extract_allowed_suffixes_by_pos(annotation_dir, period)
    suffix_lexicon = extract_suffix_lexicon(allowed)

    candidates = generate_tagging_candidates(yale, lemma_lexicon, suffix_lexicon)
    assert len(candidates) == len(set(candidates)), "중복 후보가 생김"

    print(f"입력: {yale!r} (길이 {len(yale)})")
    print(f"후보: {len(candidates)}개")
    if target is not None:
        if target in candidates:
            print(f"목표 {target!r}: {candidates.index(target) + 1}번째에 있음")
        else:
            print(f"목표 {target!r}: 후보에 없음")
    for candidate in candidates[:limit]:
        print("  " + candidate)
    if len(candidates) > limit:
        print(f"  ... 나머지 {len(candidates) - limit}개는 생략 (--limit 으로 조절)")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="한 토큰의 분석 후보(1단계+2단계 파싱)를 보여 준다."
    )
    parser.add_argument("yale", help="Yale 로마자 토큰 (예: moyngkonwoni)")
    parser.add_argument(
        "--target",
        help="후보 안에 있어야 하는 분석형 (예: moyngko/V/LEM-nwo/PRS/WO-ni/CONN)",
    )
    parser.add_argument(
        "--limit", type=int, default=10, help="보여 줄 후보의 최대 개수 (기본 10)"
    )
    parser.add_argument("--period", type=int, default=15, help="세기 (기본 15)")
    args = parser.parse_args()

    if len(args.yale) > MAX_LENGTH:
        parser.error(f"토큰이 {MAX_LENGTH}자보다 길면 후보가 너무 많아 중단합니다.")

    run_small_example()
    run_gold(args.yale, args.target, args.limit, args.period)


if __name__ == "__main__":
    main()
