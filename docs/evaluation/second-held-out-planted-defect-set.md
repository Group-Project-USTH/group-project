# The second held-out planted-defect set

74 Planted defects and 6 Benign controls in copies of 85 originals from 20 projects, written
on 2026-12-21 and 2026-12-22 under [`light-touch-study.md`](light-touch-study.md), its
deviations and its amendment of 2026-12-22. They
are listed in
[`backend/evaluation/second_held_out_planted_defect_set.json`](../../backend/evaluation/second_held_out_planted_defect_set.json),
and the patches are in
[`backend/evaluation/second_held_out_planted_defects/`](../../backend/evaluation/second_held_out_planted_defects/).
`maintainability-lens check-planted-defects` says `ok` for every one.

Agents running Claude wrote the patches, in groups of projects, from the first held-out set's
brief, in copies of the projects outside this repo. They did not read this repo, the skill,
the Measures, any Finding, the plan or the held-out results. Where a patch failed the check,
the writer saw only the failure message.

Behaviour was checked by comparing outputs before and after where the project could be
imported, and otherwise by reading the code; the writers' summaries say which. The projects'
test suites were mostly not run.

## How the set was built

Every step before the patches was mechanical, from the seed and the writers' tables:

1. **Projects:** 16 from rank 222 on (ranks 225 to 254), in
   [`second_held_out_projects.json`](../../backend/evaluation/second_held_out_projects.json).
2. **Originals:** 65 drawn with seed 20261222 (`L01` to `L65`), in
   [`second_held_out_originals.json`](../../backend/evaluation/second_held_out_originals.json).
   Six projects have fewer than 5 files that fit the strata.
3. **Kinds:** dealt by `scripts/assign_held_out_kinds.py --seed 20261222`, in
   [`second_held_out_kind_assignment.json`](../../backend/evaluation/second_held_out_kind_assignment.json).
4. **Feasibility first:** before any patch, the writers filled a table for every original: for
   each of the 15 kinds, could it be planted there within the rules. In the 65 originals, 20 of
   the dealt kinds fit.
5. **Swaps:** the first held-out set's rule, in id order. An original whose kind does not fit
   swaps with the first later original where each can take the other's kind; each original
   swaps at most once.
6. **The cut-off:** projects in rank order until 60 originals hold a feasible Planted defect.
   The 16 projects gave 47, so 6 more were selected from rank 255
   ([`second_held_out_added_projects.json`](../../backend/evaluation/second_held_out_added_projects.json))
   and 30 more originals drawn with the same seed, `L66` to `L95`
   ([`second_held_out_added_originals.json`](../../backend/evaluation/second_held_out_added_originals.json)).
   Dealing the kinds over all 95 leaves the kinds of `L01` to `L65` unchanged; the
   Benign controls stay as first dealt. The writers filled tables for the 30, and the swaps
   were computed again over all 95: 26 swaps. The cut-off then fell after babel
   (rank 259): 19 projects, 80 originals, 62 feasible Planted defects. Tornado, markdown and joserfc were dropped before any patch
   was written.
7. **Benign controls:** in id order, each goes to its dealt original if that original is kept
   and can take it, or else to the first kept original after it, wrapping round, that has no
   Benign control yet and can take it. Only 6 of 12 found a place.

The tables and the result are in
[`second_held_out_feasibility.json`](../../backend/evaluation/second_held_out_feasibility.json).
Then the writers wrote the 68 patches. 62 passed the check at once; 3 more passed after the
writers revised them from the failure message. Three proved impossible:

- **LP35**, hub in fastjsonschema's `generator.py`: the check counts production importers
  only, and no fastjsonschema function has more than 2 of them.
- **LP68**, long function in sqlparse's `filters/others.py`: the function it could inline
  into was already in the high band, so no unit moved into it, and no other helper chain
  reaches 30 lines.
- **LP70**, hard-wired dependency in babel's `download_import_cldr.py`: hard-wiring the
  progress reporter removes the branches that chose it, which moves `main` out of its
  complexity band.

That left 59, so tornado (rank 264), the next project in rank order, was added with the kinds
the resolution gives its 5 originals. One of them fits: LP80, a long parameter list in
`tornado/wsgi.py`, which its writer then wrote. The set has 20 projects and 85 originals
([`second_held_out_kept_originals.json`](../../backend/evaluation/second_held_out_kept_originals.json)).

## The 14 added on 2026-12-22

The plan's amendment narrowed the claim to mutable module state and hard-wired dependency, and
7 and 2 defects were too few to test it. So every kept original that had no Planted defect, and
whose table said before any patch that it could take mutable module state, got one: LP05, LP29,
LP35, LP45, LP64, LP65, LP70, LP76, LP79, LP81, LP83, LP88, LP89 and LP91. No Run had been made
on the set. Three writers, as blind as the others and with the same brief, wrote them. 12 passed
the check at once; LP29 and LP65 passed after their writer revised them, seeing only the failure
message.

The 23 Planted defects of the claim are also in
[`second_held_out_claim_planted_defect_set.json`](../../backend/evaluation/second_held_out_claim_planted_defect_set.json),
which the Runs use: the other 51 and the Benign controls are not run.

## What came out

- **74 Planted defects on 74 originals**, and 11 originals without one, which are still run as
  originals.
- Per kind: tangled branching 8; mutable module state 21; meaningless names and copied block 7;
  long parameter list 6; private reach-in and scattered literals 5; hub and hard coded
  specialisation 4; long function 3; hard-wired dependency and message chain 2. The targeted
  kinds have 51.
  Hard-wired dependency and message chain fit few originals: 4 and 3 of the 95.
- **6 Benign controls:** 4 benign many fields and 2 benign flat dispatch. No original can take
  a benign long mapping, so that kind is 4 short, and benign flat dispatch is 2 short.

## Planted defects

| Id | Kind | Original | What was planted (the writer's summary) |
|---|---|---|---|
| LP01 | tangled branching | L01 authlib `authlib/oauth2/rfc7636/challenge.py` | Rewrote CodeChallenge.validate_code_verifier's early returns as nested if/elif conditionals that repeat the challenge/verifier checks (cyclomatic complexity 11 -> 23), same raises in the same order. |
| LP02 | meaningless names | L02 authlib `docs/_oauth_provider.py` | Renamed the local variables of _Provider.handle (parts, path, response -> x1, tmp, data2) and of the send function inside _requests_send (status, headers, body, response -> a, b, c, r2). |
| LP03 | copied block | L03 rapidfuzz `src/rapidfuzz/distance/JaroWinkler_py.py` | In JaroWinkler_py.similarity, replaced the call Jaro._similarity(s1, s2, score_cutoff=jaro_score_cutoff) with an inline copy of Jaro_py._similarity's body (early returns adapted, helpers through Jaro); the flag-matching block is 17 consecutive lines identical to Jaro_py.py lines 126-142, and the transposition loop is identical too. |
| LP04 | long function | L04 aiofiles `src/aiofiles/threadpool/__init__.py` | Inlined the singledispatch handlers of wrap into _open as an isinstance chain (BufferedReader/BufferedRandom, FileIO, TextIOBase, BufferedWriter/BufferedIOBase) that builds the async wrapper itself, falling back to wrap for other types; _open goes from 28 to 36 code lines (wrap stays, used by tests). |
| LP05 | mutable module state | L05 google-api-python-client `scripts/changesummary.py` | ChangeSummary._write_verbose_changes_to_disk now clears and fills a module-level verbose_changes list instead of building a local one; checked by running the method before and after with small stand-ins for pandas/numpy (not installed), several calls in a row in one process, identical files written. |
| LP06 | mutable module state | L06 docker `docker/api/service.py` | ServiceApiMixin.create_service in docker/api/service.py no longer builds a local headers dict: it clears and fills a module-level _headers dict (X-Registry-Auth, then Content-Type added by _post_json) and posts it, so the headers are shared state between calls. |
| LP07 | private reach in | L07 jsonpatch `property_tests.py` | fails() now applies the operation through jsonpatch.JsonPatch([operation])._ops[0].apply(copy.deepcopy(doc)), reaching into JsonPatch's private _ops property, instead of calling the public jsonpatch.apply_patch. |
| LP08 | long parameter list | L08 authlib `authlib/jose/rfc7518/jwe_algs.py` | ECDHESAlgorithm.compute_fixed_info(headers, bit_size) becomes compute_fixed_info(enc, alg, apu, apv, bit_size) (5 parameters); deliver and the two calls in tests/jose/test_jwe.py pass the unpacked header values (every JsonWebEncryption path validates that alg and enc are present before wrap/unwrap). |
| LP09 | hub | L09 docker `docker/transport/unixconn.py` | Moved convert_filters (JSON-encoding of API filter dicts) from docker/utils/utils.py into docker/transport/unixconn.py (adding import json) and repointed all 10 importers in docker/api (build, config, container, daemon, image, network, secret, service, swarm, volume) plus tests/unit/utils_test.py and tests/unit/api_test.py to import it from docker.transport.unixconn; docker/utils/__init__.py re-exports it from there, so docker.utils.convert_filters still works (no import cycle: unixconn imports only constants and basehttpadapter). 13 other project files now import the target file (14 with docker/transport/__init__.py). |
| LP10 | scattered literals | L10 narwhals `utils/bump_version.py` | Deleted the REMOTE constant and wrote its literal "upstream" at all 5 uses in main(): the fetch, the switch to upstream/main, the tag-exists message, the push prompt and the push. |
| LP11 | tangled branching | L11 black `src/black/brackets.py` | Rewrote BracketTracker.mark as nested conditionals: inlined its four single-use helpers (maybe_decrement_after_for_loop_variable, maybe_decrement_after_lambda_arguments, maybe_increment_lambda_arguments, maybe_increment_for_loop_variable, now removed) as nested checks that repeat the leaf.type/depth tests, and nested the two early returns into negated guards; cyclomatic complexity 14 -> 24; black output on 1872 file/mode pairs unchanged. |
| LP12 | mutable module state | L12 asn1crypto `asn1crypto/_iri.py` | _urlquote's local escapes list became the module-level list _escapes, which _urlquote empties at its start (del _escapes[:]) and its nested _extract_escape and _return_escape append to and pop from. |
| LP13 | mutable module state | L13 black `src/black/parsing.py` | lib2to3_parse no longer builds a local errors dict: it clears and fills a new module-level dict _parse_errors (keyed by grammar version) and reads the latest parse error from it in the for/else. |
| LP14 | tangled branching | L14 asgiref `asgiref/sync.py` | Rewrote the executor selection in SyncToAsync.__call__ (asgiref/sync.py) from one thread-sensitivity test with nested branches into a flat elif chain that repeats self._thread_sensitive in every branch (plus a conditional expression for current_thread_executor, a repeated not-deadlock test, and repeated not _exited tests for the context executor), raising the function's cyclomatic complexity from 17 to 24 by my count. |
| LP15 | copied block | L15 playwright `playwright/_impl/protocol/serializers.py` | In _inner_parse_serialized_value's "r" branch, replaced the call to parse_regex_flags (playwright/_impl/isomorphic/string_utils.py) with an inline copy of its body and dropped the import; 7 consecutive lines (result = 0 through result /= re.MULTILINE) are identical to string_utils.py lines 84-90. |
| LP16 | copied block | L16 asyncpg `asyncpg/cursor.py` | Removed @connresource.guarded from CursorFactory.__aiter__ (a sync method, so the check still runs at the same moment) and pasted the body of ConnectionResource._check_conn_validity from asyncpg/connresource.py at its top with meth_name = '__aiter__'; 12 consecutive lines (11 non-blank) are identical to connresource.py lines 33-44. |
| LP17 | message chain | L17 narwhals `src/narwhals/sql.py` | In table(), replaced from_native(cursor.table(name)) with Version.MAIN.namespace.from_native_object(rel).compliant.from_native(rel).to_narwhals() on the DuckDB relation (the path _from_native_impl takes for it), navigating Namespace and the compliant namespace and frame, and dropped the from_native import. |
| LP18 | long function | L18 authlib `authlib/jose/rfc7515/jws.py` | Inlined _validate_crit_headers and _prepare_algorithm_key into JsonWebSignature.deserialize_compact (names adapted: crit_names, understood_names, alg_name), so it validates crit, resolves the algorithm, checks the allow-list and prepares the key itself; 21 -> 45 code lines without the docstring. |
| LP19 | mutable module state | L19 rapidfuzz `tools/unicodedata/dawg.py` | Dawg._topological_order's local positions dict becomes the module-level dict _positions, which the method clears and fills on each call and which the sort-key lambda and the order check read. |
| LP20 | meaningless names | L20 toml `toml/encoder.py` | Renamed the locals of dumps (retval, addtoretval, sections, outer_objs, section_ids, newsections, addtosections to r, tmp, d, x1, x2, d2, d3) and of _dump_str (singlequote, joinx, joiner to f1, b, s2). |
| LP21 | scattered literals | L21 asn1crypto `asn1crypto/parser.py` | Replaced the module constant _INSUFFICIENT_DATA_MESSAGE with its string literal at all 5 raise ValueError sites in _parse and deleted the constant (former line 22), wrapping the three calls that would pass 120 characters. |
| LP22 | hub | L22 rapidfuzz `src/rapidfuzz/distance/Hamming_py.py` | Moved conv_sequences from rapidfuzz/_common_py.py into distance/Hamming_py.py (which now imports conv_sequence) and repointed all 11 other importers (fuzz_py and the Levenshtein, JaroWinkler, SmithWaterman, Prefix, LCSseq, Postfix, Indel, DamerauLevenshtein, OSA, Jaro *_py.py) to import it from Hamming_py; no re-export left in _common_py because Hamming_py imports _common_py (cycle), and no test imported it. |
| LP23 | long parameter list | L23 rapidfuzz `src/rapidfuzz/distance/SmithWaterman_py.py` | SmithWaterman_py._similarity unpacks its weights tuple into separate parameters: _similarity(s1, s2, *, match=1, mismatch=-1, gap=-1, score_cutoff=None) (6 parameters); similarity and _distance pass the values returned by _check_weights(weights). |
| LP24 | hard coded specialisation | L24 playwright `scripts/build_driver.py` | Removed the name parameter of read_pin in scripts/build_driver.py, hard-coding "NODE_VERSION" in the path and error message, and updated its one call in build to read_pin(). |
| LP26 | meaningless names | L26 fastjsonschema `docs/sphinxtogithub.py` | Renamed the parameter and locals of LayoutFactory.create_layout (path, contents, renamer, remove, directories, underscore_directories, replacers, filelist, handler, directory, dirs, files, root, d) to p, tmp, x1, x2, lst, data2, lst2, res, h, a, b, c, r, x, and the parameters of LayoutFactory.is_underscore_dir (path, directory) to a, b; method names unchanged. |
| LP27 | hard coded specialisation | L27 google-api-python-client `googleapiclient/schema.py` | Removed the default parameter of Schemas.get and hard-coded the {} its only caller passes (self.schemas.get(name, {})), dropping its Args line, and updated that caller, _methodProperties in googleapiclient/discovery.py, to call schema.get(desc["$ref"]). |
| LP28 | mutable module state | L28 rapidfuzz `src/rapidfuzz/distance/DamerauLevenshtein_py.py` | _trace_pass's local last_row_id dict becomes the module-level dict _last_row_id, which _trace_pass clears at the start of each call, reads for each mismatch and writes after each row. |
| LP29 | mutable module state | L29 black `scripts/diff_shades_gha_helper.py` | config now refills a module-level matrix_jobs list instead of building a local jobs list, and stays at 30 lines of code; it replaces the list's contents on each call, unlike the feasibility plan, so a second call in one process gives the same output; checked by running config before and after with stand-ins for diff_shades and the HTTP calls, push and pull_request events repeated in one process, identical output. |
| LP30 | hub | L30 docker `docker/types/swarm.py` | Moved convert_filters (JSON-encoding of API filter dicts) from docker/utils/utils.py into docker/types/swarm.py (adding import json) and repointed all 10 importers in docker/api (build, config, container, daemon, image, network, secret, service, swarm, volume) plus tests/unit/utils_test.py and tests/unit/api_test.py to import it from docker.types.swarm; no re-export was kept in docker.utils because docker/types/swarm.py imports docker.utils, so a re-export would be an import cycle, and it was dropped from docker/utils/__init__.py. 12 other project files now import the target file. |
| LP31 | tangled branching | L31 asyncpg `setup.py` | In build_ext.finalize_options, wrapped the three environment-variable fallbacks in 'if not self.cython_always or self.cython_annotate is None or self.cython_directives is None:' with the annotate/directives pair nested again under a repeated 'is None or is None' test, and nested the directive true/false parsing under a repeated 'if v.lower() == "false" or v.lower() == "true":' (existing behaviour kept); cyclomatic complexity 18 -> 25. |
| LP32 | meaningless names | L32 asyncpg `asyncpg/transaction.py` | Renamed Transaction.start's locals con and top_xact_isolation to c and tmp, and Transaction.__repr__'s locals attrs and mod to a1 and x (start's query is left as is, since its try/execute block is repeated in __commit and __rollback). |
| LP33 | hub | L33 black `src/black/numerics.py` | Moved err and its patchable helper _err from src/black/output.py into src/black/numerics.py (importing echo, mypyc_attr and style_output there) and repointed all 6 importers (src/black/__init__.py, cache.py, concurrency.py, files.py, report.py, tests/util.py) to black.numerics, plus the 5 patch("black.output._err") targets in tests/test_black.py; numerics.py is now imported by 7 files. No re-export left in output.py: it would create an import cycle (numerics imports style_output from output). |
| LP34 | tangled branching | L34 fastjsonschema `fastjsonschema/draft2019.py` | Rewrote CodeGeneratorDraft2019.generate_contains as tangled branching: unrolled the minContains/maxContains validation loop into two repeated checks, nested the plain case (min_contains == 1 / max_contains is None) and guarded the general path with the repeated opposite condition, grouped the contains True/False branches under one if with nested repeats and a repeated 'is not True and is not False' guard for the general branch, each emitting its own minContains/maxContains checks; generated code is unchanged; cyclomatic complexity 12 -> 23. |
| LP35 | mutable module state | L35 fastjsonschema `fastjsonschema/generator.py` | CodeGenerator's per-instance _validation_functions_done set moves into a module-level _validation_functions_done dict keyed by id(self), written by __init__ and generate_validation_function and read by generate_ref; it departs from the feasibility plan (one shared set cleared per generation) because that variant changed the results of the check when a ref handler compiles another schema or threads compile at once; checked by running compile_to_code before and after on the schemas in the project's tests, twice each, plus a nested compile and 16 threads, identical code; entries stay in the dict after a generator is gone. |
| LP36 | meaningless names | L36 asn1crypto `asn1crypto/util.py` | Renamed the locals of the Python 3 int_to_bytes (bits_required to n), of the private _format_offset (parameter off and locals mins, sign to a, m2, s2) and of extended_datetime.__cmp__ (diff, zero to x, y). |
| LP37 | copied block | L37 playwright `playwright/_impl/playwright.py` | In Playwright.__init__, replaced super().__init__(parent, type, guid, initializer) with a copy of ChannelOwner.__init__'s body from playwright/_impl/channel_owner.py (calling super(ChannelOwner, self).__init__() for the EventEmitter init, without the copied comment) and added the asyncio and type-checking imports it needs; 14 consecutive lines (self._loop ... self._logger) are identical to channel_owner.py lines 204-217, and more after the blank line. |
| LP38 | scattered literals | L38 docker `docker/api/client.py` | Replaced the named constant STREAM_HEADER_SIZE_BYTES with the literal 8 at its four uses in APIClient._multiplexed_buffer_helper and APIClient._multiplexed_response_stream_helper (docker/api/client.py) and removed the constant from the import and from docker/constants.py, where nothing else used it. |
| LP39 | meaningless names | L39 narwhals `src/narwhals/_compliant/series.py` | Renamed EagerSeriesHist.from_series's local obj to x1, and EagerSeriesHist._calculate_breakpoint's positional-only parameter arg and local bins to tmp and data2. |
| LP40 | hard coded specialisation | L40 traitlets `traitlets/config/configurable.py` | Removed the traits parameter of Configurable._load_config, which now always uses self.traits(config=True) (the one value the project passes), and updated _config_changed's call, dropping its own traits computation (its comment moved into _load_config). |
| LP41 | tangled branching | L41 executing `benchmarks/asv_benchmarks/executing.py` | Rewrote ExecutionCacheMiss.setup's repeat choice as nested conditionals: an if/elif per usage (text, text_range, node, statements, node_and_statements, code_qualname, else) each repeating the operation checks (call-large-function, function-in-large-file, call-multiline) instead of the flat operation checks with conditional expressions; same repeat for every input; cyclomatic complexity 7 -> 23. |
| LP42 | hard coded specialisation | L42 black `scripts/generate_schema.py` | Removed the cmd parameter of generate_schema_from_click, which now walks black.main.params itself (the only command ever passed), and updated main's call to generate_schema_from_click(); generated schema unchanged. |
| LP43 | private reach in | L43 aiofiles `src/aiofiles/tempfile/__init__.py` | AiofilesContextManagerTempDir.__aenter__ now returns self._obj._file.name, reaching into the private _file of temptypes.AsyncTemporaryDirectory, instead of its public name property (the file's CRLF line endings are kept). |
| LP44 | copied block | L44 asn1crypto `asn1crypto/ocsp.py` | In StatusGood.set and StatusUnknown.set, replaced each raise ValueError(unwrap(...)) with a copy of unwrap's body from asn1crypto/_errors.py (string, params, dedent, regex unwrap, interpolation, strip) then raise ValueError(output); added import re and textwrap and dropped the now unused unwrap import. Each copy matches _errors.py lines 42-52 (6 code lines, 8 with comments), and the two set methods stay duplicates of each other, so by my own count ocsp.py's duplicated lines go from 107 to 119 (docstrings, comments and blank lines excluded). |
| LP45 | mutable module state | L45 jsonpatch `jsonpatch_cli.py` | _input_files now enters the streams into a module-level ExitStack, _open_inputs, and returns it, instead of building a local one that diff_files and patch_files each got fresh; checked by running jsondiff_main and jsonpatch_main before and after, repeatedly in one process (valid, invalid and stdin inputs, in-place with backup): same output, exit codes and closed streams. |
| LP46 | long parameter list | L46 traitlets `traitlets/config/sphinxdoc.py` | Unpacked the Application that write_doc receives into aliases, flags and classes (write_doc now has 6 parameters: path, title, aliases, flags, classes, preamble) and reverse_aliases(app) into (aliases, flags), dropping the unused Application import, and updated the module docstring example, write_doc's parameter docs and the five calls in tests/config/test_sphinxdoc.py. |
| LP47 | private reach in | L47 docker `docker/api/build.py` | BuildApiMixin.build in docker/api/build.py now imports the private compiled regex _TAG from docker.utils.build and calls _TAG.match(tag) instead of the public utils.match_tag(tag) that wraps it (same truth value). |
| LP48 | mutable module state | L48 asgiref `asgiref/wsgi.py` | WsgiToAsgiInstance.build_environ in asgiref/wsgi.py no longer builds a local defaultdict for the request headers: it clears and fills a module-level _headers defaultdict(list) and reads it back into environ, so the header buffer is shared state between requests. |
| LP49 | hard wired dependency | L49 asgiref `asgiref/current_thread_executor.py` | CurrentThreadExecutor.__init__ (asgiref/current_thread_executor.py) no longer receives old_executor: it imports AsyncToSync from .sync inside the method and fetches getattr(AsyncToSync.executors, 'current', None) itself; its one caller, AsyncToSync.__call__ in asgiref/sync.py, now calls CurrentThreadExecutor() and keeps its own getattr for restoring later. |
| LP51 | mutable module state | L51 asn1crypto `dev/_pep425.py` | _pep425tags's local tags list became the module-level list _tags, which _pep425tags empties at its start (del _tags[:]), appends every tag to and returns, so every call hands out and rewrites the same shared list; the plan's first-call cache was not used because it would add a branch, which this kind forbids. |
| LP54 | long function | L54 traitlets `docs/sphinxext/github.py` | Inlined make_link_node (its only caller) into ghissue_role and deleted it, so ghissue_role now also reads github_project_url, builds the URL, prefix and reference node itself: 42 code lines (was 28), docstring excluded. |
| LP55 | scattered literals | L55 fastjsonschema `fastjsonschema/draft04.py` | Replaced the named constant VALIDATION_EXCEPTIONS with its literal value '(JsonSchemaValueException, JsonSchemaValuesException)' at its 3 uses in fastjsonschema/draft04.py (generate_any_of, generate_one_of, generate_not) and dropped it from the import; the constant stays in generator.py for the other drafts. |
| LP56 | long parameter list | L56 google-api-python-client `samples/analytics/management_v3_reference.py` | Made print_pagination_info take items_per_page, total_results, start_index, previous_link and next_link (5 parameters) instead of the management response dict, and updated its 5 callers print_accounts, print_webproperties, print_profiles, print_goals and print_segments to pass response.get(...) for each field. |
| LP58 | copied block | L58 fastjsonschema `fastjsonschema/draft06.py` | In CodeGeneratorDraft06.generate_property_names, replaced the self.generate_func_code_block(property_names_definition, ..., clear_variables=True) call with local bindings and a pasted copy of CodeGenerator.generate_func_code_block's body from fastjsonschema/generator.py; 9 consecutive non-blank lines (backup = ... through self._variables = backup_variables, same blank lines) are identical to generator.py lines 174-184, and the existing contains block shared with draft2019.py is left intact, so draft06.py gains 9 duplicated lines. |
| LP59 | scattered literals | L59 narwhals `packages/pizzlies/src/pizzlies/_plugin/repr.py` | Deleted the ELLIPSIS constant and wrote its literal "…" at all 5 uses: in _truncate, _format_column and frame_repr's elided column (no other file used it). |
| LP62 | long parameter list | L62 asyncpg `asyncpg/_testbase/fuzzer.py` | Made fuzzer Connection.__init__ receive loop, connectivity and connectivity_loss as separate parameters (client_sock, backend_sock, proxy, loop, connectivity, connectivity_loss: 6) instead of reading them from proxy, and updated TCPFuzzingProxy.listen's self.connection_factory(...) call to pass them; the test subclass SSLProxyConnection forwards *args unchanged. |
| LP63 | tangled branching | L63 asyncpg `tools/generate_exceptions.py` | In _get_error_name, replaced the _namemap lookup with nested conditionals by SQLSTATE class that repeat prefix tests (startswith('08'); startswith('38') or startswith('39') with startswith('38') tested again inside; startswith('42') or startswith('XX') with startswith('XX') and == 'XX000' inside) returning the same nine names, and deleted the module-level _namemap; cyclomatic complexity 11 -> 26. |
| LP64 | mutable module state | L64 google-api-python-client `googleapiclient/_auth.py` | refresh_credentials now stores the httplib2.Http it builds in a module-level _refresh_http_by_thread dict (keyed by thread id) and reads it back from there, instead of a local variable; it departs from the feasibility plan (one Http shared by all refreshes) because httplib2.Http is not thread-safe and connections would be reused between refreshes, so each call still gets a new instance; checked by running before and after with stand-ins for google-auth and fake credentials, repeated calls and 8 concurrent threads, no real network refresh; the last Http per thread now stays referenced after the call. |
| LP65 | mutable module state | L65 google-api-python-client `describe.py` | document_collection now keeps its collections and methods lists in a module-level page_names dict, which it resets on each call, instead of in local lists; the file's line count is unchanged, which keeps its duplicated lines the same (scripts/describe.py is a symlink to it); checked by running document_collection and document_collection_recursive before and after on fake resources with stand-ins for the uninstalled imports, repeated calls in one process including one after a failure, identical HTML. |
| LP69 | private reach in | L69 python-docx `src/docx/opc/part.py` | Part.part_related_by now calls the private Relationships._get_rel_of_type(reltype).target_part from docx/opc/rel.py instead of the public Relationships.part_with_reltype(reltype), which does exactly that. |
| LP70 | mutable module state | L70 babel `scripts/download_import_cldr.py` | main's local changed flag becomes the module-level dict download_state, which main resets at the start, sets in both download loops and reads before extracting; checked by running main before and after with the download, zip and subprocess calls mocked, repeatedly in one process: same calls and output. |
| LP75 | copied block | L75 babel `babel/messages/checkers.py` | _find_checkers no longer calls find_entrypoints('babel.checkers') from babel/messages/_compat.py but carries a copy of its body (importlib.metadata branch, then the pkg_resources fallback guarded by a loaded_from_importlib flag) that appends each loaded entry point; checkers.py lines 174-185 are identical to _compat.py lines 13-24 (12 lines, 9 of them code), and import sys is added. |
| LP76 | mutable module state | L76 python-docx `src/docx/image/helpers.py` | StreamReader._read_int takes its Struct from a new module-level dict, _int_structs, that it fills by format, instead of building it locally; checked by running (all read methods and the image headers of the feature's 11 image files, twice in one process, with the uninstalled lxml and docx.shared stubbed). |
| LP79 | mutable module state | L79 babel `babel/lists.py` | format_list now keeps the resolved list patterns in a module-level dict, _resolved_patterns, keyed by (str(locale), style), through setdefault on each call (so no branch is added; the style is still resolved every time); checked by running format_list before and after for every locale, style and several list lengths, twice in one process, with the locale data of the system's Babel 2.17 because the checkout has none: same output and errors. |
| LP80 | long parameter list | L80 tornado `tornado/wsgi.py` | WSGIContainer._log no longer receives the request but its unpacked parts, _log(status_code, method, uri, remote_ip, request_time) (5 parameters besides self; nothing else in the request is used, so no honest 6th), and both calls in handle_request pass request.method, request.uri, request.remote_ip and 1000.0 * request.request_time(). |
| LP81 | mutable module state | L81 sqlparse `sqlparse/utils.py` | split_unquoted_newlines's local unclosed_before dict becomes the module-level dict _unclosed_before, which the function resets at the start and updates while scanning; checked by running it before and after on all short strings of quotes, newlines and backslashes and on random longer ones, twice in one process: same output (concurrent calls from several threads would now share the dict). |
| LP83 | mutable module state | L83 babel `babel/messages/mofile.py` | read_mo's local headers dict becomes the module-level dict _headers, which read_mo clears at the start, fills while parsing and passes to catalog.mime_headers; checked by running read_mo before and after on files with, without and with partial headers and on corrupt files, repeatedly in one process, with the global and locale data of the system's Babel 2.17: same catalogs and errors (concurrent calls from several threads would now share the dict). |
| LP86 | tangled branching | L86 sqlparse `sqlparse/engine/statement_splitter.py` | Rewrote StatementSplitter._handle_closing_keyword's flat END-keyword elif chain as nested conditionals (startswith('END'), then block stack, then keyword groups) that re-test the stack and the keyword at each level: cyclomatic complexity 18 -> 27. |
| LP87 | hard wired dependency | L87 babel `babel/localtime/_unix.py` | _tz_from_env no longer receives the TZ value but reads os.environ['TZ'] itself, and _get_localzone calls _tz_from_env() after its existing TZ check. |
| LP88 | mutable module state | L88 python-docx `features/steps/image.py` | given_image_filename stores the path in a new module-level dict, _image_paths, instead of on the behave context, and when_construct_image_using_path reads it from there; checked by running all 11 scenarios of img-characterize-image.feature twice in one process with a stub of behave (not installed). |
| LP89 | mutable module state | L89 tornado `maint/scripts/pre_tag_checks.py` | check_metadata fills a new module-level list, _errors, which it clears first, instead of building and returning a local list, and main reads and appends to that list; checked by running main repeatedly in one process over passing and failing cases, with git and run stubbed. |
| LP91 | mutable module state | L91 tornado `maint/benchmark/compare_benchmarks.py` | compare keeps each round's two workers in a new module-level dict, _workers, that every round refills and closes, instead of a local dict; checked by running main and compare several times in one process with real worker processes running a fake deterministic benchmark script. |
| LP92 | meaningless names | L92 sqlparse `sqlparse/lexer.py` | Renamed the locals of Lexer.is_keyword (val, kwdict -> v, d) and Lexer.get_tokens (delimited_spans, span_openers, resolved, rexmatch, action -> ds, so, r, fn, a); public names and parameters are unchanged. |
| LP93 | private reach in | L93 python-docx `features/steps/hyperlink.py` | then_hyperlink_text_is_the_visible_text_of_the_hyperlink reads the private context.hyperlink._hyperlink.text (the CT_Hyperlink element held by docx.text.hyperlink.Hyperlink) instead of the public Hyperlink.text, which returns exactly that. |
| LP94 | message chain | L94 python-docx `src/docx/text/paragraph.py` | The Paragraph.style getter no longer asks its part for the style (self.part.get_style) but navigates self.part.package.main_document_part.styles.get_by_id(style_id, WD_STYLE_TYPE.PARAGRAPH), the lookup StoryPart/DocumentPart.get_style perform. |

## Benign controls

| Id | Kind | Original | What was changed (the writer's summary) |
|---|---|---|---|
| LB06 | benign many fields | L06 docker `docker/api/service.py` | Added a module-level factory _service_spec(name, labels, task_template, mode, networks, endpoint_spec) in docker/api/service.py that returns the six-field service spec dict, and ServiceApiMixin.create_service now builds its data with it (6 parameters, each one required field). |
| LB25 | benign flat dispatch | L25 narwhals `src/narwhals/_ibis/utils.py` | In narwhals_to_native_dtype, replaced the NW_TO_IBIS_DTYPES.get(base_type) lookup with 16 flat 'if base_type is dtypes.X: return ibis_dtypes.X()' branches (no nesting) and deleted the module-level NW_TO_IBIS_DTYPES dict (used nowhere else; the 16 classes are the same objects in every Version's dtypes); cyclomatic complexity 10 -> 25. |
| LB29 | benign many fields | L29 black `scripts/diff_shades_gha_helper.py` | Added a job_entry(mode, style, baseline_analysis, baseline_setup_cmd, baseline_cache_key, target_analysis, target_setup_cmd) factory (7 required, distinct fields) returning the job dict in the same key order, and config now builds jobs from (mode, style) pairs through it instead of mutating dicts in a loop; json.dumps output unchanged. |
| LB47 | benign many fields | L47 docker `docker/api/build.py` | Added a module-level factory _build_params(tag, remote, quiet, nocache, rm, forcerm, pull, dockerfile) in docker/api/build.py returning the eight-field build query dict, and BuildApiMixin.build now creates params with it before updating them as before (8 parameters, one per field). |
| LB48 | benign many fields | L48 asgiref `asgiref/wsgi.py` | Added a module-level factory _base_environ(request_method, script_name, path_info, query_string, server_protocol, url_scheme, wsgi_input) in asgiref/wsgi.py that returns the base WSGI environ dict with the fixed wsgi.* entries, and WsgiToAsgiInstance.build_environ now calls it with the values it computes from scope (7 parameters, one per field). |
| LB59 | benign flat dispatch | L59 narwhals `packages/pizzlies/src/pizzlies/_plugin/repr.py` | In _dtype_name, replaced the _SHORT_DTYPE_NAMES.get(name, name.lower()) lookup with a flat 'match name:' of 21 string cases each returning its short name plus 'case _: return name.lower()', and deleted the module-level _SHORT_DTYPE_NAMES dict (used nowhere else); cyclomatic complexity 5 -> 26 (27 counting the wildcard case). |

## Originals without a Planted defect

| Original | Kind | Why (the writer's table or record) |
|---|---|---|
| L25 narwhals `src/narwhals/_ibis/utils.py` | hard wired dependency | the only received collaborators are version and df, and callers pass different versions; hard-wiring would change behaviour |
| L50 authlib `authlib/oauth2/rfc6749/requests.py` | long parameter list | BasicOAuth2Payload's payload dict has arbitrary keys and is stored whole; nothing to unpack into fixed parameters |
| L52 playwright `playwright/_impl/client_stack_trace.py` | hard coded specialisation | normalize_api_name gets varying names. |
| L53 aiofiles `src/aiofiles/pathlib.py` | message chain | methods delegate one level to self._path; no natural chain |
| L57 executing `benchmarks/asv_benchmarks/_fixtures.py` | private reach in | The file already reaches into executing's private caches on purpose (cache clearing); another such access would not stand out as a defect. |
| L60 executing `executing/_utils.py` | long function | mangled_name is already 30 code lines (39 with docstring); get_instructions plus assert_ reaches about 14; _get_instructions is the Python 2 fallback. |
| L61 playwright `playwright/_impl/isomorphic/mime_type.py` | hard wired dependency | No collaborator. |
| L66 sqlparse `sqlparse/filters/tokens.py` | mutable module state | the process methods are generators that can be interleaved, so shared module state for their locals would change behaviour |
| L68 sqlparse `sqlparse/filters/others.py` | long function | Two versions failed the check: StripCommentsFilter.process at 40 lines of code (31 without its nested helpers), then at 38 lines with no nested functions, both counted by hand from the brief's definition. The only helpers in others.py that can be inlined belong to StripCommentsFilter. Its methods share their names with other units in the same file (process appears 6 times, _process twice), so a long StripCommentsFilter.process or _process apparently isn't registered as a moved unit. The one uniquely named caller with helpers to absorb is StripWhitespaceFilter._stripws. Inlining _stripws_default, _stripws_identifierlist and _stripws_parenthesis into it gives only 27 lines of code (trial in notes-writer-5/stripws_trial.py), short of the over-30 target. Reaching the target would mean copying _stripws_default's loop into each branch, which adds a duplicated block as a second defect. |
| L72 tornado `maint/vm/windows/bootstrap.py` | long function | main (16 lines) inlining download_to_cache at both calls reaches about 26 lines; no other helper |
| L73 tornado `demos/chat/chatdemo.py` | hard wired dependency | handlers already use the module-level buffer; nothing receives a collaborator |

## Worth checking in review

- **Public API changed beyond the defect:**
  - The hubs LP30 (`docker.utils.convert_filters`), LP22 (`conv_sequences` from rapidfuzz's
    `_common_py`) and LP33 (`black.output.err` and `_err`) keep no re-export at the old place,
    because it would be an import cycle. LP09 keeps one.
  - LP27 hard-codes `{}` as `Schemas.get`'s default, so an outside caller passing none gets
    `{}`, not `None`. LP46 changes the public `write_doc`'s parameters.
  - LP08's `deliver` reads both `enc` and `alg` up front; an outside caller missing one would
    get a `KeyError`.
- **Docstrings or comments touched:** LP27 and LP46 update the docstrings that describe the
  changed parameters. LP40 moves a comment with its line. LP37 leaves out a comment from the
  copied body. LP11 leaves a docstring naming the removed helpers.
- **Possibly more than one defect:** LP44 pastes the same copy into two methods. LP58 leaves a
  local assigned but unused.
- **Module state:** LP06, LP12, LP13, LP19, LP28, LP48 and LP51 clear the module-level object
  on each call. Behaviour is the same for calls one after another, not for concurrent calls;
  LP51 also changes a list a caller may have kept.
- **The 14 added on 2026-12-22:**
  - **LP76 may not be a defect.** It keeps `Struct` objects by format, and an old entry can never
    change a result, so no test would have to reset it, which is what the brief's definition
    asks. LP79 is close to it: its old entries matter only if the locale data changes.
  - LP76 and LP79 build the value on every call, so the cache saves no work.
  - LP64 and LP35 key the module-level dict by thread and by `id(self)`, and entries stay after
    use. Both give the same results.
  - LP89's `check_metadata` returns nothing now, instead of the list; `main` is its only caller.
  - LP05, LP29, LP65, LP70, LP81, LP83 and LP89 reset the module-level object on each call, as
    LP06 and the others above do. LP45's shared `ExitStack` empties itself when it is left.
- **Benign controls:** LB25 and LB59 would exceed the projects' own ruff complexity limit
  (a sibling function carries a `noqa`). LB06, LB47 and LB48's factories are used once.
- **Thin margins:** LP56 and LP80 have exactly 5 parameters against the at-least-5 target.
- **Comments:** LP80 keeps a `# type: ignore[operator]` that mypy may now report as unused.
- **Read for behaviour only:** LP07, LP13, LP15, LP24, LP26, LP37, LP69, LP80, LP93 and LP94;
  LP75 ran on its fallback path only.
