# Living Document: Evolution of the FastAPI Repository

The FastAPI repository has undergone significant evolution in its architecture and functionality, as evidenced by the recent commits. This narrative captures the trajectory of enhancements, bug fixes, and infrastructure improvements that have shaped the framework into a robust tool for building APIs.

## Versioning and Release Management

The journey begins with the release of version 0.95.0 on March 18, 2023 (commit `d666ccb`). This release not only updated the version number in `fastapi/__init__.py` but also marked a crucial point in the ongoing development of the framework. The release notes were updated to reflect this new version, indicating a structured approach to version management and documentation.

On June 3, 2023 (commit `beedcd9`), the release notes were further updated to include a new Russian translation for the tutorial on handling multiple parameters, showcasing the project's commitment to accessibility and internationalization.

On June 22, 2023 (commit `4c401ae`), a Russian translation for the tutorial on path operation configuration was added, further enhancing the project's multilingual support.

The repository reached version 0.103.0 on August 26, 2023 (commit `415eb14`), which included updates to the version number in `fastapi/__init__.py` and the release notes (commit `d1c0e5a`).

## Enhancements in Type Handling and Router Functionality

A notable enhancement was introduced on April 13, 2023 (commit `fdf66c8`), which addressed a bug related to the use of `Annotated` in routers or path operations that were decorated multiple times. The fix involved copying `FieldInfo` from `Annotated` arguments to prevent mutation, which is essential for maintaining the integrity of the API's behavior when using nested routers. This change was accompanied by an extensive set of tests in `tests/test_annotated.py`, ensuring that the new functionality was robust and reliable.

Subsequent improvements were made on June 7, 2023 (commit `2d35651`), where the OpenAPI model fields' integer validations were fixed by changing `gte` to `ge`. This change ensures that the validation logic aligns with the expected behavior of the API, enhancing the overall reliability of the framework.

On June 11, 2023 (commit `ab03f22`), an exception handler for `WebSocketRequestValidationError` was added, allowing developers to override it as needed. This enhancement, along with the addition of support for `dependencies` in WebSocket routes (commit `d8b8f21`), demonstrates a significant expansion of FastAPI's capabilities in handling WebSocket connections, making it easier for developers to manage dependencies in their applications.

On June 30, 2023 (commit `1f21b16`), support for `deque` objects was added to the `jsonable_encoder`, allowing for more flexible data handling in API responses. This change was accompanied by new tests in `tests/test_jsonable_encoder.py`, ensuring that the new functionality works as intended.

In the latest updates, support for separating input and output JSON Schemas in OpenAPI was introduced with Pydantic v2 (commit `ea43f227`). This feature allows developers to have distinct schemas for input and output, enhancing the precision of API documentation. The `FastAPI` class was updated to include a new parameter, `separate_input_output_schemas`, which can be configured as needed.

## Continuous Integration and Dependency Management

On April 25, 2023 (commit `a3d881a`), the repository's CI/CD pipeline was improved by updating the `pypa/gh-action-pypi-publish` GitHub Action from version 1.6.4 to 1.8.5. This update is indicative of the project's commitment to maintaining modern and secure deployment practices, ensuring that the publishing process to PyPI remains efficient and reliable.

Further enhancements to the CI/CD process were made on June 10, 2023 (commit `8d29e49`), where custom tokens for GitHub Actions were introduced to avoid rate limits. This change enhances the reliability of automated workflows, ensuring that the development process remains smooth and uninterrupted.

On June 11, 2023 (commit `6595658`), the requirements for development were separated into their own `requirements.txt` files, improving clarity and organization in dependency management. This change allows developers to install only the necessary dependencies for their specific tasks, streamlining the setup process.

On June 23, 2023 (commit `42d0d6e`), the documentation build and deployment workflows were refined to trigger only on documentation changes, optimizing the CI/CD process. This change was complemented by a refactor on June 24, 2023 (commit `c09e5cd`), which introduced a dynamic matrix to run documentation builds in parallel, significantly improving build speed.

In the latest updates, the CI workflows were further refined to include debugging capabilities with Tmate (commit `a0b9872`), allowing for better troubleshooting during CI runs.

## Performance Improvements

Further performance enhancements were made on June 3, 2023 (commit `27618aa`), where the `create_cloned_field` function was updated to utilize a global cache. This change aimed to improve startup performance by avoiding unnecessary cloning of types, which is particularly beneficial for applications with complex data models. The introduction of a `WeakKeyDictionary` for caching indicates a thoughtful approach to memory management and efficiency.

On June 10, 2023 (commit `010d44e`), an optimization refactor was made to instantiate `HTTPException` only when needed, further enhancing performance by reducing unnecessary object creation.

On June 30, 2023 (commit `0a8423d`), linenums were enabled in MkDocs Material during local live development, simplifying code highlighting and improving the developer experience.

The latest updates also introduced support for Pydantic's serialization mode for responses (commit `19a2c3bb`), allowing for better handling of response models and improving the overall performance of the API.

## Documentation and User Guidance

Throughout these changes, documentation has been a focal point. For instance, on May 9, 2023 (commit `5100a9a`), the documentation for WSGI was updated to fix a warning related to `flask.escape`, ensuring that users have accurate and helpful guidance when integrating FastAPI with Flask applications. This attention to detail in documentation reflects the project's commitment to user experience and support.

On June 22, 2023 (commit `c7dad1b`), the release notes were updated to reflect changes made to the `Annotated` notes in the schema extra example documentation, further enhancing the clarity and usability of the framework's documentation.

On June 24, 2023 (commit `51d3a8f`), a MkDocs hook was added to rename sections based on the first index file, improving the organization of documentation across multiple languages. This was part of a broader effort to simplify the documentation structure and enhance the user experience.

On July 2, 2023 (commit `07e1dea`), a fix was implemented to ensure that JSON Schema correctly handles boolean values, enhancing the robustness of the API's schema validation.

On July 9, 2023 (commit `2dcf78f`), a French translation for the contributing guidelines was added, further expanding the project's accessibility to non-English speakers.

In the latest updates, a new "How To" section was added to the documentation (commit `8cd7cfc2`), moving less critical information to this section to streamline the main documentation. Additionally, support for `openapi_examples` in FastAPI parameters was introduced (commit `1b714b3`), enhancing the documentation capabilities for API parameters.

## Conclusion

The evolution of the FastAPI repository showcases a dynamic and responsive development process. From version management and bug fixes to performance optimizations and documentation enhancements, each commit contributes to a more robust framework. The proactive measures taken to prepare for future library updates and the continuous improvement of testing and CI/CD practices highlight a commitment to quality and user satisfaction. As FastAPI continues to grow, it remains a powerful tool for developers seeking to build high-performance APIs with Python.