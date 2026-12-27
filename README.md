# ⚠️ Virtual Bank & Wallet (Active Development)

This project is currently under active development and is continuously evolving.

Features, architecture, database structure, admin workflows, and internal banking logic may change as the system grows.

The project is under active development with the goal of simulating a real-world banking platform, with a strong focus on:

- secure financial workflows
- deterministic account provisioning
- role-based access control (RBAC)
- transaction safety
- concurrency protection
- scalable banking architecture
- clean domain-driven design principles

---

# Virtual Bank & Wallet (Django + PostgreSQL)

This project is a **virtual banking simulation system** built with Django and PostgreSQL.

It includes:

- wallet functionality
- user management
- banking operations
- role-based administration
- sequential account provisioning
- internal access control workflows

The system is designed to simulate banking-style infrastructure and operational workflows in a controlled development environment.

---

# Table of Contents

- [Python Version Requirements](#python-version-requirements-important)
- [Project Setup](#project-setup)
- [Database Setup](#database-setup-postgresql--pgadmin)
- [Environment Variables](#environment-variables)
- [Generate the Email Outbox Encryption Key](#generate-the-email-outbox-encryption-key)
- [Email Outbox Fernet Key Rotation (Phase 4)](#email-outbox-fernet-key-rotation-phase-4)
  - [Batch Rotation and Transaction Safety](#batch-key-rotation)
  - [Primary-Key Detection and Safe Retries](#primary-key-detection)
  - [Operational Failure Handling](#operational-failure-handling)
  - [Environment-Based Previous-Key Configuration](#environment-based-previous-key-configuration)
  - [Interrupted Rotation Recovery and Idempotency](#interrupted-rotation-recovery-and-idempotency)
  - [Bounded Failure Reporting](#bounded-failure-reporting)
  - [Fernet Configuration Preflight Validation](#fernet-configuration-preflight-validation)
  - [Dry-Run Behaviour](#dry-run-behaviour)
  - [Post-Rotation Primary-Key Verification](#post-rotation-primary-key-verification)
  - [Key Rotation Testing](#testing)
  - [Current Key Rotation Limitations](#current-limitations)
- [Run Migrations](#run-migrations)
- [Seed Demo Banking Data](#seed-demo-banking-data)
- [Seed Banks](#seed-banks)
- [Reset Simulation Data](#reset-simulation-data)
- [Reseeding Workflow](#reseeding-workflow)
- [Static Logo Files](#static-logo-files)
- [Why Static Assets Are Used for Logos](#why-static-assets-are-used-for-logos)
- [Create Superuser](#-create-superuser)
- [Development Email Storage](#-development-email-storage)
- [Password Reset Security & Timing Attack Mitigation](#password-reset-security--timing-attack-mitigation)
- [Available Routes](#some-available-routes)
- [Troubleshooting](#-troubleshooting)
- [Role-Based Access Control (RBAC)](#role-based-access-control-rbac)
- [Creating Roles](#creating-roles)
- [Assigning Permissions to Roles](#assigning-permissions-to-roles)
- [Assigning Users to Roles](#assigning-users-to-roles)
- [Django Admin Access Requirement](#django-admin-access-requirement)
- [User Visibility and Security Filtering](#user-visibility-and-security-filtering)
- [Create Banks and Bank Accounts](#create-banks-and-bank-accounts)
- [Why Sequential Generation Is Used](#why-sequential-generation-is-used)
- [Why Random Generation Is Avoided](#why-random-generation-is-avoided)
- [Concurrency Safety](#concurrency-safety)
- [Allocation Architecture](#allocation-architecture)

---

# Python Version Requirements (IMPORTANT)

This project is tested and recommended with:

- Python **3.11 – 3.13.x**
- Python **3.14+ is not recommended yet** due to partial ecosystem support across Django dependencies and third-party packages

See the official Python downloads page:

https\://www.python.org/downloads/

### Recommended Check Before Setup

```bash

python --version

```

---

# Project Setup

## 1. Clone the Repository

```bash

git clone https://github.com/EgbieAndersonUku1/full_stack_virtual-bank .

```

---

## 2. Create a Virtual Environment (IMPORTANT)

### Recommended (ensures correct Python version)

```bash

py -3.13 -m venv venv

```

If Python 3.13 is not installed:

```bash

py -3.12 -m venv venv

```

---

# Activate Virtual Environment

## Windows (PowerShell)

```bash

.\venv\Scripts\Activate.ps1

```

## Windows (CMD)

```bash

venv\Scripts\activate

```

## macOS / Linux

```bash

source venv/bin/activate

```

---

## 3. Upgrade pip (Recommended)

```bash

python -m pip install --upgrade pip

```

---

## 4. Install Dependencies

```bash

pip install -r requirements.txt

```

---

# 🗄️ Database Setup (PostgreSQL + pgAdmin)

## Requirements

- Python 3.11–3.13
- PostgreSQL
- pgAdmin 4
- pip / virtualenv

---

# Install PostgreSQL & pgAdmin

1. Download pgAdmin:

   https\://www.pgadmin.org/download/

2. Download PostgreSQL:

   https\://www.postgresql.org/download/

3. Set the `postgres` password during installation

4. Restart the system if pgAdmin does not load correctly

---

# Create Database

Inside pgAdmin:

- Servers → PostgreSQL
- Right-click `Databases`
- Create → Database
- Name: `virtual_bank`
- Owner: `postgres`

---

# Environment Variables

Create a `.env` file:

```env

NAME=
USER=postgres
PASSWORD=
HOST=localhost
PORT=5432
EMAIL_OUTBOX_FERNET_KEY =
EMAIL_OUTBOX_OLD_FERNET_KEYS=

```

⚠️ Never commit `.env` files to GitHub.

## Generate the Email Outbox Encryption Key

The email outbox encrypts its stored payloads using Fernet. Before using the email outbox, generate a unique key for your local environment. Run this command from the project root (the directory containing `manage.py`) after installing dependencies:

```powershell

python create_email_outbox_key.py

```

The script prints a generated Fernet key. Copy **only the key value** and add it to your local `.env` file:

```dotenv

EMAIL_OUTBOX_FERNET_KEY=<paste-your-generated-key-here>

```

The `.env.example` file includes an empty `EMAIL_OUTBOX_FERNET_KEY` entry as a configuration reference. **Do not put the generated key in `.env.example`, the README, or Git.** Never share the key or commit your local `.env` file.

Django reads the key in `src/settings.py` using:

```python

EMAIL_OUTBOX_FERNET_KEY = getenv("EMAIL_OUTBOX_FERNET_KEY")

```

Make sure your existing `.env` loading configuration is active, then restart Django or any background processes after adding the value so they load the new setting. The email outbox requires this key to encrypt and decrypt payloads.

**Important:** Generate the key once for each environment and store it securely. **Do not generate a new key every time the server starts**: changing the key without a planned rotation can make previously encrypted queued emails unreadable. Key rotation support is still under development.

For local development, the payload URL allowlist in `src/settings.py` currently permits `localhost` and `127.0.0.1`. Configure your trusted application domain before using the outbox in a production environment.

---

## Email Outbox Fernet Key Rotation (Phase 4)

**Status:** Development Complete — Production Readiness Outstanding

### Overview

The Fernet key rotation management command has been extended to support database-wide payload rotation through bounded batch processing.

The implementation focuses on preserving encrypted payload integrity, avoiding unnecessary database writes, and supporting recovery from interrupted rotation operations.

### CLI Usage & Options

Run the management command with optional flags to control batch sizing, failure handling, and dry-run previews:

```bash

# Validate Fernet configuration and preview eligible record count without modifying the database
python manage.py rotate_email_outbox_keys --dry-run
# Rotate in batches of 500, skipping bad tokens and reporting them at the end (default)
python manage.py rotate_email_outbox_keys --batch-size 500
# Abort immediately on the first decryption failure
python manage.py rotate_email_outbox_keys --batch-size 500 --fail-fast

```

| Flag | Default | Description |
|---|---|---|
| `--batch-size <int>` | `100` | Maximum number of record identifiers fetched per keyset pagination query. |
| `--dry-run` | `False` | Validates Fernet configuration and counts eligible non-empty records without writing to the database. |
| `--fail-fast` | `False` | Stops execution immediately on the first `InvalidToken` instead of skipping failed records. |

### Batch Key Rotation

The management command retrieves eligible email outbox records using UUID-based keyset pagination.

Each record is processed independently using a database transaction and row-level locking.

This approach:

- Limits the number of record identifiers retrieved per batch.
- Avoids loading the entire email outbox into memory.
- Prevents repeated selection of the same record within a rotation run.
- Avoids holding database locks across the entire rotation operation.
- Preserves successful progress when a subsequent record fails.

### Primary-Key Detection

Before rotating an encrypted payload, the command attempts authenticated decryption using the configured primary Fernet key.

If decryption succeeds, the payload is already encrypted with the required key and does not require rotation.

The original encrypted token remains unchanged, and no database update is performed.

If primary-key decryption fails, the command attempts rotation using the configured MultiFernet key chain.

| Payload Condition | Behaviour |
|---|---|
| Empty payload | Skip |
| Encrypted with the primary key | Skip |
| Encrypted with a configured previous key | Rotate |
| Cannot be decrypted with any configured key (default) | Log error, skip record, continue run, and raise `CommandError` at completion |
| Cannot be decrypted with any configured key (`--fail-fast`) | Abort immediately and raise `CommandError` |

### Environment-Based Previous-Key Configuration

The `.env.example` template documents both the primary key and previous keys:

```dotenv
EMAIL_OUTBOX_FERNET_KEY=
EMAIL_OUTBOX_OLD_FERNET_KEYS=
```

Previous keys can be supplied as a comma-separated string, for example `EMAIL_OUTBOX_OLD_FERNET_KEYS=<previous-key-1>,<previous-key-2>`. These are illustrative placeholders, not valid keys. Leave the setting empty when no previous keys are required.

Django retrieves the environment variables in `src/settings.py` using the independently tested utility imported from `utils.configuration`:

```python
from utils.configuration import parse_old_fernet_keys

EMAIL_OUTBOX_FERNET_KEY = getenv("EMAIL_OUTBOX_FERNET_KEY")
EMAIL_OUTBOX_OLD_FERNET_KEYS = parse_old_fernet_keys(
    getenv("EMAIL_OUTBOX_OLD_FERNET_KEYS", "")
)
```

The parser is a pure function: it returns an empty list for an empty string, preserves key order, strips surrounding whitespace from each entry and deliberately preserves malformed empty entries. Whitespace-only input therefore produces a list containing an empty string rather than an empty list.

This separates environment retrieval, deterministic parsing and cryptographic validation. Malformed entries are not silently discarded; the payload codec validates configured keys when constructing Fernet instances.

The codec centralises key-chain validation and encrypted payload validation. `is_encrypted_with_primary_key()` authenticates the token using only the primary key, while validating the entire configured key chain before checking the token. MultiFernet uses the primary key for new encryption and supports decryption with configured previous keys. Invalid key configuration must not be mistaken for a token encrypted with a previous key.

### Rotation Counting

The `rotate_record()` method communicates whether a database rotation was performed through its return value.

- `True`: The encrypted payload was successfully rotated and updated.
- `False`: No rotation was performed because the record no longer exists, the payload is empty, or the payload is already encrypted with the primary key.
- Exception (`InvalidToken`): The record could not be safely rotated because cryptographic processing failed.
- Exception (`OperationalError`): A database operation failed. The exception propagates rather than being treated as a legitimate skip condition.

Only successfully rotated records contribute to the command's rotation count. Operational database failures must not be misclassified as normal skip conditions.

### Transaction Management and Partial Failures

Each record is processed within its own atomic database transaction.

The rotation command does not use a single transaction covering the entire operation.

If a record fails decryption (`InvalidToken`):

- Earlier successful rotations remain committed under normal autocommit execution.
- The failing record retains its original encrypted payload.
- **Default mode (`--fail-fast` omitted):** The error is logged to `stderr`, remaining records continue processing, and a summary `CommandError` is raised at the end of the run.
- **Fail-fast mode (`--fail-fast` enabled):** Execution halts immediately and raises a `CommandError` identifying the failing record, leaving subsequent records unprocessed.

Automated regression tests verify partial failure behaviour within Django's test transaction.

A dedicated `TransactionTestCase` additionally verifies committed progress through an independent PostgreSQL connection following a fail-fast cryptographic failure.

The independent transaction test verifies that:

- The original and observer database connections use distinct PostgreSQL backend process identifiers.
- An earlier successfully rotated payload remains committed and independently visible after a subsequent `InvalidToken` failure.
- The rotated payload can be decrypted using only the new primary key, with its original plaintext preserved.
- The failing record retains its exact original encrypted token.
- The subsequent record retains its exact original encrypted token.
- All three database records remain present.

This establishes independent committed-state visibility under the tested fail-fast scenario. It does not establish durability following a database crash or recovery from an actual database outage. Concurrent rotation behaviour is verified separately under the Essential Concurrency Safeguards section.

### Operational Failure Handling

The rotation command distinguishes legitimate skip conditions, cryptographic failures and operational database failures.

#### Missing Records

A record may be deleted after its identifier has been retrieved during batch pagination but before the command attempts to retrieve and lock the record.

The `rotate_record()` method catches `EmailOutbox.DoesNotExist` within the record retrieval boundary and returns `False`.

This ensures that:

- Missing records do not interrupt the rotation of other eligible records.
- Missing records do not contribute to the successful rotation count.
- Missing records are not recreated.
- Transaction boundaries and row-level locking remain unchanged.

#### Database Operational Failures

Database `OperationalError` exceptions are deliberately allowed to propagate rather than being converted into legitimate skip conditions.

When an operational database failure occurs during record processing:

- The command terminates immediately.
- Subsequent records are not processed.
- The normal successful rotation summary is not emitted.
- The operational failure remains distinguishable from cryptographic failures and legitimate skip conditions.

This behaviour applies independently of the `--fail-fast` option, which controls `InvalidToken` failure handling.

After the underlying operational issue has been resolved, the command is designed to support safe re-execution through primary-key detection, provided the required encryption keys remain configured.

Automated regression tests verify missing-record handling, processing continuity, simulated operational exception propagation and command-level termination.

Independent committed-state visibility has been verified following a fail-fast cryptographic failure. Preservation of committed progress following an actual operational database failure and recovery from a PostgreSQL outage remain unverified.

### Interrupted Rotation Recovery and Idempotency

Automated regression tests verify recovery from an interrupted rotation. After a failed record is made decryptable by restoring the required key configuration, a subsequent execution rotates the remaining payload while preserving the exact token of an already-rotated record. A further execution reports zero rotations and leaves both tokens unchanged.

This demonstrates sequential command idempotency under the tested recovery conditions. Concurrent rotation idempotency is verified separately under the Essential Concurrency Safeguards section. These tests do not establish crash durability or general safety under all concurrent writers.

### Essential Concurrency Safeguards

The key rotation command uses pessimistic row-level locking through `select_for_update()` within an atomic transaction.

Candidate eligibility is re-evaluated after the record has been retrieved and locked. Only the encrypted payload is updated during successful rotation, preventing unnecessary modifications to unrelated fields.

#### Competing Rotation Operations

A dedicated `TransactionTestCase` verifies concurrent rotation of the same email outbox record using independent PostgreSQL database sessions.

The test verifies that:

- The first rotation successfully re-encrypts the payload using the primary key.
- Both rotation operations use distinct PostgreSQL backend process identifiers.
- Genuine database lock contention is observed using `pg_blocking_pids()`.
- The competing rotation waits while the first transaction holds the row lock.
- After the first transaction commits, the competing rotation recognises that the payload is already encrypted with the primary key and returns `False`.
- The exact encrypted token produced by the first rotation remains unchanged.
- The final payload can be decrypted using only the primary key.
- The original plaintext remains intact.

Bounded polling, database session timeouts and explicit connection cleanup are used to coordinate the test and reduce the risk of indefinite waiting.

This establishes concurrent rotation idempotency and exact ciphertext preservation under the tested conditions.

#### Stale Candidate Eligibility

A separate regression test verifies that candidate eligibility can change between candidate discovery and record processing.

The test creates an eligible `PENDING` record, discovers its identifier through the production batch pagination method, and subsequently simulates a valid cancellation by transitioning the record to `SUPERSEDED` and clearing its encrypted payload.

The test verifies that:

- The previously discovered candidate is skipped.
- The rotation method returns `False`.
- The cleared payload is not restored.
- The `SUPERSEDED` status remains unchanged.
- The original supersession timestamp and cancellation reason are preserved.
- No unintended successor record is associated with the cancelled record.

This test uses a deterministic sequential lifecycle transition rather than simultaneous database transactions.

#### Concurrency Verification Boundaries

These regression tests establish competing rotation safety and stale candidate handling under their respective tested conditions.

General concurrent-writer safety is not yet established. Email outbox workers have not yet been implemented.

Future write paths must follow appropriate locking protocols, avoid stale writes and restrict database updates to their intended fields.

All payload-producing writers must use the new primary encryption key before an operational rotation sweep begins.

### Bounded Failure Reporting

In default skip-and-report mode, the command tracks the total number of `InvalidToken` failures independently of the retained failed record IDs.

- `failed_count` counts every failed record.
- `failed_ids` retains only the first `MAX_DISPLAYED_ERRORS` (20) record IDs in processing order.
- Individual errors are written to `stderr` for the first 20 failures.
- The 21st failure emits one suppression warning; subsequent failures do not emit individual error messages or additional suppression warnings.
- The final `CommandError` reports the full failure count and the retained IDs, adding `(showing first 20)` only when the total exceeds 20.
- Fail-fast mode continues to abort immediately on the first `InvalidToken`.

This reduces auxiliary failed-ID storage from O(n) to O(1) for a fixed display limit, where n is the number of failures. This is a code-level storage bound, not a measured reduction in total process memory.

### Fernet Configuration Preflight Validation

The management command validates the configured primary and previous Fernet keys before querying eligible email outbox records.

Validation follows a deliberate execution order:

1. Validate the batch-size argument.
2. Validate the complete Fernet key configuration.
3. Count eligible email outbox records.
4. Execute the requested dry-run or rotation operation (or return if no eligible records exist).

Invalid batch-size arguments take precedence over invalid Fernet configuration.

Configuration validation is performed even when no eligible records exist or when the command is executed in dry-run mode.

#### Safe Exception Translation

The management command translates domain-specific configuration exceptions raised during preflight into controlled, operator-facing `CommandError` messages.

| Configuration failure | Command error message |
|---|---|
| Invalid primary or previous Fernet key | Invalid email outbox Fernet key configuration. |
| Missing primary Fernet key | Email outbox primary Fernet key is not configured. |

Both exception handlers use `raise ... from None` to suppress the underlying exception chain in standard traceback output.

This reduces the risk of sensitive configuration details appearing in formatted tracebacks. It does not remove the underlying exception context from memory or guarantee confidentiality across all logging, debugging and monitoring mechanisms.

#### Defensive Validation and Architectural Decision

Configuration validation is deliberately retained within both `handle()` and `rotate_record()`, alongside the existing cryptographic helper validation.

Command-level preflight validation detects configuration failures before record processing begins, while record-level validation protects independent invocations of `rotate_record()`.

Although this introduces repeated configuration validation, no performance bottleneck has been established through measurement.

The current implementation prioritises correctness, defensive validation and architectural simplicity. Optimisation is deferred until performance profiling provides evidence that additional complexity is justified.

### Dry-Run Behaviour

The management command supports a dry-run option that validates the configured primary and previous Fernet keys and counts records containing nonempty encrypted payloads without modifying the database.

If the Fernet configuration is invalid or the primary key is missing, the command raises a controlled `CommandError` before counting eligible records, even when no eligible records exist.

The dry-run count represents candidate records, not necessarily records requiring rotation.

Successful dry-run execution confirms that the configured Fernet keys pass configuration validation. It does not authenticate individual encrypted payloads, determine which encryption key was used, or guarantee that all eligible payloads can be decrypted with the configured keys.

### Post-Rotation Primary-Key Verification

The `verify_email_outbox_keys` management command independently verifies that stored, non-empty email outbox payloads can be authenticated and decrypted using only the current primary Fernet key.

Unlike normal payload decryption, which supports the configured MultiFernet key chain, post-rotation verification deliberately excludes previous encryption keys. This prevents successful fallback decryption from concealing a continued dependency on deprecated keys.

Verification operates at the cryptographic byte level without requiring UTF-8 decoding, JSON deserialisation or application-level payload validation.

The command is read-only. It does not rotate, repair, overwrite or clear encrypted payloads, and it does not modify email outbox lifecycle metadata.

#### Command Usage

Run independent primary-key verification using the default batch size:

```powershell
python manage.py verify_email_outbox_keys
```

Alternatively, specify a custom batch size:

```powershell
python manage.py verify_email_outbox_keys --batch-size 50
```

The default batch size is 100 records. The `--batch-size` argument must be a positive integer.

A zero or negative batch size raises a controlled `CommandError` before Fernet configuration validation or database record processing begins.

#### Primary-Key Configuration Preflight

The verification command validates `EMAIL_OUTBOX_FERNET_KEY` before retrieving eligible database records, including when no eligible payloads exist.

Missing or invalid primary-key configuration raises a controlled `CommandError` without exposing the configured encryption key.

The command deliberately ignores `EMAIL_OUTBOX_OLD_FERNET_KEYS`. Previous encryption keys are neither validated nor used during independent primary-key verification.

Configuration exception chains are suppressed using `raise ... from None` to reduce the risk of sensitive configuration details appearing in standard formatted tracebacks.

Successful configuration validation establishes that the primary key is structurally valid. It does not establish that the configured key is the intended operational key.

#### Verification Scope and Batch Processing

The verification command examines every email outbox record containing a non-empty encrypted payload, regardless of its lifecycle status.

Records with empty payloads are excluded because they contain no encrypted material requiring verification.

Eligible records are retrieved using bounded keyset pagination, ordered by primary key. Each batch retrieves only the record ID and encrypted payload rather than complete model instances.

This approach limits the number of records retrieved per batch and avoids unnecessary model instantiation and per-record database retrieval queries.

Verification does not acquire explicit row-level locks or perform database modifications.

Keyset pagination does not provide a consistent database-wide snapshot. Concurrent record creation, payload modification or payload clearing may affect verification coverage.

#### Verification Results and Failure Handling

The command maintains separate counts of successfully verified and failed payloads.

A payload passes verification when it can be authenticated and decrypted using only the current primary Fernet key.

A payload that raises `InvalidToken` is counted as a verification failure. This does not distinguish between encryption under a different key, malformed ciphertext or corrupted ciphertext.

Record-level cryptographic failures do not interrupt verification of subsequent eligible records.

The command retains at most 20 failed record IDs for diagnostic reporting while maintaining the complete failure count. Additional failed record IDs are omitted, and the number omitted is reported.

After completing the verification sweep, the command reports the total number of examined, verified and failed records.

If any payload fails verification, the command raises `CommandError` and does not emit the success message.

Unexpected operational failures, including database retrieval failures, propagate immediately rather than being misclassified as cryptographic verification failures. An interrupted sweep does not emit the normal completion summary or success message.

#### Verification Security and Key Retirement Boundaries

Verification diagnostics are designed to report aggregate counts and bounded failed record IDs without exposing encryption keys, encrypted payloads or decrypted payload contents.

Successful verification establishes that every payload examined during the completed sweep was authenticated and decrypted using the configured primary Fernet key.

It does not establish application-level payload validity, database-wide snapshot consistency or protection against subsequent writes using deprecated keys.

All payload-producing writers must use the new primary key before the rotation sweep begins. Operational safeguards must prevent subsequent writes using deprecated encryption keys.

Successful primary-key verification is a necessary but not sufficient condition for retiring previous encryption keys.

Previous keys must remain securely available until all relevant encrypted data dependencies, backup and recovery requirements, and operational retirement conditions have been assessed.

The verification command does not automatically remove previous encryption keys or modify encryption configuration.

### Security Considerations

- Previous encryption keys must remain available throughout the rotation process.
- Previous keys must not be removed until all relevant encrypted payloads have been successfully rotated and verified.
- Payloads that cannot be decrypted must be investigated rather than overwritten.
- Records already encrypted with the primary key should remain unchanged.
- Encryption keys and decrypted payloads must never be exposed through command output or application logs.
- Fernet configuration is validated before eligible record counting and rotation, including during dry-run execution.
- Missing and invalid Fernet configuration exceptions raised during preflight are translated into controlled `CommandError` messages without including configured key values.
- Configuration exception chains are suppressed at the preflight boundary using `raise ... from None` to reduce sensitive information disclosure through standard formatted tracebacks.
- Failure reporting retains at most 20 failed record IDs and suppresses further individual error logs after a single warning, while preserving the full failure count.
- Rotation must not unnecessarily modify email outbox lifecycle metadata.

### Testing

The key rotation management command currently has 34 passing automated tests.

Test coverage includes:

- Individual encrypted payload rotation.
- Empty payload protection.
- Failed decryption protection.
- Batch pagination without duplicate or missing records.
- Exclusion of cleared payloads.
- Invalid batch-size validation.
- Dry-run database protection.
- Rotation across multiple batches.
- Command-level failure protection (`--fail-fast` and default skip-and-report modes).
- Invalid previous-key rejection, even when the payload uses the primary key.
- Interrupted rotation recovery and repeated execution idempotency.
- Individual primary-key detection.
- Command-level skipping of already-rotated records.
- Partial rotation failure behaviour.
- Boundary regression tests for 20, 21 and 25 failed records, including accurate totals, retained and excluded IDs, truncation notices and suppression warning counts.
- Invalid previous-key configuration rejection when no eligible records exist.
- Invalid previous-key configuration rejection during dry-run execution.
- Invalid primary-key configuration rejection.
- Missing primary-key configuration rejection.
- Invalid batch-size argument precedence over invalid Fernet configuration.
- Structural verification of invalid configuration exception chain suppression.
- Structural verification of missing key exception chain suppression.
- Behavioural verification that simulated sensitive invalid configuration details are excluded from standard formatted tracebacks.
- Behavioural verification that simulated sensitive missing key details are excluded from standard formatted tracebacks.
- Missing-record handling without raising an exception or performing a rotation.
- Command-level processing continuity after encountering a missing record, including payload integrity, accurate rotation counting and prevention of unintended record creation.
- Method-level propagation of simulated database `OperationalError` exceptions without misclassifying them as legitimate skip conditions.
- Command-level termination following a simulated operational database failure, including exact invocation order, prevention of subsequent record processing and absence of a misleading success summary.
- Independent transaction verification using `TransactionTestCase` and a separate PostgreSQL connection, confirming preservation of committed progress following a fail-fast cryptographic failure, primary-key decryption, plaintext integrity and exact encrypted token preservation for failing and subsequent records.
- Concurrent rotation verification using `TransactionTestCase` and independent PostgreSQL database sessions, confirming genuine row-lock contention, concurrent rotation idempotency, exact ciphertext preservation, primary-key decryptability and plaintext integrity.
- Stale candidate eligibility verification through a deterministic lifecycle transition after candidate discovery, confirming that cancelled records are skipped without restoring cleared payloads or modifying supersession metadata.

| Failed records | Individual error logs | Retained IDs | Suppression warnings | Truncation notice |
|---:|---:|---:|---:|---|
| 20 | 20 | 20 | 0 | No |
| 21 | 20 | 20 | 1 | Yes |
| 25 | 20 | 20 | 1 | Yes |

These tests verify observable reporting behaviour; the bounded storage property is established by inspection of the implementation.

Run the management command test suite:

`python manage.py test email_outbox.tests.test_rotate_email_outbox_keys`

**Current Result: 34 tests passing.**

#### Post-Rotation Verification Tests

The independent post-rotation verification management command has 17 passing automated tests.

Test coverage includes:

- Zero batch-size rejection.
- Negative batch-size rejection.
- Missing primary-key configuration rejection.
- Invalid primary-key configuration rejection.
- Independence from invalid previous-key configuration.
- Successful verification when no eligible payloads exist.
- Rejection of payloads encrypted using a previous key.
- Rejection of payloads encrypted using an unknown key.
- Rejection of malformed encrypted payloads.
- Successful cryptographic verification of non-UTF-8 plaintext.
- Continued verification after an individual record fails.
- Verification scope based on non-empty payloads across lifecycle statuses.
- Bounded keyset pagination, exact record coverage and deterministic ordering.
- Record state preservation and absence of detected database modification queries during successful verification.
- Bounded failure reporting with accurate aggregate counts and omitted record ID reporting.
- Propagation of simulated operational database failures without misleading completion or success messages.
- Protection against disclosure of synthetic sensitive values through standard output, standard error and command exception messages.

Run the dedicated verification command test suite:

```powershell
python manage.py test email_outbox.tests.test_verify_email_outbox_keys
```

**Current Result: 17 tests passing.**

#### Cryptographic Helper Regression Tests

The encryption utility now provides a byte-level decryption method, `decrypt_bytes()`, which separates cryptographic authentication and decryption from plaintext decoding and JSON deserialisation.

Six additional encryption utility tests cover:

- Preservation of original plaintext bytes.
- Acceptance of encrypted tokens supplied as bytes.
- Successful decryption of non-UTF-8 plaintext.
- Rejection of unsupported encrypted token types.
- Rejection of malformed encrypted tokens.
- Rejection of tokens encrypted using a different key.

Seven additional payload codec tests cover:

- Primary-key verification of non-UTF-8 plaintext.
- Primary-key verification with missing primary-key configuration.
- Primary-key verification with invalid primary-key configuration.
- Primary-key verification independently of invalid previous-key configuration.
- Primary-key configuration preflight independently of invalid previous-key configuration.
- Preflight rejection of missing primary-key configuration.
- Preflight rejection of invalid primary-key configuration.

Run the dedicated cryptographic helper test suites:

```powershell
python manage.py test utils.tests.test_encryption
python manage.py test email_outbox.tests.test_payload_codec
```

**Current Results:**

- Encryption utility: 17 tests.
- Payload codec: 29 tests.

Both modules passed within the final combined regression suite.

#### Configuration Parsing Tests

Seven independent unit tests cover empty configuration, single and multiple keys, whitespace normalisation, malformed empty entries, trailing commas and whitespace-only input. Five manual configuration smoke tests also verified environment-based settings before the parser extraction.

```powershell
python -m unittest utils.tests.test_configuration -v
python manage.py test email_outbox utils.tests.test_configuration utils.tests.test_encryption
```

| Test Suite | Passing Tests |
|---|---:|
| Key rotation management command (subset) | 34 |
| Post-rotation verification command (subset) | 17 |
| Payload codec (subset) | 29 |
| Key rotation lifecycle integration tests | 3 |
| Other email outbox tests | 72 |
| **Email outbox subtotal** | **155** |
| Configuration parser | 7 |
| Encryption utility | 17 |
| **Combined total** | **179** |

#### Key Rotation Lifecycle Integration Tests

Three isolated application-level integration tests cover:

- Successful configuration transition, dry run, rotation, independent verification and simulated previous-key removal.
- Partial rotation and controlled forward recovery following a missing historical encryption key.
- Historical ciphertext dependencies and temporary historical key recovery following successful live payload rotation.

Run the dedicated lifecycle integration test suite:

```powershell
python manage.py test email_outbox.tests.test_key_rotation_lifecycle --verbosity 2
```

**Current result: 3 tests passing.**

The full application regression suite now contains 222 passing tests. The Django system check identified no issues.

The rehearsal uses disposable encryption keys, synthetic payloads, temporary configuration overrides and an isolated test database.

Detailed rehearsal evidence is recorded in Section 15.24 of the [Email Outbox Key Rotation and Key Retirement Runbook](docs/operations/email_outbox_key_rotation_runbook.md).

### Current Limitations

- Configuration preflight validation, safe exception translation and bounded `InvalidToken` failure reporting are implemented and regression-tested.
- Missing-record handling, processing continuity, operational exception propagation and command-level termination are implemented or preserved and regression-tested.
- Operational failure regression tests use simulated database exceptions. Recovery from an actual PostgreSQL outage has not been verified.
- Preflight assumes stable Fernet configuration throughout execution. Configuration failures raised during subsequent record-level validation are not covered by the preflight exception translation boundary.
- Traceback confidentiality tests cover standard formatted tracebacks with simulated sensitive details, not all logging, debugging or monitoring mechanisms.
- Repeated configuration validation is retained deliberately; its performance cost has not been profiled.
- Independent committed-state visibility following a fail-fast cryptographic failure has been verified using `TransactionTestCase` and a separate PostgreSQL connection.
- Concurrent rotation idempotency and exact ciphertext preservation have been verified using independent PostgreSQL sessions with observed row-lock contention.
- Stale candidate eligibility revalidation and cancellation state preservation have been verified through a deterministic lifecycle transition after candidate discovery.
- Crash durability, preservation of committed progress following actual operational database failures and general concurrent-writer safety remain unverified. Future email outbox worker write paths will require dedicated concurrency verification.
- All writers must use the new primary key before the rotation sweep; keyset pagination is not a snapshot.
- Independent primary-key verification is implemented and regression-tested, including byte-level cryptographic verification, bounded batch processing, read-only behaviour and bounded failure reporting.
- Verification deliberately excludes previous encryption keys and does not establish application-level payload validity.
- Verification does not provide database-wide snapshot consistency or prevent subsequent writes using deprecated encryption keys.
- Verification diagnostics have been tested against disclosure of synthetic sensitive values through standard output, standard error and command exception messages. Comprehensive diagnostic confidentiality remains unverified.
- Verification behaviour under operational database failure has been tested using simulated exceptions, not an actual PostgreSQL outage.
- Successful primary-key verification is necessary but not sufficient for safe retirement of previous encryption keys.
- A draft operational key rotation and key retirement runbook has been completed. Deployment-specific validation, operational authorisation and production key retirement safeguards remain outstanding.
- Isolated lifecycle integration tests provide supporting application-level recovery evidence but do not establish production infrastructure, backup restoration or deployment-level concurrency guarantees.

### Production Readiness

The application-level email outbox encryption key rotation and independent post-rotation primary-key verification capabilities have been implemented and regression-tested.

The development milestone includes:

- MultiFernet encryption and decryption support.
- Previous-key configuration parsing and validation.
- Bounded key rotation processing.
- Independent primary-key verification.
- Operational failure handling and controlled re-execution.
- Isolated lifecycle and recovery integration tests.
- Operational key rotation and key retirement documentation.
- Resolution of the identified source-code documentation and configuration maintenance findings.

The full application regression suite contains 222 passing tests.

The [Email Outbox Key Rotation and Key Retirement Runbook](docs/operations/email_outbox_key_rotation_runbook.md) defines the proposed operational requirements, recovery procedures, historical key dependency safeguards and previous-key retirement criteria.

The runbook is a draft operational framework and has not been approved for production execution.

Outstanding requirements include:

- Email outbox producer and worker integration.
- Production secret management and secure configuration distribution.
- Application-wide writer coordination and concurrency validation.
- Production database backup and restoration validation.
- Historical encryption key dependency management.
- Deployment-specific operational rehearsal.
- Independent operational authorisation.
- Previous-key retirement and permanent destruction validation.

The command examples documented above describe the implemented management command interfaces. They do not authorise production execution.

Successful automated testing and isolated lifecycle rehearsal do not independently establish production readiness.

**Phase 4 application-level development is complete. Production operational readiness and authorisation remain outstanding.**

---

## PostgreSQL Must Be Running

If the Django development server hangs after:

```

System check identified no issues (0 silenced).

```

and does not continue to:

```

Starting development server at http\://127.0.0.1:8000/

```

then the most likely cause is that the PostgreSQL service is not running.

Django attempts to connect to the database during startup, and if the database is unavailable, the server may appear to freeze or fail to complete startup.

---

### Fix (Windows)

1. Press `Win + R`

2. Type:

```

services.msc

```

3. Locate **PostgreSQL**

4. Ensure the service is **Running**

   - If not, click **Start**

   - Or right-click → **Restart**

5. (Recommended) Set Startup Type to:

```

Automatic

```

---

### Quick Port Check

```bash

netstat -ano | findstr :5432

```

---

### Why this happens

Django connects to PostgreSQL during startup.

If the database is not running:

- migrations cannot be checked
- connection times out
- server startup halts

---

# Django Database Configuration

Configure `settings.py`:

```python

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': getenv("NAME"),
        'USER': getenv("USER"),
        'PASSWORD': getenv("PASSWORD"),
        'HOST': getenv("HOST"),
        'PORT': getenv("PORT"),
    }
}

```

---

# Run Migrations

```bash

python manage.py makemigrations
python manage.py migrate

```

---

# Seed Demo Banking Data

This project includes management commands for seeding and resetting simulation banking data during development.

The seed command provisions demo banks using the internal banking allocation system.

This includes:

- banks
- sort code allocation ranges
- allocation state records
- provisioning metadata

⚠️ These commands are intended for development environments or testing simulations only.

---

# Seed Banks

Run the following command:

```bash

python manage.py seed_banks

```

This will create the predefined demo banks included with the project.

Example seeded data includes:

- digital banks
- investment banks
- mutual banks
- high-street banking simulations

The command uses the internal:

```python

BankProvisioningService

```

to ensure all required allocation and provisioning workflows are executed correctly.

---

# Reset Simulation Data

To clear simulation banking data during development:

```bash

python manage.py reset_simulations

```

This command removes simulation allocation records and seeded banking data so the environment can be reseeded cleanly.

Example cleanup includes:

- bank accounts
- sort codes
- allocation state records
- seeded banks

⚠️ This command should only be used in development or for running the simulation.

---

# Reseeding Workflow

Typical development workflow:

```bash

python manage.py reset_simulations
python manage.py seed_banks

```

This allows the banking simulation environment to be rebuilt from a clean state.

---

# Static Logo Files

Bank logos are stored as static assets.

Expected location:

```text

static/banks/logo/

```

Example:

```text

static/banks/logo/atlas-bank.png

```

The seed data references these static image paths directly.

---

# Why Static Assets Are Used for Logos

The project intentionally stores demo bank logos inside static assets instead of user-uploaded media files.

This ensures:

- cloned repositories work immediately
- seeded banks always have logo references
- contributors do not need manual media setup
- demo environments remain reproducible

This approach is intended for simulation and development workflows.

---

# 👤 Create Superuser

```bash

python manage.py createsuperuser

```

---

# Open Two Terminals

## Terminal One — Run Django Server

```bash

python manage.py runserver

```

---

# 📧 Development Email Storage

Since this project is a **banking simulation environment**, emails are handled locally during development instead of being sent through an external email provider. This keeps the project self-contained and avoids requiring developers to configure an external email service while testing workflows.

This allows registration emails and other notifications generated by the application to be tested without requiring email service configuration.

After performing actions such as user registration or account-related workflows, generated emails can be found inside:

```text

send_emails/dev/

```

Example:

```text

send_emails/
└── dev/
    ├── welcome_email.log
    ├── verification_email.log
    └── account_notification.log

```

This approach keeps the development setup simple by:

- avoiding the need to configure external email services
- allowing developers to view generated emails locally
- making email workflows easier to test during development

In a production environment, emails would typically be delivered through a configured email service provider. This local email storage workflow is intended only for the simulated banking environment.

**Note:**

- The filenames shown above in the examples are simplified examples for readability. In the actual application, the backend controls email file naming and generates a unique random filename with a `.log` extension. To locate your email, check the latest generated file.

---

## Terminal Two — Run Django-Q

This allows background tasks such as email processing.

```bash

python manage.py qcluster

```

---

# Password Reset Security & Timing Attack Mitigation

The password reset functionality is designed to reduce the risk of **user enumeration through timing attacks**, while ensuring that email processing does not block the application.

## What is a timing attack?

A timing attack occurs when an attacker measures differences in application response times to infer information that should remain private.

For example, when a user requests a password reset, the application returns the same generic message regardless of whether the email address exists:

> If an account exists with this email address, a password reset link will be sent.

Although this prevents the application from explicitly revealing whether an account exists, the time taken to return the response may still expose that information.

Consider two scenarios:

**Scenario 1 — Email address exists**

1. The application searches for the email address.

2. The associated user is found.

3. A password reset token is generated.

4. A password reset email is prepared and sent.

5. The application returns a response.

**Scenario 2:  Email address does not exist**

1. The application searches for the email address.

2. No matching user is found.

3. The application returns a response.

The first scenario may take longer because additional operations are performed.

An attacker could repeatedly submit different email addresses and compare their response times. Over many requests, these differences may allow the attacker to infer which addresses are registered.

This is known as **timing-based user enumeration**.

Although discovering a registered email address does not directly compromise an account, it provides information that could be used in further attacks.

## How does the application mitigate this?

The application uses **Django-Q** to delegate password reset processing to an asynchronous background task.

Instead of performing account-dependent operations during the HTTP request, the application queues the work for background processing.

The intended workflow is:

1. A user submits their email address through the forgotten password form.

2. The application queues a background task using Django-Q.

3. The application returns the same generic response regardless of whether the email address exists in the same time which instantaneously.

4. The Django-Q worker processes the request independently.

5. If an eligible account exists, a password reset token is generated and an email is prepared for delivery.

6. If no eligible account exists, no reset email is generated.

By moving account-dependent operations into the background task, the application reduces differences in HTTP response times that could otherwise reveal whether an account exists.

This approach also improves the user experience because the application does not need to wait for email processing before responding.

**Important:** Asynchronous processing reduces timing-based information leakage but does not guarantee its elimination. The user lookup and other account-dependent operations must occur inside the background task for this mitigation to be effective.

## Current implementation status

The password reset functionality is currently under development.

The initial implementation introduces asynchronous request handling and a password reset page.

However:

- Password reset email delivery is not yet implemented.
- Password reset tokens are not yet validated.
- The reset page currently accepts arbitrary username and token values.
- Password updating through the reset link is not yet functional.

These features will be implemented in subsequent development stages.

---

# Some Available Routes

- App:

  http\://127.0.0.1:8000/

- Dashboard:

  http\://127.0.0.1:8000/dashboard

- Terms:

  http\://127.0.0.1:8000/terms-and-conditions

- Admin:

  http\://127.0.0.1:8000/admin/

---

# 🧪 Troubleshooting

## ❌ Dependency or Import Errors

- Ensure the correct Python version is installed (3.11–3.13)
- Recreate the virtual environment

---

## ❌ Database Connection Failed

- Ensure PostgreSQL service is running
- Verify `.env` values

---

## ❌ Migration Issues

```bash

python manage.py migrate --run-syncdb

```

---

# 📌 Notes

- Django connects directly to PostgreSQL
- pgAdmin is only a graphical database management tool
- Always use environment variables for secrets
- Keep dependencies pinned for stability
- Recreate the virtual environment if the Python version changes

---

# Role-Based Access Control (RBAC)

The system includes a structured Role-Based Access Control (RBAC) implementation using Django Groups and Permissions.

This transforms the Django admin into a:

> role-aware banking-style internal access control system

with:

- role assignment
- permission mapping
- secure admin workflows
- user visibility restrictions
- internal administrative controls

---

# Creating Roles

As a superuser navigate to:

```text

Authentication and Authorisation → Groups

```

Then:

1. Click `Add group`

2. Enter a role name such as:

   - Admin

   - Teller

   - Support

   - Customer

3. Assign permissions to the role

4. Click save

The group now acts as a reusable system role.

---

# Assigning Permissions to Roles

Inside the group:

- Add permissions for relevant models
- Define what actions the role can perform

Example:

| Role    | Example Permissions            |
| ------- | ------------------------------ |
| Teller  | View accounts, change accounts |
| Support | View customers                 |
| Admin   | Full permissions               |

Django permissions include:

- view
- add
- change
- delete

---

# Assigning Users to Roles

Navigate to:

```text

Groups → Users tab

```

Then:

1. Click `Add another User`

2. Select the user

3. Click save

This automatically assigns all permissions attached to the group to the selected user.

⚠️ It is important to save the group before configuring admin access for the user.

Without saving the user into the group first, the role permissions may not yet be attached to the user account, which can result in manually reassigning permissions later.

---

# Django Admin Access Requirement

For a user to access Django admin:

```python

is_staff = True

```

must be enabled.

To enable this:

1. Open the user account

2. Enable `is_staff`

3. Click save

Without this, the user will authenticate successfully but will not be authorised to access the admin interface.

Example:

```text

You are authenticated as \\\\\\\\<email>, but are not authorised to access this page.

```

---

# User Visibility and Security Filtering

Admin user selection is automatically filtered to:

- active users only
- unlocked users only
- staff-aware visibility restrictions

This prevents inactive or locked accounts from being assigned within sensitive workflows.

---

# Permission-Based Admin Visibility

Once a user has been assigned:

- a role (group permissions)
- `is_staff=True`

they can successfully login and access the Django admin interface.

However, users will only see:

- models
- admin pages
- actions
- workflows

that their assigned permissions allow them to access.

This means the admin interface dynamically changes depending on the user's assigned role and permissions.

Example:

| Role    | Example Admin Visibility                     |
| ------- | -------------------------------------------- |
| Teller  | Accounts and transaction-related models only |
| Support | Customer support related models only         |
| Admin   | Full administrative access                   |

This ensures that internal users only interact with the parts of the system required for their operational responsibilities set to

them by the superuser.

The design is to ensure a secure and banking-style internal administration system built around the principle of:

> least privilege access control

# Create Banks and Bank Accounts

This project uses **sequential allocation** for both sort codes and account numbers.

The system intentionally avoids random number generation for financial identifiers.

---

# Why Sequential Generation Is Used

Sequential generation provides several guarantees required in banking and financial systems:

- predictable allocation boundaries
- collision prevention
- deterministic identifier issuance
- easier auditing and traceability
- efficient concurrency handling
- allocation integrity across banks

In this system, each bank receives an isolated allocation block.

All generated identifiers are issued sequentially within the assigned range.

Example:

```text

Bank A allocation block:
0 → 200000
Generated identifiers:
Sort Code:     000001
Account No:    00000001
Next:
Sort Code:     000002
Account No:    00000002

```

Another bank receives a different allocation range:

```text

Bank B allocation block:
200001 → 400000
Generated identifiers:
Sort Code:     200001
Account No:    00000001

```

This guarantees that identifier spaces never overlap between banks.

---

# Why Random Generation Is Avoided

The system intentionally avoids random generation because banking systems require strong guarantees around:

- uniqueness
- traceability
- allocation safety
- deterministic provisioning

Example of avoided approach:

```python

random.randint(0, 9999999)

```

Random generation introduces risks such as:

- collision handling complexity
- retry logic during concurrency
- fragmented identifier spaces
- reduced auditability
- non-deterministic allocation behaviour

Sequential allocation provides a safer and more predictable approach.

---

# Concurrency Safety

Identifier generation is protected using:

- database transactions
- row-level locking (`select_for_update`)

This prevents race conditions during concurrent account creation.

Guarantees include:

- no duplicate identifiers
- consistent allocation state
- atomic account creation workflows

---

# Allocation Architecture

The allocation system is composed of several domain components:

| Component                 | Responsibility                     |
| ------------------------- | ---------------------------------- |
| `SortCodeAllocationState` | Tracks global allocation progress  |
| `SortCodeRangePool`       | Stores reusable allocation ranges  |
| `SortCode`                | Tracks per-bank issued identifiers |
| `BankProvisioningService` | Creates and provisions banks       |
| `AccountService`          | Safely provisions bank accounts    |

This architecture helps maintain strict allocation integrity while supporting scalability and concurrency safety.
