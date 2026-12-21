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
import random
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
    exclude_source_ids: set[str] | None = None,
) -> list[Token]:
    """
    코퍼스 파일 하나를 읽어서, 후보(tagged_candidates)가 채워진 Token의 목록을 돌려준다.

    corpus_path         코퍼스 파일 하나 (.xml)
    period              세기 (예: 15)
    annotation_dir      골드 파일이 들어 있는 폴더 (예: data/annotation)
    encoding            파일 인코딩 (기본 utf-16)
    exclude_source_ids  후보를 만드는 렉시콘(레마, 접미사)을 만들 때 읽지 않을 골드의 줄.
                        기본값(None)이면 골드 전체로 만든다.
                        extract_test_source_ids()가 돌려준 집합을 넣으면, 시험용 줄의
                        레마와 접미사는 렉시콘에 들어가지 않는다.

    돌려주는 것: list[Token]. 각 토큰의 값은 점으로 꺼낸다.
        token.yale, token.tagged_candidates 등 (필드 목록은 model.py의 Token)

    gold_lookup(extract_gold_lookup)은 이 인자와 상관없이 골드 전체를 담는다.
    시험용 토큰의 정답도 필요하기 때문이다.
    """
    tokens = parse_file(corpus_path, encoding=encoding, period=period)
    tokens = attach_yale(tokens)

    lemma_lexicon = extract_lemma_lexicon(
        period,
        annotation_dir=annotation_dir,
        exclude_source_ids=exclude_source_ids,
    )
    allowed_suffixes_by_pos = extract_allowed_suffixes_by_pos(
        annotation_dir,
        period,
        exclude_source_ids,
    )
    suffix_lexicon = extract_suffix_lexicon(allowed_suffixes_by_pos)

    tokens = tag_tokens(
        tokens,
        lemma_lexicon=lemma_lexicon,
        suffix_lexicon=suffix_lexicon,
    )

    return tokens


def extract_test_source_ids(
    period: int | str,
    annotation_dir: Path,
    test_ratio: float = 0.2,
    seed: int | None = 123,
) -> set[str]:
    """
    골드 파일의 줄들을 학습용과 시험용으로 나누고, 시험용 줄의 source_id 집합을 돌려준다.

    period, annotation_dir  어느 골드 파일을 읽는지 (extract_gold_lookup과 같음)
    test_ratio              나누는 단위 중 시험용으로 뗄 비율 (기본 0.2)
    seed                    섞는 방법. 같은 값이면 언제나 같은 집합이 나온다 (기본 123)

    돌려주는 것: {"1447_석보상절6:28b:2:kor", ...}  (시험용 줄의 source_id)

    나누는 단위는 source_id 하나(코퍼스의 <sent> 한 줄)이다. 다른 단위(예: 문서)로
    나누어야 하면 이 함수를 확장한다. source_id의 모양은 코퍼스마다 다를 수 있어서
    지금은 그 모양에 기대지 않는다.

    이 집합을 렉시콘을 만드는 함수(exclude_source_ids)와 학습/시험을 나누는 함수에 같이
    넘기면, 시험용 줄의 레마와 접미사가 렉시콘에 섞이지 않는다.
    골드가 달린 줄만 나눈다.
    """
    annotation_path = resolve_annotation_path(annotation_dir, period)

    source_ids = set()
    with open(annotation_path, encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            row = json.loads(line)
            if row.get("source_id") is None or not row.get("gold_morph"):
                continue
            source_ids.add(row["source_id"])

    source_ids = sorted(source_ids)
    rng = random.Random(seed)
    rng.shuffle(source_ids)
    n_test = max(1, int(len(source_ids) * test_ratio))
    return set(source_ids[:n_test])
