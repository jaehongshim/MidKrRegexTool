# scripts/show_pipeline_objects.py
"""pipeline.py의 두 함수가 돌려주는 객체가 어떻게 생겼는지 터미널에 보여 준다.

    python scripts/show_pipeline_objects.py "D:\\Corpus\\...\\HXRW2320000612.xml"

1. extract_gold_lookup  ->  gold_lookup: {(source_id, token_index): 골드 분석형}
2. load_tagged_tokens   ->  tokens: 후보가 채워진 Token의 목록

2번에서는 골드가 달린 토큰을 앞에서부터 몇 개 골라, 그 토큰의 필드와 후보,
gold_lookup에서 찾은 정답과 그 정답이 후보 중 몇 번째인지를 같이 보여 준다.
"""

import argparse
from pathlib import Path

from midkrregextool.pipeline import extract_gold_lookup, load_tagged_tokens

REPO_ROOT = Path(__file__).resolve().parents[1]


def show_gold_lookup(gold_lookup: dict, how_many: int) -> None:
    print("=" * 70)
    print("1. gold_lookup  (extract_gold_lookup이 돌려준 것)")
    print("=" * 70)
    print(f"자료형: dict | 항목 수: {len(gold_lookup)}")
    print("열쇠 (source_id, token_index)  ->  값 (골드 분석형)")

    shown = 0
    for key, gold_morph in gold_lookup.items():
        print(f"  {key}")
        print(f"      -> {gold_morph}")
        shown += 1
        if shown == how_many:
            break


def show_tokens(tokens: list, gold_lookup: dict, how_many: int) -> None:
    print()
    print("=" * 70)
    print("2. tokens  (load_tagged_tokens가 돌려준 것)")
    print("=" * 70)
    print(f"자료형: list of Token | 토큰 수: {len(tokens)}")
    print(f"골드가 달린 토큰을 앞에서부터 {how_many}개 보인다.")

    shown = 0
    for token in tokens:
        key = (token.source_id, token.token_index)
        gold_morph = gold_lookup.get(key)
        if gold_morph is None:
            continue

        candidates = token.tagged_candidates
        print()
        print(f"  source_id        : {token.source_id}")
        print(f"  token_index      : {token.token_index}")
        print(f"  unicode_form     : {token.unicode_form}")
        print(f"  yale             : {token.yale}")
        print(f"  sent_type        : {token.sent_type}")
        print(f"  tagged_candidates: {len(candidates)}개 (앞 3개)")
        for number, candidate in enumerate(candidates[:3], start=1):
            print(f"      {number}. {candidate}")
        print(f"  gold_lookup[{key}]")
        print(f"      -> {gold_morph}")
        if gold_morph in candidates:
            position = candidates.index(gold_morph) + 1
            print(f"      이 정답은 후보 {len(candidates)}개 중 {position}번째에 있음")
        else:
            print("      이 정답은 후보에 없음")

        shown += 1
        if shown == how_many:
            break


def main() -> None:
    parser = argparse.ArgumentParser(
        description="pipeline.py가 돌려주는 객체를 보여 준다."
    )
    parser.add_argument("corpus", type=Path, help="코퍼스 파일 하나 (.xml)")
    parser.add_argument("--period", type=int, default=15, help="세기 (기본 15)")
    parser.add_argument("--show", type=int, default=3, help="보여 줄 개수 (기본 3)")
    args = parser.parse_args()

    annotation_dir = REPO_ROOT / "data" / "annotation"

    gold_lookup = extract_gold_lookup(args.period, annotation_dir)
    show_gold_lookup(gold_lookup, args.show)

    tokens = load_tagged_tokens(args.corpus, args.period, annotation_dir)
    show_tokens(tokens, gold_lookup, args.show)


if __name__ == "__main__":
    main()
