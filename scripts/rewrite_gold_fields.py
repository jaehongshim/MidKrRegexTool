# scripts/rewrite_gold_fields.py
"""골드 파일의 각 줄을 모델에 필요한 필드만 남기는 모양으로 다시 쓴다.

    python scripts/rewrite_gold_fields.py data/annotation/annotation_15c.jsonl

- `token`은 `unicode_form`으로 이름을 바꾼다.
- `period`, `sent_type`, `context`, `prev_context`, `next_context`는 지운다.
- 남는 순서: source_id, token_index, unicode_form, gold_morph, skipped (있는 것만).
- 바이그램 줄(`bigram`, `gold_morph_a`, `gold_morph_b`)도 같은 규칙을 따른다.
- 이미 새 모양인 줄은 그대로라서 여러 번 실행해도 결과가 같다.
"""

import argparse
import json
from pathlib import Path


def rewrite_row(row: dict) -> dict:
    new_row = {
        "source_id": row["source_id"],
        "token_index": row["token_index"],
        "unicode_form": row["token"],
        "gold_morph": row["gold_morph"],
    }
    if row.get("skipped"):
        new_row["skipped"] = True
    return new_row


def main() -> None:
    parser = argparse.ArgumentParser(
        description="골드 파일에 모델에 필요한 필드만 남긴다."
    )
    parser.add_argument("path", type=Path, help="골드 파일 경로")
    args = parser.parse_args()

    rows = []
    with open(args.path, encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as e:
                raise ValueError(f"[GOLD ERROR] line {line_no}: invalid JSON ({e})")
    new_rows = []
    for row in rows:
        new_rows.append(rewrite_row(row))

    with open(args.path, "w", encoding="utf-8", newline="\n") as f:
        f.writelines(
            json.dumps(new_row, ensure_ascii=False) + "\n" for new_row in new_rows
        )

    print(f"{len(rows)}줄을 다시 썼습니다: {args.path}")


if __name__ == "__main__":
    main()
