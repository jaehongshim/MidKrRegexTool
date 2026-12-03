# src/midkrregextool/candidate_segmentation.py

from __future__ import annotations

from itertools import product
from typing import Iterator


def generate_segmentations(yale: str) -> Iterator[tuple[str, ...]]:
    """
    yale 문자열을 나눌 수 있는 모든 방법을 하나씩 내보낸다 (태그 없음).
    예: "nahi" -> ("nahi",), ("nah", "i"), ("na", "hi"), ... 총 2**3 = 8개

    조각을 이어 붙이면 항상 yale과 같다. 그 밖의 제약은 두지 않는다.
    """
    if not yale:
        return

    for boundaries in product((False, True), repeat=len(yale) - 1):
        pieces = []
        start = 0
        for gap, has_boundary in enumerate(boundaries, start=1):
            if has_boundary:
                pieces.append(yale[start:gap])
                start = gap

        pieces.append(yale[start:])
        yield tuple(pieces)
