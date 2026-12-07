# scripts/check_suffix_lexicon.py

import argparse
from pathlib import Path

from midkrregextool.annotation import extract_allowed_suffixes_by_pos
from midkrregextool.tagger import extract_suffix_lexicon


def run_small_example() -> None:
    """골드 없이 작은 사전으로 함수가 하는 일을 확인한다."""
    allowed = {"V": {"nwo/PRS/WO", "ni/CONN"}, "N": {"ni/ASS"}}
    expected = {"nwo": {"nwo/PRS/WO"}, "ni": {"ni/CONN", "ni/ASS"}}
    result = extract_suffix_lexicon(allowed)
    assert result == expected, result
    print("작은 예시 통과")


def run_gold(period: int, surfaces: list[str]) -> None:
    """실제 골드로 만든 접미사 사전의 크기와, 요청한 표면형의 태그를 보여 준다."""
    annotation_dir = Path(__file__).resolve().parents[1] / "data" / "annotation"
    allowed = extract_allowed_suffixes_by_pos(annotation_dir, period)
    lexicon = extract_suffix_lexicon(allowed)

    n_pieces = sum(len(tags) for tags in lexicon.values())
    print(
        f"품사 {len(allowed)}종, 접미사 표면형 {len(lexicon)}개, 태그된 조각 {n_pieces}개"
    )
    for surface in surfaces:
        print(f"  {surface!r} -> {sorted(lexicon.get(surface, []))}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="접미사 사전(suffix_lexicon)을 점검한다."
    )
    parser.add_argument("surfaces", nargs="*", help="조회할 접미사 표면형 (예: ni nwo)")
    parser.add_argument("--period", type=int, default=15, help="세기 (기본 15)")
    args = parser.parse_args()

    run_small_example()
    run_gold(args.period, args.surfaces)


if __name__ == "__main__":
    main()
