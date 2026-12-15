# Development Learning Log

This document records technical challenges, implementation
decisions and lessons learned during the development of the
Multi-Agent Industrial Order Assistant.

## 2026-12-14 – Development environment setup

### Objective

Establish a reproducible local Python development environment
for building a multi-agent AI application.

### Environment

- macOS Sonoma 14.8.9
- Intel Core i5-8210Y
- 8 GiB RAM
- Python 3.12.16
- uv 0.13.15
- SQLite 3.55.0
- Ollama 0.40.16

### Implementation

Created an isolated Python environment using uv, initialized
a Git repository and configured dependency management using
pyproject.toml and uv.lock.

The original macOS developer tools Python installation was
preserved.

### Lessons learned

- Python interpreter selection and virtual environments
- Project-specific dependency management
- Git configuration and commit email privacy
- Reproducible development environments

## 2026-12-14 – Strands SDK installation on Intel macOS

### Problem

Installing Strands Agents SDK with Ollama support failed
while building the cryptography package.

The dependency chain was:

```text
strands-agents 1.69.0
└── mcp 2.3.0
    └── PyJWT 2.15.1
        └── cryptography 51.0.1
```

### Root cause

A compatible prebuilt wheel for cryptography 51.0.1 was
unavailable for Intel macOS.

The installation attempted to compile the package from
source, but the build environment could not locate the
required OpenSSL development headers and libraries.

Python's existing SSL support did not provide the development
files required by the native build process.

### Solution

Built OpenSSL 3.5.10 from source for x86_64 macOS and
installed it into a user-specific directory.

Configured the native build to use the local OpenSSL
installation.

```bash
OPENSSL_DIR="$HOME/.local/openssl-3.5.10" \
OPENSSL_STATIC=1 \
CARGO_BUILD_JOBS=2 \
uv add 'strands-agents[ollama]'
```

### Verification

- OpenSSL SHA256 functional test passed.
- Strands Agent import succeeded.
- OllamaModel import succeeded.
- The tool decorator was available.
- Cryptography reported OpenSSL 3.5.10.
- All 49 installed packages passed uv pip check.
- The dependency lockfile was validated.

Verified package versions:

| Package | Version |
|---------|---------|
| strands-agents | 1.69.0 |
| ollama | 0.6.5 |
| pydantic | 2.14.4 |
| cryptography | 51.0.1 |
| mcp | 2.3.0 |

### Lessons learned

- Direct and transitive dependencies
- Binary wheels and source distributions
- Runtime and build-time dependencies
- Native compilation and static linking
- Architecture-specific package compatibility
- Investigating dependency installation failures

### Limitations

The current setup has been verified on one Intel-based
macOS development machine.

The complete OpenSSL upstream test suite was not executed.
A functional SHA256 test and Python import checks were used.

Running an actual language model through Strands remains
to be verified.

## From the first model call to a containerized quotation

The first Qwen runs mistranslated Finnish industrial terms. The document
workflow now preserves source terms and checks quantities and cities before
catalog matching. Ambiguous references require review. The pricing workflow
uses Python and SQLite. A review found that quote generation ignored price
validity dates. The regression suite now covers expired, future and historical
records. The date comparison uses inclusive calendar days on the runtime host.

The first Compose API container exited on a permission error in approval.py.
A direct application import isolated the failing file. Normalizing source
permissions and adding a non-root build-time import check fixed startup.
The streamed demo returned EUR 1,952.97. One run took about 335 seconds.
Observations from a single run cannot isolate container overhead.

A trailing blank line in Dockerfile blocked the staged whitespace check.
The archive therefore captured the previous commit. Before sharing a release,
check the working tree and inspect the archive contents.
