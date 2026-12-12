# CP5 multi-repository benchmark (embedder: hashing, noise filter: v2)

Ground truth: condensed maintainer changelogs; labels map each milestone to its commits (see tests/test_ground_truth/*_retrieval_labels.json).

## Ranges and noise filter

| Repo | Range | Commits | Kept | Dropped | Drop reasons | Milestones | Labelled commits dropped |
|---|---|---|---|---|---|---|---|
| flask | 3.0.3 -> 3.1.0 | 118 | 64 | 54 | merge commit: 47, docs/translation files only: 6, trivial change: 1 | 10 | none |
| fastapi | 0.99.0 -> 0.103.0 | 155 | 36 | 119 | docs/translation files only: 113, trivial change: 3, dependency pin files only: 2, binary/asset files only: 1 | 9 | none |
| requests | v2.31.0 -> v2.32.0 | 129 | 61 | 68 | merge commit: 44, docs/translation files only: 19, trivial change: 4, dependency pin files only: 1 | 10 | none |
| tqdm | v2.0.0 -> v3.1.4 | 96 | 65 | 31 | merge commit: 12, version bump only: 5, docs/translation files only: 5, trivial change: 5, binary/asset files only: 4 | 6 | none |

## A. Milestone retrieval (each milestone used as a query)

| Repo | Variant | Chunks | Hit@1 | Hit@5 | Recall@5 | Recall@10 | MRR |
|---|---|---|---|---|---|---|---|
| flask | per_commit | 118 | 0.8 | 1.0 | 1.0 | 1.0 | 0.9 |
| flask | per_commit+filter | 64 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| fastapi | per_commit | 155 | 0.556 | 1.0 | 1.0 | 1.0 | 0.759 |
| fastapi | per_commit+filter | 36 | 0.889 | 1.0 | 1.0 | 1.0 | 0.944 |
| requests | per_commit | 129 | 0.7 | 1.0 | 0.95 | 0.95 | 0.85 |
| requests | per_commit+filter | 61 | 0.9 | 1.0 | 0.95 | 0.95 | 0.95 |
| tqdm | per_commit | 96 | 0.5 | 0.667 | 0.417 | 0.525 | 0.583 |
| tqdm | per_commit+filter | 65 | 0.5 | 0.667 | 0.45 | 0.633 | 0.604 |

## B. Milestones with a labelled commit in the LLM context (k=5 per query)

| Repo | Variant | Queries | Commits in context | Milestones covered | Context precision | Missed |
|---|---|---|---|---|---|---|
| flask | per_commit | cp3_single_query | 5 | 1/10 | 0.2 | drop_py38, min_dependencies, automatic_options, open_resource_encoding, resource_limits, partitioned_cookie, env_file_precedence, secret_key_rotation, server_name_matching |
| flask | per_commit | cp4_multi_query | 21 | 4/10 | 0.19 | min_dependencies, resource_limits, partitioned_cookie, env_file_precedence, secret_key_rotation, trusted_hosts |
| flask | per_commit+filter | cp3_single_query | 5 | 1/10 | 0.2 | drop_py38, min_dependencies, automatic_options, open_resource_encoding, resource_limits, partitioned_cookie, env_file_precedence, secret_key_rotation, server_name_matching |
| flask | per_commit+filter | cp4_multi_query | 20 | 6/10 | 0.3 | min_dependencies, resource_limits, partitioned_cookie, trusted_hosts |
| fastapi | per_commit | cp3_single_query | 5 | 1/9 | 0.2 | openapi_examples, response_validation_error_details, serialization_mode, anyurl_compat, pydantic_v2, new_param_fields, pydantic_settings, json_schema_bools |
| fastapi | per_commit | cp4_multi_query | 22 | 4/9 | 0.091 | separate_io_schemas, response_validation_error_details, serialization_mode, anyurl_compat, json_schema_bools |
| fastapi | per_commit+filter | cp3_single_query | 5 | 2/9 | 0.4 | response_validation_error_details, serialization_mode, anyurl_compat, pydantic_v2, new_param_fields, pydantic_settings, json_schema_bools |
| fastapi | per_commit+filter | cp4_multi_query | 17 | 7/9 | 0.294 | response_validation_error_details, anyurl_compat |
| requests | per_commit | cp3_single_query | 5 | 0/10 | 0.0 | verify_false_pool, ssl_context_reuse, optional_chardet, emoji_content_length, jsondecodeerror_pickle, leading_path_separator, python_312, pypy_versions, drop_python_37, src_layout |
| requests | per_commit | cp4_multi_query | 23 | 1/10 | 0.043 | verify_false_pool, ssl_context_reuse, optional_chardet, jsondecodeerror_pickle, leading_path_separator, python_312, pypy_versions, drop_python_37, src_layout |
| requests | per_commit+filter | cp3_single_query | 5 | 0/10 | 0.0 | verify_false_pool, ssl_context_reuse, optional_chardet, emoji_content_length, jsondecodeerror_pickle, leading_path_separator, python_312, pypy_versions, drop_python_37, src_layout |
| requests | per_commit+filter | cp4_multi_query | 19 | 3/10 | 0.158 | verify_false_pool, optional_chardet, jsondecodeerror_pickle, leading_path_separator, pypy_versions, drop_python_37, src_layout |
| tqdm | per_commit | cp3_single_query | 5 | 1/6 | 0.2 | dynamic_resize, setup_make, smoothing, maxinterval, perf_test |
| tqdm | per_commit | cp4_multi_query | 21 | 5/6 | 0.238 | setup_make |
| tqdm | per_commit+filter | cp3_single_query | 5 | 2/6 | 0.4 | dynamic_resize, smoothing, maxinterval, perf_test |
| tqdm | per_commit+filter | cp4_multi_query | 21 | 6/6 | 0.476 | - |
