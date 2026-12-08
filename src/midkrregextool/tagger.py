# tagger.py

from __future__ import annotations

import json
import pickle
import re
import unicodedata
from itertools import product
from pathlib import Path

import torch

from .bilstm import (
    CandidateScorer,
    get_adjacent_words,
    predict_best_candidate,
)
from .candidate_segmentation import generate_segmentations
from .model import Token

CATEGORY_CHANGERS = {"NMLZ": "N", "COP": "COP"}


def default_annotation_dir() -> Path:
    repo_root = Path(__file__).resolve().parents[2]
    return repo_root / "data" / "annotation"


def resolve_annotation_path(
    annotation_dir: Path | None, period: int | str | None = None
) -> Path:
    period_tag = _period_tag(period)
    if annotation_dir is None:
        annotation_dir = default_annotation_dir()
    return annotation_dir / f"annotation_{period_tag}.jsonl"


def _period_tag(period: int | str | None) -> str | None:
    if period is None:
        return None
    if isinstance(period, int):
        return f"{period}c"
    p = str(period).strip()
    if not p:
        return None
    return p if p.endswith("c") else f"{p}c"


def extract_lemma_lexicon(
    period: int | str | None = None, *, annotation_dir: Path
) -> dict[str, set[str]]:

    def _assign_pos(form_pos: str) -> tuple[str, str]:
        """
        Expected input: kwoksik/N or mwot/NEG/PREFIX-ho/V, returns form and pos
        Fallback: kwoksik or mwot/NEG/PREFIX-ho, returns form and "UNK"
        """

        lem = None
        pos = None

        if "/PREFIX-" in form_pos:
            if "/" in form_pos.split("/PREFIX-")[0]:
                prefix = form_pos.split("/PREFIX")[0].split("/")[0]
                lem = form_pos.split("/PREFIX-")[1].split("/")[0]
                lem = prefix + lem
                pos = form_pos
            else:
                lem = form_pos.split("/PREFIX-")[1]
                pos = form_pos + "/UNK"

        elif "/" in form_pos:
            lem = form_pos.split("/")[0]
            pos = form_pos

        else:
            lem = form_pos
            pos = form_pos + "/UNK"

        if lem is None:
            raise ValueError(
                f"[LEMMA ERROR] Could not extract lemma from form_pos: '{form_pos}'"
            )

        return (lem, pos)

    def _add_lemma_entry(m: str) -> None:
        """
        Expected input: (LEMMA)/(POS)/LEM or (LEMMA)/(POS)/LEM-(SUFFIXES)
        Fallback: (Lemma)/LEM or (LEMMA)/LEM-(SUFFIXES)
        """
        if m is None:
            return

        m1 = m.split("/LEM")[0]  # The part before "/LEM", e.g., kwoksik/N <-

        lem, pos = _assign_pos(m1)

        lex.setdefault(lem, set()).add(pos)

    lex: dict[str, set[str]] = {}

    if annotation_dir is not None:
        annotation_path = resolve_annotation_path(annotation_dir, period)

        try:
            with open(annotation_path, encoding="utf-8") as f:
                for raw in f:
                    obj = json.loads(raw)

                    if not obj:
                        continue

                    for k in ("gold_morph", "gold_morph_a", "gold_morph_b"):
                        m = obj.get(k)
                        if m:
                            _add_lemma_entry(m)
        except (OSError, json.JSONDecodeError):
            return lex

    return lex


def extract_suffix_lexicon(
    allowed_suffixes_by_pos: dict[str, set[str]],
) -> dict[str, set[str]]:
    """
    품사별 허용 접미사 조각을 표면형 기준 사전으로 다시 묶음.
    {"V": {"nwo/PRS/WO", "ni/CONN", ... }, "N": {"ni/ASS", ... }} -> "{"nwo": {"nwo/PRS/WO"}, "ni": {"ni/CONN", "ni/ASS"}, ...}
    """
    suffix_lexicon: dict[str, set[str]] = {}

    for tagged_suffixes in allowed_suffixes_by_pos.values():
        for tagged_suffix in tagged_suffixes:
            if "/" not in tagged_suffix:
                raise ValueError(
                    f"[GOLD ERROR] suffix piece without tag: {tagged_suffix!r}"
                )
            surface = tagged_suffix.split("/", 1)[0]
            suffix_lexicon.setdefault(surface, set()).add(tagged_suffix)

    return suffix_lexicon


def tag_segmentation(
    segmentation: tuple[str, ...],
    lemma_lexicon: dict[str, set[str]],
    suffix_lexicon: dict[str, set[str]],
) -> list[str]:
    """
    1단계 파싱이 만든 분절 하나에 골드의 태그를 붙인다 (2단계 파싱).
    첫 조각은 렘마 자리라서 골드에 없어도 통과하고, 없으면 /UNK로 둔다.
    나머지 조각은 모두 골드 접미사여야 하고, 하나라도 없으면 [] 이다.

    예시 입력: ᄆᆡᇰᄀᆞ노니 moyngkonwoni
        ("moyngko", "nwo", "ni")
        -> ["moyngko/V/LEM-nwo/PRS/WO-ni/CONN", "moyngko/V/LEM-nwo/PRS/WO-ni/ASS"]
    """
    first, *rest = segmentation

    lemma_options = sorted(lemma_lexicon.get(first) or {f"{first}/UNK"})

    suffix_options = []
    for piece in rest:
        tags = suffix_lexicon.get(piece)
        if not tags:
            return []
        suffix_options.append(sorted(tags))

    candidates = []
    for lemma in lemma_options:
        for suffixes in product(*suffix_options):
            candidates.append("-".join([f"{lemma}/LEM", *suffixes]))
    return candidates


def generate_tagging_candidates(
    yale: str,
    lemma_lexicon: dict[str, set[str]],
    suffix_lexicon: dict[str, set[str]],
) -> list[str]:
    """한 토큰의 가능한 분석 후보를 모두 만든다 (1단계 + 2단계 파싱)"""
    candidates = []
    for segmentation in generate_segmentations(yale):
        candidates.extend(tag_segmentation(segmentation, lemma_lexicon, suffix_lexicon))
    return candidates


def contains_han(s: str) -> bool:

    for ch in s:

        if "CJK UNIFIED IDEOGRAPH" in unicodedata.name(ch, ""):
            return True
    return False


def label_han(yale: str) -> list[str, str]:

    labeled_forms = []

    # compiling regex pattern for Chinese characters
    # light verb ᄒᆞ/호가 붙은 형태
    m1 = re.match(
        r"^([\u4E00-\u9FFF]+hw?o)(.*?)$", yale
    )  # verb with a Sino-Korean root
    m2 = re.match(
        r"^(.+?)([\.A-Za-z]+)$", yale
    )  # yale containing a non-Chinese character

    # 1-1. If yale contains a verbalizer, CH+ho/LEM.../INFL
    if m1:
        lem = m1.group(1)
        suf = m1.group(2)

        # hwo(호)일 경우
        if lem.endswith("hwo"):
            lem = f"{lem}/V.CH/WO/LEM"
        # ho(ᄒᆞ)일 경우
        else:
            lem = f"{lem}/V.CH/LEM"
        suf = f"{suf}/INFL"

    # 1-2. If yale contains any non-Chinese characters, parse a boundary between CH/LEM-...
    elif m2:
        lem = m2.group(1)
        suf = m2.group(2)

        lem = f"{lem}/N.CH/LEM"
        suf = f"{suf}/INFL"

    # 1-3. else, yale is lemma.
    else:
        lem = f"{yale}/N.CH/LEM"
        suf = ""

    labeled_forms.append(lem)
    labeled_forms.append(suf)

    return labeled_forms


def analyze_yale(
    yale: str,
    lemma_lexicon: dict[str, str] | None = None,
    suffix_chains: dict[str, list[str]] | None = None,
) -> list[str]:

    candidates = []

    if not yale:
        return []  # guard against missing yale

    if not suffix_chains:
        suffix_chains = {}

    if not lemma_lexicon:
        lemma_lexicon = dict()

    lemma_list = sorted(lemma_lexicon.keys(), key=len, reverse=True)

    # First, prefer exact surface lemma matches already present in the lemma_lexicon.
    if yale in lemma_lexicon:
        candidates.append(f"{lemma_lexicon[yale]}/LEM")

    # Then check lemmas with restored material in parentheses.
    # Ignore the parenthesized part only for surface matching.

    # Gold 파일에서 추출한 lemma가 yale에 들어있는지 검사하고 yale에 일치하는 문자열이 있으면 나머지 부분을 굴절 어미로 초벌 태깅하여 candidates 리스트에 더하기
    for lem in lemma_list:
        surface_lem = re.sub(r"\([^)]*\)", "", lem)

        if not surface_lem:
            continue

        if yale.startswith(surface_lem):
            suffix = yale[len(surface_lem) :]

            lem_pos = lemma_lexicon[lem]

            if not suffix:
                candidates.append(f"{lem_pos}/LEM")
            if suffix in suffix_chains:
                candidates.append(f"{lem_pos}/LEM-{suffix}/INFL")

    # 한자를 포함하는 경우 기계적으로 태깅이 가능하도록 한자어 포함 여부를 검사
    has_han = contains_han(yale)

    # 만약 한자어를 포함하면 label_han의 규약에 따라 기계적으로 candidate 생성
    if has_han:

        labeled_forms = label_han(yale)

        labeled_form = "-".join(labeled_forms)

        labeled_form = labeled_form.strip("-")

        candidates.append(labeled_form)

    return list(dict.fromkeys(candidates))


def load_bilstm_model_and_vocab(
    model_path: Path | None = None,
    vocab_path: Path | None = None,
    *,
    model_parameter: str | None = None,
) -> tuple[CandidateScorer | None, dict[str, int] | None]:
    """
    학습된 BiLSTM 모델과 그 짝인 vocab을 최선을 다해 불러온다.
    model_parameter 값이 "c"냐 "m"이냐에 따라 각각 bilstm_c_model.pt, bilstm_c_vocab.json / bilstm_m_model.pt, bilstm_c_vocab.json을 model_path, vocab_path를 불러오게 된다.
    파일이 없거나 불러오다 실패하면 (None, None)을 반환해서,
    tag_tokens()이 규칙 기반(candidates[0])으로 자연스럽게 대체되도록 한다.
    """
    if (not model_path) or (not vocab_path):

        repo_root = Path(__file__).parents[2].resolve()
        model_dir = (repo_root / "data" / "model").resolve()

        if model_parameter == "c":
            model_path = model_dir / "bilstm_c_model.pt"
            vocab_path = model_dir / "bilstm_c_vocab.json"

        elif model_parameter == "m":
            model_path = model_dir / "bilstm_m_model.pt"
            vocab_path = model_dir / "bilstm_m_vocab.json"

    if not model_path.exists() or not vocab_path.exists():
        return None, None

    try:
        with open(vocab_path, encoding="utf-8") as f:
            vocab = json.load(f)
        model = CandidateScorer(vocab_size=len(vocab))
        model.load_state_dict(torch.load(model_path))
    except (OSError, ValueError, RuntimeError, EOFError, pickle.UnpicklingError) as e:
        input(f"[WARN] BiLSTM 모델/vocab 로딩 실패: {e}. 규칙 기반으로 대체합니다.")
        return None, None

    model.eval()
    input(
        f"[INFO] BiLSTM 모델/vocab 로딩 성공:\n\tmodel_parameter: {model_parameter}\n\t{model_path}\n\t{vocab_path}"
    )
    return model, vocab


def tag_tokens(
    tokens: list[Token],
    *,
    lemma_lexicon: dict[str, str],
    suffix_chains: dict[str, str] | None = None,
    allowed_suffixes_by_pos: dict[str, set[str]] | None = None,
    model: CandidateScorer | None = None,
    vocab: dict[str, int] | None = None,
    model_parameter: str | None = None,
    n: int = 2,
) -> list[Token]:
    """Enrich tokens with morphological tagging for downstream processing."""

    def _segmented_chain_allowed(analyzed: str, segmented: str) -> bool:
        left = analyzed.split("/LEM", 1)[0]
        if "/" not in left:
            return True

        parts = segmented.split("-")
        if not parts:
            return True

        if not allowed_suffixes_by_pos:
            return True

        state = left.split("/")[-1]

        for part in parts:
            allowed = allowed_suffixes_by_pos.get(state)
            if allowed and part not in allowed:
                return False

            tag = part.split("/")[-1]
            if tag in CATEGORY_CHANGERS:
                state = CATEGORY_CHANGERS[tag]

        return True

    for i, token in enumerate(tokens):

        # 초벌 태깅: `token`의 `yale`에 대해 가능한 [LEMMA]/POS/LEM-[SUFFIX]/INFL를 담은 리스트를 돌려주는 부분
        analyzed_list = analyze_yale(
            token.yale,
            lemma_lexicon,
            suffix_chains,
        )

        # 2026년 10월 27일 현재 한자어를 포함한 경우가 아니라면 가능한 형태소 분석형이 골드로부터 추출되지 않는 경우 아예 "NO-TAGGED-FORM"이 리턴됨.
        if not analyzed_list:
            token.tagged_candidates = [token.yale + "/" + "NO-TAGGED-FORM"]
            token.tagged_form = token.tagged_candidates[0]
            continue

        candidates: list[str] = []

        # 정밀 태깅
        for analyzed in analyzed_list:
            if "/INFL" not in analyzed:
                if analyzed.endswith("/LEM"):
                    if "/" in analyzed.split("/LEM")[0]:
                        candidates.append(analyzed)
                        continue
                else:
                    continue

            if suffix_chains is not None:
                infl = infl_from_tagged_form(analyzed)
                segmented_list = suffix_chains.get(infl)
                if not segmented_list:
                    candidates.append(analyzed)
                    continue

                filtered_segmented = [
                    segmented
                    for segmented in segmented_list
                    if _segmented_chain_allowed(analyzed, segmented)
                ]
                for segmented in filtered_segmented:
                    candidates.append(
                        analyzed.split("/LEM", 1)[0] + "/LEM-" + segmented
                    )

        if not candidates:
            token.tagged_candidates = [token.yale + "/NO-TAGGED-FORM"]
        else:
            token.tagged_candidates = list(dict.fromkeys(candidates))

    pending_token_idx = []

    for i, token in enumerate(tokens):
        if model is not None and vocab is not None and len(token.tagged_candidates) > 1:
            (
                left_context,
                right_context,
            ) = get_adjacent_words(tokens, i, n)
            token.tagged_form = predict_best_candidate(
                token.tagged_candidates,
                vocab,
                model,
                model_parameter,
                left_context,
                right_context,
            )
        else:
            token.tagged_form = token.tagged_candidates[0]

    # post-adjustment

    nominal_tag_re = re.compile(r"(/N(\.[A-Z]+)?|NMLZ)$")

    def _has_nominal_tag(tagged_form: str | None) -> bool:
        if tagged_form is None:
            return False

        for morph in tagged_form.split("-"):
            if nominal_tag_re.search(morph):
                return True
        return False

    for i in pending_token_idx:

        # print(f"[DEBUG] pending token: {tokens[i].tagged_form}")
        # print(f"\tNext token: {tokens[i+1].tagged_form}")

        gen_context = False
        if i + 1 >= len(tokens):
            continue

        if _has_nominal_tag(tokens[i + 1].tagged_form):
            gen_context = True

        if (
            gen_context
            and (tokens[i].tagged_form is not None)
            and (
                ("oy/DAT" in tokens[i].tagged_form)
                or ("uy/DAT" in tokens[i].tagged_form)
            )
        ):
            # print(f"[DEBUG] Original tag: {tokens[i].tagged_form}")
            tokens[i].tagged_form = tokens[i].tagged_form.replace("/DAT", "/GEN")
            # print(f"[DEBUG] New tag: {tokens[i].tagged_form}")

    return tokens


def infl_from_tagged_form(tagged_form: str) -> str | None:
    if not tagged_form:
        return None
    if "/LEM-" not in tagged_form or "/INFL" not in tagged_form:
        return None
    return tagged_form.split("/LEM-", 1)[1].split("/INFL", 1)[0]
