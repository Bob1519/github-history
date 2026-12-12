Version 2.32.0 (2024-05-20)
Security: fixed an issue where setting verify=False on the first request from a Session caused subsequent requests to the same origin to also skip certificate verification, regardless of the value of verify.

verify=True now reuses a global SSLContext, which reduces request-time variance between the first and later requests and minimizes certificate load time on Windows with OpenSSL 3.x.

Character detection (chardet or charset_normalizer) became optional for repackaged or vendored copies; Response.text and apparent_encoding default to utf-8 if neither library is present.

Fixed length detection so that emoji and other multi-byte characters are counted correctly in the request Content-Length.

Fixed a deserialization bug in JSONDecodeError.

Fixed a bug where an extra leading "/" path separator could make urllib3 unnecessarily reparse the request URI.

Added official support for CPython 3.12.

Added official support for PyPy 3.9 and 3.10 and dropped PyPy 3.7 and 3.8.

Dropped support for CPython 3.7.

Packaging: the source files moved to src/requests (src layout).
