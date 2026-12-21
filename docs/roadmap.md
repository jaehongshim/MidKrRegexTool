<!-- Last updated: 2026-12-21 -->

# Roadmap: Pipeline-oriented Refactoring & Feature Expansion

Where to look: what was done → `DEVLOG.md`; what is planned → this file; what is implemented → `design.md`.
Each phase shows a `Done:` summary and its open items. The full list of completed items is folded at the bottom.

## Overall goal
Gradually refactor the system into a clear, modular pipeline  
(**parse → romanize → tag → analyze/annotate → search → report**),  
while extending the morphological tagger to analyze internal structure of
inflectional morphology (beyond a flat `/INFL` label).

## Current focus
**Phase 8** (BiLSTM) on `bilstm`: Sangah Lee builds the model.
**Phase 7** (candidate generation) is done except for the open items in it.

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

Done: stem + ordered inflectional morpheme chains, `gold_morph` format in JSONL, morpheme-level lexicon from annotation data, learned suffix decomposition.

No open items.

---

## Phase 4. Annotation Efficiency

Done: re-annotation prevention, candidate caching, timing instrumentation.

- ⬜ Skip tokens already covered by gold (an earlier version was never called and has been removed)

---

## Phase 5. Analysis / Corpus Overview Mode

Done: `--print-corpus` mode, coverage display in annotation mode.

- ⬜ Collect and rank tokens with an unknown (`/UNK`) lemma or with suffix pieces absent from gold, and export them to guide annotation

---

## Phase 6. Search & Reporting Enhancements

- ⬜ Fix word-final boundary issue in monogram searches
- ⬜ Improve handling of Unicode input by automatically providing PUA mappings
- ⬜ Visualize progress when tagging very large corpora

---

## Phase 7. Candidate Generation Redesign (staged parsing)

Branch: `candidate-segmentation` · Meetings: 2026-11-12, 2026-12-03, 2026-12-07

Pipeline: Stage 1 segmentation → Stage 2 gold piece matching → Stage 3 tag-level rules (deferred) → BiLSTM. Decisions and reasons: `DEVLOG.md` (2026-12-03). Annotation mode keeps its own short candidate list for humans.

Done: gold fix, segmentation (Stage 1), renaming, suffix dictionary, gold piece matching (Stage 2) connected to `tag_tokens()`, old candidate code removed, slimmed gold file, `pipeline.py` (`extract_gold_lookup`, `load_tagged_tokens`, `extract_test_source_ids`), and lexicons that can be built without the test lines. BiLSTM selection is off in the CLI until the new model arrives.

### Tasks (one item = one commit)

- ⬜ Annotation mode: for unknown lemmas, show the inferred POS set in one line (e.g. `moyngko/{V|A}/LEM-...`)
- ⬜ Stop generating candidates at a cap (value from Sangah Lee; known-lemma candidates already come first)

### Cleanup (small, any time)

- Move `test_candidate_generator.py` to `scripts/` (`parents[1]`; pass `allowed_suffixes_by_pos`, now a `TypeError`).
- Remove duplicates: the `annotation_data = args.annotation_data` alias and three copies of the annotation file path in `cli.py` (use `resolve_annotation_path()`); `load_gold_morph_by_surface()` called twice in a row; leftover names `adjacent_contexts`, `annotated_keys`, `annotated_examples`.
- Errors: `extract_suffix_chains()` lacks a `None` guard and has a broad `except`; `extract_lemma_lexicon()` quietly returns a partial dictionary on JSON errors (keep that only for a missing file).
- Speed and warnings: import `torch` only where the BiLSTM is used (about 20 s per run); `torch.load(..., weights_only=True)`.

### Open questions

- **Chinese-character tokens:** fold a run of Chinese characters into one piece? Fate of `label_han()` (an unseen Chinese word now gets `/UNK` instead of `N.CH` / `V.CH`).
- **`/UNK` lemmas:** assign POS probabilistically later; and whether a lemma known with another POS (`ney`) also gets a `/UNK` candidate.
- **Stage 3 (12-07 meeting):** only forms that do not change, written at the tag level, possibly accepting only chains seen in the training data; morphophonological variants are postponed.

---

## Phase 8. BiLSTM Model Training

Branch: `bilstm`

Done: BiLSTM re-ranking with `tagged_candidates[0]` as fallback, two-pass `tag_tokens()` with separate forward/backward LSTMs, context integration (`sent_type`-aware neighbors, `<SEP>/<BOS>/<EOS>`, window `n`), `evaluate_model()`.

- ⬜ Hand the new BiLSTM to Sangah Lee: the 12-07 input format (previous/next `n` gold tokens + the token's candidates; line-boundary and context-size parameters), the neighbor context at inference (untagged text has no gold), the training script `run_bilstm_demo.py`, retraining and evaluation, and the accuracy drop after context integration. For the split, pass the set from `extract_test_source_ids()` to both `load_tagged_tokens(exclude_source_ids=)` and `split_train_test(test_source_ids=)`.
- ⬜ Turn BiLSTM selection back on when the new model arrives: pass `model`, `vocab`, `model_parameter` to `tag_tokens()` in the three modes of `cli.py`
- ⬜ Fix `conllu.py` (return inside a for loop; off-by-one ID) before CoNLL-U export is used

---

## Future

- Bigram / n-gram annotation and search (shelved; keep `annotate()`'s bigram branch): skip criteria, regex input, morpheme-level tagging of results, hits at the end of a context
- Searching by morphological tags or tag sequences
- A relabeling session to give finer POS to `/LEM`-only tagged tokens
- Input format: the `.txt` / `.xml` layout, and what `is_note` and `sent_type` mean, come from the current data and not from the file types. Let users describe their own format, for example in a preamble file given as an extra input.
- Remote compute (VS Code Remote Window / SSH / GPU) if local training becomes a bottleneck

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
- ~~Search and print modes: pass `allowed_suffixes_by_pos` to `extract_suffix_chains()` (was `TypeError`)~~ (`6e0ccb2`)
- ~~Connect Stage 2 to `tag_tokens()` (BiLSTM selection off in the CLI)~~ (`2b68f82`)
- ~~Remove the old candidate generation code (`analyze_yale()`, `infl_from_tagged_form()`, `is_covered_by_gold()`, `candidate_mining_legacy.py`)~~ (`96321bb`)
- ~~Count `/UNK` tokens as uncovered in the annotation coverage display~~ (`0e5ec67`)
- ~~Remove the unused previous-token check from the annotation candidate cache~~ (`59a4425`)
- ~~Slim the gold file to `source_id`, `token_index`, `unicode_form`, `gold_morph` (and `skipped`)~~ (`e7110f0`, fix `043d1ed`)
- ~~`pipeline.py`: `extract_gold_lookup`, `load_tagged_tokens`, `scripts/show_pipeline_objects.py`~~ (`15b98e3`, `f857452`, `8b33e26`)
- ~~Build the lexicons without the test lines: `exclude_source_ids` in the lexicon builders, `extract_test_source_ids`, `load_tagged_tokens(exclude_source_ids=)`, `split_train_test(test_source_ids=)`~~ (`f52c232`, `885d811`, `974ae98`, `459bc26`)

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