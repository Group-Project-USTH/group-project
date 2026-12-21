# The held-out planted-defect set

41 Planted defects and 3 Benign controls in copies of the held-out
originals, written on 2026-12-21 under [`held-out-study.md`](held-out-study.md) and its
deviations 2 to 4. They are listed in
[`backend/evaluation/held_out_planted_defect_set.json`](../../backend/evaluation/held_out_planted_defect_set.json),
and the patches are in
[`backend/evaluation/held_out_planted_defects/`](../../backend/evaluation/held_out_planted_defects/).
`maintainability-lens check-planted-defects` says `ok` for every one.

Four agents running Claude wrote the patches, one per group of projects. They worked from a
brief that held the kind definitions and the writing rules, in copies of the projects outside
this repo. They did not read this repo, the skill, the rubric, any Finding or the 2026-12-17
review. Where a patch failed the check, the writer saw only the failure message.

Behaviour was checked by reading the code. Where noted in the writers' summaries, it was also
checked by comparing outputs before and after. The projects' test suites were mostly not run:
pytest and several dependencies were not installed.

## How the set came out short

- **52 originals were drawn**, and the 12 kinds were dealt to them.
- **First round:** the writers planted 35. They reported most of the rest as impossible in
  small files that lack what the kind needs.
- **Swaps (deviation 4):** each writer filled a table of which kinds each of its originals
  could take. The swap rule then made 10 swaps
  ([`held_out_feasibility.json`](../../backend/evaluation/held_out_feasibility.json)). 8 of
  them replaced a patch that had passed.
- **Second round:** 4 of the swapped patches proved impossible when written (H11, H22, H39,
  H41).

The result is 41 Planted defects on 41 originals: 2 hubs, and 3 or 4
of every other kind. There are 3 Benign controls: no original can take a benign
flat dispatch, and only one can take each of the others.

## Planted defects

| Id | Kind | Original | What was planted (the writer's summary) |
|---|---|---|---|
| HP01 | long function | H01 google-genai `google/genai/_gaos/utils/url.py` | Inlined the globals pass of _populate_path_params into generate_url, which now walks the globals model's fields and serializes their path params itself, so generate_url grows from 15 to 78 lines of code while _populate_path_params keeps serving the first pass. |
| HP02 | message chain | H02 mpmath `mpmath/ctx_iv.py` | In ivmpc.__contains__, the containment test no longer asks each part interval whether it contains the other but navigates through s.real/s.imag and t.real/t.imag to their endpoint intervals (.a/.b) and compares them. |
| HP03 | copied block | H03 contourpy `lib/contourpy/array.py` | In codes_from_offsets, the call to check_offset_array (lib/contourpy/typecheck.py) is replaced by a copy of its 8-line body. |
| HP04 | hard coded specialisation | H04 langchain `libs/core/langchain_core/language_models/_utils.py` | Removed the output_version parameter of _update_message_content_to_blocks and hard-coded 'v1' (the value every caller passed), updating its six callers in chat_models.py (stream, astream, _generate_with_cache, _agenerate_with_cache). |
| HP05 | private reach in | H05 gitpython `git/index/fun.py` | run_commit_hook now reads IndexFile's private slot index._file_path for GIT_INDEX_FILE instead of its public path property. |
| HP06 | hard coded specialisation | H06 mpmath `mpmath/calculus/polynomials.py` | Removed the cleanup parameter of polyroots and hard-coded the cleanup of small real or imaginary parts (the value every caller passes, True); dropped cleanup=True from the six calls in mpmath/tests/test_calculus.py. |
| HP07 | meaningless names | H07 langchain `libs/langchain/langchain_classic/embeddings/base.py` | Renamed the private helper _check_pkg to _do_it (parameter x2, local tmp2) and the locals of init_embeddings (providers, model_name, pkg) to tmp, x1 and data; public parameters unchanged. |
| HP08 | scattered literals | H08 pre-commit `pre_commit/languages/ruby.py` | Replaced the ENVIRONMENT_DIR constant with its literal 'rbenv' at its three uses in in_env, _install_rbenv and install_environment; the constant stays defined because repository.py reads lang.ENVIRONMENT_DIR. |
| HP09 | mutable module state | H09 gitpython `gitdb/gitdb/fun.py` | create_pack_object_header now fills a shared module-level bytearray _pack_header_buffer, cleared on each call, instead of building its header in a local bytearray. |
| HP10 | copied block | H10 langchain `libs/langchain/langchain_classic/chains/conversational_retrieval/base.py` | In BaseConversationalRetrievalChain.save, replaced the super().save(file_path) call with a copy of Chain.save's body from chains/base.py (memory check, model_dump, path handling, json/yaml dump), adding the json and yaml imports. |
| HP12 | tangled branching | H12 google-genai `google/genai/_gaos/types/interactions/computeruse.py` | Rewrote ComputerUse.serialize_model's flat key and filter expressions as nested if/elif branches that repeat the skip-filter checks per key case and the value checks per naming mode, raising its cyclomatic complexity to 25. |
| HP13 | meaningless names | H13 prometheus-client `prometheus_client/mmap_dict.py` | Renamed the parameters and locals of the module-level _read_all_values (data/used/pos/encoded_len/encoded_key/padded_len/value/timestamp -> buf/n/p/x1/tmp/x2/v1/v2) and the locals of MmapedDict._init_value (encoded/padded/value -> data2/tmp/x), updating the keyword call in MmapedDict._read_all_values. |
| HP14 | message chain | H14 gitpython `git/repo/fun.py` | _tree_path now reaches Git through repo.odb.git() (a new GitCmdObjectDB.git accessor) instead of asking the repo for repo.git directly. |
| HP15 | copied block | H15 gitpython `gitdb/gitdb/db/base.py` | Replaced the import of force_text from gitdb.utils.encoding with a verbatim module-level copy of that function in gitdb/db/base.py, used by FileDBBase.db_path and CompoundDB.partial_to_complete_sha_hex. |
| HP16 | hard wired dependency | H16 opentelemetry-instrumentation `instrumentation/opentelemetry-instrumentation-redis/src/opentelemetry/instrumentation/redis/__init__.py` | _instrument_client now takes the tracer_provider and builds its own tracer by calling RedisInstrumentor._get_tracer instead of receiving the Tracer, and RedisInstrumentor.instrument_client passes the provider instead of a tracer. |
| HP18 | hard wired dependency | H18 pre-commit `pre_commit/git.py` | git.no_git_env no longer receives the environment (_env) but reads os.environ itself; updated its callers that passed one (languages/golang.py install_environment, tests/git_test.py test_no_git_env). |
| HP19 | scattered literals | H19 pre-commit `pre_commit/clientlib.py` | In CONFIG_REPO_DICT, replaced the LOCAL and META constants with their literal values 'local' and 'meta' at all four uses in clientlib.py (the constants stay defined because repository.py, gc.py and autoupdate.py import them). |
| HP20 | long function | H20 identify `identify/identify.py` | Inlined the private helpers _parse_nix_shebang and _shebang_split into parse_shebang (removing both), so parse_shebang grows from 19 to 40 lines of code and also handles the nix-shell continuation lines. |
| HP21 | mutable module state | H21 xlsxwriter `xlsxwriter/url.py` | Url._parse_url now writes the external link's file URL into a module-level dict _external_link_parts and reads it back from there, instead of keeping it in the local file_url. |
| HP23 | long parameter list | H23 opentelemetry-instrumentation `resource/opentelemetry-resourcedetector-gcp/src/opentelemetry/resourcedetector/gcp_resource_detector/__init__.py` | _faas_resource no longer receives an extra_attrs mapping but three more parameters (faas_version, job_execution, job_task_index; six in all) that it adds to the attributes when not None, and its five callers (_cloud_run_resource, _cloud_functions_resource, _cloud_run_job_resource, _cloud_run_worker_pool_resource, _cloud_run_instance_resource) pass the values separately. |
| HP24 | hub | H24 pre-commit `pre_commit/languages/haskell.py` | Moved the envcontext context manager from pre_commit/envcontext.py into pre_commit/languages/haskell.py and repointed all its importers (commands/hook_impl.py, the 14 other language modules and 13 test files) to import it from pre_commit.languages.haskell. |
| HP25 | meaningless names | H25 google-genai `google/genai/_gaos/utils/eventstreaming.py` | Renamed the local variables of _parse_event (block, lines, publish, event, data_parts, line, delim, field, value, has_data, data, out, out_dict) and the parameters and locals of the private _peek_sequence (position, buffer, sequence, i, seq) to meaningless names such as tmp, lst, flag, obj, x, n, s1, s2, res, d, a, b, c. |
| HP26 | message chain | H26 opentelemetry-instrumentation `instrumentation/opentelemetry-instrumentation-django/src/opentelemetry/instrumentation/django/middleware/sqlcommenter_middleware.py` | _QueryWrapper.__call__ now reaches the database engine by navigating context['cursor'].db.settings_dict (cursor, then its connection, then its settings) instead of using the connection the execute-wrapper context hands it directly. |
| HP27 | long parameter list | H27 xlsxwriter `xlsxwriter/vml.py` | Unpacked the Image that Vml._write_image_shape received into separate name, width, height, x_dpi, y_dpi, ref_id and position parameters (9 in all), updated its caller _assemble_xml_file to pass the image's fields, and dropped the now-unused Image import. |
| HP28 | mutable module state | H28 contourpy `lib/contourpy/util/mpl_renderer.py` | MplRenderer.grid no longer builds a local kwargs dict for its plot calls; it writes color and alpha into a new module-level dict _grid_kwargs (overwriting alpha for the quad_as_tri lines) and plots with it. |
| HP29 | private reach in | H29 prometheus-client `prometheus_client/multiprocess.py` | MultiProcessCollector._accumulate_metrics now tests the most-recent gauge modes against the private class attribute Gauge._MOST_RECENT_MODES from metrics.py instead of its own ('mostrecent', 'livemostrecent') tuple. |
| HP30 | hard coded specialisation | H30 opentelemetry-instrumentation `instrumentation/opentelemetry-instrumentation-pymssql/src/opentelemetry/instrumentation/pymssql/__init__.py` | PyMSSQLInstrumentor.instrument_connection no longer takes a tracer_provider parameter and always passes tracer_provider=None (the global provider, the only value the project's own callers use) to dbapi.instrument_connection. |
| HP32 | long function | H32 gitpython `git/objects/tree.py` | Inlined the per-token child lookup that Tree.join did through tree[token] (Tree.__getitem__ -> join) into join's path walk, so join scans each tree's cache and builds the child object itself, growing to 33 lines of code. |
| HP33 | hard wired dependency | H33 sentry-sdk `sentry_sdk/integrations/pydantic_ai/__init__.py` | register_hooks no longer receives the Hooks collaborator but imports pydantic_ai.capabilities.Hooks and builds its own instance, and PydanticAIIntegration.setup_once now just calls register_hooks() inside its ImportError guard. |
| HP34 | long parameter list | H34 prometheus-client `prometheus_client/exposition.py` | generate_latest's inner sample_line now takes the Sample's name, labels, value and timestamp as four separate parameters (six in all) instead of the Sample itself, and both of its call sites unpack the sample. |
| HP35 | tangled branching | H35 mpmath `mpmath/libmp/libintmath.py` | Rewrote jacobi_symbol's guard clauses and flat checks as one nested if/else tree that re-tests s before s % 2, wraps the loop in a repeated m != 1 test and spells out n % 8 in [3, 5] as two comparisons (cyclomatic complexity 17 -> 22). |
| HP36 | tangled branching | H36 sentry-sdk `sentry_sdk/integrations/openai_agents/spans/ai_client.py` | ai_client_context's flat request-model if/elif chain and its flat model-setting checks are rewritten as nested conditionals that re-test agent.model, isinstance and _sentry_request_model and repeat the temperature/top_p checks under both arms of a presence/frequency-penalty test (cyclomatic complexity 15 -> 23). |
| HP37 | long function | H37 prometheus-client `prometheus_client/metrics.py` | Inlined Histogram._prepare_buckets (bucket parsing and NaN/order/+Inf/size validation) into Histogram.__init__ and removed the helper, so __init__ grows from 23 to 32 lines of code and both validates buckets and initialises the metric. |
| HP38 | message chain | H38 xlsxwriter `xlsxwriter/contenttypes.py` | ContentTypes._add_image_types now receives the Packager and navigates packager.workbook.image_types itself, instead of being handed the image_types dict; Packager._write_content_types_file passes self. |
| HP43 | scattered literals | H43 xlsxwriter `dev/fuzzing/xlsx_fuzzer.py` | Removed the FuncChoice enum and replaced its members with the bare literals 0, 1 and 2 in the choices list and in TestOneInput's dispatch comparisons. |
| HP44 | meaningless names | H44 langchain `libs/partners/anthropic/langchain_anthropic/output_parsers.py` | Renamed the locals of ToolsOutputParser.parse_result (message, tool_calls, id_to_index, tc, block, i to obj, data, tmp, x, item, n) and the private method _pydantic_parse to _handle with parameter d and local x2. |
| HP45 | mutable module state | H45 mpmath `mpmath/functions/qfunctions.py` | qhyper no longer keeps its converted parameter lists a_s and b_s as locals but writes them into a new module-level dict _params, which it and its nested terms() generator then read. |
| HP46 | long parameter list | H46 sentry-sdk `sentry_sdk/_types.py` | AnnotatedValue.__init__ no longer receives the Relay metadata dict but six separate parameters (value, original_length, remark_rule, remark_type, range_start, range_end) from which it builds the dict, and every construction (its four classmethods, utils.strip_string's truncation, Client's breadcrumb count and the test_general cases) passes the fields individually. |
| HP47 | hub | H47 langchain `libs/langchain/langchain_classic/__init__.py` | Moved validate_tools_single_input from langchain_classic/agents/utils.py into langchain_classic/__init__.py (agents/utils.py now re-exports it) and repointed its six importers (agents mrkl, conversational, conversational_chat, self_ask_with_search, react, chat base.py) to import it from langchain_classic. |
| HP48 | tangled branching | H48 prometheus-client `prometheus_client/openmetrics/exposition.py` | _generate_latest_2_0's formatter lookup table and _FAMILY_NAME_SUFFIXES_2_0 suffix lookup are replaced by nested if/elif chains that re-test metric.type in overlapping or-groups (cyclomatic complexity 4 -> 24). |
| HP51 | private reach in | H51 sentry-sdk `sentry_sdk/integrations/gnu_backtrace.py` | GnuBacktraceIntegration.setup_once's process_gnu_backtrace now enters sentry_sdk.utils' private _CAPTURE_INTERNAL_EXCEPTION object directly instead of calling the public capture_internal_exceptions() that returns it. |

## Benign controls

| Id | Kind | Original | What was changed (the writer's summary) |
|---|---|---|---|
| HB02 | benign long mapping | H02 mpmath `mpmath/ctx_iv.py` | In MPIntervalContext._init_builtins, the ten step-by-step _wrap_mpi_function assignments and ten _constant assignments become two flat literal tables (interval_functions: name -> (real, complex) function; constants: name -> mpf constant) applied in a loop. |
| HB26 | benign many fields | H26 opentelemetry-instrumentation `instrumentation/opentelemetry-instrumentation-django/src/opentelemetry/instrumentation/django/middleware/sqlcommenter_middleware.py` | Added a small _SqlCommenterOptions record whose __init__ takes the six SQLCOMMENTER_WITH_* flags as required fields (built by from_django_settings), and _QueryWrapper.__call__ now reads its flags from that record instead of six loose locals. |
| HB28 | benign many fields | H28 contourpy `lib/contourpy/util/mpl_renderer.py` | Added a module-level factory _gridspec_spacing(*, left, right, top, bottom, wspace, hspace) that returns the gridspec keyword dict, and MplTestRenderer.__init__ now builds its gridspec with it instead of a dict literal. |

## Originals without a Planted defect

| Original | Last kind tried | Why it could not be planted |
|---|---|---|
| H11 sentry-sdk `sentry_sdk/integrations/pydantic_ai/spans/invoke_agent.py` | copied block | The only call to another file's function with a body of 6+ lines that can be inlined cleanly, normalize_message_roles, sits inside two blocks this file already shares with other files (its sentry_sdk.ai.utils import list and the 'if messages: ... set_data_normalized(...)' block). Inlining it means importing normalize_message_role, which breaks the shared import block, and replacing the call breaks the other block, so shared lines fell from 29 to 27. Without the new import only 7 copied lines stay identical, a net gain of 5. The other cross-file calls have bodies under 6 lines (set_data_normalized, _set_agent_data) or would need sentry_sdk.scope's private context variables (Scope.get_client). |
| H17 google-genai `google/genai/_gaos/types/interactions/createmodelinteraction.py` | private reach in | Every place createmodelinteraction.py calls another project module is in generated code repeated verbatim across the interactions package: the imports from .. and ..basemodel, and the _serialize_model_with_info/_serialize_model serializer. So switching any of those calls to a private name changes 6-line blocks shared with other files. The file's unique lines (its type aliases, TypedDict and model field declarations, and its optional_fields list) call no project function or attribute that has a private counterpart to reach into. |
| H22 contourpy `lib/contourpy/__init__.py` | hub | No function can move into lib/contourpy/__init__.py in a way that raises its fan-in. The only movable function with 6 or more importers is benchmarks' corner_mask_to_bool (16 importers), but all 16 benchmark files already import contourpy, so the number of files importing __init__.py stays the same. No other function has 6 importers that do not already import contourpy: as_fill_type and as_line_type would add only 3 (__init__, convert, dechunk) and would create an import cycle, because __init__ imports convert and dechunk before any function in it is defined. (This corrects my feasibility table, which marked hub true for H22.) |
| H31 contourpy `docs/sphinxext/table.py` | scattered literals | docs/sphinxext/table.py defines no named constant at all (only the Table class with per-instance attributes such as _ncols), so there is no constant used in 3 places to replace with its literal. |
| H39 tabulate `tabulate/cli.py` | hub | tabulate has only four production (non-test) Python files: tabulate/__init__.py, tabulate/__main__.py, tabulate/cli.py and benchmark/benchmark.py. So at most 3 production files could ever import cli.py, never 6 more than now. The only functions with 6 or more importers are tabulate() (imported by tests, and the package's main API, which cli.py itself imports) and test/common.py helpers imported only by test files, which do not count. |
| H40 pre-commit `pre_commit/commands/autoupdate.py` | hard wired dependency | No function in autoupdate.py receives a collaborator it could build or fetch itself without changing behaviour: config_file, tags_only, freeze, repos and jobs all come from command-line options via main.py (config_file can be overridden with -c), and the collaborators it uses (temporary directory, thread pool, git commands, output) are already built or reached directly inside the functions. |
| H41 contourpy `lib/contourpy/dechunk.py` | copied block | dechunk.py calls only four cross-file functions with bodies of 6 or more lines: check_filled, check_lines, as_fill_type and as_line_type. The check_* bodies call typecheck's private _check_tuple_of_lists_with_same_length, so a copy would need a private reach-in (a second defect) or would have to inline that helper as well. The as_*_type bodies end in return statements that must become assignments once inlined, which breaks every run of identical lines below 6. The concat_*_or_none bodies are only 5 lines. (This corrects my feasibility table, which marked copied_block true for H41.) |
| H42 xlsxwriter `xlsxwriter/chart_line.py` | hard coded specialisation | No function reachable from chart_line.py has a generalising parameter that the project passes a single value for: ChartLine.__init__ takes user options (subtype varies), _write_line_chart/_write_chart_type get args whose primary_axes is True and False, _write_d_pt_point overrides Chart's hook with varying index and point, and the inherited helpers it calls (_write_grouping, _write_axis_ids, _write_idx) receive varying values from several chart classes. |
| H49 mpmath `mpmath/functions/orthogonal.py` | long function | Every function in orthogonal.py does its work inside a nested callback passed to hypercomb or sum_accurately. The file's only helper, _hermite_param (already 35 lines), is shared by hermite, pcfd and pcfv, so inlining it would duplicate its body. The only chain that can be inlined without duplication (pcfu and pcfd into pcfw) gives about 26 lines, and the defun_wrapped callees (legendre, etc.) change precision in their wrapper, so inlining them would change results. |
| H50 opentelemetry-instrumentation `instrumentation/opentelemetry-instrumentation-celery/src/opentelemetry/instrumentation/celery/__init__.py` | message chain | Every collaborator the Celery signal handlers use is already reached in one step from the signal kwargs or a utils helper (task, task.request, the stored (span, activation, token) tuple), and the longer paths to the same objects either change behaviour (task.request_stack.top is None when signals are sent by hand, as the tests do; task.request.task is not task.name), go through library internals (the span wrapped inside the use_span activation), or are this repo's normal idiom rather than a defect (propagate.get_global_textmap().extract(...) is used across the instrumentations), so no behaviour-preserving, recognisable message chain can be planted. |
| H52 google-genai `google/genai/operations.py` | hard wired dependency | No function in operations.py receives a collaborator it could build or fetch itself with the same behaviour: the API client is injected through BaseModule by Client from the user's credentials and settings (rebuilding it would change auth, transport and retries), the per-call config of get/_get_videos_operation/_fetch_predict_videos_operation comes from the user (or is derived from it), and the module logger is already fetched at module level and unused. |

## Worth checking in review

- **Possibly more than one defect:**
  - HP01 inlines one pass of a helper that is still used elsewhere, so about 50 lines now
    appear twice within `url.py`.
  - HP10 copies the whole body of `Chain.save` (14 shared 6-line blocks).
- **Possibly weak:**
  - HP02's chain is two steps, inside one method of the class.
  - HP26 adds one hop to a lookup that was already two steps.
  - HP29's file already reaches into another private name of the same class.
  - HP43 removes an enum whose three members are used 5 times between them; no single
    constant is used 3 times.
  - HB28's factory is used once.
- **Comments or API changed beyond the defect:**
  - HP27 drops the comment `# Get the image parameters` with the lines it described, and an
    import that became unused.
  - HP46 rewrites metadata comments as trailing comments and drops bare `# Remark` ones.
  - HP48 removes a constant that became unused but keeps its comment.
  - HP30 removes a public parameter that no caller in the project uses.
  - HP04 and HP18 change private or internal signatures and update their callers.
- **Read for behaviour:**
  - HP32 rebuilds a child lookup inside `Tree.join`.
  - The hub moves HP24 (`envcontext` into `haskell.py`, 28 importers) and HP47 were checked
    for import cycles by reading only.
  - HP15 replaces an import with a module-level copy of the function.
  - HB02 sets 28 attributes from two flat dictionaries in a loop.
- **Thin margins:** HP37's function is 32 lines of code against the over-30 target.
