# MidKrRegexTool — Design Overview

This document summarizes the core architecture of the tool as it is implemented.
Low-level details are in the code; the history of decisions is in `DEVLOG.md`; plans are in `roadmap.md`.

The design prioritizes explicit execution modes and minimal control logic. Guard clauses and validations are introduced only when required by concrete usage, rather than as speculative defensive measures.

---

## 1. Processing Pipeline

```
Hanyang PUA text files (.txt / .xml)
    ↓ parser.py     → list[Token]
    ↓ yale.py       → Token.unicode_form, Token.yale
    ↓ tagger.py     → Token.tagged_candidates, Token.tagged_form
    ↓ search.py     → hits (monogram or bigram)
    ↓ report.py     → CLI output + optional UTF-16 file save
```

---

## 2. Execution Modes (`cli.py`)

`main()` → `parse_cli_args()` → `run()` dispatches to one of:

| Mode | Flag | Description |
|---|---|---|
| Search | *(default, requires `--pattern`)* | Interactive multi-round regex search, with narrowing within results |
| Annotation | `--annotation-mode` | Interactive morphological annotation; saves gold analyses to JSONL |
| Print corpus | `--print-corpus` | Prints `unicode_form: tagged_form` for every token |
| Print tokens | `--print-tokens` | Prints every field of every `Token` |
| Corpus list | `--corpus-list` | Prints the list of available corpora |

---

## 3. Token Model (`model.py`)

`Token` is the data structure shared across the pipeline:

| Field | Set by | Description |
|---|---|---|
| `pua` | parser | Raw Hanyang PUA string |
| `source_id` | parser | Source marker (e.g., `釋詳3:1a`) |
| `token_index` | parser | Position within the source block |
| `is_note` | parser | In `.txt`: whether the token is inside `[note]...[/note]`. In `.xml`: the sentence type |
| `sent_type` | parser (XML only) | Sentence type from TEI (`main`, `anno`, `title`) |
| `context` | parser | Surrounding tokens, for display |
| `lang` | parser (XML only) | Language tag from TEI (`kor`, `chi`, ...) |
| `path` | parser | Source file path |
| `unicode_form` | yale | Unicode conversion of the PUA string (NFC-normalized) |
| `yale` | yale | Yale romanization (from the non-normalized Unicode) |
| `tagged_candidates` | tagger | All candidate analyses, e.g., `kwoksik/N/LEM` |
| `tagged_form` | tagger | The chosen analysis |
| `matched_part` | search | The part of the token matched by the pattern |

---

## 4. Parsing (`parser.py`)

1. Reads PUA-encoded `.txt` or `.xml` files.
2. Detects source markers (e.g., `<釋詳3:1a>`) and resets `token_index` per source block.
3. Handles markup: `[note] ... [/note]` is tracked in `is_note`; `[head]` and `[add]` tags are removed and their contents kept.
4. For XML files, reads the TEI structure and attaches `lang`, `sent_type` and `<date>` metadata.
5. Splits segments on whitespace into `Token` objects.

The parser performs **no character normalization**.

---

## 5. Yale Conversion (`yale.py`)

Fills `unicode_form` and `yale` with the `YaleKorean` package.

- `unicode_form` is NFC-normalized; `yale` is converted from the non-normalized text.
- Chinese characters stay unconverted; mixed tokens give mixed Yale output.
- Tokens with `lang="chi"` are filtered out by default (`--classical-ch` keeps them).
- `--exclude-ch` also drops tokens that contain any Chinese character.

---

## 6. Tagging (`tagger.py`, `candidate_segmentation.py`)

`tag_tokens()` fills `tagged_candidates` and `tagged_form` for each token.

**Candidates** (`generate_tagging_candidates()`):

1. Segmentation: every way to split the Yale form (2^(n−1) ways), without tags.
2. Gold piece matching: the first piece is the lemma slot and gets its POS from the gold lemma lexicon, or `/UNK` if the lemma is unknown. Every later piece must be a suffix in the gold suffix lexicon, otherwise the segmentation is dropped.
3. Order: candidates with a known lemma come first, then `/UNK` candidates.

Example: `moyngkonwoni` gives `moyngko/V/LEM-nwo/PRS/WO-ni/CONN` among its candidates.

**Choice:** `tagged_form` is the BiLSTM's best candidate when a model is passed to `tag_tokens()`, and the first candidate otherwise. The CLI currently passes no model. A token without a Yale form gets `NO-TAGGED-FORM`.

**Gold-derived data** (built per period by `extract_lemma_lexicon()` and `extract_suffix_lexicon()`):

| File | Role |
|---|---|
| `data/annotation/annotation_{period}c.jsonl` | Gold annotations (not committed) |
| `data/model/bilstm_{c,m}_model.pt`, `bilstm_{c,m}_vocab.json` | BiLSTM weights and vocabulary (`c` character-based, `m` morpheme-based) |

**Period:** `--period` accepts a century (15–20) or a year (converted by `convert_to_century()`). XML files need a `<date>` element in their TEI header; files without one are skipped with a warning.

---

## 7. Search (`search.py`)

`search_tokens()` checks whether the pattern contains a space:

- **Monogram:** matches one token's `tagged_form` or `yale` (chosen by `--token-repr`).
- **Bigram:** matches two adjacent tokens joined by a space.

---

## 8. Reporting (`report.py`)

- `report_hits()`: CLI display of hits with context.
- `maybe_save_hits()`: interactive save to a UTF-16 tab-delimited file.

---

## 9. Annotation (`annotation.py`)

The annotation loop shows a short list of candidate analyses for each token and saves the chosen gold analysis to the JSONL file.

- **Candidates** (`suggest_annotation_candidates()`): gold lemma + learned suffix chain, or learned suffix chain + gold lemma, filtered by which suffixes each POS allows. A choice made earlier in the session comes first.
- **Skipping:** a token whose position is already in the annotation file is not shown again. A token skipped with `s` is recorded as `skipped` and shown again in a later session.
- **Order** (`annotation_sort_key()`): tokens are sorted before the loop.

| Priority | Condition |
|---|---|
| 0 (first) | Neither stem nor suffix is known |
| 1 | Stem known, suffix unknown |
| 2 | Suffix known, stem unknown |
| 3 (last) | Both known |

- **Coverage:** at start, the share of tokens whose first candidate has a lemma found in the gold lexicon is printed.
- **Bigram annotation:** starts when `--pattern` contains a space. A pair is annotated together, and each member is also saved as a single-token entry. This path is kept but not developed.

---

## 10. CLI Arguments

| Argument | Description |
|---|---|
| `--path` | Input file or directory (default: current directory) |
| `--pattern` | Regex pattern. In annotation mode, only matching tokens are shown |
| `--purpose` | Free-form label saved with the results |
| `--encoding` | File encoding (default: `utf-16`) |
| `--period` | Century filter |
| `--annotation-mode` | Enable annotation mode |
| `--annotation-data` | Directory with the annotation files (default: `data/annotation`) |
| `--sort` | Sort XML files by `published_year` or `published_century` |
| `--token-repr` | `yale` or `tagged_form`, for search and annotation |
| `--classical-ch` | Also process classical Chinese tokens |
| `--exclude-ch` | Exclude tokens with Chinese characters |
| `--document-type` | `letter` or `non-letter` |
| `--chunk-start` | Start from a given `source_id` |
| `--model-parameter` | Model unit: `c` character-based or `m` morpheme-based |
| `--print-corpus`, `--print-tokens`, `--corpus-list` | Other modes (section 2) |