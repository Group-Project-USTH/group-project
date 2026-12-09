# The planted-defect set

27 planted defects in copies of Evaluation set files, written on 2026-12-09 under the rules
in [`planted-defects.md`](planted-defects.md). They are listed in
[`backend/evaluation/planted_defect_set.json`](../../backend/evaluation/planted_defect_set.json),
and the patches are in
[`backend/evaluation/planted_defects/`](../../backend/evaluation/planted_defects/).
`maintainability-lens check-planted-defects` says `ok` for every one (see
`backend/README.md`).

Agents running Claude wrote the patches, one per Characteristic. They did not read any
Findings. Behaviour was checked by reading the code. Where an agent could install a
project's dependencies, it also ran that project's tests or compared outputs before and
after the patch. Those checks are noted below.

## Planted defects

| Id | Kind | Original | What was planted |
|---|---|---|---|
| P01 | hub | F17 `beetsplug/edit.py` | `should_write`, `should_move` and `_bool_fallback` moved here from `beets/ui/__init__.py`; 18 importers (16 plugins, 2 core commands) repointed. 383 beets tests pass. |
| P02 | hub | F20 `rich/ansi.py` | `loop_last` moved here from `rich/_loop.py`; 9 modules repointed (2 import it inside a function to avoid a cycle). Full rich suite passes. |
| P03 | hub | F26 `youtube_dl/extractor/nbc.py` | `clean_podcast_url` moved here from `youtube_dl/utils.py`; 7 podcast extractors repointed. |
| P04 | private reach-in | F01 `youtube_dl/extractor/yandexdisk.py` | `self._match_id(url)` replaced by the name-mangled private `self._InfoExtractor__match_valid_url(url)` plus `.group('id')`. |
| P05 | private reach-in | F09 `youtube_dl/extractor/rai.py` | The same, on `RaiPlayIE` from another class. |
| P06 | private reach-in | F12 `rich/_win32_console.py` | Reads `style._color` and `style._bgcolor` instead of the public properties. |
| P07 | long parameter list | F27 `httpx/_urls.py` | `URL.__repr__` passes the 7 unpacked URI fields to a new `_masked_url(...)` (7 parameters). 90 URL tests pass. |
| P08 | long parameter list | F28 `rich/box.py` | `Box.__init__` takes 8 separate row strings instead of one drawing; all 19 constants updated. Output byte-identical; 42 tests pass. |
| P09 | long parameter list | F21 `src/requests/cookies.py` | `morsel_to_cookie` takes the Morsel's 10 fields as parameters instead of the Morsel; 6 callers updated (5 in tests). Its unit size also moves from moderate to high. 27 cookie tests pass. |
| P10 | hard-coded specialisation | F07 `beetsplug/bucket.py` | `extend_year_spans` loses `start=1900, end=2014`; the years are hard-coded. 15 tests pass. |
| P11 | hard-coded specialisation | F23 `tqdm/utils.py` | `FormatReplace.__init__` loses `replace`; always `''`. 90 tests pass. |
| P13 | long function | F08 `beetsplug/lastgenre/client.py` | `_last_lookup` and a copy of `fetch_genres` inlined into `fetch` (3 to 34 lines); 1 test call repointed. |
| P16 | meaningless names | F30 `httpx/_exceptions.py` | Locals in `request_context` and the `request` setter renamed `x1`, `val`. |
| P17 | meaningless names | F08 `beetsplug/lastgenre/client.py` | Locals and parameters of `fetch_genres` and `_last_lookup` renamed `val`, `data2`, `tmp`, `s1`, `k2`, `res2`. |
| P18 | meaningless names | F27 `httpx/_urls.py` | Locals of `URL.__repr__` and `QueryParams.__init__` renamed `x0`, `s2`, `h1`, `tmp`, `val`, `data2`, `x1`. |
| P19 | copied block | F27 `httpx/_urls.py` | The import of `primitive_value_to_str` replaced by a verbatim copy of it from `_utils.py`. |
| P20 | copied block | F22 `src/requests/sessions.py` | The call to `rewind_body` replaced by its 13-line body from `utils.py`. |
| P21 | copied block | F26 `youtube_dl/extractor/nbc.py` | The import of `try_get` replaced by a verbatim copy from `utils.py`. |
| P22 | scattered literals | F23 `tqdm/utils.py` | 3 uses of `RE_ANSI` replaced by the regex literal. |
| P23 | scattered literals | F07 `beetsplug/bucket.py` | 3 uses of `ASCII_DIGITS` replaced by `"0123456789abcdefghijklmnopqrstuvwxyz"`. |
| P24 | scattered literals | F22 `src/requests/sessions.py` | 5 `codes.*` status names replaced by 301, 302, 303, 307, 308. |
| P25 | tangled branching | F05 `rich/_log_render.py` | `LogRender.__call__`: the time-format fallback and path cell become nested branches (complexity 17 to 21). Identical over 10,368 input combinations. |
| P26 | tangled branching | F22 `src/requests/sessions.py` | `should_strip_auth`: early returns and a ports lookup become nested per-scheme conditionals (10 to 22). Identical on 15,376 URL pairs. |
| P27 | tangled branching | F29 `src/requests/adapters.py` | `cert_verify` split into repeated branches (14 to 21). Identical on 1,620 cases. |
| P28 | hard-wired dependency | F07 `beetsplug/bucket.py` | `build_alpha_spans` reads the global `beets.config` instead of receiving its two values. |
| P29 | hard-wired dependency | F23 `tqdm/utils.py` | `SimpleTextIOWrapper` computes its encoding instead of receiving it. |
| P30 | hard-wired dependency | F05 `rich/_log_render.py` | `LogRender.__call__` calls `datetime.now()` instead of using the console's clock. |

P12, P14 and P15 are not used: no eligible original fits a long function or a third
hard-coded specialisation.

## Skipped originals

| Characteristic | Original | Offered to | Why it was skipped |
|---|---|---|---|
| modularity | F08 | hub | `pylast` is optional and is built at import time; every candidate creates a cycle |
| modularity | F14 | hub | the CLI's dependencies are optional; a core helper would create a cycle |
| modularity | F29 | hub | no requests function has 6 importers (the most is 5) |
| reusability | F21 | specialisation | every function either gets varying values or is documented public API |
| reusability | F15 | specialisation | the top-level public API |
| reusability | F30 | long parameter list | public exception classes only |
| analysability | F27 | long function | its one long unit is already high; no helpers to inline |
| analysability | F14 | long function | inlining reaches 25 at most |
| analysability | F12 | long function | inlining reaches 29; going further breaks the project's tests |
| analysability | F15 | long function | thin 5-line wrappers |
| modifiability | F28 | scattered literals | no literal-valued constant |
| modifiability | F08 | scattered literals | no constant with 3 uses |
| modifiability | F15 | copied block | the only cross-file call is a stateful 15-parameter method |
| modifiability | F12 | scattered literals | no constant with 3 uses |
| modifiability | F30 | copied block | calls no function from another file |
| testability | F27, F15, F30 | hard-wired dependency | value types, wrappers or exceptions: nothing receives a collaborator |
| testability | F26 | hard-wired dependency | bypassing the injected downloader would change behaviour |
| testability | F28 | hard-wired dependency | the global console would change results for custom consoles |
| testability | F21 | hard-wired dependency | the jars are chosen per call |
| testability | F08, F14, F03 | tangled branching | no function gets above 20 without invented branches |

## Worth checking in review

- **Possibly weak:**
  - P16 renames names in 2- to 4-line functions.
  - P11 and P29 are mild: a reviewer could call either harmless.
- **P09 and P08** also lengthen their unit into a higher unit size band, since the signature
  lines count. That comes with the long parameter list.
- **Wide planted-line areas, which make "points at the defect" easier to hit:**
  - P08 changes about 160 lines.
  - P01 touches 20 files.
- **P01** makes two core beets commands import from a plugin. That is what makes it a hub,
  and it is also unusual.
- **P04 and P05** use name-mangled access. In youtube-dl, single-underscore methods are the
  extractors' public API, so this was the only clearly private level the files could reach.
- **P19 and P21** paste a whole helper instead of importing it, rather than inlining a call.
  Only P20 inlines at the call site.
- **P24** reads "named constant" broadly: the `codes` lookup, with 5 different status codes.
- **Tests not updated:**
  - P30 breaks rich's tests that inject `get_datetime`. That is the defect.
  - P13 changes one beets test call.
