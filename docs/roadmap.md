<!-- Last updated: 2026-12-08 -->

# Roadmap: Pipeline-oriented Refactoring & Feature Expansion

## Overall goal
Gradually refactor the system into a clear, modular pipeline  
(**parse → romanize → tag → analyze/annotate → search → report**),  
while extending the morphological tagger to analyze internal structure of
inflectional morphology (beyond a flat `/INFL` label).

## Current focus
**Phase 7** (candidate generation redesign) on `candidate-segmentation`.
Phase 8 (BiLSTM) resumes on `bilstm-disambiguation` after Phase 7.

Each phase shows a `Done:` summary and only its open items. The full list of completed items is folded at the bottom.

---

## Phase 1. CLI & Pipeline Stabilization ✅

Done: mode-specific pipelines, clear mode semantics, dead branches removed, documentation updated.

- ⬜ Extend `--document-type` beyond `letter` / `non-letter`

---

## Phase 2. Tagger Refactoring: Engine vs Interaction ✅ (partial)

Done: analysis separated from the interactive UI (`annotation.py`), annotation loop and candidate generation consolidated there, no duplicated interaction helpers remain.

- ⬜ Improve handling of tokens where a Chinese character is followed by its phonetic realization

---

## Phase 3. Morphological Analysis Expansion ✅

Done: stem + ordered inflectional morpheme chains, `gold_morph` format in JSONL, morpheme-level lexicon from annotation data (`suffix_chains`, `allowed_suffixes_by_pos`), learned suffix decomposition. In Phase 7 the tagging pipeline stops using whole-suffix-chain lookup; annotation mode keeps it.

No open items.

---

## Phase 4. Annotation Efficiency

Done: re-annotation prevention, candidate caching, timing instrumentation.

- ⬜ Skip tokens already covered by gold. `is_covered_by_gold()` (formerly `has_known_parse`) has no caller; `annotation_sort_key()` only reorders tokens. Decide: restore skipping or drop the function.
- ⬜ Unknown-lemma tokens: propose `stem/{POS|POS}/LEM-suffixes`, with the POS set inferred from the known suffix (see Phase 7)

---

## Phase 5. Analysis / Corpus Overview Mode

Done: `--print-corpus` mode, coverage display in annotation mode.

- ⬜ Collect and rank tokens whose only analysis has a `/UNK` lemma, or that contain suffix pieces absent from gold
- ⬜ Export them to guide further annotation

---

## Phase 6. Search & Reporting Enhancements

- ⬜ Fix word-final boundary issue in monogram searches
- ⬜ Improve handling of Unicode input by automatically providing PUA mappings
- ⬜ Visualize progress when tagging very large corpora
- ⬜ (Future) Enable searching by morphological tags or tag sequences

---

## Phase 7. Candidate Generation Redesign (staged parsing)

Branch: `candidate-segmentation` · Meetings: 2026-11-12, 2026-12-03, 2026-12-07

```
Token.yale
  → Stage 1: all 2^(n-1) segmentations, no tags      (candidate_segmentation.py)
  → Stage 2: consume pieces with gold; drop partial  (tagger.py)
  → Stage 3: tag-level rules (optional, deferred)
  → BiLSTM picks the most probable candidate
```

Annotation mode keeps its own constrained candidates for human annotators.
Design decisions and reasons: see `DEVLOG.md` (2026-12-03).

Done: gold fix of 8 entries lacking `/LEM` (`f65233d`); Stage 1, `candidate_segmentation.py` (`032ee1b`); renaming for clarity (`b9bc8fc`, `588270d`, `919ffea`, `31ed06c`, `0ba50d6`); `extract_suffix_lexicon` (`25a3572`); Stage 2, `tag_segmentation` and `generate_tagging_candidates` (`3661ae1`); narrowed the broad `except` in `load_bilstm_model_and_vocab()` (`0a5bac6`). Check scripts are in `scripts/`.

### Tasks (one item = one commit)

- ⬜ Annotation mode: for unknown lemmas, show the inferred POS set in one line (e.g. `moyngko/{V|A}/LEM-...`)
- ⬜ Hand over to Sangah Lee (next meeting: 12-14 or 12-17): a short manual, and a function that takes a Yale token and returns the candidate list. `generate_tagging_candidates()` also needs the two dictionaries, so a thin function that loads them once and reuses them is needed. Questions for her are listed under "To discuss with Sangah Lee" below.
- ⬜ Generate candidates in priority order (known lemmas first, then `/UNK`) and stop at a cap, instead of building every candidate and filtering. Cap value: ask Sangah Lee.
- ⬜ Fix the Chinese-character code mismatch (bug). The corpus token gives the unified ideograph (`降`, U+964D) after conversion, while `gold_morph` stores the compatibility ideograph (U+FA09). They look the same, so `降服ᄒᆡ오샤` does not find `降服ho/V.CH` in the dictionary. 19 gold tokens are affected. Keep the input text unchanged (no normalization policy) and unify only the key used to build and query the dictionaries.
- ⬜ Decide whether a lemma that is in the dictionary with another POS also gets a `/UNK` candidate. Example: gold `ney/PRON.2SG/LEM`, but the dictionary has only `ney/PRON.2SG.GEN`, so the gold analysis is never produced. It enlarges the candidate set.
- ⬜ Write a script that measures, on unseen documents (split by `source_id`), how often the gold analysis is among the candidates and how many candidates a token gets, so that the changes above can be compared.
- ⬜ Connect `generate_tagging_candidates()` to `tag_tokens()` (needs "candidate order" and "candidate explosion" below)
- ⬜ Remove replaced code in `tagger.py`: `analyze_yale()`, `_segmented_chain_allowed()`, `infl_from_tagged_form()`, its `CATEGORY_CHANGERS`; drop the arguments `cli.py` no longer needs to pass to `tag_tokens()`
- ⬜ Update `design.md` (also fix: `has_known_parse` skip logic is not implemented)

### Cleanup found while renaming (separate commits, after the tasks above or as convenient)

- ⬜ Delete `candidate_mining_legacy.py`: it cannot be imported (needs `extract_infl_from_gold` and `split_lem_infl`, which no longer exist) and nothing uses it.
- ⬜ Move `test_candidate_generator.py` to `scripts/` and rename it. Change `parents[2]` to `parents[1]`. It raises `TypeError` today because it does not pass `allowed_suffixes_by_pos` to `extract_suffix_chains()`.
- ⬜ `cli.py`: remove the alias `annotation_data = args.annotation_data` in the three `run_*` functions, and replace the three copies of `annotation_dir / f"annotation_{period}c.jsonl"` with `resolve_annotation_path()`.
- ⬜ `annotation.py`: `load_gold_morph_by_surface(out_path)` is called twice in a row (`token_gold_file`, `token_gold`).
- ⬜ `extract_suffix_chains()`: no `None` guard for `allowed_suffixes_by_pos`; the broad `except Exception` hides the cause.
- ⬜ `extract_lemma_lexicon()`: `except (OSError, json.JSONDecodeError)` quietly returns the partly built dictionary. Keep that only for a missing file (a new period starts with an empty dictionary) and raise `[GOLD ERROR]` for JSON errors.
- ⬜ `tagger.py` imports `torch` at module top, so every run that imports the package waits for it (about 20 s of a 21 s check script on 2026-12-07). Import it only where the BiLSTM is used.
- ⬜ Align leftover names: `adjacent_contexts` and `t_build_adjacent_context` (`cli.py`), `annotated_keys` (`annotation.py`), `annotated_examples` (`bilstm.py`).

### Open questions

- **Candidate order:** proposed: candidates with a known lemma first, then `/UNK` ones (confirm with Sangah Lee). Within a group the order is still Stage 1's, so what `tagged_candidates[0]` (fallback when no model is loaded) means is not fully settled. Whether it is still the neighbor context at inference depends on the BiLSTM input question in Phase 8.
- **Candidate explosion:** order candidates with known lemmas first, then `/UNK`, and stop generating at a loose cap (value decided with Sangah Lee). Measured on unseen documents (tokens up to 14 characters): known-lemma candidates have a median of 4 and a maximum of about 300,000 per token; `/UNK` candidates a median of 12 and a maximum of about 60,000. Stage 1 itself is 2^(n-1), so generating in order and stopping early is also needed.
- **Chinese-character tokens:** fold a run of Chinese characters into one piece? Fate of `label_han()`.
- **`/UNK` lemmas:** assign POS probabilistically later in the pipeline.
- **Stage 3 (12-07 meeting):** morphophonological variants are postponed; rules for forms that do not change are written at the tag level, possibly accepting only chains attested in the training data (a gold transition table instead of POS-based allowed sets). Optional user-supplied rule dictionary (json/txt) is still open.
- **Gold readers:** merge into one `gold.py`? (separate commit)

### To discuss with Sangah Lee (next meeting: 12-14 or 12-17)

Handover of the candidate generator (the BiLSTM architecture itself is hers):

1. How many candidates per token can the model take? (the cap value)
2. Candidate order: known lemmas first, then `/UNK` (confirm).
3. Training: what to do with tokens whose gold analysis is not among the candidates (skip, or add the gold)?
4. How should `/UNK` (unknown lemma POS) be represented in the model input?

Two new parameters for the BiLSTM input (decided 12-07):

- line boundary (True/False): whether context may come from other lines of the corpus.
- context size (int): how many tokens before and after the target.

### Regression tokens

Rerun now that Stage 2 works (the script takes Yale input): `盛hi`, `降服ᄒᆞ려뇨`, `아라`, `몯`, `nawos`, `恭敬hwon`, `네`, `가`, `나`.
(Old problems are recorded in `DEVLOG.md`, 2026-10-26 and 2026-12-02.)

---

## Phase 8. BiLSTM Disambiguation

Branch: `bilstm-disambiguation`

Done: BiLSTM re-ranking with `tagged_candidates[0]` as fallback, two-pass `tag_tokens()` with separate forward/backward LSTMs, context integration (`sent_type`-aware neighbors, `<SEP>/<BOS>/<EOS>`, window `n`), `evaluate_model()`.

- ⬜ Investigate the accuracy drop after context integration (hypotheses in `DEVLOG.md`; verify status first)
- ⬜ Change the BiLSTM input to the 12-07 format: at training, previous `n` gold tokens + the token's mechanical candidates + next `n` gold tokens; whether the context may cross corpus boundaries is a parameter.
- ⬜ Decide the neighbor context at inference. Untagged text has no gold, so inference neighbors must be candidates; this differs from training and from the earlier decision to keep both conditions the same (neighbors from `tagged_candidates[0]`).
- ⬜ Rewrite `run_bilstm_demo.py` for the new pipeline (broken by the renames: old keyword names, `annotation_data=`)
- ⬜ Retrain and re-evaluate once Phase 7 changes the candidates
- ⬜ Fix `conllu.py` (return inside a for loop; off-by-one ID) before CoNLL-U export is used
- ⬜ (Future) Remote compute if local training becomes a bottleneck

---

## Future

- Bigram / n-gram annotation and search: shelved. Keep `annotate()`'s bigram branch; new candidate generation takes one token as its unit, so it can extend to token pairs later.
  - Bigram skip criteria (analytic constructions)
  - Improve bigram regex pattern UX
  - Morpheme-level tagging for bigram search results
  - Ignore bigram hits where the first token is the last word in its context

---

## Notes

- Completed items are summarized in each phase's `Done:` line; the full list is folded at the bottom, so open items stay easy to see.
- Each phase is designed to be commit-friendly and independently testable.
- The roadmap prioritizes pipeline clarity and research-driven extensibility over short-term feature additions.
- `/LEM`-only tagged tokens will eventually require a dedicated relabeling session to attach finer-grained POS information.
- Function name prefixes: `load_` reads a file, `extract_` builds a dictionary from gold, `generate_` makes all candidates (for BiLSTM), `suggest_` makes few candidates (for humans), `tag_` attaches tags, `build_` makes training material, `is_` returns bool.
- Documents: `DEVLOG.md` records only work actually done and decisions with reasons; plans and open questions live here; `design.md` describes only what is implemented.

---

<details>
<summary>Completed items (full list)</summary>

### Phase 1
- ~~Split `run()` into mode-specific pipelines (`run_search`, `run_annotation`, `run_print_corpus`)~~
- ~~Clarify mode semantics: annotation mode triggered by `--annotation-mode`, print mode by `--print-corpus`~~
- ~~Remove dead/unreachable branches~~
- ~~Update documentation to reflect updated pipeline~~

### Phase 2
- ~~Separate analysis logic from interactive UI: `annotation.py` extracted from `tagger.py`~~
- ~~Consolidate annotation loop and candidate generation into `annotation.py`~~
- ~~Consolidate duplicated interaction helpers (`ask_yes_no`)~~ (no duplicate remains; defined only in `report.py`)

### Phase 3
- ~~Extend analysis model to support stem + ordered inflectional morpheme chains~~
  - e.g., `nilo/V/LEM-te/IPFV-si/HON-ni/FIN`
- ~~Redesign annotation data format to store inflectional segmentation (`gold_morph` in JSONL)~~
- ~~Introduce morpheme-level lexicon built from annotation data (`suffix_chains`, `allowed_suffixes_by_pos`)~~
- ~~Implement inflection-internal segmenter (learned suffix decomposition from annotation data)~~

### Phase 4
- ~~Skip tokens already present in `token_gold` (re-annotation prevention)~~
- ~~Add candidate caching to avoid repeated `suggest_annotation_candidates()` calls~~
- ~~Add timing instrumentation to annotation pipeline~~

### Phase 5
- ~~`--print-corpus` mode: prints `unicode_form: tagged_form` per token~~
- ~~Coverage display in annotation mode (covered/total tokens)~~

### Phase 7
- ~~Fix 8 gold entries lacking the `/LEM` marker in `annotation_15c.jsonl`~~ (`f65233d`)
- ~~Stage 1: `candidate_segmentation.py`, `scripts/check_segmentation.py`~~ (`032ee1b`)
- ~~Rename for clarity~~ (`b9bc8fc`, `588270d`, `919ffea`, `31ed06c`, `0ba50d6`; old → new names in each commit message)
- ~~`extract_suffix_lexicon`: derive the suffix-piece dictionary from `allowed_suffixes_by_pos`~~ (`25a3572`, `scripts/check_suffix_lexicon.py`)
- ~~Stage 2: `tag_segmentation` and `generate_tagging_candidates` (Stage 1 + Stage 2; unseen lemma → `/UNK`)~~ (`3661ae1`, `scripts/check_tagging_candidates.py`)
- ~~Narrow the broad `except Exception` in `load_bilstm_model_and_vocab()`~~ (`0a5bac6`)

### Phase 8
- ~~Rule-based candidates re-ranked by BiLSTM; `tagged_candidates[0]` as fallback~~
- ~~Two-pass `tag_tokens()`; separate forward/backward LSTMs~~
- ~~Context integration: `sent_type`-aware neighbors, `<SEP>/<BOS>/<EOS>`, window `n`~~
- ~~`evaluate_model()`~~

### Completed features (reference)
- ~~Support multiple searches without reopening the program~~
- ~~Support searching within existing search results~~
- ~~Rename `--comment` to `--purpose`; allow optional comment when saving results~~
- ~~Support `--displaycontext` / `--display-context` to inspect surrounding context of hits~~
- ~~If no `--path` is given, search in the current working directory~~
- ~~Major refactoring to support NIKL XML corpus structure~~
- ~~Period-based file filtering via `<date>` TEI metadata~~
- ~~Bigram search support (space-triggered)~~
- ~~`--exclude-ch`: exclude tokens with Chinese characters~~
- ~~`--classical-ch`: include minimally-annotated classical Chinese tokens~~
- ~~`--sort published_year` for XML files~~
- ~~`--token-repr`: select `yale` vs `tagged_form` for search/annotation~~

</details>