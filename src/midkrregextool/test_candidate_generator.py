# test_candidate_generator.py

from pathlib import Path

from midkrregextool.annotation import (
    extract_suffix_chains,
    suggest_annotation_candidates,
)
from midkrregextool.model import Token
from midkrregextool.tagger import extract_lemma_lexicon


def make_token(
    yale: str, prev_tagged: str | None = None, next_tagged: str | None = None
):
    t = Token(
        path="",
        source_id="test",
        token_index=1,
        pua="",
        lang="kor",
        yale=yale,
        tagged_form=None,
    )

    if prev_tagged is not None:
        prev = Token(
            path="",
            source_id="test",
            token_index=0,
            pua="",
            lang="kor",
            yale="",
            tagged_form=prev_tagged,
        )
        token_lookup = {("test", 0): prev}
    elif next_tagged is not None:
        next = Token(
            path="",
            source_id="test",
            token_index=2,
            pua="",
            lang="kor",
            yale="",
            tagged_form=next_tagged,
        )
        token_lookup = {("test", 2): next}
    else:
        token_lookup = {}

    return t, token_lookup


TEST_CASES = [
    {
        "name": "basic learned suffix",
        "yale": "hosinila",
        "prev": None,
        "next": None,
    },
    {
        "name": "suffix-first case",
        "yale": "nwolwomila",
        "prev": None,
        "next": None,
    },
    {
        "name": "aux context",
        "yale": "polikwo",
        "prev": "ho/V/LEM-ya/CONN",
        "next": None,
    },
    {
        "name": "gen context",
        "yale": "alphuy",
        "prev": None,
        "next": "pich/N/LEM",
    },
    {
        "name": "non gen context",
        "yale": "alphuy",
        "prev": None,
        "next": "naka/V/LEM-si/SUBJ/HON-ni/ASS-la/DECL",
    },
    {
        "name": "lemma-only",
        "yale": "twuluhhye",
        "prev": None,
        "next": None,
    },
    {
        "name": "sino-korean noun",
        "yale": "種子",
        "prev": None,
        "next": None,
    },
    {
        "name": "sino-korean + suffix",
        "yale": "種子lol",
        "prev": None,
        "next": None,
    },
]


def run_tests():
    period = 15
    repo_root = Path(__file__).resolve().parents[2]
    annotation_dir = repo_root / "data" / "annotation"

    lemma_lexicon = extract_lemma_lexicon(period, annotation_dir=annotation_dir)
    suffix_chains = extract_suffix_chains(
        annotation_dir / f"annotation_{period}c.jsonl"
    )

    for case in TEST_CASES:
        token, token_lookup = make_token(case["yale"], case["prev"], case["next"])

        out = suggest_annotation_candidates(
            token,
            period=period,
            token_lookup=token_lookup,
            suffix_chains=suffix_chains,
            lemma_lexicon=lemma_lexicon,
        )

        print(f"\n[CASE] {case['name']}")
        print(f"yale = {case['yale']}")
        print(f"prev = {case['prev']}")
        print(f"next = {case['next']}")
        print("OUTPUT = [")
        for cand in out:
            print(f'    "{cand}",')
        print("]")


if __name__ == "__main__":
    run_tests()
