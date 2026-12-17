# src/midkrregextool/pipeline.py
"""BiLSTM 모델을 만드는 사람이 이 도구에서 필요한 객체를 얻는 곳.

이 파일의 함수로 얻는 객체

1. gold_lookup  (extract_gold_lookup으로 얻는다)

    코퍼스의 토큰 하나가 가진 정답(골드 분석형)을 찾는 딕셔너리.
    아래 코퍼스의 한 줄에서 네 번째 토큰 '부톄시다'를 예로 든다.

    코퍼스 (XML)

        <sent type="main" lang="kor" page="18a" n="2">三世옛 이ᄅᆞᆯ 아ᄅᆞ실ᄊᆡ 부톄시다 ᄒᆞᄂᆞ니ᇰ다</sent>

    골드 파일의 한 줄

        {"source_id": "1447_석보상절6:18a:2:kor", "token_index": 4,
         "unicode_form": "부톄시다",
         "gold_morph": "pwuthye/N/LEM-y/COP-si/HON.SUBJ-ta/DECL"}

    gold_lookup에는 이 줄이 이렇게 들어 있다.

        gold_lookup[("1447_석보상절6:18a:2:kor", 4)]
            ->  "pwuthye/N/LEM-y/COP-si/HON.SUBJ-ta/DECL"

    열쇠 ("1447_석보상절6:18a:2:kor", 4)

        source_id    '문서:쪽:줄:언어'. 코퍼스의 <sent> 하나(한 줄)를 가리킨다.
                     1447_석보상절6  문서
                     18a             <sent>의 page
                     2               <sent>의 n (줄 번호)
                     kor             <sent>의 lang
        token_index  그 줄 안에서 토큰의 순서 (위의 4)

    값 "pwuthye/N/LEM-y/COP-si/HON.SUBJ-ta/DECL" (골드 분석형)

        pwuthye/N/LEM    렘마 pwuthye(부텨), 품사 N
        -y/COP           접미사 y, 계사
        -si/HON.SUBJ     접미사 si, 주체 높임
        -ta/DECL         접미사 ta, 평서

    쓰는 법

        gold_lookup.get((token.source_id, token.token_index))   # 정답이 없으면 None

    골드가 달린 토큰만 들어 있다. 건너뛴 토큰은 들어 있지 않다.
"""

from __future__ import annotations

import json
from pathlib import Path

from .annotation import extract_allowed_suffixes_by_pos
from .model import Token
from .parser import parse_file
from .tagger import (
    extract_lemma_lexicon,
    extract_suffix_lexicon,
    resolve_annotation_path,
    tag_tokens,
)
from .yale import attach_yale


def extract_gold_lookup(
    period: int | str, annotation_dir: Path
) -> dict[tuple[str, int], str]:
    """
    골드 파일을 읽어서, 토큰 하나의 정답(골드 분석형)을 찾는 딕셔너리를 돌려준다.

    period          세기. 15 또는 "15c"이면 annotation_dir 안의 annotation_15c.jsonl을 읽는다.
    annotation_dir  골드 파일이 들어 있는 폴더 (예: data/annotation)

    돌려주는 것: {(source_id, token_index): gold_morph}

        gold_lookup[("1447_석보상절6:18a:2:kor", 4)]
            ->  "pwuthye/N/LEM-y/COP-si/HON.SUBJ-ta/DECL"      (토큰 '부톄시다')
    """

    annotation_path = resolve_annotation_path(annotation_dir, period)

    gold_lookup = {}
    with open(annotation_path, encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            row = json.loads(line)

            source_id = row.get("source_id")
            token_index = row.get("token_index")
            gold_morph = row.get("gold_morph")
            if source_id is None or token_index is None or not gold_morph:
                continue

            gold_lookup[(source_id, token_index)] = gold_morph

    return gold_lookup


def load_tagged_tokens(
    corpus_path: Path,
    period: int,
    annotation_dir: Path,
    encoding: str = "utf-8",
) -> list[Token]:
    """
    코퍼스 파일 하나를 읽어서 후보가 채워진 토큰의 목록을 돌려준다.
    """
    tokens = parse_file(corpus_path, encoding=encoding, period=period)
    tokens = attach_yale(tokens)

    lemma_lexicon = extract_lemma_lexicon(period, annotation_dir=annotation_dir)
    allowed_suffixes_by_pos = extract_allowed_suffixes_by_pos(annotation_dir, period)
    suffix_lexicon = extract_suffix_lexicon(allowed_suffixes_by_pos)

    tokens = tag_tokens(
        tokens,
        lemma_lexicon=lemma_lexicon,
        suffix_lexicon=suffix_lexicon,
    )

    return tokens
