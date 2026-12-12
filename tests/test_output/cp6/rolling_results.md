# CP6 rolling window vs single pass

Embedder: bge-m3-512; window size 100; retrieval per window/pass: per-commit chunks, noise filter, forced first/last commit + README, 5 CP4 queries, k=5.

## 1. What reaches the LLM (no OpenAI cost)

| Repo | Commits | Config | Kept after filter | Commits in context | Milestones covered | Context precision | LLM calls | Max chars per call* |
|---|---|---|---|---|---|---|---|---|
| fastapi_large | 424 | single_v1 | 411 | 25 | 2/23 | 0.08 | 1 | 55,927 |
| fastapi_large | 424 | single_v2 | 85 | 20 | 8/23 | 0.4 | 1 | 65,053 |
| fastapi_large | 424 | rolling_v1 | 411 | 79 | 6/23 | 0.076 | 4 | 54,858 |
| fastapi_large | 424 | rolling_v2 | 91 | 55 | 16/23 | 0.291 | 4 | 63,297 |

*Commit context only. In a rolling run, windows 2+ also carry the Living Document (the update prompt targets 1,500-2,500 words, about 10-17k chars).

## Milestones missed

- fastapi_large / single_v1: add_support_for_openapi_examples_in_all_, add_support_for_disabling_the_separation, add_responsevalidationerror_printable_de, enable_pydantic_s_serialization_mode_for, replace_multhosturl_to_anyurl_for_compat, pydantic_v2, new_param_fields, pydantic_settings, fix_json_schema_accepting_bools_as_valid, add_support_for_deque_objects_and_childr, allow_disabling_redirect_slashes_at_the_, add_support_for_dependencies_in_websocke, add_exception_handler_for_websocketreque, upgrade_and_fully_migrate_to_ruff_remove, update_internal_type_annotations_and_upg, simplify_asyncexitstackmiddleware_as_wit, fix_httpexception_header_type_annotation, fix_openapi_model_fields_int_validations, remove_media_type_from_orjsonresponse_as, instantiate_httpexception_only_when_need, fix_using_annotated_in_routers_or_path_o
- fastapi_large / single_v2: add_support_for_disabling_the_separation, add_responsevalidationerror_printable_de, replace_multhosturl_to_anyurl_for_compat, pydantic_v2, new_param_fields, pydantic_settings, fix_json_schema_accepting_bools_as_valid, add_support_for_deque_objects_and_childr, allow_disabling_redirect_slashes_at_the_, add_support_for_dependencies_in_websocke, upgrade_and_fully_migrate_to_ruff_remove, simplify_asyncexitstackmiddleware_as_wit, remove_media_type_from_orjsonresponse_as, instantiate_httpexception_only_when_need, fix_using_annotated_in_routers_or_path_o
- fastapi_large / rolling_v1: add_support_for_disabling_the_separation, add_responsevalidationerror_printable_de, replace_multhosturl_to_anyurl_for_compat, pydantic_v2, new_param_fields, pydantic_settings, fix_json_schema_accepting_bools_as_valid, add_support_for_deque_objects_and_childr, allow_disabling_redirect_slashes_at_the_, add_support_for_dependencies_in_websocke, add_exception_handler_for_websocketreque, upgrade_and_fully_migrate_to_ruff_remove, simplify_asyncexitstackmiddleware_as_wit, fix_httpexception_header_type_annotation, remove_media_type_from_orjsonresponse_as, instantiate_httpexception_only_when_need, fix_using_annotated_in_routers_or_path_o
- fastapi_large / rolling_v2: replace_multhosturl_to_anyurl_for_compat, pydantic_v2, new_param_fields, pydantic_settings, upgrade_and_fully_migrate_to_ruff_remove, simplify_asyncexitstackmiddleware_as_wit, remove_media_type_from_orjsonresponse_as

## Coverage by position in the range (oldest third / middle / newest third)

| Repo | Config | Oldest third | Middle third | Newest third |
|---|---|---|---|---|
| fastapi_large | single_v1 | 1/6 | 1/12 | 0/5 |
| fastapi_large | single_v2 | 3/6 | 3/12 | 2/5 |
| fastapi_large | rolling_v1 | 2/6 | 2/12 | 2/5 |
| fastapi_large | rolling_v2 | 5/6 | 7/12 | 4/5 |

## 2. End-to-end summaries judged against the ground truth (2 run(s) each, gpt-4o-mini)

Recall/precision/F1 recomputed in code from the judge's per-item labels.

| Repo | Config | LLM calls | Max chars per call | Words | Recall | Precision | F1 (mean) | F1 per run |
|---|---|---|---|---|---|---|---|---|
| fastapi_large | single_v1 | 1 | 55,927 | 564 | 0.191 | 0.291 | 0.214 | [0.323, 0.105] |
| fastapi_large | single_v2 | 1 | 65,053 | 592 | 0.247 | 0.209 | 0.226 | [0.174, 0.278] |
| fastapi_large | rolling_v2 | 4 | 68,938 | 1182 | 0.476 | 1.0 | 0.645 | [0.645, 0.645] |
