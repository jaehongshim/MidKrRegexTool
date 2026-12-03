# midkrregextool/scripts/check_segmentation.py

import argparse
from itertools import islice

from midkrregextool.candidate_segmentation import generate_segmentations


def show_token(yale: str, limit: int) -> None:
    """토큰을 받아 그 토큰의 분절을 앞에서부터 limit개까지 보여 준다."""
    total = 2 ** (len(yale) - 1) if yale else 0

    print(f"입력: {yale!r} (길이 {len(yale)})")
    print(f"가능한 분절: 총 {total}개")

    shown = 0
    for seg in islice(generate_segmentations(yale), limit):
        assert "".join(seg) == yale, f"이어 붙이면 달라짐 {seg}"
        print(" " + "-".join(seg))
        shown += 1

    if total > shown:
        print(f" ... 나머지 {total - shown}개는 생성하지 않음 (--limit으로 조절)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Yale 토큰의 가능한 분절을 보여 준다.")
    parser.add_argument(
        "token", nargs="?", default=None, help="Yale 로마자 토큰 (예: nahi, isini)"
    )
    parser.add_argument(
        "--limit", type=int, default=50, help="보여 줄 분절의 최대 개수 (기본 50)"
    )
    args = parser.parse_args()

    show_token(args.token, args.limit)


if __name__ == "__main__":
    main()
