<!-- DEVLOG - MidKrRegexTool -->

# 2025-12-08

## What I did today
- Created the Github repository `MidKrRegexTool' and cloned it locally.
- Added `README.md`, `DEVLOG.md`, and basic documents under `docs/`.

## Decisions made
- DEVLOG will primarily be maintained in this repository (as a version-controlled file).
- Notion will be used as an external mirrored reference for DEVLOG, updated manually for now (automation can be added later).
- No additional normalization step is required for now, since the input corpus is already consistent in Hanyang PUA.
- The original Middle Korean corpus does not need to be stored inside this repository.
The tool will always take one or more external file paths as input.

## Next tasks
- Draft the overall architecture in `docs/design.md` (e.g., CLI tool structure, module layout).
- Decide on the initial module layout under `src/` (parsing, conversion, search, CLI)

# 2025-12-09

## Goal
- Draft the overall architecture in `docs/design.md`
- Decide on the initial module layout under `src/`

## What I actually did today
- Implemented the first functional version of `parser.py`, which:
        - detects source markers (e.g., `<釋詳3:1a>`),
        - performs whitespace-based tokenization on Middle Korean text encoded in Hanyang PUA,
        - handles both main text and note content (wrapped with [note] ... [/note] markers),
        and assign token-level metadata (`source_id`, `token_index`, `is_note`).
- Checked if `parser.py` works properly using `sample_sekpo_excerpt.txt`, confirming:
        - correct source marker detection and `token_index` reset,
        - correct identification of note vs. non-note segments,
        - and stable handling of Hanyang PUA characters.

## Decisions made
- Notes (`[note] ... [/note]`) are included in the token stream, distinguished only by an `is_note` flag.
- Automated tests (pytest) will be added after the Yale conversion and regex-based search modules are drafted.

## Next tasks
- Begin drafting the Yale conversion layer (`yale.py`) to fill the `yale` field of tokens.
- Draft `search.py`, which will search specific strings based on regex.
- Later: add `pytest`-based tests for parser behavior.

# 2025-12-10

## What I did today
- Improved `quick_check_parser.py` to make parser verification easier:
- Reviewed parser behavior with the sample excerpt and confirmed correct handling of:
        - source marker resets,
        - note vs. main text distinction,
        - token indexing logic.
- Add parser behavior documentation to `design.md`.

## Next tasks
- Begin drafting the Yale conversion module (`yale.py`)

# 2025-12-11

## What I did today
- Implemented `yale.py`
        - Used YaleKorean package (https://github.com/SeHaan/YaleKorean/)
- Connected the parser output to the Yale conversion module (`yale.py`).
- Verified the pipeline using `quick_check_parser.py`, confirming:
        - correct PUA -> Unicode -> Yale transformations,
        - consistent behavior for mixed hanja/PUA tokens,
        - Collected several post-processing rule candidates based on the observed ouput patterns. 

## Decisions made
- Yale conversion will be kept as a separate stage rather than integrated into the parser.
- Post-processing of Yale output will be handled later, after the search module is implemented.

## Next tasks
- Begin implementing `search.py`, which will support:
        - regex search over Yale forms,
        - extraction of matched tokens and their metadata,
- After search is stable, revisit and finalize the post-processing rules.

# 2025-12-12 (logged on 2025-12-15)

> Note: The following work was carried on December 12, 2025
> but is being committed and logged on December 15, 2025

## Work summary

- Implemented and experimented with a helper script (`quick_check_parser.py`).
- Explored how parsed tokens flow through:
        - file parsing (`parse_file`)
        - token objects (`Token`)
        - Yale romanization attachment (`attach_yale`)
        - regex-based search over `token.yale`
- Encountered significant complexity relative to the intended goal of a "quick" inspection script.

## Notes

- The helper script was helpful for checking whether the program runs as expected, but not helpful at all in terms of learning how to implement programs. 

# 2025-12-16

## Work summary

- Implemented `report.py`, which plays the following two key roles:
        1. Display search results
        2. Optionally save the results as a UTF-8 text file.
- Designed `report.py` so that only `report_hits` and `maybe_save_hits` are exposed as its public interface. 

## Next tasks

- Extend the module to support processing multiple files at once. 
- Add an optional `comment` field to the list of `Token` objects so that the researcher can keep track of what they intended to investigate with a given regex pattern.

# 2025-12-17

## Work summary

- Extended the regex search to **bigram searches**.
        - Bigram search is triggered when the user's regex pattern contains a **literal space character** (`" "`, as opposed to `\s`).
- Updated `search.py` so that:
        - monogram search returns `list[Token]`
        - bigram search returns `list[tuple[Token, Token]]`
- Updated `readme.md` to reflect the current search behavior and limitation.

## Example

- Monogram search:
```bash
python quick_check_parser.py --pattern "[^\s]+[ae]"
```
- Bigram search:
```bash
python quick_check_parser.py --pattern "[^\s]+[ae] is"
```

## Known limitations
- Bigram search results are not yet saved as a UTF-8 text file.
- The tool currently processes only a single input file at a time.

## Next tasks
- Extend the module to support processing multiple input files at once. 
- Add an optional `comment` field to the `Token` objects so that the researcher can keep track of the intended purpose of a given regex pattern.
- Implement `maybe_save_hits` support for bigram search results. 
        
# 2025-12-18

## What I did today 
- Implemented a batch function for regex searches 
- Implemented UTF-8 file output support for bigram search results
- Added UTF-16 (with UTF-8 fallback) support for input text files by modifying the file-opening logic in `parser.py`.

## What to do next 
- Needs to improve the file-saving function to support UTF-16 output. 
- Implement a full CLI interface (beyond `quick_check_parser.py`)
- Reorganize argument handling and search-mode selection logic.
- Unify monogram and bigram search APIs to improve usability (schematically: monogram functions + bigram functions -> unified functions)

# 2025-12-19

## What I did today
- Started migrating `quick_check_parser.py` into the package as `cli.py`.
- Added a minimal CLI scaffold using `argparse` (`build_parser`) and a typed argument container (`CLIArgs`).
- Kept the existing search + report pipeline (batch accumulation and save-at-end behavior)
- Added a contemporary Korean charcters normalization function to combine Hangul characters properly.

## What to do next
- Finish wiring `build_parser()` into `main()` and remove the legacy `parse_args()` path.
- Clean up migration leftovers (typos, missing imports, unused preview/interactive code).
- Add a package entry point (`__main__.py`) for `python -m midkrregextool`.

# 2025-12-22

## What I did today
- Completed the migration from the helper script (`quick_check_parser.py`) to a full package-level CLI (`cli.py`).
- Finalized the CLI execution pipeline.
        - argument parsing via `argparse`
        - validation and normalization in `parse_cli_args`
        - batch-capable execution logic in `run`
- Added support for running the tool on the **working directory** when no `--path` argument is provided. 
- Enforced `--pattern` as a required argument with a clear error message.
- Verified that the tool runs correctly via the package entry point (`python -m midkrregextool`)
- Confirmed stable behavior for:
        - directory-based batch searches,
        - monogram and bigram regex patterns,
        - interactive saving of aggregated search results.

## Decisions made
- Argument validation (e.g., missing `--pattern`, default path resolution) is handled exclusively in `parse_cli_args`, keeping `run` free of input validation logic.
- When a directory is provided (explicitly or via working directory fallback), search results are accumulated and saved once at the end.
- the CLI now assumes that a valid regex pattern is always provided; graceful handling of missing patterns is treated as a CLI-level error, not a runtime condition.

## Next tasks
- Prepare the package for public installation via `pip`:
        - finalize `pyproject.toml`,
        - add console entry points if needed.
- Revise and expand `README.md` with:
        - installation instructions,
        - CLI usage examples,
        - sample outputs.

# 2025-12-23

## What I did today
- Added a minimal `pyproject.toml` to support standard Python packaging.
- Enabled editable installation (`pip install -e .`) for `MidKrRegexTool`.
- Confirmed that `python -m midkrregextool` works independently of CWD.
- Registered a console script entry point (`midkrregextool`).
- Finalized the `src/`-layout-compatible packaging configuration.

## Notes
- This change removes the previous reliance on `PYTHONPATH` / CWD-dependent execution.
- The project is now ready for pip-based usage and future PyPI distribution.

# 2026-01-05    
*(work carried out roughly between 2025-12-24 and 2026-01-05, committed on 2026-01-05)*

## Work summary

- Introduced an initial **morphological tagging layer** (`tagger.py`) on top of the existing
    parser → Yale conversion pipeline.
- Extended the `Token` model with a `tagged_form` field to store morphologically annotated output.
- Implemented a **suffix-based lemma/inflection split** over Yale-romanized forms, designed as a
    preprocessing step prior to regex-based search.
- Added support for **externalized suffix management**:
    - inflectional suffixes are now loaded from a separate text file (`infl_suffixes.txt`),
        rather than being hard-coded.
- Implemented a **corpus-driven suffix discovery mechanism**:
    - suffix candidates are collected from tokens where inflectional parsing fails,
    - candidate suffixes are aggregated across all input files using a global `Counter`,
    - final proposals are generated once at the end of batch processing.
- Integrated the suffix discovery pipeline into the CLI execution flow,
    while keeping it clearly separated from the core search functionality.

## Design notes

- The suffix discovery logic is intentionally **non-destructive**:
    automatically proposed suffixes are *not* added to the active suffix list,
    but are instead intended for manual review and incremental refinement.
- Inflectional parsing currently relies on suffix matching heuristics;
    this is recognized as an intentionally incomplete baseline to be improved
    with lemma-aware and score-based decision rules in later iterations.

## Timeline / status

- This work spans several incremental development sessions following the
    stabilization of the package-level CLI (post-2025-12-23).
- All changes related to the tagging layer and suffix proposal mechanism
    are committed together in this update on **2026-01-05**.

## Next tasks

- Refine the inflectional parser to reduce false positives:
    - move from greedy suffix matching to candidate-based scoring,
    - incorporate lemma-level heuristics and/or lemma whitelists.
- Improve filtering of automatically proposed suffixes
    (e.g., minimum lemma quality, script boundaries, noise reduction).
- Decide how tagged forms should interact with downstream regex search
    (search over raw Yale vs. tagged representations).

    # 2026-01-06

## What I did today
- Introduced a lemma whitelist mechanism to guide morphological analysis.
- Added `lemma_whitelist.txt` and implemented loading known lemmas as a `set`.
- Added support for consulting a lemma whitelist during tagging.
- Extended the analyzer to support han-aware lemma–inflection splits
    (e.g. Chinese character + verbalizer patterns).
- Refined lemma candidate collection by separating exploratory tools
    (lemma/suffix proposal) from the main tagging logic.
- Integrated lemma seed collection into the CLI as a debug-only workflow.

## Design decisions
- Lemma whitelist is introduced as an explicit external resource
    but its matching strategy is still under active development.
- Lemma/suffix proposal mechanisms are kept inspectable and non-automatic.
- Core tagging logic and exploratory diagnostics are explicitly separated.

## Notes
- Some whitelist-based matching strategies were explored and temporarily
    commented out during development; only the stable structure is recorded here.

# 2026-01-07

## What I did today
- Refactored `analyze_yale()` to make the decision order explicit (whitelist → han-aware rules → inflection suffix rules → fallback).
- Removed unintended `/INFL` tagging when the lemma exactly matches the input.
- Replaced unordered set-based lemma iteration with a length-sorted list to ensure deterministic and stable whitelist matching.
- As a result, improved both correctness and runtime stability of the tagging process.

## Notes
- Set the corpus directory path as an environment variable using `setx`, allowing access via `%midkr15c%` in `cmd`.

# 2026-01-08

## What I did today
- Tested the program with practical purposes.
- Came up with some additional features (described below)

# 2026-01-13

## What I did today
- Enabled multiple searches without restarting the program, using a `while True` loop with an Enter / `q` control flow.
- Implemented searching within existing search results by filtering the hit list from the previous search, supporting both monogram and bigram hits. 

## Next step
- Improve monogram search to correctly respect word-final boundaries.
- Add a context display option (`--displaycontext`) to show surrounding tokens of matched items. 
- Rename the `--comment` argument to `--purpose`, and allow adding an optional free-form comment when saving results.


# 2026-01-14

## What I did today
- Implement `--encoding` argument to support files with non-UTF-16 encodings.

# 2026-01-19

## What I did today
- Implemented XML parsing support and integrated it into the existing parsing pipeline.

## Next task
- Improve monogram search to correctly respect word-final boundaries.
- Add a context display option (`--displaycontext`) to show surrounding tokens of matched items. 
- Rename the `--comment` argument to `--purpose`, and allow adding an optional free-form comment when saving results.

# 2026-01-22

## What I did today
- Added a context display option (`--displaycontext`) to show the sentence-level context containing matched items.
    - When `--displaycontext` is enabled, the context is displayed with the matched token highlighted using brackets (`<<...>>`).
    - Context highlighting is implemented based on token indices, so that only the actual hit token is highlighted even when the same string appears multiple times.
- Added a period selection option (`--period`) as a date filter for corpus files.
    - XML files are filtered by extracting year information from `<date>` tags and converting it to centuries. 
    - Currently, searching over more than one century is not implemented.
- Rename the `--comment` argument to `--purpose`, allowing an optional free-form description to be attached when saving results.

# 2026-01-23

## What I did today
- Reassigned the `token_index` to be scoped to the part-level loop rather than the line-level loop in `parse_file` (`parser.py`) to ensure correct context display for matched items in TXT files.
- Updated the saving workflow so that results can be saved without terminating the search session.
- Added support for optional notes/comments for each search round.

# 2026-01-24

## What I did today
- **Started developing an automatic tagging function**
    - Initiated `feature/label-mode` branch

# 2026-01-25

## What I did today
- Introduced an interactive training pipeline for manual morphological annotation.
    - Implemented a `train()` function that presents candidate analyses per token and records gold selections in a JSONL file.
    - Training data are now saved separately by period (e.g., `training_15c.jsonl`) to prevent cross-period contamination.
- Refactored CLI logic to support training-mode interaction across multiple search rounds.
    - Period filtering is enforced in training mode and can be updated between rounds.
    - Tokens from all target files are aggregated before training to support batch annotation.
- Standardized period handling by normalizing user input to integer centuries internally and tagging outputs with a canonical `{period}c` format.
- Added scaffolding for a rule-based candidate generation framework.
    - `candidate_generator()` is currently a placeholder and will be extended to generate LEM/INFL split candidates based on suffix rules.

## Notes
- At this stage, lemma lists are intentionally not used in candidate generation to prioritize recall.
- Lemma-based filtering or weighting will be introduced in a later iteration once INFL segmentation is stabilized.

# 2026-01-26

## What I did today
- Improved `parse_xml_file` to detect the volume information in a given file and incorporate it into `doc_name`.

# 2026-01-27

## What I did today
- Included the published year of a given source to `source_id` for XML files.
- Implemented an interactive training pipeline for morphological tagging.
    - Added a `train()` routine that presents candidate analyses and records gold labels.
    - Introduced period-specific training data files (e.g. `training_15c.jsonl`).
- Initiated `candidate_generator()` and connected it to the training loop.
- Added support for reusing previously trained data:
    - Loaded gold analyses from existing training files.
    - Extended candidate rules with learned INFL suffixes.
- Created a dedicated `data/training` under the root repo to manage training corpora.
- Randomized the order of tokens during training to avoid biased data accumulation.
- Implemented a training-only mode when a `--pattern` argument is not provided. 
- Refactored the CLI control flow to separate search logic from the main dispatcher.
    - Added `run_search()` and moved the interactive search loop into it.
    - Simplified `run()` to act as a lightweight mode dispatcher (`run_train` vs. `run_search`).
- Fixed boolean flag parsing for training mode by switching `--training-mode` to `action="store_true"`.
- Added a `build_rules()` helper to construct tagging rules by merging base INFL suffixes with learned suffixes from training data (when `--training-data` and `--period` are provided).
- Tightened CLI validation so that `--pattern` is required unless `--training-mode` is enabled.
- Expanded `collect_input_files()` to include `.txt` files even when no period filter is given, while keeping XML-only period filtering based on `<date>` metadata.

# 2026-01-31

## What I did today
- Implemented `--sort` argument to control the ordering of input files.
- Added support for period-based sorting (`--sort published_year`) for XML files using metadata dates.

# 2026-02-01

## What I did today
- Added a dedicated candidate-mining mode to the CLI
    - Introduced `--candidate-mining {lemma, suffix}` as a first-class execution mode.
    - Implemented `run_candidate_mining()` as a top-level CLI workflow, replacing the former debug-only logic.
    - Candidate-mining now runs independently from search and training.
- Reorganized CLI execution logic around three explicit modes
    - Search mode: requires `--pattern`
    - Training mode: allows running without `--pattern`
    - Candidate-mining mode: allows running without `--pattern` (with `pattern` optionally reused as a suffix anchor).
    - Updated `parse_cli_args()` accordingly so that `--pattern` is required *only* in search mode.
- Removed legacy debug scaffolding and consolidated it into a reusable workflow
- Stabilized the candidate-mining execution path
- Extablished a clear roadmap for further refactoring

# 2026-02-05

## Summary
Implemented morph-aware search infrastructure on top of the existing coarse (LEM/INFL) tagger, and improved training/search usability.

## Training mode
- Extended training data format to optionally store morph-level analyses (`gold_morph`) alongside coarse `gold`.
- Allowed manual input of full morph strings (e.g. `si/HON-li/FUT-le/IPFV-la/DECL`) in training mode.
- Normalized morph-level input to coarse `gold` + `gold_morph` at save time.
- Ensured training mode can be restricted to tokens matching a regex pattern via `--pattern`.

## Tagging
- Tokens are always assigned a coarse `tagged_form`.
- If morph analyses exist in training data, corresponding tokens are enriched with:
    - `token.morph_str` (full morph string)
    - `token.morphs` (parsed list of `(form, tag)` pairs)

## Search
- Search now prefers `token.morph_str` when available, falling back to `tagged_form`.
- Added `matched_part` attribute to tokens to store the exact regex match.
- Search results display matched substrings explicitly.

## Reporting
- Search output now includes:
    - `[TAGGED-FORM]`
    - `[MORPH-STR]` (when available)
    - `[MATCHED-PART]`
    - `[CONTEXT]`

## Notes
- No attempt was made to auto-generate morph candidates during training yet.
- Current changes focus on infrastructure and correctness, not coverage.

# 2026-02-08

## What I did today
- Implemented a bigram training function.

## What to do next
- Support an interactive "active training" entry mode for adding gold annotations from the CLI.

# 2026-02-12

## What I did today
- Rename attributes in the `Token` class:
    - `tagged_form` -> `coarse_form`
    - `morph_str` -> `tagged_form`
- Add a `token-repr` argument to allow the user to select the token representation used in both search and training modes.    
    - If `token-repr` is not provided, "yale" is used as the default for training mode and "tagged_form" for search mode.

# 2026-02-23

## What I did today
- Temporarily disabled the `candidate-mining` module to simplify the pipeline.
- Separated training logic into a new `training.py`, simplifying `tagger.py` and clarifying module responsibilities.
- Reduced false positives and false negatives in stem-suffix boundary detection.
    - Boundary evaluation is now performed **only when both the lemma and the suffix are attested** in the recorded lexicon and training files.
- Incorporated POS information provided during training into the existing lemma inventory to improve tagging accuracy. 
- Enabled optional POS output during search/training.
- Identified a limitation:
    - Negative prefixes are recorded separately in the training file, but prefix information is not currently reflected in tagging. -> Temporarily solved by an ad hoc solution.
    - Possible optimal solution: introduce a small, controlled prefix list and handle prefix annotation explicitly.

# 2026-02-24

## What I did today
- Renamed `displaycontext` -> `display-context` and converted it into a boolean flag for cleaner CLI behavior.
- Introduced an empty `rest_set()` fallback for cases where `--training-data` is not provided.
- Restructured the `lexicon` dictionary to support prefix annotation.
    - Legacy structure: {"mwotho":"V", "kwoksik":"N", ...}
    - Updated structure: {"mwotho":"mwot/NEG/PREFIX-ho/V", "kwoksik":"kwoksik/N"}
- Integrated jsonl training file lookup into `candidate_generator`.
    - Added `load_lemma_lexicon` support inside `candidate_generator`
- Enabled full training-from-scratch workflow.
- Refined `parse_gold_morph_to_coarse` function to correctly render coarse forms. 

## Detected issues
- The current lemma whitelist does not properly handle tokens with prefixes.
    - Temporary workaround: remove such tokens from the whitelist and delegate handling to the jsonl-based training lexicon. 
- Need a more efficient strategy for predicates with Sino-Korean (Chinese) roots.

# 2026-02-26

## Detected issue
- Classical Chinese segments (e.g., <sent type="main" lang="chi" page="04b" n="5">孟子ᅵ 對曰</sent>) do not need to be included in default search or training.
    - These texts are minimally annotated and irrelevant to the core Middle Korean analysis.
    - Example: <sent type="main" lang="chi" page="04b" n="5">孟子ᅵ 對曰</sent>

# 2026-02-27

## What I did today
- Excluded minimally annotated classical Chinese (`lang="chi"`) segments from search and training **by default**. 
    - Users must explicitly pass `--include-ch` to include such texts.    
    - Updated `attach_yale` in `yale.py`:
        - Tokens with `lang="chi"` are filtered out unless `--include-ch` argument is provided.
- Forced context display in training mode to ensure full visibility during training diagnostics.

# 2026-03-09

## What I did today
- Removed `gold` and `coarse_form` attributes entirely from the pipeline.
- Implemented candidate generation based on learned suffix decompositions (`infl_decomp`) and the lemma lexicon, enabling automatic suggestions of `gold_morph` candidates during training.
- Refactored training data loading so that suffix decompositions are derived directly from the current period-specific training file.
- Implemented an analysis coverage display in training mode.
- Improved training UI when tagging tokens containing Sino-Korean characters.
- Introduced context-sensitive tagging support for auxiliary verbs (based on preceding verb + -a/e form).

# 2026-03-11

## What I did today
- Supported searching phonologically reduced form, if relevant underlying forms are trained by the user. 

# 2026-03-26

# 2026-03-25 (committed on 2026-03-26)

## What I did today
- Introduced split-point based search in `training_priority()` to eliminate full lexicon/rest scans.
- Removed redundant training data loading in `run_train()` (reused `rest_set` instead of reloading).
- Added timing instrumentation to training pipeline:
    - file collection
    - parsing + Yale attachment
    - tagging
    - target selection
    - sorting
    - training loop
- Implemented candidate caching in `train()`:
    - cache key based on `(yale, aux_context)`
    - avoided repeated calls to `candidate_generator()` for identical inputs
- Built a minimal test script (`test_candidate_generator.py`) to verify candidate equivalence before/after refactoring.

## Performance note
- Current bottleneck is `tag_tokens`, taking approximately **2 minutes 30 seconds** during training.

## Why this matters
- Eliminates major sources of repeated computation in training mode.
- Establishs measurement points to identify real bottlenecks.
- Ensures all optimizations preserve original candidate generation behavior.

## Notes
- No linguistic behavior was changed.
- All optimizations are strictly structural (performance-oriented).

# 2026-03-28

## What I did today
- Fixed an issue where tokens not present in the lexicon were incorrectly tagged as /LEM.
	- Debugging strategy:
		- Inspected all outputs returned by `analyze_yale`.

	- Issue 1: Misanalysis of Sino-Korean tokens containing Roman letters
		- Some tokens containing Hanja + Roman letters were incorrectly analyzed as /N.CH/LEM.

		- Cause:
			- These tokens should have been matched by `m2`, but some failed to match. 
			- `m2` was intended to match C+N+.
			- Tokens not matched by `m1` or `m2` fall back to "/N.CH/LEM".
		- Problem:
			- Some Chinese characters in the corpus are not covered by the predefined Hanja filter.
			- -> These tokens failed to match `m2`.
			- -> These tokens fall back to "/N.CH/LEM".
		
	- Fix:
		- Observed that all intended `m2` targets end with Roman letters.
		- Updated filtering condition:
			- `^(.+?)([\.A-Za-z]+)$`
		- This captures all tokens ending in Roman letters as `m2`.

	- Result:
		- Only pure Hanja tokens (no Roman letters) fall back to elsewhere. 
		- Visual inspection suggests expected behavior is carried on. 

- Issue 2: Incorrect fallback behavior
	- Cause:
		- Likely inherited from legacy code
	- Fix:
		- Removed the problematic final fallback logic from `analyze_yale()`
		- Verified outputs under the current pipeline assumptions.

- Excluded tokens with `type="dharani"` from both training and search targets. 
- Refined fallback behavior for unanalyzable tokens:

	- If neither stem nor suffix is analyzable:
		- Assign "NO-TAGGED-FORM" to `tagged_form`

	- If stem is analyzable but suffix is not found in `infl_decomp` with the given stem:
		- Preserve the output of `analyze_yale()` as being assgined to `tagged_form`

# 2026-03-29

## What I did today
- Expand look-up function for a more precise tagging function. 
	- Tokens now look up not only previous tokens but also following tokens (Test required)


# 2026-04-15

## What I did today
- Support `exclude_ch` mode to improve efficency
    - When `exclude_ch` mode is on, only tokens with Chinese characters are excluded from the further pipeline. 
- Support a tagged-corpus print function to overview morpheme-tagging performance.
    - To be developed further.

# 2026-04-21

## What I did today
- Improved monogram training mode to skip tokens that are already fully parseable from known data.
    - Added `has_known_parse()` in `training.py`:
        - Returns `True` if a token's Yale form can be split into a lexicon stem + a known `infl_decomp` suffix, or vice versa.
        - Checks only learned suffix decompositions (`infl_decomp`), not the base inflectional suffix rules — avoiding over-confident skips.
    - In the monogram training loop, tokens that pass `has_known_parse` are skipped before the candidate prompt is shown.
    - Bigram training loop is unchanged for now; criteria for skipping bigrams require further consideration.

## Design note
- The motivation: tokens like `듣ᄌᆞᄫᆞ시고` (tut/V + coWosikwo suffix) were surfacing as training candidates even though both components existed in the training data. The fix ensures that only genuinely ambiguous or unknown tokens reach the annotation prompt.
- Bigram skip criteria are deferred: the appropriate definition of a "known" bigram depends on what analytic constructions are worth training, which has not yet been decided.

# 2026-04-26

## What I did today
- Support specifying the document type via --document-type argument.
- Improve xml parsing function
    - There was a bug in which vernacular letter files were filtered from analysis in a wholesale way. 
    - The problem stemmed from `analyze_yale` function's Classical Chinese-filtering line where tokens without `lang` attribute are completely filtered out.    

# 2026-05-08

## What I did today
- Develop a function to print the list of corpus

# 2026-06-10

## What I did today
- Try to integrate the Universal Dependencies framework

# 2026-07-12

## 한 일

- 새 브랜치를 파기 전에 `universal-dependencies`의 working tree를 정리(커밋)해둠
- `tagger.py` 재점검: 지금은 토큰마다 후보 하나만 고르고 나머지는 버리는 구조.
    BiLSTM 기반 disambiguation을 적용하려면 이 구조부터 바꿔야 함
- 브랜치 로드맵 정리:
    - `tagger-candidates`(main에서 새로 분기) — `tagger.py`가 후보를 전부
        노출하도록 리팩토링
    - 완료되면 `main`에 merge
    - `universal-dependencies`는 그 뒤에 `main`을 merge해서 리팩토링 결과를 받아옴
    - `bilstm-disambiguation`(갱신된 `main`에서 새로 분기)에서 BiLSTM 작업 시작
    - 두 브랜치 모두 리팩토링된 `tagger.py` 위에 올라간 뒤에는 서로 독립적으로 진행
- `tagger-candidates` 브랜치 생성

- `infl_suffixes.txt`, `lemma_whitelist.txt` 재평가
    - 둘 다 손으로 되는대로 적어둔 불완전한 placeholder였지, 신뢰할 수 있는
        언어학적 참고자료가 아니었음. 특히 `infl_suffixes.txt`는 형태소 배열
        제약이 전혀 없는 원자 단위 목록이라, 이걸 그대로 쓰는 코드 경로는
        구조적으로 overgeneration에 취약함
    - 16~18세기 구간은 이미 파일 내용이 비어있는 상태로도 도구가 멀쩡히
        돌아간다는 걸 실증적으로 확인 — `rest_set`(training jsonl 기반)이
        이미 같은 역할을 더 나은 형태로 대신하고 있었기 때문
    - 결정: 두 파일 다 삭제. 이건 코드만 봐서 판단할 수 있는 게 아니라,
        코퍼스에 대한 도메인 지식에 기반한 내 판단

- 월~화 계획 (수요일 오전 이상아 교수님 미팅 전)
    - 월: `tagger-candidates` 리뷰 + `main` merge만. BiLSTM은 손대지 않음
    - 화: `bilstm-disambiguation` 브랜치, 최소 동작 baseline 한 번 — 목표는
        "정확도"가 아니라 "에러 없이 한 바퀴 도는 것". 뭐가 나오든 수요일
        미팅에 그대로 들고 가기

- Claude Code로 기계적 리팩토링 실행 (판단은 위에서 이미 끝났고, 이 커밋은
    그걸 코드에 반영한 것뿐 — atomic commit으로 분리)
    - `infl_suffixes`/`rules` 완전 제거. `infl_suffixes.txt` 삭제 이후
        `build_rules()`가 이미 무조건 `[]`를 반환하고 있어서, 그 아래 딸린
        파라미터와 분기(`analyze_yale()`의 `infl_suffixes` 관련 두 분기,
        `tag_tokens()`의 `rules` 파라미터, `candidate_generator()`의 fallback
        블록 3–4번)가 전부 죽은 코드였음
    - `rest_set`을 `infl_decomp`으로 통합. 둘 다 같은 training jsonl의
        `gold_morph` 필드에서 동일한 파싱 로직으로 만들어지고 있었음
        (`load_rest_surfaces_from_training()`이 `load_infl_decomp_from_training()`의
        키 생성 로직을 그대로 중복). `analyze_yale()`의 `suffix in rest_set`은
        `suffix in infl_decomp`과 동치라서(dict 멤버십 검사는 키만 봄) `rest_set`은
        중복이었음
    - `tag_tokens()`를 실제 15세기 training 데이터로 돌려보고
        `test_candidate_generator.py`로 검증 완료

# 2026-07-13

## 한 일

- [x] `analyze_yale()` 리팩토링
    - `tagger.py`의 `analyze_yale()` 함수가 이미 매치된 lemma가 있어도 더 짧은 lemma로 분석될 수 있는지 검토하도록 리팩토링. 
        - `analyze_yale()`의 아웃풋 시그니처를 str에서 list[str]으로 변경
        - `analyze_yale()`의 시작 지점에 candidates = []로 초기화
        - 이전에 매치된 어형을 return 시키던 라인을 모두 candidates.append...로 교체
    - 가능한 모든 분석을 `tag_tokens()`가 뽑아낼 수 있도록 리팩토링해야 함. 
- [x] 커맨드 라인 인자 개선
    - `--training-data` 인자 관련 사용성 개선: `--training-data` 인자가 주어지지 않으면 기본 디렉토리로 리디렉트하도록 개선함. 
    - `--display-context` 인자 삭제: 기본적으로 context를 보이도록 함. 
- [x] `tag_tokens()` 리팩토링
- [x] `Token` 모델 리팩토링

# 2026-07-14

## 한 일

- 현 상황 진단
	- PyTorch가 활용할 수 있는 `형태 분석형 후보 목록` -- `정답` 매치가 필요함. 
	- 현재 트레이닝 JSONL 파일에는 토큰의 gold 어형이 있지만 각 토큰의 앞 뒤 맥락이 주어져 있지 않다는 문제가 있어 이를 먼저 해결.
- 중요 결정 사항: 
	- **BiLSTM 모델링 목적으로는 기존 트레이닝 파일 폐기 및 트레이닝 방식 변경**
	- training.py 수정 필요
		- sent type에 따른 단위별 트레이닝 가능하게 할 것
		- 청크는 랜덤화하되 각 청크 안에서는 모든 토큰을 순차적으로 트레이닝하게 할 것
		- 트레이닝 스키마 확장

- 트레이닝 파이프 라인 개편 (CLAUDE 이용)
	- [x] training_15c.jsonl 레거시 파일로 유지
	- [x] cii.py: anno 청크 선택 로직 추가
		<span class="note">나중에 anno가 아닌 다른 sent type도 고려할 가능성??</span>
	- [x] training.py의 train() 수정
		- [x] 청크를 입력으로 받도록 변경
			- [x] 특정 청크를 --chunk-start 인자로 받도록 추가
		- [x] random.shuffle(tokens) 제거
		- [x] 트레이닝 파일 스키마에 `source_id`, `token_index` 필드 추가
	- [x] 중복 트레이닝 방지 기준 변경
		- if token.unicode_form in token_gold -> (source_id, token_index) 기준
	- [x] training_priority() 정렬 로직 처리

- 실제 태깅으로 toy 데이터 만들기
	- [x] 추천된 청크 --training-mode로 태깅

- BiLSTM 학습 데이터 변환
	- [x] 학습 예시 뽑아내기
	- [x] 문자를 숫자로 바꾸기
	- [x] PyTorch Dataset으로 포장

- 모델과 학습
	- [x] BiLSTM 모델 뼈대
	- [x] 학습 루프 작성: **이해는 일단 포기**
	- [x] 테스트

# 2026-07-15

## 미팅 결과 할 일 

- `training` 관련 용어 수정: `annotation`으로
- `annotation` 파이프라인 개선
	- segmentation과 annotation 분리
- 다음 미팅까지 BiLSTM 구현 목표
	- 컨택스트가 주어졌을 때 후보 각각의 존재 확률을 구하는 방식으로 최적형 판단하게 구현.

# 2026-07-17

## 오늘 한 일

- `annotation` (`training`) 모듈 개선
	- [x] `training` 관련 용어 모두 `annotation`으로 수정
		- CLAUDE CODE에 CLAUDE.md만 수정하라고 말하기.
	- [x] `annotation` 절차 세분화해서 편의성 증진
		- `annotation.py` 모듈의 `prompt_gold`에서 segmentation (if ans == "")
		- [x] `_segmentation()` 함수
		- [x] `_labeling()` 함수
- annotation 진행

- 나중 과제: 파일이 path로 주어질 때 period 등 필요한 정보 안 주어져도 바로 뽑아쓸 수 있게 구현 필요

# 2026-07-18

## 오늘 한 일

- [x] `annotation.py`의 `prompt_gold()` 사용성 개선
    - `_segmentation()`의 출력 `parsed_forms`의 원소가 한자로 시작하면 사용자 인터페이스에 미리 plausible gold를 제시.
        
        - 예: 

            > parsed_form == 巖
            >
            > Please label 巖 with an appropriate label: 巖/N.CH/LEM <- 기본 제시

    - 현재 비슷한 기능을 수행하는 부분이 `tagger.py`의 `analyze_yale`에 있으므로 `tagger.py`에 이 부분을 전담하는 함수 `label_han()`을 구현
        - `candidate_generator()`에도 비슷한 부분이 있어 정리 필요할 수 있음. 

# 2026-07-19

## 오늘 한 일

- 유저 편의성 증진
    - [x] 개별 파일이 `--path`로 들어오면 `--period` 인자가 주어지지 않아도 그냥 모든 모드를 실행시킬 수 있도록 함.    
        - `parse_cli()` 초단부에서 `--path`가 개별 파일인 것으로 확인되면 강제로 `--period` 인자를 주는 방식

- [x] `sent type`을 토큰 메타데이터로 받아올 수 있게 `model.py`의 `Token` 자료형j 확장
    - [x] 이미 훈련한 데이터에 `sent_type` = "anno" 따위의 데이터 추가할 것

- `annotation.py` 확장
    - gold에 `sent_type` 필드 추가
    - `anno` 뿐 아니라 모든 sent type을 할 수 있게.
        - [x] `build_anno_chunks()` 함수 이름을 `sent_type_selection()`으로 변경 
        - [x] `cli.py`의 `sent_type_selection()` 초단에 해당 코퍼스의 `sent type`이 무엇이 있는지 모두 보여주고 분석 원하는 sent type 선택하게 하기. 
        - [x] annotation에 포함할 `sent_type` 선택하는 유저 인터페이스 추가

# 2026-07-22
## 오늘 한 일
- `tagger.py`에 bilstm 이용한 추론 함수 `predict_best_candidate()` 구현
    - [x] 함수 파이프라인 구현
    - [x] tag_tokens()의 기존 candidate 선택 라인 대체
        - [x] tag_tokens()의 input에 다음을 추가
            - model: CandidateScorer | None = None,
            - vocab: dict[str, int] | None = None,
        - [x] tag_tokens()의 기존 candidate selection line은 fallback으로 남겨 둠. 

# 2026-07-23

## 오늘 한 일

- gold file 관련
    - [x] gold file의 tagged_form이 모두 surface form에 기반하도록 업데이트
        - 괄호 포함하는 토큰 검색해서 수정
    - 현재 모델 트레이닝 시 context 정보가 직접적으로 들어가고 있지 않다는 문제가 있음. 
        - 앞 뒤 sent chunk를 gold에 정보로 넣어 이후 트레이닝 시 context가 필요하면 바로 활용할 수 있도록 확장
        - 지금까지 annotation한 토큰에 context 정보 넣을 수 있도록 확장 필요함.

            1. [x] annotate.py의 annotate()에서 저장 코드에 다음 필드를 추가.
                - "context": token.context
                - "prev_context": prev_context
                - "next_context": next_context

            2. [x] prev_context와 next_context 할당
                - 다음 정보를 기반으로 처리:
                    - 현재 token_index
                    - 현재 sent_type
                - 이전 컨텍스트와 다음 컨텍스트는 모두 **sent_type**이 같은 것 가운데
                    **source_id**가 가장 가까운 것을 가져온다 (중간에 다른 sent_type이
                    끼어 있어도 건너뛰고, 같은 sent_type 안에서만 가장 가까운 이웃을 찾음).
                - 구현 방식:
                    - [x] 토큰에 태깅된 직후, sent_type별로 (그 sent_type에 속한 토큰만
                                필터링된) source_id:token.context 사전을 담은
                                context_by_sent_type 생성
                    - [x] sent_type이 바뀔 때만 context_by_source_id / context_idx를
                                새로 계산하고, 그 외에는 직전에 계산해둔 것을 재사용
                                (재계산 여부와 무관하게, 매 토큰은 항상 처리된다)
                    - [x] current_context_idx = context_idx.index(token.source_id)로
                                현재 위치 확인
                    - [x] prev_context, next_context는 서로 독립적으로 판단 —
                                맨 처음 위치면 prev_context = None, 맨 마지막 위치면
                                next_context = None, 그 외에는 각각
                                context_idx[current_context_idx - 1] /
                                context_idx[current_context_idx + 1]로 조회
                    - [x] main과 anno 모두 동일한 방식(sent_type별 사전 + source_id 순서
                                색인)으로 처리
                    - [ ] lang까지 같이 걸러서 그룹 짓는 것은 아직 미반영 —
                                지금은 sent_type만으로 그룹화 (다음 단계 과제)

            3. [x] 지금까지 한 annotation 파일에 context 정보(context/prev_context/
                        next_context)를 소급 추가 -> Claude AI 활용

            4. [x] anno의 prev/next_context가 실제로는 인접하지 않은 경우까지
                        연결되는 버그 수정
                - 문제: sent_type별로 필터링된 source_id 목록에서만 이웃을 찾다 보니,
                    두 anno 문장 사이에 main 문장이 끼어 있어도(즉, 실제 원문 순서상
                    서로 떨어져 있어도) "같은 sent_type 안에서 가장 가까운 이웃"으로
                    잘못 연결되고 있었음.
                - 수정: sent_type == "anno"인 토큰에 한해서는, 전체 문서 순서
                    (sent_type 무관, cli.py의 sent_type_by_source_id)상 바로 이전/다음
                    source_id를 확인하고, 그 source_id도 sent_type == "anno"일 때만
                    prev_context/next_context로 사용. main은 기존 방식 그대로 유지.
                - annotation_15c.jsonl의 기존 anno 항목(659개 중 655개)도 corpus
                    원문(D:\Corpus\NIKL 소재 XML)을 다시 파싱해 소급 수정.

            4. [x] sent_type = "anno"일 경우 인접한 chunk만을 context로 참조하게 리팩토링.

# 2026-07-24

## 오늘 한 일

## 오늘 할 일
- BiLSTM 모듈 개선
    - [x] bilstm.py > build_annotated_examples() > annotated_example 확장
        - 목표: annotated_example에 prev_context, next_context를 추가
            - 선결 과제: prev_context와 next_context를 bilstm.py에서 참조할 수 있는 방안 마련
                - 지금은 prev_context와 next_context가 annotation.py > annotate()에서 할당되어 골드로 들어가기 때문에 bilstm 파이프라인에서 이를 직접 참조할 수 없음. 
                - 해결 방안:
                    - [x] annotate.py > annotate()에서 prev_context와 next_context 및 current_context를 만드는 로직을 build_adjacent_contexts()로 함수화. 
                        - 이 함수는 다음 입력을 필요로 함.
                            - tokens
                            - sent_type_by_source_id
                            - context_by_source_id
                        - 출력은 모든 토큰 각각의 source_id를 키로 하여 (sent_type, prev_context, current_context, next_context)를 값으로 하는 dictionary
                        - 맨 끝단에서 다른 출전에서 나온 것들끼리 context로 잡는 것을 막을 수 있도록 guard clause 넣어줄 것. 
                    - [x] source_id 만을 입력으로 받는 래퍼 함수 get_adjacent_context()도 함수화.
                    - [x] cli.py에 맞추어 리팩토링
                    - [x] sent_type_selection()을 prompt_sent_types()와 filter_chunks_by_sent_type()으로 분리. 

# 2026-07-27

## 오늘 한 일
- BiLSTM 모듈 개선
    - [x] 자소가 아닌 형태소 단위로 토큰화해서 encode할 수 있도록 refactoring
        - 실제 나오는 vocab 확인할 것
        - [x] build_morph_vocab() 구현
    - 기반하는 모델을 선택하도록 하는 model_parameter 도입
        - [x] 자소 단위(접두사 c_)와 형태소 단위(접두사 m_)로 각각 학습
        - [x] 자소 단위 모델을 쓸지 형태소 기반 모델을 쓸지 결정하도록 하는 인자 model_parameter 도입.
            - tagger.py > tag_tokens() > predict_best_candidate() > encode_string() 파이프라인에서 encode_string()이 model_parameter()를 필요로 함.
                - [x] cli.py에서 tag_tokens()에 model_parameter가 전달되어야 함.    
                - [x] predict_best_candidate()과 encode_string()에 model_parameter 인자 추가
                - encode_string()이 받는 vocab을 m_vocab으로 할지 c_vocab으로 할지 정해주는 분기
                    - [x] load_bilstm_artifacts()에 model_parameter 분기

- xml 파일 처리시 연도 처리 기능 개선
    - xml에서 읽은 원시 연도 데이터 raw_published_year에서 노이즈를 제거하는 cli.py > trimming_date() 구현하고 collect_input_files()에 적용
    - run_corpus_list() 구현 시 출판 세기 정보가 아예 없는 것들 제외하고는 모두 출판 세기 정보를 뽑아 정렬 가능해짐. 
        - 언간처럼 연대가 여러 세기에 걸치는 자료형은 아직 완전하게 처리하지 못 함.

- 언간(letter) XML의 letter 단위 처리 구현 (Claude Code 활용, 위에서 남긴 "언간처럼 연대가 여러 세기에 걸치는 자료형" 문제 해결)
    - `parser.py`
        - [x] `LetterInfo` dataclass와 `get_info_from_letters()` 추가
            - `<letter>`의 attribute / 내부 element(`<writer>`, `<addressee>`, `<year>`, `<date>`) / 같은 부모 아래 형제 element, 세 가지 구조 모두에서 sender/receiver/year를 우선순위대로 정규화
            - 형제 metadata는 인접한 다른 `<letter>`로 경계지어진 구간 안에서만 탐색(`_get_corresponding_sibling_text()`)해 무관한 다른 letter의 정보가 섞이지 않도록 함
        - [x] `trimming_date()`, `convert_to_century()`를 `cli.py`에서 `parser.py`로 이동
            - `get_info_from_letters()`가 이 둘을 필요로 하는데 `parser.py`가 `cli.py`를 import하면 순환 참조가 생기기 때문
            - `trimming_date()`의 반환 타입을 실제 동작(`"1400s"`, `"<UNK>"` 등 문자열도 반환)에 맞춰 `int | str | None`으로 수정
        - [x] `parse_file()` / `parse_xml_file()`에 `period` 인자 추가, `_parse_letter_xml()` 신설
            - letter가 있는 xml이면 letter 단위로 세기/연도 필터링·정렬 후 해당 letter의 `<sent>`만 Token화 (다른 세기 letter는 건드리지 않음)
            - 일반 xml은 기존 동작 그대로 유지
    - `cli.py`
        - [x] `collect_input_files()`: letter xml이면 파일 안에 요청한 세기의 letter가 하나라도 있으면 그 파일을 포함하도록 변경, `sorting_key` 타입을 실제 저장값(tuple)에 맞게 수정
        - [x] `run_annotation()` / `run_search()` / `run_print_corpus()` / `collect_available_sent_types()`가 `parse_file()`에 `period`를 넘기도록 수정
        - [x] `run_corpus_list()`: letter 하나당 한 행을 출력하도록 변경 (같은 파일 안에 다른 세기 letter가 섞여 있으면 행이 나뉨), 일반/언간 공통 헤더로 통일(Author/Sender/Receiver 컬럼 추가), `--sort published_year`가 행 단위로도 적용되도록 수정
    - [x] `tests/test_letter_parsing.py` 신규 작성 (13개 테스트, 전부 통과): attribute / writer-attribute / 내부요소 / date-fallback / 형제요소 / 세기혼재 파일 / period 필터링 / corpus-list 다중 행 / 정수·문자열 혼합 연도 정렬 / 연도 누락 / 일반 xml 회귀

# 2026-07-29

"자소 기반 모델 vs 형태소 기반 모델" 성능 비교 기능을 설계하는 과정에서, 비교의 대상이 두 가지로 나뉠 수 있다는 걸 확인함:

    - 병렬적 비교 (오늘 실제로 필요했던 것): 같은 시점에 c_model과 m_model 중 뭐가 더 잘 맞히는가
    - 통시적 비교 (앞으로 필요할 것): annotation을 계속 추가하면서 같은 모델이 시간이 지나 개선되고 있는가

이 둘을 분명히 구분하고, 오늘 필요한 건 병렬적 비교라는 점을 확정함.

최종 결정한 범위 (병렬 비교):

1. build_annotated_examples() 결과를 train/test로 1회 분리 (학습에 쓴 데이터로 채점하면 정확도가 부풀려지므로 필수 — 이 원칙은 병렬/통시 비교 모두에 공통)
2. train으로 c_model, m_model 각각 학습
3. 동일한 test 리스트에 대해 evaluate_model()을 c_model / m_model / baseline(candidates[0]) 세 번 실행, correct/total 비교

해시 기반 고정 split과 로그 누적 방식은 통시적 비교 전용이므로 이번 범위에서는 제외. 다음 세션에서 evaluate_model() 구현부터 시작 예정.

## 오늘 할 일
- 자소 기반 모델(c_model)과 형태소 기반 모델(m_model) 병렬 비교 로직 구현
    - [x] test/train 데이터 나누는 함수 split_train_test()를 bilstm.py에 구현
    - [x] 모델 비교 함수 evaluate_model() (c_model / m_model / baseline 세 가지 비교)
        - [x] 순환 참조를 피하기 위해 predict_best_candidate()을 bilstm.py로 옮김
        - [ ] ~~cli.py에 관련 인터페이스 구축~~ -> 오늘은 run_bilstm_demo.py에서 임시로 검증.

1. split_train_test() 구현

토큰을 source_id 기준으로 나누어 같은 source_id에서 나온 토큰이 test 데이터와 train 데이터로 나뉘는 것을 방지.

# 2026-07-31 — BiLSTM 맥락(context) 정보 접목 아이디어 정리

## 목표 (한 줄 요약)
BiLSTM 모델에 맥락 정보를 추가하자.

## 오늘 실제로 한 것 (개념 정리만, 코드 구현은 없음)
문맥을 BiLSTM에 접목한다는 아이디어를, 아래 실제 문장으로 구체화함:

> 彌勒 위ᄒᆞ야 說法ᄒᆞ샤미 부텻 나히 셜흔아호비러시니

"나히"를 채점한다고 할 때:

- 앞 토큰("부텻")과 뒤 토큰("셜흔아호비러시니")의 정보를 문맥으로 함께 봄
- 문맥으로 줄 정보는 "부텻"의 골드 정답이 아니라, 규칙 기반이 짐작한 값(`tagged_candidates[0]`)으로 함 — annotation 골드는 학습 시점에만 존재하고, 실전에서 새 코퍼스를 태깅할 때는 "부텻"도 아직 정답을 모르는 상태이므로 학습/실전 조건을 일치시키기 위함
- "부텻" + "나히 후보" + "셜흔아호비러시니"를 하나로 이어붙여 모델에 넣되, 어디까지가 이웃 정보고 어디부터가 채점 대상인지 구분할 표시(`<SEP>`)가 필요함
- "나히"가 문장 맨 끝이라 뒤에 볼 토큰이 없는 경우는 `<EOS>`로 대신 채움

## 구현이 필요한 하위 항목 (설계만 됨, 코드 없음)
- [x] `tag_tokens()`를 2-pass로 분리 — "나히"를 채점하기 전에 "셜흔아호비러시니"의 `tagged_candidates`가 먼저 만들어져 있어야 함 (현재는 앞에서부터 한 바퀴만 돌며 그 자리에서 바로 채점까지 끝내버려서, 뒤 토큰 정보가 아직 없음)
- [x] `get_adjacent_words()` — 특정 토큰 기준 앞뒤 n개 토큰의 `tagged_candidates[0]`을 가져오는 함수. 문서 경계에서는 `<BOS>`/`<EOS>`로 채움
- [x] vocab(`build_char_vocab()`, `build_morph_vocab()`)에 `<SEP>`, `<BOS>`, `<EOS>` 예약 토큰 추가
- [x] `encode_candidate_with_context()` — "왼쪽 문맥 + `<SEP>` + 후보 + `<SEP>` + 오른쪽 문맥"을 하나의 시퀀스로 이어붙여 인코딩. 기존 `encode_string()`은 그대로 재사용
- [x] build_annotated_examples()에 문맥 반영
- [x] DisambiguationDataset.__getitem__ 수정
- [x] predict_best_candidate()에 문맥 인자 추가
- [ ] `evaluate_model()`로 문맥 추가 전/후 성능 비교

# 2026-09-19

* 발견한 문제점
    - 실제로 CAUS로 분석되면 안 되는 것이 CAUS로 분석되는 예 보임.

# 2026-10-26

## 작업자: 심재홍
- analyze_yale() refactoring

## 판단 기준

- 아직 코드에 반영하지 않은 분석이 안 나오는 것(예: `盛hi/V.CH/ADVZ/LEM`)은 미구현이므로 문제로 보지 않음.
- 문제로 보는 것은 아래 두 가지.
    - 후보가 입력 표면형 전체를 설명하지 못하고 일부를 버리는 경우
    - 불가능한 결합이나 환경의 후보가 제시되는 경우

## 디버깅 목록

| # | 토큰 | 현상 | 유형 |
|---|------|------|------|
| 1 | 굴근, 잇ᄂᆞᆫ | 굴근은 `kwulk/A/LEM-un/ADN.NFUT`인데 용언 뒤에 불필요한 `/TOP`이 붙음. 잇ᄂᆞᆫ도 같은 유형이나 실제 후보 문자열은 미기록 | 오염 |
| 2 | (명사 전반) | 명사 뒤에 `/ADN.NFUT`가 붙은 후보가 생성됨. 구체적 토큰 미정 | 오염 |
| 3 | 降服ᄒᆞ려뇨 | 수동 분절 `降服ho / ly / e / nywo`에서 후보가 `降服/N.CH/LEM`으로만 제시됨. 입력 뒷부분을 설명하지 못한 채 제시되는지 확인 필요 | 입력 일부 소실 여부 확인 필요 |
| 4 | nawos | 정답 `na/PRON.1SG/LEM-wos/EMPH` 대신 `na/V/LEM-wos/EMPH`가 제시됨. 정답이 후보에 없는지, 있는데 순위가 밀린 것인지 미확인 | 오염 + 정답 누락 또는 순위 문제 |
| 5 | 恭敬hwon | `恭敬hwo/V.CH/LEM-n/ADN.NFUT`로 제시되는데, 정답은 `恭敬hwo/V.CH/WO/LEM-n/ADN.NFUT`로 `WO`가 빠짐 | 표지 누락 |
| 6 | 네 (ney) | 골드에 있는 `ney/PRON.2SG.GEN/LEM`이 후보에 없고 `ney/NUM/LEM`, `ne/PRON.2SG/LEM-y/NOM`만 나옴 | 정답 후보 누락 |
| 7 | 가, 나 | `ka/V/CONN/LEM`, `na/V/CONN/LEM` 대신 `ka/V/LEM`, `na/V/LEM`만 제시됨. 두 후보가 공존해야 하는지는 확인 필요 | 표지 누락 |
| 8 | 몯 (단독) | `mwot/NEG/LEM`이 없고, 불가능한 `mwot/V/LEM`(용언 어간 단독)만 제시됨 | 정답 누락 + 오염 |
| 9 | 盛히 (`盛hi`) | `hi`를 버린 `盛/N.CH/LEM`이 제시됨. 입력 일부가 소실된 후보 | 오염(입력 일부 소실) |
| 10 | 아라 | `a/V/LEM-la/DECL`이 제시됨. 골드에 `a/V/LEM`과 `al/V/LEM`, `ta/V/LEM`과 `la/V/LEM`이 모두 등재되어 있는데, `la`는 계사 뒤에서만 나타나므로 잘못된 분석 | 오염(이형태 분포 조건 미반영) |

## 유형별 정리

- **오염(불가능한 결합)**: 1, 2, 4, 10
- **오염(입력 일부 소실)**: 9, 그리고 3번 확인 결과에 따라 3
- **정답 후보 누락**: 4(가능성), 6, 8
- **표지 누락**: 5, 7

## 미결정 사항

- **용언 어간 단독 후보를 규칙으로 막을지, 확률 모델(BiLSTM)에 맡길지** (8번에서 제기)
    - 용언은 어간만으로 실현되지 않으므로 8번의 `mwot/V/LEM`은 단독 토큰에서 성립할 수 없음.
    - 결정은 내리지 않음.
    - 1, 2, 4, 10번의 "결합·환경 제약을 어디서 적용할 것인가"와 같은 질문인지는 아직 묶지 않았음.

## 확인 필요 항목

- 1번: 잇ᄂᆞᆫ의 실제 후보 문자열
- 2번: 명사 + `/ADN.NFUT` 사례의 구체적 토큰
- 3번: 降服ᄒᆞ려뇨가 실제로 내놓는 후보 전체
- 4번: 정답 `na/PRON.1SG/LEM-wos/EMPH`가 후보에 있는지 여부와 순위
- 7번: `CONN` 없는 후보와 `CONN` 포함 후보가 공존해야 하는지

## 메모 (가설, 미검증)

- 3번과 9번은 한자 + `ho`/`hi` 형태에서 같은 패턴일 가능성이 있음.
- 5번과 7번은 어간 뒤 보조 표지(`WO`, `CONN`)가 빠진다는 공통점이 있음.
- `tagged_candidates[0]`에 오염 후보가 오면 BiLSTM 이웃 문맥의 잡음 원인이 될 수 있어, 정확도 하락 조사와 연결될 가능성이 있음.

# 2026-10-27

## 디버그해야 할 부분 파악
- [x] `candidate_generator` 실행 시 불가능한 조합이 추천되는 문제
    - [x] /V 뒤에 /TOP이 추가되는 문제 (`na/V/LEM-non/TOP`, `tut/V/LEM-coW/HON.OBJ-a/EMPH-n/ADN.NFUT-mal/N-on/TOP` 등): gold 파일에 annotation 실수가 있었음. gold 수정 완료
        - [x] 잇ᄂᆞᆫ 포함 `V`/`A` 뒤 `/TOP` 잔여 없음 확인
    - [x] /N 뒤에 /ADN이 추가되는 문제 (`nom/N/LEM-i/COP-n/ADN.NFUT` 계열): `CATEGORY_CHANGERS`에 `"COP": "COP"` 추가 (코드 반영 확인 완료)
        - [x] `N` 뒤 `/ADN` 잔여 없음 확인
    - 앞으로 다른 전성어미 부류가 발견되면 추가하면 됨.

## Candidate generator 개선

- [x] `tagger.py/analyze_yale()` 개선
    - [x] 단어가 형성되는 과정에서 형태소의 분절음이 삭제되는 경우를 더 이상 고려하지 않으므로 관련 처리 코드 삭제

# 2026-11-04

## Candidate generator 개선

- 새로 발견한 문제:
    - 이 모든 문제는 `annotation.py/candidate_generator`를 수정해야 함.

    - [x] `내니`에 대해 후보군에 `nay/V/LEM-ni/CONN`가 나타나지 않음.
        - -> `candidate_generator`가 받는 `lexicon`에 `nay/V/LEM`이 포함되지 않았을 가능성 
        - **`tagger.py/load_lemma_lexicon`** 검토 필요
        - 진단 결과: nay/V/LEM가 lexicon에 아예 포함되지 않음.
        - 딕셔너리 자료형을 쓰니 값이 덮어 쓰여지는 문제가 있는 것으로 보임.
        - 해결 방안: `tagger.py/load_lemma_lexicon`의 출력 자료형을 dict[str, str]에서 dict[str, set]로 변경할 것.

    - [ ] `못과`에 대해 `mwos/V/LEM-kwa/COM`가 제시됨. 두 가지 문제
        - [x] `mwos/N/LEM`이 포함되지 않음: gold에 이미 `mwos/N/LEM`이 있음.
            - -> `candidate_generator`가 받는 `lexicon`에 `mwos/N/LEM`이 포함되지 않았을 가능성
        - [ ] N 다음에 /COM가 제시되는데 이미 전성 어미가 개재할 경우 그 뒤는 날려버린 상태임에도 계속 이렇게 제시됨.

# 2026-11-06

## Candidate generator 개선 (계속)

- [x] 어휘 부류에 따라 후행할 수 있는 어미의 종류가 필터링되지 않는 문제
    - 문제: 현재는 분절된 레마 후보의 어휘 부류에 따라 어미를 걸러내는 과정이 없다는 것을 발견함.
    - 해결 방법: candidate_generator() 내 helper 함수로 `suffix_filter`를 정의하고 활용.
        - 개요: 
        - 입력:
            - `lem_pos: str`: 어휘 부류 정보가 태그된 레마  
            - `segmented: str`: 어미 후보
            - `pos_to_allowed_morphemes: dict[str,set[str]]`: 골드로부터 자동으로 생성되는 어휘 부류에 후행 가능한 어미 목록
        - 출력:
            - `possible_tagging: bool`
        - 필요한 feature
            - [x] `lem_pos`에는 세부적인 어휘 부류 정보가 들어 있으므로 이를 적절히 상위 어휘 부류로 인식하는 과정 필요함. 
            - [x] `pos_to_allowed_morphemes`를 받아올 수 있도록 `candidate_generator`, `annotate`까지 이를 인수로 추가해야 함. 

- 어휘 부류에 따라 후행할 수 있는 어미를 알려주는 사전을 생성하는 `load_pos_to_allowed_morphemes_inventory_from_annotation` 개선
    - 하위 부류 각각을 별개의 어휘 부류로 파악하는 문제가 있었다. N과 N.CH는 이 함수의 목적에서 N이라는 어휘 부류 정보만 가져오면 되는데 N과 N.CH를 별개의 어휘 부류로 처리하는 문제가 있었던 것이다. 이를 개선하여 N만 가져올 수 있도록 했다. 

# 2026-11-09

## Candidate generator 개선 (계속)

- [x] 나와야 하는 후보가 누락되는 문제
    - 문제점: `ᄀᆞ초`의 전사형 `kochwo`에 대해 `koch/V/LEM-wo/WO`가 제안되지 않음.
        - 이미 `segmented` 자료형에 wo/WO가 안 들어와 있음.
        - `segmented`는 `load_infl_decomp_from_annotation`이 출력하는 `infl_decomp`로부터 생성되므로 `infl_decomp`부터 `-wo/WO`가 누락될 가능성 의심.
            - `infl_decomp`에서 누락된 것 확인.
        - 골드에 동사에 단독으로 -wo/WO만 후행하는 경우가 없어서 생기는 일. 이는 어말 어미와 선어말 어미의 구별이 확실한 한국어에서는 바람직한 일이지만 이후 확장을 고려했을 때는 선어말어미도 단독으로 후보형으로 올려주는 것이 바람직할 것 같다. 
        - 주어진 `infl_surface`가 `pos_to_allowed_morphemes`에 있는 어미 가운데 일치하는 것이 있으면 `infl_decomp[infl_surface]`의 값 집합에 넣어주는 과정이 필요할 것 같다.

    - 구현 방법:
        - `pos_to_allowed_morphemes`를 받아서 `load_infl_decomp_from_annotation`에서 생성된 `infl_surface`가 `pos_to_allowed_morphemes`에 매칭되는 어미가 있는지 검사하고 있으면 이를 `segmented`로 `infl_decomp[infl_surface]`값으로 append.

        - `load_infl_decomp_from_annotation` 시그니처 변경
        - `load_infl_decomp_from_annotation`, `load_pos_to_allowed_morphemes_inventory_from_annotation`에서 공통으로 쓸 품사 추출 함수 `identify_pos` 작성

    - 작업 결과: 이제 `pos_to_allowed_morphemes`에 있는 접미사와 `infl_surface`의 문자열이 일치하면 `infl_decomp`에 없어도 후보형으로 추천함.

    - 생각해 볼 점: 현재 candidate generator는 raw token을 lemma와 infl로 자른 후 infl을 gold에서 추출한 접미사 조합 단위로 대조하는 방식이기 때문에 gold에 존재하지 않더라도 실제로 가능한 후보형을 추천할 수 있는 방향으로 확장할 필요가 있어 보임. 

- 불필요한 정보가 `infl_decomp`나 `pos_to_allowed_morphemes`에 들어가지 않도록 ValueError를 일으키는 방어 문구를 삽입하여 불필요한 정보가 조용히 포함되지 않도록 함. 

# 2026-12-02

## 2026년 11월 12일 회의 결과

- `candidate_generator` 구현 방향을 완전히 수정하기로 함. 
    - 토큰의 가능한 parsing을 기계적으로 만드는 함수로 변경

## 오늘 한 일

- bilstm-disambiguation에 앞서 브랜치를 `candidate-segmentation`으로 변경

- `candidate_segmentation.py` 생성
    - yale 토큰을 받아 itertools의 product 함수를 이용하여 가능한 파싱을 모두 출력함.
    - 테스트함수로 `scripts/check_segmentation.py`도 구현


## 남은 과제 (TDL)

- `roadmap.md` Phase 7로 이전 (2026-12-03). 위 항목들은 새 파이프라인의 재검증 토큰(`盛hi`, `降服ᄒᆞ려뇨`, `아라`, `몯`, `nawos`, `恭敬hwon`, `네`, `가`, `나`)으로 전환함

# 2026-12-03

## 2026년 12월 3일 회의 결과

- 후보 생성을 단계로 나눔: 1단계(수학적 분절) → 2단계(골드 형태소 기계적 매칭) → 3단계(규칙 사전)
- 다음 주까지 2단계를 구현하고 3단계는 그때 판단함 (규칙은 언어마다 다를 수 있기 때문)

## 오늘 한 일

- `scripts/check_segmentation.py`가 토큰을 명령줄 인자로 받도록 변경 (`--limit`으로 출력 개수 조절)
    - 예: `python scripts/check_segmentation.py moyngkonwoni` → 12자라 분절 2048개 (2^11)
- `scripts/` 폴더를 패키지 안에서 저장소 루트로 이동
- `annotation_15c.jsonl`에서 `/LEM` 표지가 빠진 8줄을 찾음 (`귀와` `kwi/COM-wa/COM`, `나도` `na/PRON.1SG-two/POST` 등). 수정은 다음 작업
- `roadmap.md`를 새 파이프라인 기준으로 재작성

## 결정 사항

- **2단계 파싱은 첫 조각(렘마 자리)을 골드로 검사하지 않고 나머지 조각만 골드 접미사와 맞춘다.**
    - 이유: 골드 토큰의 약 5분의 1은 렘마가 골드에 한 번만 나옴. 렘마까지 검사하면 `moyngko`가 골드에 없을 때 `moyngkonwoni`의 정답 후보가 사라짐
    - 골드에 없는 렘마는 `/UNK`: `moyngko/UNK/LEM-nwo/PRS/WO-ni/CONN`
- **불가능한 조합은 BiLSTM에 맡기고 3단계 파싱은 만들지 않는다.**
    - 예: `no/PRS-la/DECL` (`no` 뒤에는 `ta/DECL`이 와야 함)
    - 이유: 규칙 사전은 언어마다 다르고, 형태소마다 세어 보는 것은 번거로움
- **후보 출력 형식은 `렘마/품사/LEM-접미사/태그`를 유지한다.**
    - 이유: BiLSTM의 골드 매칭과 `tagged_form` 검색이 이 형식에 의존함
- **접두사+어간은 한 렘마로 저장한다**: `mwotho` → `mwot/NEG/PREFIX-ho/V`. 활용형을 분리하지 않은 표기(비분절 분석)도 그대로: `tuleka` → `tuleka/V/CONN`
- **2단계 파싱은 1단계 출력을 거르는 필터로 둔다.**
    - 이유: 골드 토큰은 Yale 길이 중앙값 6, 99%가 14 이하, 최대 21이라 전수 생성 후 필터해도 빠름. `generate_segmentations()`가 계속 쓰임
- **어노테이션 모드는 기존 후보 방식을 유지하고, 렘마가 골드에 없을 때만 접미사로 품사를 추정해 `moyngko/{V|A}/LEM-...`처럼 한 줄에 묶어 제시한다.**
    - 이유: 사람에게는 적은 선택지가, BiLSTM에는 정답을 포함한 많은 후보가 필요해 목적이 다름
- **접미사 사전은 `pos_to_allowed_morphemes`에서 파생한다.** 새 골드 읽기 함수를 따로 만들지 않음
- **함수 이름은 접두어로 역할을 드러낸다**: `load_`(파일 읽기), `extract_`(골드에서 사전 추출), `generate_`(BiLSTM용 후보 전부), `suggest_`(사람용 소수 후보), `tag_`, `build_`, `is_`
- **문서 역할을 나눈다**: DEVLOG는 한 일과 이유가 붙은 결정, `roadmap.md`는 계획과 열린 질문, `design.md`는 구현된 것만

# 2026-12-04

## 오늘 한 일

- `annotation_15c.jsonl`에서 `/LEM` 표지가 빠진 8줄을 고침 (`f65233d`)
    - 예: `귀와` `kwi/COM-wa/COM` → `kwi/N/LEM-wa/COM`, `나도` `na/PRON.1SG-two/POST` → `na/PRON.1SG/LEM-two/POST`, `엇던` `esten/WH` → `esten/WH/LEM`
- 이름 변경 1/5: `annotation_data` → `annotation_dir`, `annotation_file` → `annotation_path`, `_resolve_annotation_data` → `resolve_annotation_path` (`b9bc8fc`). CLI 플래그 `--annotation-data`는 그대로
- 이름 변경 중 `test_candidate_generator.py`가 패키지 안에 있는 것을 발견

## 결정 사항

- `忽然히`는 활용형을 분리하지 않는 비분절 분석으로 적음: `忽然hi/V.CH/ADVZ/LEM`
- 파손 글자가 있는 `□□`, `버서□`는 건너뜀 처리하지 않고 `/UNK/LEM` 정답으로 남김: `□□/UNK/LEM`, `pese□/UNK/LEM`

# 2026-12-06

## 오늘 한 일

- 이름 변경 2/5~4/5 (동작 변경 없음)
    - 사전 변수: `lexicon` → `lemma_lexicon`, `infl_decomp` → `suffix_chains`, `pos_to_allowed_morphemes` → `allowed_suffixes_by_pos` (`588270d`)
    - 골드 읽기 함수: `load_lemma_lexicon` → `extract_lemma_lexicon` 등 (`919ffea`)
    - 어노테이션 함수: `candidate_generator` → `suggest_annotation_candidates`, `has_known_parse` → `is_covered_by_gold` 등 (`31ed06c`)
- 어노테이션 모드를 실제로 시작해 후보가 정상으로 뜨는 것을 확인함 (`ᄀᆞ초` → `koch/V/LEM-wo/ADVZ` 등)

## 이름 변경 중 발견한 문제 (아직 고치지 않음, `roadmap.md`에 정리)

- `candidate_mining_legacy.py`는 존재하지 않는 함수(`extract_infl_from_gold`, `split_lem_infl`)를 가져와서 import할 수 없고, 어디서도 쓰이지 않음
- `is_covered_by_gold()`(구 `has_known_parse`)는 호출처가 없음. 로드맵 Phase 4에 완료로 적혀 있던 건너뛰기는 구현되어 있지 않았음
- `test_candidate_generator.py`는 `allowed_suffixes_by_pos`를 넘기지 않아 `TypeError`. 이름 변경 전부터 있던 문제
- `run_bilstm_demo.py`는 `tag_tokens()`의 키워드 인자가 어긋나 실행되지 않음 (재작성 예정)

# 2026-12-07

## 12월 7일 회의 결과

- BiLSTM 입력은 학습 때 이웃 토큰 n개의 골드 + 해당 토큰의 기계적 후보형들 + 이웃 n개의 골드. 코퍼스 경계를 넘는지는 매개변수로 제어
- 3단계 파싱(규칙)은 형태음운적 변이는 보류하고 형태가 바뀌지 않는 것만 태그 수준에서 기술하는 방향
- 이상아 교수님께 넘길 수 있도록 간단한 매뉴얼을 쓰고, 후보 생성 함수는 텍스트를 받아 후보 목록을 돌려주는 형태로 정리. 다음 회의는 12-14 또는 12-17

## 오늘 한 일

- 이름 변경 5/5: `load_bilstm_artifacts` → `load_bilstm_model_and_vocab`, `build_annotated_examples` → `build_training_examples` (`0ba50d6`)
- `roadmap.md`를 이름 변경 완료와 정리 항목 기준으로 갱신 (`cc62368`)
- `extract_suffix_lexicon`: `allowed_suffixes_by_pos`에서 접미사 사전을 만듦 (`25a3572`)
    - 골드로 표면형 171개, 태그된 조각 230개. 예: `ni` → `{ni/ASS, ni/CONN}`, `i`는 태그 6가지
    - 점검 스크립트 `scripts/check_suffix_lexicon.py`
- 점검 스크립트 실행 시간 약 21초 중 `import torch`가 약 20초이고, 새 함수는 0.000초, 골드 읽기는 0.03초임을 확인

## 2026-12-04

### 오늘 한 일

- `annotation_15c.jsonl`에서 `/LEM` 표지가 빠진 8줄을 고침 (`f65233d`)
    - 예: `귀와` `kwi/COM-wa/COM` → `kwi/N/LEM-wa/COM`, `나도` `na/PRON.1SG-two/POST` → `na/PRON.1SG/LEM-two/POST`, `엇던` `esten/WH` → `esten/WH/LEM`
- 이름 변경 1/5: `annotation_data` → `annotation_dir`, `annotation_file` → `annotation_path`, `_resolve_annotation_data` → `resolve_annotation_path` (`b9bc8fc`). CLI 플래그 `--annotation-data`는 그대로
- 이름 변경 중 `test_candidate_generator.py`가 패키지 안에 있는 것을 발견

### 결정 사항

- `忽然히`는 활용형을 분리하지 않는 비분절 분석으로 적음: `忽然hi/V.CH/ADVZ/LEM`
- 파손 글자가 있는 `□□`, `버서□`는 건너뜀 처리하지 않고 `/UNK/LEM` 정답으로 남김: `□□/UNK/LEM`, `pese□/UNK/LEM`

## 2026-12-06

### 오늘 한 일

- 이름 변경 2/5~4/5 (동작 변경 없음)
    - 사전 변수: `lexicon` → `lemma_lexicon`, `infl_decomp` → `suffix_chains`, `pos_to_allowed_morphemes` → `allowed_suffixes_by_pos` (`588270d`)
    - 골드 읽기 함수: `load_lemma_lexicon` → `extract_lemma_lexicon` 등 (`919ffea`)
    - 어노테이션 함수: `candidate_generator` → `suggest_annotation_candidates`, `has_known_parse` → `is_covered_by_gold` 등 (`31ed06c`)
- 어노테이션 모드를 실제로 시작해 후보가 정상으로 뜨는 것을 확인함 (`ᄀᆞ초` → `koch/V/LEM-wo/ADVZ` 등)

### 이름 변경 중 발견한 문제 (아직 고치지 않음, `roadmap.md`에 정리)

- `candidate_mining_legacy.py`는 존재하지 않는 함수(`extract_infl_from_gold`, `split_lem_infl`)를 가져와서 import할 수 없고, 어디서도 쓰이지 않음
- `is_covered_by_gold()`(구 `has_known_parse`)는 호출처가 없음. 로드맵 Phase 4에 완료로 적혀 있던 건너뛰기는 구현되어 있지 않았음
- `test_candidate_generator.py`는 `allowed_suffixes_by_pos`를 넘기지 않아 `TypeError`. 이름 변경 전부터 있던 문제
- `run_bilstm_demo.py`는 `tag_tokens()`의 키워드 인자가 어긋나 실행되지 않음 (재작성 예정)

## 2026-12-07

### 12월 7일 회의 결과

- BiLSTM 입력은 학습 때 이웃 토큰 n개의 골드 + 해당 토큰의 기계적 후보형들 + 이웃 n개의 골드. 코퍼스 경계를 넘는지는 매개변수로 제어
- 3단계 파싱(규칙)은 형태음운적 변이는 보류하고 형태가 바뀌지 않는 것만 태그 수준에서 기술하는 방향
- 이상아에게 넘길 수 있도록 간단한 매뉴얼을 쓰고, 후보 생성 함수는 텍스트를 받아 후보 목록을 돌려주는 형태로 정리. 다음 회의는 12-14 또는 12-17

### 오늘 한 일

- 이름 변경 5/5: `load_bilstm_artifacts` → `load_bilstm_model_and_vocab`, `build_annotated_examples` → `build_training_examples` (`0ba50d6`)
- `roadmap.md`를 이름 변경 완료와 정리 항목 기준으로 갱신 (`cc62368`)
- `extract_suffix_lexicon`: `allowed_suffixes_by_pos`에서 접미사 사전을 만듦 (`25a3572`)
    - 골드로 표면형 171개, 태그된 조각 230개. 예: `ni` → `{ni/ASS, ni/CONN}`, `i`는 태그 6가지
    - 점검 스크립트 `scripts/check_suffix_lexicon.py`
- 점검 스크립트 실행 시간 약 21초 중 `import torch`가 약 20초이고, 새 함수는 0.000초, 골드 읽기는 0.03초임을 확인

# 2026-12-08

## 오늘 한 일

**2단계 파싱 구현** (`3661ae1`)
- `tag_segmentation`, `generate_tagging_candidates`: 한 토큰의 분석 후보를 모두 만듦. 첫 조각(렘마 자리)은 골드에 없어도 통과시키고 `/UNK`로 두며, 나머지 조각은 모두 골드 접미사여야 함
    - `moyngkonwoni` → 후보 2461개, 목표 `moyngko/V/LEM-nwo/PRS/WO-ni/CONN`이 143번째
    - 접두사 렘마 `mwothoya` → 28개, `mwot/NEG/PREFIX-ho/V/LEM-ya/CONN`이 5번째
- 점검 스크립트 `scripts/check_tagging_candidates.py`. 14자를 넘는 토큰은 후보가 너무 많아 거부함

**`except Exception` 좁히기** (`0a5bac6`)
- `load_bilstm_model_and_vocab()`이 파일이나 모델이 잘못된 경우의 예외(`OSError`, `ValueError`, `RuntimeError`, `EOFError`, `pickle.UnpicklingError`)만 잡도록 고침. `model.eval()`과 성공 안내는 `try` 밖으로 옮김. 코드의 버그가 "로딩 실패"로 숨지 않음

**검색·출력 모드의 `TypeError` 수정** (`6e0ccb2`)
- `--pattern`으로 검색하거나 `--print-corpus`를 실행하면 `extract_suffix_chains()`에서 `TypeError: 'NoneType' object is not subscriptable`로 멈췄음. 두 모드가 `allowed_suffixes_by_pos`를 넘기지 않고 불렀기 때문이고, 이름 변경 전부터 있던 문제임. 어노테이션 모드는 이미 넘기고 있었음
- 고친 뒤 `HXRW2320000612.xml`에서 호환 한자 `[\uF900-\uFAFF]`를 검색하면 21건이 나옴. 코퍼스의 `token.yale`과 골드의 `gold_morph`가 같은 한자 코드를 쓴다는 확인이기도 함 (`降服ho/V.CH` 등)

**문서**
- `roadmap.md`를 단계마다 `Done:` 요약과 열린 항목만 두는 모양으로 바꿈 (`dd146e6`)

**새 후보 생성기를 `tag_tokens()`에 연결** (`2b68f82`)
- `tagged_candidates`를 `generate_tagging_candidates`로 만듦. 렘마가 사전에 있는 후보가 먼저, `/UNK`인 후보가 그다음
    - 예: `moyngkonwoni`의 첫 후보가 `moyngko/V/LEM-nwo/PRS/WO-ni/ASS`
    - 옛 `analyze_yale()`이 찍던 `{'一切/N.CH'}/LEM` 같은 집합 모양 출력이 사라짐
- 검색·출력·어노테이션 모드에서 BiLSTM 선택을 꺼 둠. `tagged_form`은 `tagged_candidates[0]`
- `HXRW2320000612.xml`(3,575토큰)의 후보는 모두 1,783,693개(약 0.2 GB)이고 10만 개를 넘는 토큰은 2개(`syelhunneyhilesini` 127,967개 등). 옛 BiLSTM으로 후보를 하나씩 점수화하면 검색이 몇 분이 지나도 끝나지 않았고, 선택을 끄자 금방 끝남

## 결정 사항

- **로드맵은 단계마다 `Done:` 요약과 열린 항목만 두고, 완료 항목의 전체 목록은 맨 아래에 접어서 둔다.**
    - 이유: 취소선 항목이 늘어 열린 항목이 묻힘. 이력은 DEVLOG와 접힌 목록이 맡음

- **BiLSTM 선택을 상아의 새 모델이 올 때까지 끈다.**
    - 이유: 저장된 모델은 옛 후보로 학습되어 새 후보에 쓸 수 없고, 후보 178만 개를 하나씩 점수화하면 너무 오래 걸림

# 2026-12-09

## 오늘 한 일

**옛 후보 생성 코드 삭제** (`96321bb`)
- `analyze_yale()`, `infl_from_tagged_form()`, `CATEGORY_CHANGERS`(`tagger.py`), 쓰이지 않던 보정 블록, `is_covered_by_gold()`, `candidate_mining_legacy.py`를 지움. 호출처가 없음을 `git grep`으로 확인하고 지움 (329줄 삭제)

**어노테이션 모드 수정**
- 분석 적용 범위 표시가 `/UNK`를 "분석 안 됨"으로 세도록 고침 (`0e5ec67`). 아직 어노테이션하지 않은 `HXRW2320000615.xml`에서 `3075/4592 (67.0%)`. 옛 조건(`/INFL`, `NO-TAGGED_FORM`)은 새 후보에 나오지 않고, 오타(밑줄)도 있었음
- 후보 캐시의 열쇠에 쓰이던 `aux_context`(앞 토큰이 동사이고 `/LEM-a/`, `/LEM-e/`인지 검사)를 지움 (`59a4425`). 후보 생성 함수에 전달되지 않아 후보에는 영향이 없었음
- `tag_tokens` 소요 시간 5.056초 (4,592토큰, BiLSTM 선택을 끈 상태)

**도움말 오류 수정** (`35163f1`)
- `--model-parameter`의 `m`이 `model-based`로 적혀 있던 것을 `morpheme-based`로 고침 (`cli.py` 두 곳)

**문서**
- `roadmap.md`를 열린 항목 중심으로 정리 (본문 154줄 → 117줄, `d541c9a`)
- `design.md`를 코드와 대조해 다시 씀 (`b8fd663`). 옛 `analyze_yale`, `has_known_parse` 설명 삭제, 빠져 있던 `Token` 필드와 CLI 인자 추가
- 입력 형식(`.txt`/`.xml`의 모양, `is_note`, `sent_type`의 뜻)이 파일 종류가 아니라 지금 데이터에서 나온 것이라는 점을 로드맵 `Future`에 올림 (`b3b69a8`)

## 결정 사항

- **상아에게 넘기는 것은 골드 파일, 원 코퍼스, 후보가 든 토큰이다.** 후보를 부르는 별도 함수나 측정 스크립트는 만들지 않는다.
    - 이유: BiLSTM은 상아가 이 셋으로 직접 만들고, 후보가 든 토큰은 패키지를 돌리면 만들어짐

# 2026-12-14

## 오늘 한 일

**이웃 조회에 줄 경계 옵션 추가** (`70f3950`)
- `get_adjacent_words(tokens, i, n, cross_line=True)`. `True`는 같은 문서 안에서 줄을 넘어 이웃을 가져오고(기존 동작), `False`는 `source_id`가 같은 토큰(같은 줄)만 가져옴. `build_training_examples()`, `tag_tokens()`도 같은 값을 받음

**골드 파일 필드 정리** (`e7110f0`)
- 골드 한 줄을 `source_id`, `token_index`, `unicode_form`(옛 이름 `token`), `gold_morph`로 줄임. 건너뛴 토큰에는 `skipped`가 더해짐
- `period`, `sent_type`, `context`, `prev_context`, `next_context`는 쓰기만 하고 읽는 코드가 없어서 뺌
- `annotation_15c.jsonl` 3,130줄을 새 모양으로 다시 씀 (`scripts/rewrite_gold_fields.py`). 고친 뒤 읽는 결과가 그대로임을 확인함 (어노테이션한 위치 3,110개, 표면형 사전 1,906개)

**골드 다시 쓰기 스크립트 수정** (`043d1ed`)
- 두 번째로 실행하면 `KeyError`가 나기 전에 파일이 비워지는 결함이 있었음. 새 줄을 모두 만든 다음에 파일을 열도록 고침

## 결정 사항

- **골드 한 줄에는 열쇠, 라벨, 코퍼스 출처 확인용 글자만 남긴다.**
    - 이유: 나머지 정보(이웃, 문장 유형, 줄 전체)는 코퍼스에서 읽은 `Token`에서 얻을 수 있음. 옛 `token`은 PUA가 아니라 NFC로 정규화된 유니코드 형태여서 `unicode_form`으로 이름을 바꿈
- **줄 경계의 "줄"은 `source_id` 하나(원 코퍼스의 `<sent>` 한 줄)다.**
    - 이유: 원 코퍼스의 라인 하나를 컨텍스트 하나로 보려는 것

# 2026-12-17

## 오늘 한 일

**BiLSTM 구현용 객체를 얻는 `pipeline.py`**
- `extract_gold_lookup()` (`15b98e3`): 골드 파일에서 `(source_id, token_index)`를 열쇠로 하는 정답 사전을 돌려줌. 예: `gold_lookup[("1447_석보상절6:18a:2:kor", 4)]` → `pwuthye/N/LEM-y/COP-si/HON.SUBJ-ta/DECL` (`부톄시다`)
- `load_tagged_tokens()` (`f857452`): 코퍼스 파일 하나를 읽어 `tagged_candidates`가 채워진 `Token` 목록을 돌려줌
- `scripts/show_pipeline_objects.py` (`8b33e26`): 두 함수가 돌려주는 객체를 터미널에 보여 줌

**`HXRW2320000612.xml`로 확인**
- 토큰 3,575개, `gold_lookup` 항목 3,110개
- 정답이 후보에서 차지하는 위치: `世尊이` 후보 7개 중 5번째, `象頭山애` 15개 중 1번째, `가샤` 91개 중 13번째

**골드 파일**
- `annotation_15c.jsonl`에 4줄 추가
- `annotation_16c.jsonl`의 14줄을 비움. 옛 기준으로 작성된 것이고 양이 많지 않았음

**브랜치 정리**
- `candidate-segmentation`을 `main`에 합치고(`765bb37`, Fast-forward), `main`을 `bilstm-disambiguation`에 합침. 상아가 `bilstm-disambiguation`에서 BiLSTM 작업을 시작할 수 있음
- `data/corpus/`를 `.gitignore`에 추가 (`46d5c24`). 말뭉치 약정서가 원문의 복제와 배포를 금하고 있어서 코퍼스 파일은 저장소에 올리지 않음. 시험용 코퍼스는 `data/corpus/test/`에 둠
- `bilstm-disambiguation`을 `bilstm`으로 이름을 바꿈 (`0365e52`)

## 결정 사항

- **레마 렉시콘과 서픽스 렉시콘을 training corpus로부터만 만들 수 있도록 리팩터링한다.** 이 리팩터링은 `candidate-segmentation`에서 하고, 끝나면 상아가 작업하는 `bilstm-disambiguation`에 추가로 합친다.
    - 이유: 지금은 두 렉시콘을 골드 전체로 만들어서, 시험용 토큰의 정답 조각도 렉시콘에 들어 있음. 그러면 `tagged_candidates` 안에 정답이 항상 들어 있게 되어, 실제 코퍼스에서보다 시험 코퍼스에서 모델 성능이 과도하게 좋게 측정될 수 있음

# 2026-12-21

## 오늘 한 일

**레마·접미사 렉시콘을 학습용 골드로만 만들 수 있게 함**
- `extract_lemma_lexicon()`, `extract_allowed_suffixes_by_pos()`가 `exclude_source_ids`를 받아 그 줄을 읽지 않음 (`f52c232`). 주지 않으면 동작이 그대로임
    - 줄 하나(`1447_석보상절6:28b:2:kor`)를 뺐을 때 레마 렉시콘 1101개 → 1097개, 접미사 조각 322개 → 321개
- `extract_test_source_ids(period, annotation_dir, test_ratio=0.2, seed=123)` (`885d811`): 골드의 줄(`source_id`)을 비율과 `seed`로 나눠 시험용 줄의 집합을 돌려줌. 골드가 있는 줄 572개 중 114개
- `load_tagged_tokens(..., exclude_source_ids=)` (`974ae98`): 시험용 줄을 뺀 렉시콘으로 후보를 만듦
    - `HXRW2320000612.xml`(3,575토큰)의 후보 합계: 골드 전체로 만들면 1,783,693개, 시험용 줄을 빼면 1,764,903개
- `split_train_test(..., test_source_ids=)` (`459bc26`): 같은 집합으로 예시를 학습/시험으로 나눔. 주지 않으면 동작이 그대로임
    - 골드 예시 3,113개 → 학습 2,488개, 시험 625개

## 결정 사항

- **학습/시험 나누기는 골드 파일의 줄로 한 번만 하고, 그 결과(시험용 `source_id` 집합)를 렉시콘을 만들 때와 예시를 나눌 때 같이 쓴다.**
    - 이유: 렉시콘은 예시보다 먼저 만들어짐. 예시를 만든 뒤에 나누면 렉시콘이 시험용 줄의 레마와 접미사를 이미 알고 있어서, 정답이 후보에 항상 들어가 시험 코퍼스에서 모델 성능이 과도하게 좋게 측정될 수 있음
- **나누는 단위는 `source_id` 하나(원 코퍼스의 `<sent>` 한 줄)다. 다른 단위는 필요할 때 확장한다.**
    - 이유: 문서 단위로 나누면 이 골드는 문서 4개 중 `석보상절6`이 토큰의 87%여서 시험용이 지나치게 커짐. 또한 `source_id`의 모양(`문서:쪽:줄:언어`)은 지금 데이터에서 그렇게 되어 있을 뿐 코퍼스마다 다를 수 있어서 거기에 기대지 않음
- **렉시콘은 파일로 저장하지 않고, 만들 때 쓰는 골드의 범위만 정한다.**
    - 이유: 렉시콘은 지금처럼 실행할 때마다 골드에서 메모리로 만들어지고, 바뀌는 것은 읽는 범위뿐임