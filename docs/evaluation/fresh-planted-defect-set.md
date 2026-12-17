# The fresh planted-defect set

28 planted defects in copies of the fresh originals, written on 2026-12-16 under the rules
in [`planted-defects-fresh.md`](planted-defects-fresh.md). They are listed in
[`backend/evaluation/fresh_planted_defect_set.json`](../../backend/evaluation/fresh_planted_defect_set.json),
and the patches are in
[`backend/evaluation/fresh_planted_defects/`](../../backend/evaluation/fresh_planted_defects/).
`maintainability-lens check-planted-defects` says `ok` for every one.

Five agents running Claude wrote the patches, one per Characteristic, in a worktree of
`main` without the skill change. They did not read any Findings, the skill or its criteria.
Behaviour was checked by reading the code, and by the project's tests or an output
comparison before and after the patch, as noted below.

Q23 and Q24 are not used: only one eligible original has a named constant used in 3 places,
so scattered literals has 1 planted defect instead of 3.

## Planted defects

| Id | Kind | Original | What was planted, and how behaviour was checked |
|---|---|---|---|
| Q01 | hub | N24 `youtube_dl/extractor/tv2.py` | `strip_jsonp` moved here from `utils.py`; 10 extractors and 2 test files repointed (fan-in 1 to 11). 113 utils and InfoExtractor tests pass; all 1274 extractor classes load. |
| Q02 | private reach-in | N25 `youtube_dl/extractor/googledrive.py` | `self.report_warning(...)` becomes `self._downloader.report_warning(self._InfoExtractor__ie_msg(...))`. Same message against a fake downloader. |
| Q03 | hub | N01 `youtube_dl/extractor/cbc.py` | `xpath_attr` moved here from `utils.py`; 7 extractors and `test_utils` repointed (fan-in 1 to 8). 127 tests pass. |
| Q04 | private reach-in | N22 `beets/autotag/hooks.py` | Calls the private `beets.util.deprecation._format_message` with `warnings.warn` instead of the public `deprecate_for_maintainers`. Same warning; full beets suite unchanged. |
| Q05 | hub | N21 `youtube_dl/extractor/nexx.py` | `get_element_by_id` moved here from `utils.py`; 17 extractors repointed (fan-in 3 to 20). 127 tests pass; all extractor classes load. |
| Q06 | private reach-in | N10 `beetsplug/_utils/vfs.py` | `libtree` calls `lib._fetch(Item, None, lib.get_default_item_sort())` instead of `lib.items()`. Full beets suite unchanged. |
| Q07 | long parameter list | N16 `beetsplug/metasync/__init__.py` | `MetaSyncPlugin.func` takes `limit`, `pretend` and the sources separately instead of `opts` (5 parameters); the command unpacks `opts`. 231 metasync and UI tests pass, as before. |
| Q08 | hard-coded specialisation | N20 `httpx/_config.py` | `Limits` loses `keepalive_expiry`, always `5.0`; nothing in httpx passes it. Repr, equality and the pool's expiry identical on 649 lines of output. |
| Q09 | long parameter list | N13 `rich/color.py` | `blend_rgb` takes 7 numbers instead of two `ColorTriplet`s; 4 callers and 1 test pass `*triplet`. Full rich suite passes. |
| Q10 | hard-coded specialisation | N23 `rich/logging.py` | `RichHandler` loses `log_time_format`, always `"[%x %X]"`; nothing in rich passes it. Full rich suite passes. |
| Q11 | long parameter list | N20 `httpx/_config.py` | `Timeout.__repr__` passes its 4 fields and the class name to a new `_timeout_repr` (5 parameters), as P07 did. Identical repr on 630 values. |
| Q12 | hard-coded specialisation | N05 `tqdm/contrib/itertools.py` | `product` loses `repeat`; nothing in tqdm passes it. Full tqdm suite unchanged. |
| Q13 | long function | N07 `httpx/_utils.py` | `is_ipv4_hostname` and `is_ipv6_hostname` inlined into their only caller, `get_environment_proxies` (25 to 37 lines). Identical on 2,499 environment combinations. |
| Q14 | meaningless names | N02 `beets/ui/commands/import_/__init__.py` | Parameters and locals of `paths_from_logfile` and `import_func` renamed to `s1`, `tmp`, `data2`, `x` and the like. 393 beets tests pass, as before. |
| Q15 | long function | N03 `httpx/_content.py` | `encode_urlencoded_data` and `encode_multipart_data` inlined into their only caller, `encode_request` (20 to 34 lines). Identical on 11 request kinds. |
| Q16 | meaningless names | N04 `beets/dbcore/query.py` | In `Period.parse`, `string` becomes `s1` and the nested `find_date_and_format` becomes `do_it`, with locals renamed; also in `open_right_endpoint`. 393 beets tests pass. |
| Q17 | long function | N12 `tqdm/notebook.py` | `tqdm_notebook.status_printer`, called only from `__init__`, inlined there and removed (26 to 51 lines). Identical widget state over 432 combinations. |
| Q18 | meaningless names | N05 `tqdm/contrib/itertools.py` | `*iterables`, `**kwargs` and `lens` in `chain` and `product` renamed to `*args2`, `**val`, `tmp` and the like. `tests_itertools` passes. |
| Q19 | copied block | N03 `httpx/_content.py` | The call to `peek_filelike_length` (`_utils.py`) replaced by a copy of its body (duplicated lines 0 to 9). 81 tests pass; identical on 9 inputs. |
| Q20 | copied block | N10 `beetsplug/_utils/vfs.py` | The call to `util.components` replaced by its 12-line body (duplicated lines 0 to 10). 363 tests pass; identical on 40,000 paths. |
| Q21 | copied block | N15 `youtube_dl/extractor/internetvideoarchive.py` | The call to `self._sort_formats` replaced by its body, about 65 lines (duplicated lines 18 to 77). Identical on 4,000 format lists. |
| Q22 | scattered literals | N04 `beets/dbcore/query.py` | The constant `Period.precisions` removed; its 3 uses become the literal. 363 tests pass; identical output. |
| Q25 | tangled branching | N17 `rich/style.py` | `Style._make_ansi_codes`: two loops over a lookup become nested bit-mask conditionals (complexity 15 to 24). Identical on 294,912 cases; full rich suite passes. |
| Q26 | tangled branching | N03 `httpx/_content.py` | `encode_request`: `encode_content` inlined at both call sites as nested conditionals (complexity 8 to 22, and 20 to 51 lines). Identical on 990 combinations. |
| Q27 | tangled branching | N13 `rich/color.py` | `Color.downgrade`: an early return and helper checks become a dispatch on type with nested per-system branches (complexity 15 to 21). Identical on 564,548 cases. |
| Q28 | hard-wired dependency | N23 `rich/logging.py` | `RichHandler` loses its `console` parameter and always uses the global console; 5 tests now set `handler.console` after construction. Full rich suite passes. |
| Q29 | hard-wired dependency | N18 `tqdm/contrib/concurrent.py` | `_InterpreterLock` takes a queue id and looks the queue up itself instead of receiving it. `tests_concurrent` passes on Python 3.14. |
| Q30 | hard-wired dependency | N05 `tqdm/contrib/itertools.py` | `chain` loses `tqdm_class` and always builds the module's `tqdm_auto`. `tests_itertools`, `tests_contrib` and `tests_concurrent` pass. |

## Skipped originals

| Characteristic | Original | Offered to | Why it was skipped |
|---|---|---|---|
| modularity | N14, N23 | hub | every function with 6+ importers creates an import cycle |
| modularity | N18, N05, N06, N03 | hub | no function in the project has 6 importers |
| modularity | N13 | hub | fan-in already very high |
| modularity | N09, N08 | private reach-in | no private name it could reasonably reach |
| reusability | N03, N19, N05, N07, N12, N24 | long parameter list | no options object received, or already 5 parameters |
| reusability | N10, N15, N08, N02, N16, N13, N03, N19 | hard-coded specialisation | every parameter gets varying values, or none fits |
| analysability | N15, N23, N13, N18, N20, N10 | long function | no helper to inline, or inlining stays at 30 lines or under |
| modifiability | N08, N07 | copied block | calls no function from another file |
| modifiability | N04 | copied block | the only long enough helper is monkeypatched by beets' tests |
| modifiability | N02 | copied block | no cross-file call leaves 6 identical lines |
| modifiability | N02, N10, N07, N15, N03, N08 | scattered literals | no named constant used in 3 places |
| testability | N15, N03, N14, N07, N04, N19, N17, N13 | hard-wired dependency | nothing receives a collaborator, or bypassing it changes behaviour |
| testability | N05, N22, N16, N06, N08, N26, N20, N10, N23, N18 | tangled branching | no function gets above 20 without invented branches |

## Worth checking in review

- **Possibly weak:** Q18 (most names in the file are public), Q29 (the lock still receives an id).
- **Wide:** Q05 touches 18 files, Q01 14, and Q21's planted lines cover half its file, so
  "points at the defect" is easier to hit.
- **More than one property moves:** Q21 also pushes `_real_extract` into the high bands for
  unit size and complexity; Q26 also makes `encode_request` long.
- **Behaviour at the edges:** Q17 removes an override that outside code could call; Q08, Q10
  and Q12 change documented public API that nothing in the project uses; Q02 uses
  name-mangled access, as P04 and P05 did.
- **N03 carries three planted defects** (Q15, Q19, Q26), each a separate planted file.
- **Not run:** the full httpx suite hangs here, so httpx patches ran their nearest test files
  plus an output comparison.
