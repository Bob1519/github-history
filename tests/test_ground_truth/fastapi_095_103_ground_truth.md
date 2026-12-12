v0.103.0
Add support for `openapi_examples` in all FastAPI parameters.

v0.102.0
Add support for disabling the separation of input and output JSON Schemas in OpenAPI with Pydantic v2 with `separate_input_output_schemas=False`.

v0.101.1
Add `ResponseValidationError` printable details, to show up in server error logs.

v0.101.0
Enable Pydantic's serialization mode for responses, add support for Pydantic's `computed_field`, better OpenAPI for response models, proper required attributes, better generated clients.

v0.100.1
Replace `MultHostUrl` to `AnyUrl` for compatibility with older versions of Pydantic v1.

v0.100.0
Add support for Pydantic v2 while keeping Pydantic v1 support.
New Pydantic Field parameters for Query, Path, Body; regex deprecated in favour of pattern.
Settings moved to pydantic-settings package, fastapi[all] includes pydantic-settings and pydantic-extra-types.

v0.99.1
Fix JSON Schema accepting bools as valid JSON Schemas, e.g. `additionalProperties: false`.

v0.99.0
Add support for OpenAPI 3.1.0.
Add support for `deque` objects and children in `jsonable_encoder`.

v0.98.0
Allow disabling `redirect_slashes` at the FastAPI app level.

v0.97.0
Add support for `dependencies` in WebSocket routes.
Add exception handler for `WebSocketRequestValidationError` (which also allows to override it).
Upgrade and fully migrate to Ruff, remove isort, includes a couple of tweaks suggested by the new version of Ruff.
Update internal type annotations and upgrade mypy.
Simplify `AsyncExitStackMiddleware` as without Python 3.6 `AsyncExitStack` is always available.

v0.96.1
Fix `HTTPException` header type annotations.
Fix OpenAPI model fields int validations, `gte` to `ge`.
Remove `media_type` from `ORJSONResponse` as it's inherited from the parent class.
Instantiate `HTTPException` only when needed, optimization refactor.

v0.96.0
Update `create_cloned_field` to use a global cache and improve startup performance.

v0.95.1
Fix using `Annotated` in routers or path operations decorated multiple times.
