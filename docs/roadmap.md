<!-- Last updated: 2026-12-07 -->

# Roadmap: Pipeline-oriented Refactoring & Feature Expansion

## Overall goal
Gradually refactor the system into a clear, modular pipeline  
(**parse → romanize → tag → analyze/annotate → search → report**),  
while extending the morphological tagger to analyze internal structure of
inflectional morphology (beyond a flat `/INFL` label).

## Current focus
**Phase 7** (candidate generation redesign) on `candidate-segmentation`.
Phase 8 (BiLSTM) resumes on `bilstm-disambiguation` after Phase 7.

---

## Phase 1. CLI & Pipeline Stabilization ✅

- ~~Split `run()` into mode-specific pipelines (`run_search`, `run_annotation`, `run_print_corpus`)~~
- ~~Clarify mode semantics: annotation mode triggered by `--annotation-mode`, print mode by `--print-corpus`~~
- ~~Remove dead/unreachable branches~~
- ~~Update documentation to reflect updated pipeline~~
- ⬜ Extend `--document-type` beyond `letter` / `non-letter`

---

## Phase 2. Tagger Refactoring: Engine vs Interaction ✅ (partial)

- ~~Separate analysis logic from interactive UI: `annotation.py` extracted from `tagger.py`~~
- ~~Consolidate annotation loop and candidate generation into `annotation.py`~~
- ~~Consolidate duplicated interaction helpers (`ask_yes_no`)~~ (no duplicate remains; defined only in `report.py`)
- ⬜ Improve handling of tokens where a Chinese character is followed by its phonetic realization

---

## Phase 3. Morphological Analysis Expansion ✅

- ~~Extend analysis model to support stem + ordered inflectional morpheme chains~~
  - e.g., `nilo/V/LEM-te/IPFV-si/HON-ni/FIN`
- ~~Redesign annotation data format to store inflectional segmentation (`gold_morph` in JSONL)~~
- ~~Introduce morpheme-level lexicon built from annotation data (`suffix_chains`, `allowed_suffixes_by_pos`)~~
  - *Phase 7: the tagging pipeline stops using whole-suffix-chain lookup; annotation mode keeps it.*
- ~~Implement inflection-internal segmenter (learned suffix decomposition from annotation data)~~

---

## Phase 4. Annotation Efficiency

- ~~Skip tokens already present in `token_gold` (re-annotation prevention)~~
- ⬜ Skip tokens already covered by gold. `is_covered_by_gold()` (formerly `has_known_parse`) has no caller; `annotation_sort_key()` only reorders tokens. Decide: restore skipping or drop the function.
- ~~Add candidate caching to avoid repeated `suggest_annotation_candidates()` calls~~
- ~~Add timing instrumentation to annotation pipeline~~
- ⬜ Unknown-lemma tokens: propose `stem/{POS|POS}/LEM-suffixes`, with the POS set inferred from the known suffix (see Phase 7)

---

## Phase 5. Analysis / Corpus Overview Mode

- ~~`--print-corpus` mode: prints `unicode_form: tagged_form` per token~~
- ~~Coverage display in annotation mode (covered/total tokens)~~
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

Branch: `candidate-segmentation` · Meetings: 2026-11-12, 2026-12-03

```
Token.yale
  → Stage 1: all 2^(n-1) segmentations, no tags      (candidate_segmentation.py)
  → Stage 2: consume pieces with gold; drop partial  (tagger.py)
  → Stage 3: rule dictionary (optional, deferred)
  → BiLSTM picks the most probable candidate
```

Annotation mode keeps its own constrained candidates for human annotators.
Design decisions and reasons: see `DEVLOG.md` (2026-12-03).

### Tasks (one item = one commit)

- ~~Fix 8 gold entries lacking the `/LEM` marker in `annotation_15c.jsonl`~~ (`f65233d`)
- ~~Stage 1: `candidate_segmentation.py`, `scripts/check_segmentation.py`~~ (`032ee1b`)
- ~~Rename for clarity~~ (`b9bc8fc`, `588270d`, `919ffea`, `31ed06c`, `0ba50d6`; old → new names in each commit message)
- ⬜ `extract_suffix_lexicon`: derive the suffix-piece dictionary from `allowed_suffixes_by_pos` (surface → tagged pieces)
  - `feat: derive suffix piece dictionary from allowed suffixes`
- ⬜ Stage 2: `tag_segmentation` and `generate_tagging_candidates` (Stage 1 + Stage 2; unseen lemma → `/UNK`)
  - `feat: consume segmentations with gold pieces`
  - Check: `moyngkonwoni` must keep `moyngko/V/LEM-nwo/PRS/WO-ni/CONN` among the survivors.
- ⬜ Annotation mode: for unknown lemmas, show the inferred POS set in one line (e.g. `moyngko/{V|A}/LEM-...`)
- ⬜ Connect `generate_tagging_candidates()` to `tag_tokens()` (needs "candidate order" and "candidate explosion" below)
- ⬜ Remove replaced code in `tagger.py`: `analyze_yale()`, `_segmented_chain_allowed()`, `infl_from_tagged_form()`, its `CATEGORY_CHANGERS`; drop the arguments `cli.py` no longer needs to pass to `tag_tokens()`
- ⬜ Update `design.md` (also fix: `has_known_parse` skip logic is not implemented)

### Cleanup found while renaming (separate commits, after the tasks above or as convenient)

- ⬜ Delete `candidate_mining_legacy.py`: it cannot be imported (needs `extract_infl_from_gold` and `split_lem_infl`, which no longer exist) and nothing uses it.
- ⬜ Move `test_candidate_generator.py` to `scripts/` and rename it. Change `parents[2]` to `parents[1]`. It raises `TypeError` today because it does not pass `allowed_suffixes_by_pos` to `extract_suffix_chains()`.
- ⬜ `cli.py`: remove the alias `annotation_data = args.annotation_data` in the three `run_*` functions, and replace the three copies of `annotation_dir / f"annotation_{period}c.jsonl"` with `resolve_annotation_path()`.
- ⬜ `annotation.py`: `load_gold_morph_by_surface(out_path)` is called twice in a row (`token_gold_file`, `token_gold`).
- ⬜ `extract_suffix_chains()`: no `None` guard for `allowed_suffixes_by_pos`; the broad `except Exception` hides the cause.
- ⬜ Align leftover names: `adjacent_contexts` and `t_build_adjacent_context` (`cli.py`), `annotated_keys` (`annotation.py`), `annotated_examples` (`bilstm.py`).

### Open questions

- **Candidate order:** what `tagged_candidates[0]` (fallback and neighbor context for BiLSTM) should be, since Stage 1 emits the unsegmented form first.
- **Candidate explosion:** with the lemma slot unchecked, long tokens produce far too many candidates; Stage 1 itself is 2^(n-1). Needs a length cap and pruning.
- **Chinese-character tokens:** fold a run of Chinese characters into one piece? Fate of `label_han()`.
- **`/UNK` lemmas:** assign POS probabilistically later in the pipeline.
- **Stage 3:** optional user-supplied rule dictionary (json/txt); consider a gold transition table instead of POS-based allowed sets.
- **Gold readers:** merge into one `gold.py`? (separate commit)

### Regression tokens

Rerun after Stage 2 works: `盛hi`, `降服ᄒᆞ려뇨`, `아라`, `몯`, `nawos`, `恭敬hwon`, `네`, `가`, `나`.
(Old problems are recorded in `DEVLOG.md`, 2026-10-26 and 2026-12-02.)

---

## Phase 8. BiLSTM Disambiguation

Branch: `bilstm-disambiguation`

- ~~Rule-based candidates re-ranked by BiLSTM; `tagged_candidates[0]` as fallback~~
- ~~Two-pass `tag_tokens()`; separate forward/backward LSTMs~~
- ~~Context integration: `sent_type`-aware neighbors, `<SEP>/<BOS>/<EOS>`, window `n`~~
- ~~`evaluate_model()`~~
- ⬜ Investigate the accuracy drop after context integration (hypotheses in `DEVLOG.md`; verify status first)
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

## Completed features (reference)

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

---

## Notes

- Completed features are intentionally kept visible to preserve development history.
- Each phase is designed to be commit-friendly and independently testable.
- The roadmap prioritizes pipeline clarity and research-driven extensibility over short-term feature additions.
- `/LEM`-only tagged tokens will eventually require a dedicated relabeling session to attach finer-grained POS information.
- Function name prefixes: `load_` reads a file, `extract_` builds a dictionary from gold, `generate_` makes all candidates (for BiLSTM), `suggest_` makes few candidates (for humans), `tag_` attaches tags, `build_` makes training material, `is_` returns bool.
- Documents: `DEVLOG.md` records only work actually done and decisions with reasons; plans and open questions live here; `design.md` describes only what is implemented.