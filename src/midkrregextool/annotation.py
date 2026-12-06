from __future__ import annotations

import json
import random
import re
import traceback
from pathlib import Path

from prompt_toolkit import prompt

from .model import Token
from .tagger import (
    contains_han,
    default_annotation_dir,
    label_han,
    resolve_annotation_path,
)

_GLOSS_RX = re.compile(r"/[A-Za-z][A-Za-z0-9_-]*")

CATEGORY_CHANGERS = {
    "NMLZ": "N",
    "COP": "COP",
}


def prompt_with_default(message: str, default: str) -> str:
    return prompt(message, default=default)


def suggest_annotation_candidates(
    token: Token,
    period,
    *,
    token_lookup: dict[tuple[str, int], Token] | None = None,
    suffix_chains: dict[str, list[str]] | None = None,
    lemma_lexicon: dict[str, str] | None = None,
    allowed_suffixes_by_pos: dict[str, set[str]] | None = None,
) -> list[str]:

    def _suffix_filter(
        lem_pos: str, segmented: str, allowed_suffixes_by_pos: dict[str, set[str]]
    ) -> bool:

        possible_tagging = True

        if "/" not in lem_pos:
            input(f"print: {lem_pos}")

        pos = lem_pos.split("/")[1]

        # 상위 어휘 부류 정보를 찾아내서 broader_pos로 저장
        if "." in pos:
            broader_pos = pos.split(".")[0]
        else:
            broader_pos = pos

        state = broader_pos

        # segmented를 처음부터 잘라서 주어진 broader_pos에 후행 가능한지 검사
        # segmented를 각각의 형태소로 자름.
        segmented_morphemes = segmented.split("-")

        # 일단은 태그된 어형 자체로 판단하지만 나중에 태그 정보만 빼서 할 것인지 결정해야 함.
        for morpheme in segmented_morphemes:
            # 전성어미를 위해 형태소 정보만을 뽑아냄.
            tag = morpheme.split("/")[-1]
            # 해당 형태소가 현재 어휘 부류에서 허용되지 않는 것이면 bool을 FALSE로 하고 더 이상 검사하지 않음.
            if morpheme not in allowed_suffixes_by_pos[state]:
                possible_tagging = False
                return possible_tagging

            # 전성어미를 만나면 state를 바꿈.
            if tag in CATEGORY_CHANGERS:
                state = CATEGORY_CHANGERS[tag]

        return possible_tagging

    yale = (token.yale or "").strip()
    if not yale:
        return []

    if lemma_lexicon is None:
        lemma_lexicon = {}
    if suffix_chains is None:
        suffix_chains = {}

    candidates: list[str] = []

    m = re.match(r"^([\u4E00-\u9FFF]+hw?o)([^\u4E00-\u9FFF]+)$", yale)
    if m:
        lem = m.group(1)
        rest = m.group(2)
        if rest in suffix_chains:
            for segmented in suffix_chains[rest]:
                # print(f"segmented: {segmented}")
                lem_pos = lem + "/V.CH/LEM"
                if not _suffix_filter(
                    lem_pos,
                    segmented,
                    allowed_suffixes_by_pos,
                ):
                    continue
                candidates.append(f"{lem}/V.CH/LEM-{segmented}")

    else:
        m = re.match(r"^([\u4E00-\u9FFF]+)([^\u4E00-\u9FFF]+)$", yale)
        if m:
            lem = m.group(1)
            rest = m.group(2)
            if rest in suffix_chains:
                for segmented in suffix_chains[rest]:
                    # print(f"segmented: {segmented}")
                    # 여기도 필터링
                    lem_pos = lem + "/N.CH/LEM"
                    if not _suffix_filter(
                        lem_pos,
                        segmented,
                        allowed_suffixes_by_pos,
                    ):
                        continue
                    candidates.append(f"{lem}/N.CH/LEM-{segmented}")

    m = re.match(r"^([\u4E00-\u9FFF]+)$", yale)
    if m:
        lem = m.group(1)
        candidates.append(f"{lem}/N.CH/LEM")

    # 1. lemma_lexicon-first + learned exact suffix
    for lem, lem_pos_set in lemma_lexicon.items():
        if yale.startswith(lem):
            rest = yale[len(lem) :]
            if rest in suffix_chains:
                for segmented in suffix_chains[rest]:
                    # print(f"segmented: {segmented}")
                    for lem_pos in lem_pos_set:
                        if not _suffix_filter(
                            lem_pos,
                            segmented,
                            allowed_suffixes_by_pos,
                        ):
                            continue
                        candidates.append(f"{lem_pos}/LEM-{segmented}")
            elif not rest:
                for lem_pos in lem_pos_set:
                    candidates.append(f"{lem_pos}/LEM")

    # 2. suffix-first + learned exact suffix
    for rest, segmented_list in suffix_chains.items():
        if yale.endswith(rest):
            stem = yale[: -len(rest)]
            if stem and stem in lemma_lexicon:
                for segmented in segmented_list:
                    # print(f"segmented: {segmented}")
                    for lem_pos in lemma_lexicon[stem]:
                        if not _suffix_filter(
                            lem_pos,
                            segmented,
                            allowed_suffixes_by_pos,
                        ):
                            continue
                        candidates.append(f"{lem_pos}/LEM-{segmented}")

    return list(dict.fromkeys(candidates))


def print_candidates(token: Token, candidates: list[str] | None = None) -> None:
    print(
        f"[annotation] {token.source_id} [{token.path}]\n\t[Token]\t\t{token.unicode_form}\n\t[LANGUAGE]\t{token.lang}\n\t[CONTEXT]\t{token.context}"
    )
    if candidates is None:
        return
    # Display candidates
    for i, cand in enumerate(candidates, start=1):
        if i == 1:
            print(f"\t[CANDIDATES]\t{i}. {cand}")
        else:
            print(f"\t\t\t{i}. {cand}")


def _prompt_gold(
    token: Token, candidates: list[str] | None = None
) -> tuple[str | None, bool]:
    # Returns (gold_morph, quit_annotation)

    print_candidates(token, candidates)

    def _segmentation(unicode_form: str, yale: str) -> list[str]:
        """각 토큰의 unicode_form과 yale attribute를 받아 사용자료부터 띄어쓰기 된 형태를 받은 후 띄어쓰기로 구별된 각 부분을 원소로 하는 리스트로 돌려주는 함수"""

        default = yale

        parsed_forms = []

        parsed_forms = prompt_with_default(
            "Please parse the token for further morpheme tagging: ", default
        ).split()

        return parsed_forms

    def _labeling(parsed_forms: list[str]) -> str:

        labeled_forms = []

        for parsed_form in parsed_forms:

            has_han = contains_han(parsed_form)

            if has_han:

                [lem, suf] = label_han(parsed_form)

                labeled_form = prompt_with_default(
                    f"Please label {parsed_form} with an appropriate label: ", lem
                )

            else:
                labeled_form = prompt_with_default(
                    f"Please label {parsed_form} with an appropriate label: ",
                    parsed_form + "/",
                )

            labeled_forms.append(labeled_form)

            annotated_form = "-".join(labeled_forms)

        return annotated_form

    while True:
        if candidates:
            raw_ans = input(
                f"[annotation] What is the optimal candidate for {token.unicode_form}?\n"
                f"(1-{len(candidates)} to select / s=skip / m=manual input / q=quit / press enter=step-by-step annotation) > ".strip()
            )
        else:
            raw_ans = input(
                f"[annotation] No candidates for {token.unicode_form} ({token.yale}). "
                f"(m=manual / s=skip / q=quit / press enter=step-by-step annotation) > "
            ).strip()

        ans = raw_ans.lower()

        if ans == "q":
            return None, True

        if ans == "s":
            return None, False

        # step by step annotation

        if ans == "":

            parsed_forms = _segmentation(token.unicode_form, token.yale)

            annotated_form = _labeling(parsed_forms)

            return annotated_form, False

        # Manual input
        if ans == "m":
            default = ""

            if any("\u4e00" <= ch <= "\u9fff" for ch in token.yale):
                default = "".join(
                    ch for ch in token.unicode_form if "\u4e00" <= ch <= "\u9ffff"
                )

            raw = prompt_with_default(
                "Please type your desired gold_morph: ", default
            ).strip()

            if not raw:
                print("[annotation] Empty input. Try again.")
                continue

            return raw, False

        # Direct gold without typing "m"
        if _GLOSS_RX.search(raw_ans) is not None:
            raw = raw_ans.strip()
            return raw, False

        # Pick from candidates
        if candidates and ans.isdigit():
            idx = int(ans) - 1
            if 0 <= idx < len(candidates):
                return candidates[idx], False
            else:
                print("[annotation] Out of range. Try again.")
                continue

        print("[ERROR] Invalid input.")


def is_covered_by_gold(
    yale: str,
    lemma_lexicon: dict[str, str],
    suffix_chains: dict[str, list[str]],
) -> bool:
    for lem in lemma_lexicon:
        if yale.startswith(lem):
            rest = yale[len(lem) :]
            if rest in suffix_chains:
                return True
    for rest in suffix_chains:
        if yale.endswith(rest):
            stem = yale[: -len(rest)]
            if stem and stem in lemma_lexicon:
                return True
    return False


def annotation_sort_key(
    token: Token,
    *,
    lemma_lexicon: dict[str, str],
    known_rests: set[str],
) -> tuple[int, str]:
    yale = (token.yale or "").strip()

    known_stem = False
    known_rest = False

    for i in range(len(yale) + 1):
        stem = yale[:i]
        rest = yale[i:]

        if not known_stem and stem in lemma_lexicon:
            known_stem = True

        if not known_rest and rest in known_rests:
            known_rest = True

        if known_stem and known_rest:
            break

    # Lower number = higher priority
    if not known_stem and not known_rest:
        return (0, yale)
    if known_stem and not known_rest:
        return (1, yale)
    if not known_stem and known_rest:
        return (2, yale)
    return (3, yale)


def promote_session_gold(
    candidates: list[str], yale: str, session_gold: dict[str, str]
) -> list[str]:
    """
    Surface a gold_morph already chosen for the same yale form earlier in this
    annotation session as the top candidate. Monogram dedup is keyed by
    (source_id, token_index), not surface form, so the same yale form can
    reappear at a different position within one run; this lets the annotator
    reuse a just-made decision instead of re-deriving it.
    """
    gold = session_gold.get(yale)
    if not gold:
        return candidates
    if gold in candidates:
        return [gold] + [c for c in candidates if c != gold]
    return [gold] + candidates


def _print_progress(done: int, total: int, *, label: str = "targets") -> None:
    if total <= 0:
        return
    pct = done / total
    remaining = total - done
    print(
        f"[PROGRESS] {done}/{total} {label} annotated ({pct:.1%}) | {remaining} remaining"
    )


def build_source_contexts(
    tokens: list[Token] | list[tuple[Token, Token]],
    context_by_sent_type: dict[str:dict] | None = None,
    sent_type_by_source_id: dict[str, str] | None = None,
) -> dict[str:(str, str, str, str)]:

    def _remove_bracket_from_context(raw_context: str | None = None) -> str | None:
        if raw_context is None:
            return None
        context = raw_context.replace("<<", "").replace(">>", "")
        return context

    adjacent_contexts = dict()

    # source_id order across the whole document (all sent_types),
    # used to verify true adjacency for "anno" tokens: two anno
    # sentences only count as neighbors if nothing else sits
    # between them in the original document.
    full_order_ids = (
        list(sent_type_by_source_id.keys())
        if sent_type_by_source_id is not None
        else []
    )
    full_order_index = {sid: i for i, sid in enumerate(full_order_ids)}

    previous_sent_type = None

    for token in tokens:

        if previous_sent_type is None or token.sent_type != previous_sent_type:
            context_by_source_id = context_by_sent_type[token.sent_type]
            context_idx = list(context_by_source_id.keys())

        # 서로 다른 출전에 있는 토큰들끼리는 절대로 context로 잡지 않음.

        if token.sent_type == "anno" and sent_type_by_source_id is not None:
            # "anno" chunks only reference an *immediately*
            # adjacent anno sentence in the original document
            # order. If a "main" (or any other) sentence sits
            # between two anno sentences, they are not
            # adjacent, so prev/next_context must be None
            # instead of skipping over the gap.
            full_idx = full_order_index.get(token.source_id)

            prev_source_id = None
            if full_idx is not None and full_idx > 0:
                candidate_id = full_order_ids[full_idx - 1]
                if sent_type_by_source_id.get(candidate_id) == "anno":
                    prev_source_id = candidate_id

            next_source_id = None
            if full_idx is not None and full_idx < len(full_order_ids) - 1:
                candidate_id = full_order_ids[full_idx + 1]
                if sent_type_by_source_id.get(candidate_id) == "anno":
                    next_source_id = candidate_id

            prev_context = (
                context_by_source_id[prev_source_id]
                if prev_source_id is not None
                else None
            )
            next_context = (
                context_by_source_id[next_source_id]
                if next_source_id is not None
                else None
            )
        else:
            current_context_idx = context_idx.index(token.source_id)

            if current_context_idx > 0:
                prev_source_id = context_idx[current_context_idx - 1]
                prev_context = context_by_source_id[prev_source_id]
            else:
                prev_source_id = None
                prev_context = None

            if current_context_idx < len(context_idx) - 1:
                next_source_id = context_idx[current_context_idx + 1]
                next_context = context_by_source_id[next_source_id]
            else:
                next_source_id = None
                next_context = None

            # 마지막으로 출전이 다른 source에서 나온 context는 걸러냄.

            current_source = token.source_id.split(":", 1)[0]
            if prev_source_id is not None:
                prev_source = prev_source_id.split(":", 1)[0]
            else:
                prev_source = None

            if next_source_id is not None:
                next_source = next_source_id.split(":", 1)[0]
            else:
                next_source = None

            if current_source != prev_source:
                prev_context = None

            if current_source != next_source:
                next_context = None

        # Remove brackets from contexts
        prev_context = _remove_bracket_from_context(prev_context)
        next_context = _remove_bracket_from_context(next_context)
        current_context = _remove_bracket_from_context(token.context)

        adjacent_contexts[token.source_id] = (
            token.sent_type,
            prev_context,
            current_context,
            next_context,
        )
        previous_sent_type = token.sent_type

    return adjacent_contexts


def get_source_contexts(
    source_id: str, adjacent_contexts: dict[str:(str, str, str, str)]
) -> {str, str, str}:

    sent_type, prev_context, current_context, next_context = adjacent_contexts[
        source_id
    ]

    return prev_context, current_context, next_context


def annotate(
    chunks: list[list[Token]] | list[tuple[Token, Token]],
    period: int,
    adjacent_contexts: dict[str, tuple[str, str, str, str]] | None,
    annotation_dir: Path | None,
    lemma_lexicon: dict[str, str] | None = None,
    token_lookup: dict[tuple[str, int], Token] | None = None,
    allowed_suffixes_by_pos: dict[str, set[str]] | None = None,
) -> None:

    period_tag = f"{period}c"

    print("[INFO] annotation mode is ON.")

    if not period:
        raise ValueError("Period must be specified in annotation mode.")

    out_dir = annotation_dir if annotation_dir is not None else default_annotation_dir()
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"annotation_{period_tag}.jsonl"

    suffix_chains = extract_suffix_chains(
        out_path, allowed_suffixes_by_pos=allowed_suffixes_by_pos
    )

    # -wo/WO 누락된 것 맞음.

    # for item in suffix_chains:
    #     print(f"{item}")
    #     if item == "wo":
    #         m = input(f"{suffix_chains[item]}")

    # If first item is a tuple, annotation unit is a bigram: (Token, Token).
    # Otherwise each item is an anno-chunk: list[Token] (context-ordered).

    is_bigram = len(chunks) > 0 and isinstance(chunks[0], tuple)

    with open(out_path, "a", encoding="utf-8") as f:

        quit_annotation = False

        candidate_cache: dict[str, list[str]] = {}

        # gold_morph values chosen earlier in *this* session, keyed by yale.
        # Reused to surface a just-made decision as a top candidate when the
        # same yale form reappears at a different token position.
        session_gold: dict[str, str] = {}

        # Branch for chunk-based monogram annotation mode

        if not is_bigram:

            # Dedup by (source_id, token_index): the same surface form can
            # have a different gold analysis depending on context, so
            # surface-form-only dedup is not appropriate here.
            annotated_keys = load_annotated_positions(out_path)

            # Progress baseline includes tokens already annotated in prior
            # sessions, so a resumed session starts mid-way (e.g. 20/100)
            # instead of resetting to 0 against only the remaining tokens.
            total_targets = sum(len(chunk) for chunk in chunks)
            annotated_so_far = sum(
                1
                for chunk in chunks
                for tok in chunk
                if (tok.source_id, tok.token_index) in annotated_keys
            )
            _print_progress(annotated_so_far, total_targets, label="tokens")

            # Shuffle chunk order only; tokens *within* a chunk are tagged
            # in their original (context-preserving) order.
            random.shuffle(chunks)

            for chunk in chunks:
                for token in chunk:
                    # Guard clause
                    gold_morph: str | None = None

                    prev_context, current_context, next_context = get_source_contexts(
                        token.source_id, adjacent_contexts
                    )

                    if (token.source_id, token.token_index) in annotated_keys:
                        continue

                    yale = (token.yale or "").strip()

                    prev_token = None
                    if token_lookup is not None:
                        prev_token = token_lookup.get(
                            (token.source_id, token.token_index - 1)
                        )

                    cache_key = yale

                    if cache_key in candidate_cache:
                        candidates = candidate_cache[cache_key]
                    else:
                        candidates = suggest_annotation_candidates(
                            token,
                            period,
                            token_lookup=token_lookup,
                            suffix_chains=suffix_chains,
                            lemma_lexicon=lemma_lexicon,
                            allowed_suffixes_by_pos=allowed_suffixes_by_pos,
                        )
                        candidate_cache[cache_key] = candidates

                    candidates = promote_session_gold(candidates, yale, session_gold)

                    _print_progress(annotated_so_far, total_targets, label="tokens")

                    gold_morph, quit_annotation = _prompt_gold(token, candidates)

                    if quit_annotation:
                        return

                    if gold_morph is None:
                        # User pressed "s" (skip). Record the skip explicitly so
                        # the token leaves a trace in the file — otherwise a
                        # skipped token is indistinguishable from a token that
                        # was never shown at all (source_id/token_index gaps
                        # then look like silent data loss when the jsonl is
                        # inspected later). Not added to annotated_keys, so the
                        # token is still re-prompted in a future session.
                        skip_obj = {
                            "period": period_tag,
                            "source_id": token.source_id,
                            "token_index": token.token_index,
                            "token": token.unicode_form,
                            "gold_morph": None,
                            "sent_type": token.sent_type,
                            "context": current_context,
                            "prev_context": prev_context,
                            "next_context": next_context,
                            "skipped": True,
                        }
                        f.write(json.dumps(skip_obj, ensure_ascii=False) + "\n")
                        f.flush()
                        continue

                    obj = {
                        "period": period_tag,
                        "source_id": token.source_id,
                        "token_index": token.token_index,
                        "token": token.unicode_form,
                        "gold_morph": gold_morph,
                        "sent_type": token.sent_type,
                        "context": current_context,
                        "prev_context": prev_context,
                        "next_context": next_context,
                    }

                    f.write(json.dumps(obj, ensure_ascii=False) + "\n")
                    f.flush()

                    annotated_keys.add((token.source_id, token.token_index))
                    annotated_so_far += 1
                    if yale:
                        session_gold[yale] = gold_morph

        # Branch for bigram-annotation mode

        else:

            # Load token gold list (surface-form keyed; only used by bigram
            # annotation, which is unaffected by the chunk/context rework).
            token_gold_file = load_gold_morph_by_surface(out_path)
            token_gold = load_gold_morph_by_surface(out_path)

            # Progress baseline includes bigrams already annotated in prior
            # sessions, so a resumed session starts mid-way instead of
            # resetting to 0 against only the remaining bigrams.
            annotated_bigrams = load_annotated_bigrams(out_path)
            total_targets = len(chunks)
            annotated_so_far = sum(
                1
                for a, b in chunks
                if f"{a.unicode_form} {b.unicode_form}" in annotated_bigrams
            )
            _print_progress(annotated_so_far, total_targets, label="bigrams")

            random.shuffle(chunks)

            for a, b in chunks:
                skip_bigram = False
                # Bigram annotation: label token A then token B
                gold_morph_a: str | None = None
                gold_morph_b: str | None = None

                _print_progress(annotated_so_far, total_targets, label="bigrams")

                # Let the user know that we are entering the bigram loop
                print(f"[BIGRAM] {a.unicode_form} {b.unicode_form}")

                for side, token in (("a", a), ("b", b)):
                    label = "A" if side == "a" else "B"

                    print(f"[BIGRAM]-{label} tagging token: {token.unicode_form}")

                    gold_morph: str | None = None

                    token_yale = (token.yale or "").strip()

                    if token.unicode_form in token_gold:
                        cached_gold_morph = token_gold[token.unicode_form]
                        print(
                            f"[BIGRAM-{label}] already labeled -> {cached_gold_morph}"
                        )

                        if side == "a":
                            gold_morph_a = cached_gold_morph
                        else:
                            gold_morph_b = cached_gold_morph

                        continue

                    else:
                        yale = token_yale

                        prev_token = None
                        if token_lookup is not None:
                            prev_token = token_lookup.get(
                                (token.source_id, token.token_index - 1)
                            )

                        aux_context = False
                        if prev_token and prev_token.tagged_form:
                            if "/V" in prev_token.tagged_form and (
                                "/LEM-a/" in prev_token.tagged_form
                                or "/LEM-e/" in prev_token.tagged_form
                            ):
                                aux_context = True

                        cache_key = (yale, aux_context)

                        if cache_key in candidate_cache:
                            candidates = candidate_cache[cache_key]
                        else:
                            candidates = suggest_annotation_candidates(
                                token,
                                period,
                                token_lookup=token_lookup,
                                suffix_chains=suffix_chains,
                                lemma_lexicon=lemma_lexicon,
                                allowed_suffixes_by_pos=allowed_suffixes_by_pos,
                            )
                            candidate_cache[cache_key] = candidates

                        candidates = promote_session_gold(
                            candidates, yale, session_gold
                        )

                        gold_morph, quit_annotation = _prompt_gold(token, candidates)

                        if quit_annotation:
                            return
                        if gold_morph is None:
                            skip_bigram = True
                            break

                        token_gold[token.unicode_form] = gold_morph
                        if yale:
                            session_gold[yale] = gold_morph

                        if side == "a":
                            gold_morph_a = gold_morph
                        else:
                            gold_morph_b = gold_morph

                if skip_bigram:
                    continue

                # Save an instance of bigram as a line in the jsonl annotation file.
                # Use bigram as a key to avoid overlapping labeling
                obj = {
                    "period": period_tag,
                    "bigram": f"{a.unicode_form} {b.unicode_form}",
                    "gold_morph_a": gold_morph_a,
                    "gold_morph_b": gold_morph_b,
                }

                f.write(json.dumps(obj, ensure_ascii=False) + "\n")

                if obj["bigram"] not in annotated_bigrams:
                    annotated_bigrams.add(obj["bigram"])
                    annotated_so_far += 1

                # If dict does not have the gold of each token, save it as a monogram result as well.

                for side, token in (("a", a), ("b", b)):
                    if token.unicode_form in token_gold_file:
                        continue

                    if side == "a":
                        obj_mono = {
                            "period": period_tag,
                            "token": a.unicode_form,
                            "gold_morph": gold_morph_a,
                        }
                        token_gold_file[a.unicode_form] = gold_morph_a
                    else:
                        obj_mono = {
                            "period": period_tag,
                            "token": b.unicode_form,
                            "gold_morph": gold_morph_b,
                        }
                        token_gold_file[b.unicode_form] = gold_morph_b

                    f.write(json.dumps(obj_mono, ensure_ascii=False) + "\n")

                f.flush()

                if quit_annotation:
                    break

    print(f"[INFO] annotation data saved to {out_path}")


def load_gold_morph_by_surface(annotation_path: Path) -> dict[str, str]:
    token_gold_morph: dict[str, str] = {}

    if not annotation_path.exists():
        return token_gold_morph

    with open(annotation_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue

            token = obj.get("token")
            gold_morph = obj.get("gold_morph")

            if token and isinstance(gold_morph, str) and gold_morph:
                token_gold_morph[token] = gold_morph

    return token_gold_morph


def load_annotated_bigrams(annotation_path: Path) -> set[str]:
    """
    Return the set of `"{a.unicode_form} {b.unicode_form}"` bigram strings
    already fully annotated (both gold_morph_a and gold_morph_b present) in
    `annotation_path`. Used for bigram-mode progress baselines.
    """
    annotated: set[str] = set()

    if not annotation_path.exists():
        return annotated

    with open(annotation_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue

            bigram = obj.get("bigram")
            gold_a = obj.get("gold_morph_a")
            gold_b = obj.get("gold_morph_b")

            if (
                bigram
                and isinstance(gold_a, str)
                and gold_a
                and isinstance(gold_b, str)
                and gold_b
            ):
                annotated.add(bigram)

    return annotated


def load_annotated_positions(annotation_path: Path) -> set[tuple[str, int]]:
    """
    Return the set of (source_id, token_index) already labeled in
    `annotation_path`. Used to dedup chunk-based monogram annotation, since the
    same surface form can have a different gold analysis depending on
    context (unlike a surface-form-keyed dedup).
    """
    annotated_keys: set[tuple[str, int]] = set()

    if not annotation_path.exists():
        return annotated_keys

    with open(annotation_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue

            source_id = obj.get("source_id")
            token_index = obj.get("token_index")
            gold_morph = obj.get("gold_morph")
            sent_type = obj.get("sent_type")

            if (
                source_id is not None
                and isinstance(token_index, int)
                and isinstance(gold_morph, str)
                and gold_morph
                and sent_type
            ):
                annotated_keys.add((source_id, token_index))

    return annotated_keys


def extract_lemma_pos(gold: str) -> str:

    current_gold = gold

    # Strip the prefix if it exists

    gold = gold.split("/PREFIX-", 1)[-1].strip() if "/PREFIX-" in gold else gold

    # Token without suffixes

    if "/LEM-" not in gold:
        if "/LEM" in gold:
            pos = (
                (gold.split("/")[1].strip()).split(".")[0].strip()
                if "." in gold.split("/")[1].strip()
                else gold.split("/")[1].strip()
            )
            # Guard
            if pos == "LEM":
                raise ValueError(
                    f"[GOLD ERROR] POS information not found in gold: {current_gold!r}"
                )

            return pos
        else:
            raise ValueError(f"[GOLD ERROR] '/LEM' not found in gold: {current_gold!r}")

    # Token with suffixes

    gold = gold.split("/LEM-", 1)[0].strip()

    # Guard
    if "/" not in gold:
        raise ValueError(
            f"[GOLD ERROR] POS information not found in gold: {current_gold!r}"
        )

    first_tag = gold.split("/")[1].strip()

    pos = first_tag.split(".")[0].strip() if "." in first_tag else first_tag

    return pos


def extract_suffix_chains(
    annotation_path: Path,
    *,
    allowed_suffixes_by_pos: dict[str, set[str]] | None = None,
) -> dict[str, list[str]]:

    d: dict[str, list[str]] = {}

    """
    - 정밀 태깅을 위해 analyze_yale()에서 만들어지는 활용 곡용 어미의 초벌태깅 결과에 골드 파일에서 추출한 활용/곡용 어미 조합을 짝지어은 사전을 리턴하는 함수
    - 예를 들어 `ᄒᆞ니라`라는 토큰의 어미 `nila/INFL`에 대해 골드로부터 `n/ADN.NFUT-i/N.DEP/COP-la/DECL`, `ni/ASS-la/DECL` 등을 짝지은 {"nila":["n/ADN.NFUT-i/N.DEP/COP-la/DECL","ni/ASS-la/DECL"]}를 돌려주게 됨.  
    """
    current_gm = None
    try:
        with open(annotation_path, "r", encoding="utf-8") as f:
            for line in f:
                obj = json.loads(line)

                for key in ("gold_morph", "gold_morph_a", "gold_morph_b"):
                    gm = obj.get(key)
                    current_gm = gm
                    if not isinstance(gm, str) or not gm:
                        continue

                    if "/LEM-" not in gm:
                        continue

                    pos = extract_lemma_pos(gm)

                    segmented = gm.split("/LEM-", 1)[1].strip()
                    parts = segmented.split("-")
                    infl_surface = "".join(
                        seg.split("/", 1)[0] for seg in parts if "/" in seg
                    )

                    if infl_surface:
                        if infl_surface not in d:
                            d[infl_surface] = []
                        if segmented not in d[infl_surface]:
                            d[infl_surface].append(segmented)

                        # 마지막으로 allowed_suffixes_by_pos 검사

                        for tagged_suffix in allowed_suffixes_by_pos[pos]:
                            suffix = tagged_suffix.split("/", 1)[0].strip()
                            if suffix == infl_surface:
                                if tagged_suffix not in d[infl_surface]:
                                    d[infl_surface].append(tagged_suffix)

                        # if "wo" in segmented:
                        #     print(f"segmented: {segmented}")
                        #     print(f"\tinfl_surface:{infl_surface}")
                        #     input(f"\tinfl_decomp(infl_surface):{d[infl_surface]}")
    except Exception as e:
        print(f"[ERROR] {e}. suffix_chains has not been created.")
        print(f"[ERROR] last gm: {current_gm!r}")
        traceback.print_exc()
        raise

    return d


def extract_allowed_suffixes_by_pos(
    annotation_dir: Path, period: int | str | None = None
) -> dict[str, set[str]]:
    allowed_suffixes_by_pos: dict[str, set[str]] = {}

    def _add_allowed_suffixes(m: str) -> None:
        """
        골드 파일로부터 추출한 활용/곡용 어미 전체 목록에 대해 각 어미가 후행할 수 있는 어휘 부류 정보를 담은 사전을 돌려주는 함수
        Input: "nulk/A/LEM-no/PRS-ni/AOR-la/DECL"
        Output:
        {
            "V": {"no/PRS", "ni/AOR", "la/DECL", ...}
            "A": {"no/PRS", "ni/AOR", "la/DECL", ...}
        }
        """
        # Guard clauses
        if not isinstance(m, str) or not m:
            return
        if "/LEM-" not in m:
            return

        right = m.split("/LEM-", 1)[1].strip()

        # m = "nulk/A/LEM-no/PRS-ni/AOR-la/DECL"
        #   → left  = "nulk/A", "naawona/V/KE", ...,
        #   → right = "no/PRS-ni/AOR-la/DECL"

        state = extract_lemma_pos(m)

        parts = right.split("-")

        # right = "no/PRS-ni/AOR-la/DECL"
        # parts = ["no/PRS", "ni/AOR", "la/DECL"]

        for part in parts:

            # part = "no/PRS"
            # state = "A"

            if "/" not in part:
                continue

            if state not in allowed_suffixes_by_pos:
                allowed_suffixes_by_pos[state] = set()
                # allowed_suffixes_by_pos = {"A": set()}
            if state in ("A", "V") and part.endswith("/TOP"):
                print(f"[DEBUG] {state}에 TOP 추가: {m}")
            # 여전히 불필요한 정보가 있는지 걸러내는 가드
            if "/LEM" in part:
                raise ValueError(f"[GOLD ERROR] Unnecessary information found in {m!r}")
            allowed_suffixes_by_pos[state].add(part)
            # allowed_suffixes_by_pos["A"] = set()
            # allowed_suffixes_by_pos["A"].add("no/PRS") → {"no/PRS"}

            tag = part.split("/")[-1]
            # tag = "PRS"
            if tag in CATEGORY_CHANGERS:
                state = CATEGORY_CHANGERS[tag]

            # if tag = "NMLZ",
            #   -> state = CATEGORY_CHANGERS["NMLZ"] = "N"
            # Then, the subsequent suffixes are added to "N":{}

    annotation_path = resolve_annotation_path(annotation_dir, period)

    try:
        with open(annotation_path, encoding="utf-8") as f:
            for raw in f:
                obj = json.loads(raw)

                for k in ("gold_morph", "gold_morph_a", "gold_morph_b"):
                    m = obj.get(k)
                    if m:
                        _add_allowed_suffixes(m)
    except (OSError, json.JSONDecodeError):
        return allowed_suffixes_by_pos

    return allowed_suffixes_by_pos
