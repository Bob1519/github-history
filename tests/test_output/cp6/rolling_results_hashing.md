# CP6 rolling window vs single pass

Embedder: hashing; window size 100; retrieval per window/pass: per-commit chunks, noise filter, forced first/last commit + README, 5 CP4 queries, k=5.

## 1. What reaches the LLM (no OpenAI cost)

| Repo | Commits | Config | Kept after filter | Commits in context | Milestones covered | Context precision | LLM calls | Max chars per call* |
|---|---|---|---|---|---|---|---|---|
| fastapi_large | 424 | single_v1 | 411 | 27 | 3/23 | 0.037 | 1 | 63,371 |
| fastapi_large | 424 | single_v2 | 85 | 22 | 8/23 | 0.273 | 1 | 41,599 |
| fastapi_large | 424 | rolling_v1 | 411 | 95 | 9/23 | 0.074 | 4 | 68,580 |
| fastapi_large | 424 | rolling_v2 | 91 | 56 | 15/23 | 0.232 | 4 | 56,587 |
| flask | 118 | single_v1 | 70 | 21 | 5/10 | 0.238 | 1 | 38,212 |
| flask | 118 | single_v2 | 64 | 21 | 6/10 | 0.286 | 1 | 42,310 |
| flask | 118 | rolling_v1 | 70 | 21 | 5/10 | 0.238 | 1 | 38,212 |
| flask | 118 | rolling_v2 | 64 | 21 | 6/10 | 0.286 | 1 | 42,310 |
| fastapi | 155 | single_v1 | 151 | 23 | 4/9 | 0.087 | 1 | 50,162 |
| fastapi | 155 | single_v2 | 36 | 18 | 7/9 | 0.278 | 1 | 61,012 |
| fastapi | 155 | rolling_v1 | 151 | 40 | 5/9 | 0.075 | 2 | 60,517 |
| fastapi | 155 | rolling_v2 | 38 | 27 | 8/9 | 0.222 | 2 | 39,477 |
| requests | 129 | single_v1 | 81 | 23 | 3/10 | 0.13 | 1 | 27,649 |
| requests | 129 | single_v2 | 61 | 20 | 3/10 | 0.15 | 1 | 23,774 |
| requests | 129 | rolling_v1 | 81 | 37 | 4/10 | 0.108 | 2 | 24,214 |
| requests | 129 | rolling_v2 | 63 | 32 | 6/10 | 0.188 | 2 | 24,315 |
| tqdm | 96 | single_v1 | 70 | 21 | 6/6 | 0.381 | 1 | 41,286 |
| tqdm | 96 | single_v2 | 65 | 21 | 6/6 | 0.476 | 1 | 38,277 |
| tqdm | 96 | rolling_v1 | 70 | 21 | 6/6 | 0.381 | 1 | 41,286 |
| tqdm | 96 | rolling_v2 | 65 | 21 | 6/6 | 0.476 | 1 | 38,277 |

*Commit context only. In a rolling run, windows 2+ also carry the Living Document (the update prompt targets 1,500-2,500 words, about 10-17k chars).

## Milestones missed

- fastapi_large / single_v1: add_support_for_openapi_examples_in_all_, add_support_for_disabling_the_separation, add_responsevalidationerror_printable_de, enable_pydantic_s_serialization_mode_for, replace_multhosturl_to_anyurl_for_compat, fix_json_schema_accepting_bools_as_valid, add_support_for_openapi_3_1_0, add_support_for_deque_objects_and_childr, allow_disabling_redirect_slashes_at_the_, add_support_for_dependencies_in_websocke, add_exception_handler_for_websocketreque, upgrade_and_fully_migrate_to_ruff_remove, update_internal_type_annotations_and_upg, simplify_asyncexitstackmiddleware_as_wit, fix_httpexception_header_type_annotation, fix_openapi_model_fields_int_validations, remove_media_type_from_orjsonresponse_as, instantiate_httpexception_only_when_need, update_create_cloned_field_to_use_a_glob, fix_using_annotated_in_routers_or_path_o
- fastapi_large / single_v2: add_support_for_disabling_the_separation, add_responsevalidationerror_printable_de, enable_pydantic_s_serialization_mode_for, replace_multhosturl_to_anyurl_for_compat, fix_json_schema_accepting_bools_as_valid, add_support_for_deque_objects_and_childr, allow_disabling_redirect_slashes_at_the_, add_support_for_dependencies_in_websocke, add_exception_handler_for_websocketreque, upgrade_and_fully_migrate_to_ruff_remove, update_internal_type_annotations_and_upg, simplify_asyncexitstackmiddleware_as_wit, fix_httpexception_header_type_annotation, fix_openapi_model_fields_int_validations, fix_using_annotated_in_routers_or_path_o
- fastapi_large / rolling_v1: add_support_for_disabling_the_separation, add_responsevalidationerror_printable_de, enable_pydantic_s_serialization_mode_for, replace_multhosturl_to_anyurl_for_compat, fix_json_schema_accepting_bools_as_valid, add_support_for_deque_objects_and_childr, allow_disabling_redirect_slashes_at_the_, add_support_for_dependencies_in_websocke, add_exception_handler_for_websocketreque, upgrade_and_fully_migrate_to_ruff_remove, update_internal_type_annotations_and_upg, fix_httpexception_header_type_annotation, fix_openapi_model_fields_int_validations, update_create_cloned_field_to_use_a_glob
- fastapi_large / rolling_v2: add_responsevalidationerror_printable_de, replace_multhosturl_to_anyurl_for_compat, add_support_for_deque_objects_and_childr, allow_disabling_redirect_slashes_at_the_, add_support_for_dependencies_in_websocke, update_internal_type_annotations_and_upg, fix_httpexception_header_type_annotation, fix_openapi_model_fields_int_validations
- flask / single_v1: min_dependencies, resource_limits, partitioned_cookie, secret_key_rotation, trusted_hosts
- flask / single_v2: min_dependencies, resource_limits, partitioned_cookie, trusted_hosts
- flask / rolling_v1: min_dependencies, resource_limits, partitioned_cookie, secret_key_rotation, trusted_hosts
- flask / rolling_v2: min_dependencies, resource_limits, partitioned_cookie, trusted_hosts
- fastapi / single_v1: separate_io_schemas, response_validation_error_details, serialization_mode, anyurl_compat, json_schema_bools
- fastapi / single_v2: response_validation_error_details, anyurl_compat
- fastapi / rolling_v1: response_validation_error_details, serialization_mode, anyurl_compat, json_schema_bools
- fastapi / rolling_v2: anyurl_compat
- requests / single_v1: verify_false_pool, optional_chardet, jsondecodeerror_pickle, leading_path_separator, pypy_versions, drop_python_37, src_layout
- requests / single_v2: verify_false_pool, optional_chardet, jsondecodeerror_pickle, leading_path_separator, pypy_versions, drop_python_37, src_layout
- requests / rolling_v1: verify_false_pool, jsondecodeerror_pickle, leading_path_separator, pypy_versions, drop_python_37, src_layout
- requests / rolling_v2: jsondecodeerror_pickle, pypy_versions, drop_python_37, src_layout
- tqdm / single_v1: none
- tqdm / single_v2: none
- tqdm / rolling_v1: none
- tqdm / rolling_v2: none

## Coverage by position in the range (oldest third / middle / newest third)

| Repo | Config | Oldest third | Middle third | Newest third |
|---|---|---|---|---|
| fastapi_large | single_v1 | 0/6 | 3/12 | 0/5 |
| fastapi_large | single_v2 | 3/6 | 4/12 | 1/5 |
| fastapi_large | rolling_v1 | 3/6 | 5/12 | 1/5 |
| fastapi_large | rolling_v2 | 4/6 | 8/12 | 3/5 |
| flask | single_v1 | - | 2/2 | 3/8 |
| flask | single_v2 | - | 2/2 | 4/8 |
| flask | rolling_v1 | - | 2/2 | 3/8 |
| flask | rolling_v2 | - | 2/2 | 4/8 |
| fastapi | single_v1 | 3/5 | 0/1 | 1/3 |
| fastapi | single_v2 | 4/5 | 1/1 | 2/3 |
| fastapi | rolling_v1 | 3/5 | 0/1 | 2/3 |
| fastapi | rolling_v2 | 4/5 | 1/1 | 3/3 |
| requests | single_v1 | 1/2 | 1/2 | 1/6 |
| requests | single_v2 | 1/2 | 1/2 | 1/6 |
| requests | rolling_v1 | 1/2 | 1/2 | 2/6 |
| requests | rolling_v2 | 1/2 | 1/2 | 4/6 |
| tqdm | single_v1 | 2/2 | 1/1 | 3/3 |
| tqdm | single_v2 | 2/2 | 1/1 | 3/3 |
| tqdm | rolling_v1 | 2/2 | 1/1 | 3/3 |
| tqdm | rolling_v2 | 2/2 | 1/1 | 3/3 |
