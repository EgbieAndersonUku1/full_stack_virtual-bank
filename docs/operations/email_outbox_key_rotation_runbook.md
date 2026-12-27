# Email Outbox Key Rotation and Key Retirement Runbook

**Document status:** Draft — Not approved for production use

**Project:** Full Stack Virtual Bank

**Component:** Transactional Email Outbox

**Development phase:** Phase 4 — Encryption Key Rotation

## 1. Purpose

This runbook defines the operational procedure for securely rotating encryption keys used to protect stored email outbox payloads and safely retiring previous encryption keys.

The objectives of this procedure are to:

- Maintain the confidentiality and integrity of encrypted email outbox payloads.
- Preserve access to existing encrypted payloads throughout the rotation process.
- Prevent continued dependency on deprecated encryption keys.
- Establish controlled and repeatable key rotation procedures.
- Independently verify successful migration to the current primary encryption key.
- Define operational safeguards against concurrent writes using deprecated encryption keys.
- Establish failure handling and recovery procedures.
- Define the conditions under which previous encryption keys may be safely retired.
- Support operational accountability, auditability and traceability.

Successful key rotation and independent primary-key verification do not, by themselves, establish that previous encryption keys can be safely retired.

## 2. Scope

### 2.1 In Scope

This runbook applies to the encryption keys and encrypted payloads associated with the transactional email outbox component.

The procedure covers:

- Primary Fernet encryption key management.
- Previous Fernet encryption key management.
- MultiFernet configuration transitions.
- Secure generation, storage and distribution of encryption keys.
- Coordination of payload-producing writers.
- Pre-rotation configuration validation and dry-run execution.
- Rotation of eligible encrypted email outbox payloads.
- Independent post-rotation primary-key verification.
- Operational failure handling and recovery.
- Backup and historical encrypted data dependencies.
- Previous-key retirement criteria.
- Operational evidence collection and authorisation.

### 2.2 Out of Scope

This runbook does not define procedures for:

- Rotation of Django secret keys.
- Database credential rotation.
- Authentication token or session signing key rotation.
- Encryption key management for unrelated application components.
- Database infrastructure encryption key rotation.
- Automatic or scheduled encryption key rotation.
- Repair or reconstruction of corrupted encrypted payloads.
- Application-level validation of decrypted email outbox payload contents.

### 2.3 Operational Boundaries

The email outbox key rotation and independent primary-key verification management commands operate within their documented implementation boundaries.

Keyset pagination does not provide a consistent database-wide snapshot. Successful verification establishes that the payloads examined during a completed verification sweep can be authenticated and decrypted using the configured primary Fernet key.

It does not establish protection against subsequent writes using deprecated encryption keys, application-level payload validity or the absence of historical dependencies on previous keys.

Production execution remains prohibited until the required operational safeguards, recovery procedures, concurrency controls and authorisation criteria have been established and validated.

## 3. Operational Prerequisites

All mandatory operational prerequisites must be satisfied before an email outbox encryption key rotation is authorised.

Failure to satisfy any mandatory prerequisite must prevent the rotation from proceeding.

### 3.1 Application and Infrastructure Readiness

Before initiating a key rotation, the responsible operator must confirm that:

- The approved application version supports MultiFernet encryption and decryption.
- The key rotation management command is available.
- The independent primary-key verification management command is available.
- The relevant automated regression tests have passed against the approved application version.
- All required database migrations have been applied.
- The application database is available and operational.
- The target application environment and database have been positively identified.
- Sufficient operational resources and an appropriate maintenance window are available.
- No unresolved application or infrastructure incident could compromise the rotation process.

### 3.2 Encryption Configuration Readiness

The responsible operator must confirm that:

- The existing primary encryption key is available and securely stored.
- All previous encryption keys required to decrypt existing payloads remain securely available.
- The replacement primary encryption key has been securely generated and validated.
- The replacement primary key is distinct from the existing primary key and all retained previous keys.
- The proposed encryption configuration has been independently reviewed.
- All relevant application processes can receive the updated encryption configuration.
- Encryption keys are not exposed through source control, application logs, operational documentation or diagnostic output.

The following application settings are relevant to the rotation procedure:

- `EMAIL_OUTBOX_FERNET_KEY`
- `EMAIL_OUTBOX_OLD_FERNET_KEYS`

Structural validation of a Fernet key does not establish that it is the intended operational key.

### 3.3 Backup and Recovery Readiness

Before rotation begins:

- An appropriate database backup must be available.
- The backup must satisfy the applicable recovery requirements.
- Backup restoration procedures must have been validated.
- Encryption keys required to decrypt restored historical payloads must remain securely available.
- The relationship between retained backups and their required encryption keys must be understood.
- Recovery responsibilities and escalation procedures must be established.
- The consequences of partial rotation and configuration rollback must be assessed.

A database backup alone is insufficient to guarantee recovery of encrypted payloads if the required encryption keys are unavailable.

### 3.4 Writer Coordination Readiness

All application processes capable of creating or modifying encrypted email outbox payloads must be identified before rotation begins.

These may include:

- Web application processes.
- Background workers.
- Scheduled tasks.
- Management commands.
- Administrative operations.
- External integrations capable of initiating payload-producing application operations.

The responsible operator must establish an operational mechanism that prevents subsequent writes using deprecated encryption keys.

All payload-producing writers must use the replacement primary encryption key before the rotation sweep begins.

Where this cannot be reliably established, affected writers must remain suspended until an approved configuration transition and verification procedure has been completed.

The rotation and verification management commands do not independently enforce these operational safeguards.

### 3.5 Operational Authorisation

Before executing a rotation, the following must be established:

- An approved change record or equivalent operational authorisation.
- A defined rotation scope and target environment.
- An identified responsible operator.
- An identified reviewer or authorising authority.
- An agreed maintenance window, where required.
- Documented execution, verification and recovery procedures.
- Defined success criteria and failure escalation conditions.
- An approved method for recording operational evidence without exposing sensitive information.

Production key rotation must not proceed solely on the basis of successful automated regression testing.

### 3.6 Mandatory Stop Conditions

The rotation must not begin if any of the following conditions apply:

- The target environment cannot be positively identified.
- Required encryption keys are missing or inaccessible.
- The proposed encryption configuration cannot be validated.
- Required backups or recovery capabilities are unavailable.
- Payload-producing writers cannot be reliably coordinated.
- An unresolved incident threatens database or application availability.
- Required operational authorisation has not been obtained.
- The approved execution or recovery procedure is incomplete.

Any unmet prerequisite must be documented and resolved before operational authorisation is reconsidered.

## 4. Roles and Responsibilities

Key rotation and key retirement require clearly defined operational accountability.

The roles described below represent proposed operational responsibilities. They do not establish that dedicated personnel or organisational functions currently exist within the project.

### 4.1 Change Owner

The change owner is responsible for:

- Defining the purpose and scope of the rotation.
- Coordinating operational planning.
- Ensuring that mandatory prerequisites are satisfied.
- Establishing execution and recovery responsibilities.
- Obtaining the required operational authorisation.
- Ensuring that operational evidence and outstanding risks are documented.

### 4.2 Responsible Operator

The responsible operator is responsible for:

- Confirming the target environment.
- Performing approved operational prerequisite checks.
- Coordinating the encryption configuration transition.
- Executing the approved rotation management command.
- Executing independent post-rotation primary-key verification.
- Recording non-sensitive execution results.
- Stopping execution when defined failure conditions arise.
- Escalating unexpected operational failures.

The responsible operator must not independently retire previous encryption keys without the required retirement authorisation.

### 4.3 Encryption Key Custodian

The encryption key custodian is responsible for:

- Secure generation and storage of encryption keys.
- Controlled access to cryptographic material.
- Secure distribution of approved encryption configuration.
- Maintaining the availability of required previous encryption keys.
- Assessing historical encryption key dependencies.
- Executing authorised key retirement activities.

Encryption key values must not be included in operational evidence, change records or runbook documentation.

### 4.4 Application and Infrastructure Owner

The application and infrastructure owner is responsible for:

- Identifying relevant application processes and payload-producing writers.
- Coordinating worker suspension, restart or configuration reload where required.
- Establishing safeguards against deprecated-key writes.
- Confirming application and database availability.
- Supporting backup, restoration and operational recovery activities.
- Assessing infrastructure and concurrency-related risks.

### 4.5 Independent Reviewer or Authorising Authority

The independent reviewer or authorising authority is responsible for:

- Reviewing the proposed rotation scope and operational prerequisites.
- Reviewing the execution and recovery procedures.
- Assessing the recorded rotation and verification results.
- Confirming that unresolved failures have been appropriately addressed.
- Reviewing backup and historical encryption key dependencies.
- Authorising previous-key retirement only when all applicable retirement criteria have been satisfied.

Successful primary-key verification must not be treated as automatic authorisation to retire previous encryption keys.

### 4.6 Separation of Duties

Where operational resources permit, execution, review and key retirement authorisation should be assigned to separate individuals.

For development or simulated environments, a single individual may perform multiple operational roles, provided that the responsibilities and limitations are explicitly documented.

Production execution requires an approved accountability and authorisation model. Any exceptions to separation-of-duties requirements must be formally assessed and authorised.

### 4.7 Operational Accountability

All significant operational decisions must be traceable to the responsible role and applicable authorisation.

The operational record must distinguish between:

- Authorisation to initiate key rotation.
- Confirmation of rotation execution.
- Confirmation of independent primary-key verification.
- Authorisation to resume suspended application operations, where applicable.
- Authorisation to retire previous encryption keys.

These are distinct operational decisions and must not be treated as interchangeable.

## 5. Key Generation and Secure Storage

Email outbox encryption keys constitute sensitive cryptographic material and must be protected throughout their operational lifecycle.

The confidentiality of encrypted email outbox payloads depends on the confidentiality of the encryption keys used to protect them.

### 5.1 Implemented Key Generation Mechanism

The application provides a Fernet encryption key generation method through the `Encryption` utility located at:

`utils/security/encryption.py`

The `Encryption.generate_key()` method delegates key generation to the Fernet implementation provided by the Python `cryptography` library:

```python
return Fernet.generate_key().decode()
```

The generated key is a URL-safe Base64-encoded representation of 32 bytes of cryptographically generated key material.

The application does not implement a custom cryptographic random key generation algorithm.

The generated key must be preserved in its complete, unmodified form.

### 5.2 Existing Standalone Key Generation Script

The repository contains a standalone key generation script:

`create_email_outbox_key.py`

The script delegates key generation to `Encryption.generate_key()`.

The existing script prints the generated encryption key to standard output.

Consequently, generated encryption keys may be exposed through:

- Terminal output and scrollback.
- Terminal session transcripts.
- Redirected standard output.
- Automated execution logs.
- Screen recordings and screenshots.
- Shared or remotely observed terminal sessions.

The standalone script must not be treated as an approved production key provisioning mechanism in its current form.

Production key generation requires an approved mechanism that securely transfers generated cryptographic material into the designated secret storage system without unnecessary disclosure.

The availability of a cryptographically secure key generation method does not independently establish the security of the surrounding key provisioning process.

### 5.3 Replacement Key Generation Requirements

A replacement primary encryption key must:

- Be generated using an approved cryptographically secure key generation mechanism.
- Be structurally valid for use with Fernet.
- Be distinct from the existing primary encryption key.
- Be distinct from all retained previous encryption keys.
- Be generated within an appropriately controlled operational environment.
- Be securely stored before it is introduced into application configuration.
- Be accessible only to authorised personnel and application processes.

Encryption keys must not be derived from passwords, predictable strings, timestamps or manually constructed values.

Replacement key uniqueness must be assessed without exposing encryption key values through operational evidence or diagnostic output.

Encryption keys must not be automatically regenerated during application startup.

### 5.4 Secure Key Storage

Production encryption keys must be stored using an approved secret management mechanism appropriate to the deployment environment.

The selected mechanism must support:

- Controlled access to cryptographic material.
- Protection of stored secrets.
- Secure retrieval by authorised application processes.
- Operational access auditing where applicable.
- Retention of previous encryption keys.
- Recovery of required encryption keys following an operational failure.
- Controlled modification and retirement of stored secrets.

Encryption keys must not be stored in:

- Source-controlled application files.
- Committed environment configuration files.
- Application documentation.
- Issue tracking systems.
- Unprotected operational notes.
- Application or infrastructure logs.
- Unapproved messaging or communication systems.

The `.env.example` file must contain configuration names and illustrative placeholders only.

Local development environment files containing actual encryption keys must remain excluded from source control and must be appropriately protected.

The use of a local environment file does not independently establish production-grade secret management.

### 5.5 Application Encryption Configuration

The canonical email outbox encryption configuration settings are:

- `EMAIL_OUTBOX_FERNET_KEY`
- `EMAIL_OUTBOX_OLD_FERNET_KEYS`

The primary setting identifies the encryption key used for new encrypted email outbox payloads.

The previous-key setting identifies additional retained encryption keys required to decrypt payloads encrypted using earlier keys.

The application supports multiple previous encryption keys through its MultiFernet configuration.

Configuration values must be obtained through the approved secret provisioning mechanism.

Actual encryption key values must not be included in this runbook or its associated operational evidence.

### 5.6 Secure Key Distribution

Replacement encryption keys must be distributed only to authorised application processes through an approved configuration or secret provisioning mechanism.

Before rotation begins, the responsible operator must establish that:

- All relevant application instances have received the intended encryption configuration.
- Payload-producing writers use the replacement primary encryption key.
- Required previous encryption keys remain available for decryption.
- Stale application processes cannot continue producing payloads using deprecated encryption keys.
- Configuration changes have been applied consistently across the relevant deployment environment.

Updating a stored configuration value does not independently establish that all running application processes have loaded the updated value.

Process restart, configuration reload or other deployment-specific mechanisms may be required.

The appropriate configuration distribution and process coordination mechanisms must be established and validated for the target environment.

### 5.7 Previous-Key Preservation

The existing primary encryption key must be preserved when introducing a replacement primary key.

All previously retained encryption keys must remain available unless their retirement has already been independently authorised.

The replacement primary key must not be introduced in a manner that removes access to encrypted payloads that still depend on earlier keys.

Previous encryption keys may remain necessary for:

- Existing encrypted email outbox payloads.
- Partially completed rotation operations.
- Operational failure recovery.
- Historical database backups.
- Restored application environments.
- Other identified historical encrypted data dependencies.

Successful rotation and independent primary-key verification do not automatically eliminate these dependencies.

Previous encryption keys must remain securely available until all applicable retirement criteria have been satisfied.

### 5.8 Suspected Encryption Key Exposure

If an encryption key is suspected or confirmed to have been exposed, the event must be treated as a security incident.

The responsible operator must:

- Prevent further unnecessary disclosure.
- Notify the responsible security or authorising role.
- Identify the affected encryption key and relevant operational dependencies without reproducing its value in incident records.
- Assess the potential impact on encrypted payload confidentiality and integrity.
- Preserve required recovery capabilities.
- Follow the approved security incident response procedure.

A suspected compromise must not be treated as an ordinary scheduled key rotation without an appropriate security assessment.

Rotating an exposed encryption key does not reverse previous disclosure or prevent decryption of historical ciphertext already obtained by an unauthorised party.

### 5.9 Operational Evidence and Confidentiality

Key generation and provisioning evidence may include:

- An approved change reference.
- The generation date and time.
- The responsible operational role.
- The target environment.
- A non-sensitive key identifier or secret version reference.
- Confirmation of structural key validation.
- Confirmation of secure storage.
- Confirmation of authorised distribution.
- Confirmation that required previous keys remain available.

Operational evidence must not contain:

- Actual encryption key values.
- Complete encryption configuration containing secret values.
- Encrypted email outbox payloads.
- Decrypted email outbox payload contents.
- Unredacted secret management output.

### 5.10 Current Implementation Limitations

The following limitations remain relevant:

- The standalone key generation script exposes generated encryption keys through standard output.
- The standalone script has not been established as a secure production key provisioning mechanism.
- A production secret management mechanism has not yet been established and validated within this runbook.
- Secure configuration distribution and consistent process-level configuration adoption require deployment-specific validation.
- Automated key lifecycle management and retirement are not implemented within the reviewed email outbox rotation workflow.

These limitations must be assessed and appropriately resolved or mitigated before production key rotation is authorised.

## 6. Writer Coordination and Concurrency Safeguards

Successful encryption key rotation requires coordination of all application processes capable of creating, modifying or consuming encrypted email outbox payloads.

The key rotation and independent primary-key verification management commands do not independently establish application-wide concurrency safeguards.

### 6.1 Current Implementation Status

At the current stage of Phase 4 development, the transactional email outbox component provides:

- An email outbox database model.
- Database-level integrity constraints.
- Payload schema validation.
- Payload encryption and decryption utilities.
- MultiFernet encryption configuration support.
- An encryption key rotation management command.
- An independent primary-key verification management command.

Application-level email outbox producers and background email outbox workers have not yet been implemented or identified within the reviewed application integration paths.

Existing password reset email delivery functionality predates the transactional email outbox implementation.

The existence of legacy email delivery functionality must not be interpreted as evidence of transactional email outbox integration.

The operational writer coordination requirements described in this section are therefore prospective safeguards that must be implemented and validated as the transactional email outbox architecture develops.

### 6.2 Payload Lifecycle and Database Constraints

The email outbox model defines the following lifecycle statuses:

- `PENDING`
- `PROCESSING`
- `FAILED`
- `SENT`
- `SUPERSEDED`

The `eo_payload_matches_status` database constraint requires non-empty payloads for records in the `PENDING`, `PROCESSING` and `FAILED` statuses.

Records in the `SENT` and `SUPERSEDED` statuses must contain empty payloads.

These constraints establish payload presence requirements associated with the email outbox lifecycle.

They do not establish:

- Cryptographic validity of stored payloads.
- Correct encryption key usage.
- Successful encryption key rotation.
- Application-wide writer coordination.
- Protection against deprecated-key writes.

Rotation and independent verification operate on non-empty stored payloads within their documented implementation boundaries.

### 6.3 Worker Ownership and Processing Infrastructure

The email outbox model includes fields intended to support future worker ownership and processing coordination:

- `claim_version`
- `processing_started_at`
- `processing_lease_expires_at`
- `processing_deadline_at`
- `processing_worker_id`

Associated database constraints establish consistency requirements for records in the `PROCESSING` status.

The existence of these fields and constraints does not independently establish an implemented worker claiming mechanism, processing lease management service or operational worker suspension procedure.

Future worker implementations must be assessed for their interaction with encryption key rotation, payload mutation and operational recovery.

### 6.4 Identification of Relevant Application Processes

Before production rotation is authorised, all processes capable of interacting with encrypted email outbox payloads must be identified.

Depending on the implemented application architecture, these may include:

- Web application processes.
- Email outbox producer services.
- Background email delivery workers.
- Retry and recovery services.
- Scheduled maintenance tasks.
- Administrative operations.
- Management commands.
- External integrations that initiate email outbox operations.

The operational inventory must distinguish between:

- Processes that create encrypted payloads.
- Processes that replace or modify encrypted payloads.
- Processes that decrypt or consume encrypted payloads.
- Processes that clear payloads during lifecycle transitions.
- Processes that update unrelated record metadata.
- Processes that perform read-only inspection.

The operational inventory must be reviewed whenever new email outbox integration paths are introduced.

### 6.5 Deprecated-Key Write Risk

A running application process may retain encryption configuration loaded before a replacement primary encryption key is introduced.

Such a process may continue producing encrypted payloads using the previous primary key.

If deprecated-key writes occur during or after rotation, the database may continue to contain payloads that depend on previous encryption keys.

A successful rotation command does not independently establish that all application processes have adopted the replacement primary encryption key.

Similarly, successful independent verification does not prevent a subsequent write using a deprecated encryption key.

All relevant payload-producing writers must adopt the replacement primary encryption key before the rotation sweep begins, or remain suspended until their configuration has been updated and validated.

### 6.6 Concurrent Payload Mutation Risk

Application processes may modify, replace, clear or delete email outbox payloads while a rotation or verification operation is in progress.

The operational implications of concurrent payload mutation must be assessed against the implemented database transaction behaviour, record locking mechanisms and application lifecycle services.

Record-level coordination does not independently establish application-wide coordination.

The responsible operator must not assume that a record-level transaction or lock prevents:

- Subsequent writes using deprecated encryption keys.
- Writes to records outside the current transaction.
- Creation of new encrypted payloads.
- Application processes retaining stale encryption configuration.
- Changes occurring after a record has been verified.

The appropriate concurrency safeguards must be established and validated before production execution.

### 6.7 Keyset Pagination and Snapshot Limitations

The rotation and independent verification commands use keyset pagination to process eligible records in bounded batches.

Keyset pagination does not provide a consistent database-wide snapshot.

The email outbox model uses UUID primary keys.

Newly created records may have primary key values that sort before or after the current pagination position.

Consequently, concurrent insertion of records may result in records not being examined during a particular sweep.

Concurrent modification of previously examined records may also invalidate assumptions based on earlier examination results.

Operational safeguards must therefore prevent deprecated-key writes and establish an appropriately controlled verification scope.

Where a stable dataset is required to support operational acceptance criteria, relevant payload mutations must be suspended or otherwise reliably controlled.

### 6.8 Proposed Writer Coordination Procedure

The following procedure defines required operational behaviour rather than an existing automated implementation.

Before commencing a rotation sweep, the responsible operator must:

1. Identify all relevant application processes.
2. Establish which processes can create or modify encrypted email outbox payloads.
3. Prevent uncontrolled writes using the existing primary encryption key.
4. Allow relevant in-flight operations to complete or safely terminate them through an approved procedure.
5. Introduce the approved transitional encryption configuration.
6. Ensure that relevant application processes adopt the intended configuration.
7. Confirm that required previous encryption keys remain available.
8. Confirm that no uncontrolled process can continue producing payloads using a deprecated encryption key.
9. Establish whether relevant payload mutations must remain suspended throughout rotation and verification.
10. Obtain authorisation to commence the rotation sweep.

Where reliable writer coordination cannot be established, rotation must not proceed.

### 6.9 Writer Suspension and Resumption

Where required, affected application processes must remain suspended throughout the relevant rotation and verification stages.

Suspension and resumption mechanisms must be appropriate to the implemented deployment architecture.

Before suspended processes are authorised to resume, the responsible operator must confirm that:

- The intended primary encryption key is configured.
- Required previous encryption keys remain available.
- Relevant processes have adopted the intended encryption configuration.
- Stale process instances cannot resume with deprecated configuration.
- In-flight operations and processing ownership have been appropriately addressed.
- Applicable rotation and verification acceptance criteria have been satisfied.
- Unresolved operational failures have been assessed.
- Resumption has been appropriately authorised.

The resumption of application operations does not independently authorise previous-key retirement.

### 6.10 Current Operational Limitations

The following capabilities have not yet been established and validated for the transactional email outbox:

- Complete application-level producer integration.
- Background email outbox worker implementation.
- Operational worker suspension and resumption.
- Application-wide configuration adoption verification.
- Automated prevention of deprecated-key writes.
- Deployment-specific concurrency coordination.
- A validated production maintenance procedure.

These limitations constitute outstanding production readiness requirements.

## 7. Encryption Configuration Transition

Encryption key rotation requires a controlled transition from the existing primary encryption key to a replacement primary encryption key while preserving access to previously encrypted payloads.

### 7.1 Implemented Configuration Settings

The application loads email outbox encryption configuration through Django settings defined in:

`src/settings.py`

The canonical configuration settings are:

- `EMAIL_OUTBOX_FERNET_KEY`
- `EMAIL_OUTBOX_OLD_FERNET_KEYS`

The primary encryption key is obtained from the corresponding environment variable.

The previous encryption key configuration is obtained from its corresponding environment variable and processed using `parse_old_fernet_keys()`.

The configuration transition must use the supported configuration format and parsing behaviour of the approved application version.

Actual encryption key values must not be included in this runbook.

### 7.2 MultiFernet Configuration Behaviour

The application constructs a MultiFernet configuration containing the primary encryption key followed by the configured previous encryption keys.

The primary encryption key is used for new encryption operations.

The configured previous encryption keys remain available for decrypting payloads encrypted using earlier keys.

Introducing a replacement primary encryption key must not remove access to any encryption key that remains necessary for existing payloads or operational recovery.

### 7.3 Symbolic Encryption Key Identifiers

The following symbolic identifiers are used to describe the configuration transition:

- Key A: The existing primary encryption key.
- Key B: The replacement primary encryption key.
- Key H: A previously retained historical encryption key.

These identifiers represent illustrative key roles and are not actual Fernet encryption keys.

The number of retained historical encryption keys may vary according to the operational environment.

### 7.4 Existing Configuration

Before rotation, the application configuration may be represented as:

| Configuration setting | Symbolic value |
|---|---|
| `EMAIL_OUTBOX_FERNET_KEY` | Key A |
| `EMAIL_OUTBOX_OLD_FERNET_KEYS` | Key H |

Under this configuration, new encrypted payloads use Key A.

Existing stored payloads may depend on Key A or another retained historical encryption key.

### 7.5 Transitional Configuration

The replacement primary encryption key must be introduced while preserving all required previous encryption keys.

The transitional configuration may be represented as:

| Configuration setting | Symbolic value |
|---|---|
| `EMAIL_OUTBOX_FERNET_KEY` | Key B |
| `EMAIL_OUTBOX_OLD_FERNET_KEYS` | Key A, Key H |

The values shown are symbolic representations rather than literal environment variable assignments.

Under the transitional configuration:

- Key B becomes the primary encryption key.
- Key A remains available as a previous encryption key.
- Key H remains available as a historical encryption key.
- New encryption operations performed by correctly configured processes use Key B.
- Existing payloads encrypted using retained keys remain decryptable.

The transitional configuration must be preserved throughout the rotation and independent verification stages unless an approved recovery procedure requires otherwise.

### 7.6 Configuration Transition Procedure

Before commencing the rotation sweep, the responsible operator must:

1. Confirm the identity of the target environment.
2. Confirm the approved rotation scope.
3. Confirm secure availability of the existing primary encryption key.
4. Confirm secure availability of all required historical encryption keys.
5. Confirm secure availability of the replacement primary encryption key.
6. Confirm that the replacement key is structurally valid and distinct from retained keys.
7. Establish the required application process coordination safeguards.
8. Promote the replacement key to the primary encryption configuration.
9. Retain the former primary key within the previous-key configuration.
10. Preserve all other required historical encryption keys.
11. Apply the configuration through the approved secret provisioning mechanism.
12. Ensure that relevant application processes adopt the intended configuration.
13. Validate the transitional encryption configuration.
14. Confirm that the operational prerequisites remain satisfied.
15. Obtain authorisation to proceed with the pre-rotation dry run.

Actual configuration changes must be performed only through an approved environment-specific procedure.

### 7.7 Configuration Adoption Validation

Updating an environment variable or stored secret does not independently establish that running application processes have adopted the updated configuration.

Django settings are loaded within the application process.

Existing application processes may retain previously loaded settings until an appropriate restart, reload or other validated configuration adoption mechanism has occurred.

Before rotation begins, the responsible operator must establish that:

- Relevant processes use the intended replacement primary key or remain suspended.
- Required previous encryption keys remain available.
- The rotation management command will execute using the intended transitional configuration.
- The independent verification command will execute using the intended replacement primary key.
- Configuration validation has completed successfully.
- Stale application instances cannot continue uncontrolled operations.

Configuration adoption evidence must not expose actual encryption key values.

Structural key validation alone does not establish that the intended replacement key has been selected.

### 7.8 Mixed Configuration Risk

During an uncontrolled configuration transition, different application processes may temporarily use different primary encryption keys.

A process using the replacement primary key may create encrypted payloads that cannot be decrypted by an older process if that process does not have access to the replacement key.

A process retaining the former primary key may continue creating payloads that depend on a deprecated encryption key.

The approved configuration transition procedure must prevent or appropriately control these conditions.

An uncoordinated rolling configuration update must not be assumed to be safe.

Where continuous application availability is required, an explicitly designed and validated compatibility transition must be established before production rotation is authorised.

### 7.9 Post-Rotation Configuration

Successful rotation and independent primary-key verification do not require immediate removal of previous encryption keys.

Following successful verification, the transitional configuration may remain in place while historical dependencies and retirement criteria are assessed.

| Configuration setting | Symbolic value |
|---|---|
| `EMAIL_OUTBOX_FERNET_KEY` | Key B |
| `EMAIL_OUTBOX_OLD_FERNET_KEYS` | Key A, Key H |

Previous encryption keys must remain securely available until their removal from active configuration or permanent retirement has been separately authorised.

### 7.10 Configuration Rollback Safeguards

Configuration rollback must not be treated as a simple restoration of the original encryption settings.

Once any payload has been encrypted or rotated using the replacement primary key, removing access to that key may render affected payloads undecryptable.

If an approved recovery procedure requires restoration of Key A as the primary encryption key, Key B must remain available for decryption wherever payloads may depend on it.

All other required historical encryption keys must also remain available.

A possible recovery configuration may therefore be represented as:

| Configuration setting | Symbolic value |
|---|---|
| `EMAIL_OUTBOX_FERNET_KEY` | Key A |
| `EMAIL_OUTBOX_OLD_FERNET_KEYS` | Key B, Key H |

This representation illustrates key preservation requirements and does not constitute automatic rollback authorisation.

Configuration rollback does not reverse previously committed database updates.

Any rollback must be coordinated across relevant application processes and assessed against the current database state, recovery requirements and operational risks.

### 7.11 Current Configuration Maintenance Findings

The previously identified redundant primary-key and intermediate previous-key configuration assignments in `src/settings.py` have been removed under KR-005.

The canonical primary-key configuration and the effective `parse_old_fernet_keys()` parsing mechanism have been preserved.

The cleanup has been reviewed and validated through the full 219-test regression suite and Django system check.

This maintenance change does not establish production configuration transition readiness.

## 8. Pre-Rotation Validation and Dry-Run Execution

Pre-rotation validation establishes whether the required operational prerequisites and encryption configuration conditions have been satisfied before database-mutating rotation operations are authorised.

The dry-run functionality provides a non-mutating assessment of the number of stored email outbox payloads eligible for processing.

Successful dry-run execution does not independently establish that an encryption key rotation will complete successfully.

### 8.1 Implemented Rotation Management Command

The application provides an email outbox encryption key rotation management command located at:

`email_outbox/management/commands/rotate_email_outbox_keys.py`

The command is invoked through the Django management command interface.

The supported command-specific arguments are:

| Argument | Default | Purpose |
|---|---|---|
| `--dry-run` | Disabled | Count eligible payloads without modifying the database. |
| `--batch-size` | `100` | Specify the maximum number of candidate record identifiers retrieved per batch. |
| `--fail-fast` | Disabled | Abort processing on the first `InvalidToken` failure. |

The batch size must be a positive integer.

Invalid batch sizes are rejected before encryption configuration validation and database record processing.

### 8.2 Pre-Rotation Operational Checks

Before executing the dry run, the responsible operator must confirm that:

- The target environment and database have been positively identified.
- The approved application version is available.
- The operational prerequisites defined in Section 3 have been satisfied.
- The required backup and recovery capabilities are available.
- The replacement primary encryption key has been securely provisioned.
- The former primary encryption key remains available.
- All required historical encryption keys remain available.
- The transitional encryption configuration has been applied.
- Relevant application processes have adopted the intended configuration or remain appropriately suspended.
- The required operational authorisation has been obtained.

The management command does not independently establish that these operational prerequisites have been satisfied.

### 8.3 Encryption Configuration Validation

The rotation management command validates the configured primary and previous Fernet encryption keys through the payload codec's MultiFernet configuration mechanism.

Configuration validation occurs before the initial eligible-record count.

The validation is performed even when no eligible records exist and when the command is executed in dry-run mode.

The command rejects missing primary-key configuration and invalid primary or previous-key configuration.

The command provides controlled error messages for recognised encryption configuration failures.

Structural configuration validation does not establish:

- That the configured primary key is the intended replacement key.
- That all historically required encryption keys have been retained.
- That every stored payload is decryptable using the configured keys.
- That the configured keys have been securely stored.
- That all relevant application processes have adopted the intended configuration.
- That the replacement primary key is distinct from all retained keys.

These conditions require separate operational validation.

### 8.4 Dry-Run Execution

The supported dry-run command is:

```powershell
python manage.py rotate_email_outbox_keys --dry-run
```

An explicit positive batch size may also be supplied:

```powershell
python manage.py rotate_email_outbox_keys --dry-run --batch-size 100
```

These commands are illustrative execution instructions for an appropriately authorised environment.

They must not be executed against a production environment until the applicable operational prerequisites and authorisation requirements have been satisfied.

### 8.5 Dry-Run Processing Behaviour

During dry-run execution, the command:

1. Validates the supplied batch size.
2. Validates the configured primary and previous Fernet encryption keys.
3. Counts email outbox records containing non-empty payloads.
4. Reports the eligible-record count.
5. Exits without performing payload rotation or database updates.

The dry run does not retrieve and cryptographically inspect individual payloads.

Although the batch-size argument is validated during dry-run execution, individual record batches are not processed.

The fail-fast argument has no practical effect on dry-run payload processing because individual payload rotation is not attempted.

### 8.6 Dry-Run Output Interpretation

The expected successful dry-run output follows this format:

```text
Dry run: N email outbox payload(s) eligible for rotation.
```

The value represented by `N` is the number of records containing non-empty payloads at the time of the count query.

This count may include:

- Payloads encrypted using the former primary encryption key.
- Payloads encrypted using retained historical encryption keys.
- Payloads already encrypted using the replacement primary encryption key.
- Payloads that cannot be authenticated or decrypted using the configured encryption keys.

The eligible-record count must not be interpreted as the number of records that necessarily require re-encryption.

A successful dry run does not establish that all eligible payloads are decryptable.

### 8.7 Empty Dataset Behaviour

A successful dry run may report zero eligible payloads.

A zero-record result establishes that no non-empty payloads were identified by the eligible-record count query.

It does not establish:

- That the intended database was selected.
- That historical backups contain no encrypted payloads.
- That no previous encryption key dependencies exist.
- That future application operations cannot create encrypted payloads.
- That previous encryption keys may be retired.

Unexpected zero-record results must be investigated before further operational authorisation is granted.

### 8.8 Dry-Run Failure Handling

If dry-run execution fails, the responsible operator must:

- Stop progression to database-mutating rotation.
- Record the non-sensitive failure information.
- Confirm the target environment and database.
- Assess the reported configuration or operational failure.
- Resolve the identified issue through an approved procedure.
- Reassess the operational prerequisites.
- Repeat the dry run only after the issue has been appropriately addressed.

Actual encryption key values must not be included in diagnostic output, operational records or incident documentation.

Unexpected operational exceptions must not be treated as successful dry-run completion.

### 8.9 Dry-Run Acceptance Criteria

Progression to database-mutating rotation requires:

- Successful encryption configuration validation.
- Successful dry-run command completion.
- An eligible-record count consistent with operational expectations.
- Resolution or approved assessment of unexpected results.
- Confirmation that writer coordination safeguards remain effective.
- Confirmation that required encryption keys and recovery capabilities remain available.
- Explicit authorisation to commence database-mutating rotation.

Dry-run success alone does not constitute authorisation to execute a rotation.

### 8.10 Dry-Run Operational Evidence

The operational record should include:

- The approved change reference.
- The target environment.
- The approved application version.
- The execution date and time.
- The responsible operator.
- The command arguments used.
- The reported eligible-record count.
- The command exit status.
- Any non-sensitive failure information.
- The resulting operational decision.

Actual encryption keys and encrypted or decrypted payload contents must not be recorded.

## 9. Encryption Key Rotation Execution

The encryption key rotation management command re-encrypts eligible stored email outbox payloads using the configured primary Fernet encryption key.

Rotation must be performed only after the operational prerequisites, configuration transition and dry-run acceptance criteria have been satisfied.

### 9.1 Rotation Execution Authorisation

Before commencing database-mutating rotation, the responsible operator must confirm that:

- The approved change record remains valid.
- The intended replacement primary encryption key is configured.
- The former primary encryption key remains available for decryption.
- All required historical encryption keys remain available.
- The required writer coordination safeguards remain effective.
- Backup and recovery capabilities remain available.
- Pre-rotation dry-run execution has completed successfully.
- Any unexpected dry-run results have been appropriately assessed.
- The intended command arguments have been reviewed.
- Database-mutating rotation has been explicitly authorised.

No previous encryption keys may be retired as part of this execution authorisation.

### 9.2 Standard Rotation Command

The standard rotation command is:

```powershell
python manage.py rotate_email_outbox_keys
```

The command uses the default batch size of 100 and continues processing subsequent records when an individual payload raises `InvalidToken`.

An explicit batch size may be supplied:

```powershell
python manage.py rotate_email_outbox_keys --batch-size 100
```

The selected batch size must be appropriate to the target environment and approved operational procedure.

These commands modify eligible encrypted payloads and must not be executed without the required operational authorisation.

### 9.3 Fail-Fast Rotation Mode

The command supports fail-fast execution:

```powershell
python manage.py rotate_email_outbox_keys --batch-size 100 --fail-fast
```

In fail-fast mode, the command aborts when an individual payload raises `InvalidToken`.

Previously committed record transactions are not automatically reversed.

Fail-fast execution does not establish database-wide atomicity.

The selected failure handling mode must be determined before rotation begins and recorded in the approved execution procedure.

### 9.4 Eligible Record Selection

The rotation command selects email outbox records containing non-empty payloads.

Candidate selection is not restricted to a particular email outbox lifecycle status.

The command initially counts eligible records before beginning rotation processing.

The initial eligible-record count does not establish a fixed database-wide processing snapshot.

Records may be created, modified, cleared or deleted after the initial count unless appropriate operational safeguards prevent these changes.

### 9.5 Batch Processing and Keyset Pagination

The command retrieves candidate record identifiers in bounded batches ordered by primary key.

Subsequent batches are retrieved using primary key values greater than the last identifier from the preceding batch.

The batch-size argument controls the maximum number of candidate record identifiers retrieved per batch.

The batch-size argument does not define the database transaction boundary.

The command does not wrap the complete rotation sweep or each candidate batch in a single transaction.

Keyset pagination limits candidate retrieval size but does not provide a consistent database-wide snapshot.

The concurrency safeguards defined in Section 6 remain mandatory.

### 9.6 Per-Record Encryption Configuration Validation

The command validates the configured primary and previous Fernet encryption keys before processing each candidate record.

This validation occurs before the record-level transaction begins.

Repeated configuration validation does not independently establish that the intended replacement key has been selected or that other application processes have adopted the same configuration.

The approved transitional encryption configuration must remain stable throughout the rotation procedure.

### 9.7 Record-Level Transaction Processing

Each candidate record is processed within an individual `transaction.atomic()` block.

Within the transaction, the command:

1. Retrieves the current database record using `select_for_update()`.
2. Skips the candidate if the record no longer exists.
3. Skips the record if its payload is empty.
4. Checks whether the payload can already be authenticated and decrypted using the configured primary encryption key.
5. Skips the record if the primary-key check succeeds.
6. Attempts to rotate the encrypted payload using the configured MultiFernet instance.
7. Updates only the encrypted payload field.
8. Completes the record-level transaction.

The command requests record-level locking through Django's `select_for_update()` mechanism.

The effectiveness and operational characteristics of record locking depend on the database backend and transaction behaviour.

Production database locking and concurrency behaviour must be validated against the intended deployment environment.

### 9.8 Already-Rotated Payload Handling

Before attempting re-encryption, the command checks whether the current primary encryption key can authenticate and decrypt the stored payload.

The primary-key check does not use previous encryption keys.

If the primary-key check succeeds, the command skips the payload without replacing its encrypted token.

This behaviour avoids unnecessary re-encryption of payloads that already use the configured primary encryption key.

It also supports controlled re-execution following an interrupted or partially completed rotation.

The primary-key check does not validate the application-level structure or semantic correctness of the decrypted payload.

### 9.9 Encrypted Payload Rotation

Payload rotation is performed through the `rotate_payload()` function in:

`email_outbox/payload_codec.py`

The function delegates token rotation to the configured MultiFernet instance.

MultiFernet authenticates and decrypts the existing token using an available configured encryption key and re-encrypts the underlying plaintext using the current primary encryption key.

The Fernet token's original timestamp is preserved by MultiFernet rotation.

The rotation operation does not require application-level JSON deserialisation or payload schema validation.

Successful cryptographic rotation does not establish application-level payload validity.

### 9.10 Database Mutation Boundaries

The rotation command updates only the encrypted `payload` field of a successfully rotated record.

The command does not intentionally modify:

- Email outbox lifecycle status.
- Payload schema version.
- Worker ownership fields.
- Processing lease information.
- Attempt counters.
- Scheduling information.
- Failure metadata.
- Provider metadata.
- Supersession information.
- Record creation timestamps.
- Record update timestamps.

The payload update is performed using Django's queryset `update()` method.

The model's `auto_now` update timestamp is not automatically refreshed by this queryset update.

The rotation operation must not be treated as an email delivery attempt or an email outbox lifecycle transition.

### 9.11 Missing and Empty Record Handling

A candidate record may no longer exist when its record-level transaction begins.

A previously eligible record may also contain an empty payload by the time it is retrieved.

The command skips missing records and records whose payloads have become empty.

These skips do not increment the successfully rotated record count.

The command does not report separate aggregate counts for missing records, empty records or already-rotated records.

Operational acceptance must not rely on reconciliation of the initial eligible-record count against the successfully rotated count alone.

### 9.12 Default InvalidToken Failure Handling

By default, the command continues processing subsequent candidate records when an individual payload raises `InvalidToken`.

An `InvalidToken` failure indicates that the relevant cryptographic operation could not successfully authenticate or decrypt the payload.

Possible causes may include:

- Missing required historical encryption keys.
- Incorrect encryption configuration.
- Malformed encrypted tokens.
- Corrupted encrypted tokens.
- Unauthorised modification of encrypted tokens.

The exception does not independently identify the underlying cause.

The affected record is not successfully rotated.

Its existing encrypted payload is preserved by the failed record transaction.

The command records the failure and continues processing subsequent candidates.

After completing the processing sweep, the command raises `CommandError` if any `InvalidToken` failures occurred.

Successful rotation of other records does not convert the overall command outcome into success.

### 9.13 Fail-Fast InvalidToken Handling

When the `--fail-fast` argument is enabled, the command raises `CommandError` on the first encountered `InvalidToken` failure.

The affected record transaction does not complete successfully.

Subsequent candidate records are not processed.

Previously committed record transactions remain committed during ordinary standalone command execution.

The normal end-of-sweep rotation summary is not produced when execution aborts immediately.

The resulting database state may contain a mixture of payloads encrypted using the replacement primary key and retained previous encryption keys.

### 9.14 Bounded Error Reporting

The default failure handling mode limits individual `InvalidToken` error reporting to the first 20 failed record identifiers.

When the number of failures exceeds this limit, the command emits a warning indicating that further individual error messages are being suppressed.

The command continues counting additional `InvalidToken` failures.

The final failure summary reports the total failure count and includes the bounded list of failed record identifiers.

The displayed record identifiers must not be interpreted as a complete list when the failure count exceeds the reporting limit.

The reporting limit does not restrict the number of records processed or the total number of failures counted.

Operational evidence containing record identifiers must be handled according to applicable access and confidentiality requirements.

### 9.15 Unexpected Operational Failures

The command specifically handles `InvalidToken` failures arising during individual record processing.

Other unexpected operational exceptions are not treated as ordinary skippable payload failures.

Such exceptions may include:

- Database connectivity failures.
- Database transaction failures.
- Database locking errors.
- Unexpected configuration failures.
- Other application or infrastructure exceptions.

Unexpected exceptions may terminate command execution before the normal end-of-sweep summary is produced.

Previously committed record transactions may remain committed.

The responsible operator must stop progression to operational acceptance and follow the approved failure handling and recovery procedure.

### 9.16 Rotation Output Interpretation

After completing a non-empty processing sweep, the command reports the number of successfully rotated payloads using the following output format:

```text
Successfully rotated N email outbox payload(s).
```

The value represented by `N` is the number of records whose encrypted payloads were successfully replaced during that execution.

This count does not include:

- Payloads already encrypted using the primary key.
- Missing candidate records.
- Candidate records whose payloads became empty.
- Failed rotation attempts.

The successful rotation summary may be printed before the command raises `CommandError` for accumulated `InvalidToken` failures.

The summary must therefore be interpreted together with the final command exit status and failure output.

A success-formatted summary line does not independently establish successful command completion.

### 9.17 Empty Dataset Execution

If the initial eligible-record count is zero, the command reports:

```text
No encrypted email outbox payloads require processing.
```

Encryption configuration validation is performed before this result is reported.

The command does not perform payload rotation when no eligible records are identified by the initial count.

This result does not establish the absence of historical encryption key dependencies or authorise previous-key retirement.

### 9.18 Partial Rotation and Transaction Boundaries

The rotation command does not provide a single database-wide atomic transaction.

Under ordinary standalone execution, successful record-level transactions commit independently.

If execution is interrupted or fails after one or more records have been successfully rotated, those previously committed updates remain in the database.

The database may therefore contain payloads encrypted using different retained encryption keys.

All encryption keys required to decrypt the resulting database state must remain securely available.

A failed command execution must not be interpreted as evidence that no database changes occurred.

### 9.19 Controlled Re-Execution

The rotation command supports controlled re-execution by skipping payloads that can already be authenticated and decrypted using the configured primary encryption key.

Re-execution begins a new candidate processing sweep rather than resuming from a persisted pagination checkpoint.

Before re-execution, the responsible operator must:

- Assess the cause of the preceding failure or interruption.
- Confirm the intended primary encryption key remains configured.
- Confirm all required previous encryption keys remain available.
- Confirm the target environment and database.
- Confirm writer coordination safeguards remain effective.
- Assess the current database and application state.
- Obtain the required recovery or re-execution authorisation.

Repeated execution must not be used as a substitute for investigating unresolved cryptographic or operational failures.

### 9.20 Rotation Execution Evidence

The responsible operator must record:

- The approved change reference.
- The target environment.
- The approved application version.
- The execution start and completion times.
- The responsible operator.
- The command arguments used.
- The preceding dry-run eligible-record count.
- The successfully rotated count, where reported.
- The reported failure count, where applicable.
- Permitted non-sensitive failure information.
- The command exit status.
- Any interruption or unexpected operational exception.
- Any authorised recovery or re-execution activity.

Actual encryption keys and encrypted or decrypted payload contents must not be included in the operational evidence.

### 9.21 Rotation Execution Acceptance Criteria

Successful rotation command execution requires:

- Completion without an unhandled operational exception.
- Completion without a reported `InvalidToken` failure.
- A successful command exit status.
- Assessment of the reported rotation count.
- Confirmation that operational safeguards remained effective.
- Confirmation that the required encryption keys remain securely available.

The responsible operator must not require the successfully rotated count to equal the preceding dry-run eligible-record count without considering already-rotated payloads and other documented skip conditions.

Successful rotation command execution establishes completion of the implemented rotation processing procedure within its operational boundaries.

It does not independently establish that every stored non-empty payload can be decrypted using the replacement primary encryption key.

Independent post-rotation primary-key verification is mandatory before the rotation outcome may be accepted.

### 9.22 Rotation Execution Limitations

The implemented rotation management command does not independently provide:

- Database-wide atomicity.
- Database-wide snapshot consistency.
- Application-wide writer coordination.
- Automated prevention of deprecated-key writes.
- Verification of intended key identity.
- Application-level decrypted payload validation.
- Persistent rotation progress checkpoints.
- Complete reporting of all failed record identifiers beyond the configured display limit.
- Independent post-rotation verification.
- Historical encryption key dependency assessment.
- Automatic previous-key retirement.

These limitations must be addressed through the applicable operational safeguards, independent verification and recovery procedures.

Successful rotation command execution must not be treated as authorisation to remove or destroy previous encryption keys.

## 10. Independent Post-Rotation Primary-Key Verification

Independent post-rotation verification establishes whether examined non-empty email outbox payloads can be authenticated and decrypted using only the configured primary Fernet encryption key.

The verification procedure is independent of the rotation management command and its MultiFernet fallback decryption behaviour.

Successful rotation execution must be followed by successful independent primary-key verification before the rotation outcome may be operationally accepted.

### 10.1 Implemented Verification Management Command

The application provides an independent primary-key verification management command located at:

`email_outbox/management/commands/verify_email_outbox_keys.py`

The command is invoked through the Django management command interface.

The verification command examines non-empty stored email outbox payloads without modifying them.

Its purpose is to establish cryptographic compatibility between the examined payloads and the configured primary encryption key.

### 10.2 Supported Command Arguments

The verification command supports the following command-specific argument:

| Argument | Default | Purpose |
|---|---|---|
| `--batch-size` | `100` | Maximum number of email outbox records retrieved per verification batch. |

The batch size must be a positive integer.

Zero and negative batch sizes are rejected before primary-key configuration validation and database examination.

The verification command does not implement a separate dry-run mode because its normal execution does not modify stored payloads.

The verification command does not implement fail-fast processing for individual cryptographic verification failures.

### 10.3 Verification Operational Prerequisites

Before independent verification begins, the responsible operator must confirm that:

- The target environment and database have been positively identified.
- The approved application version is available.
- The preceding rotation command has completed successfully, or verification has been separately authorised for diagnostic or recovery purposes.
- The intended replacement primary encryption key remains configured.
- Required previous encryption keys remain securely available.
- Relevant application processes have adopted the intended configuration or remain appropriately suspended.
- The writer coordination safeguards defined in Section 6 remain effective.
- The verification scope is appropriately controlled.
- Unresolved operational failures have been assessed.
- The required verification authorisation has been obtained.

The verification command does not independently establish that these operational prerequisites have been satisfied.

### 10.4 Independent Primary-Key Configuration Validation

Before examining stored payloads, the verification command invokes:

`validate_primary_fernet_configuration()`

This function validates the configured primary encryption key through the primary-only encryption mechanism implemented in:

`email_outbox/payload_codec.py`

The validation mechanism obtains the primary encryption key from:

`EMAIL_OUTBOX_FERNET_KEY`

The verification command rejects missing or invalid primary encryption key configuration.

Primary-key configuration validation is performed even when no eligible records exist.

Structural primary-key validation does not independently establish that the configured key is the intended replacement encryption key.

The intended key identity must be established through the approved operational configuration adoption and secret provisioning procedures.

### 10.5 Independence from Previous Encryption Keys

The verification mechanism does not construct a MultiFernet fallback configuration.

It does not consult `EMAIL_OUTBOX_OLD_FERNET_KEYS` when authenticating and decrypting individual payloads.

Consequently, a payload that can be decrypted only through a previous encryption key does not satisfy independent primary-key verification.

The verification mechanism does not require previous encryption keys to be removed from active configuration.

Previous encryption keys must remain securely available throughout the verification procedure.

Invalid previous-key configuration is not independently detected by the primary-only verification mechanism.

Successful verification must therefore not be interpreted as validation of the complete MultiFernet configuration.

Application startup and other environment-specific configuration loading requirements must still be satisfied before the management command can execute.

### 10.6 Verification Execution

The standard verification command is:

```powershell
python manage.py verify_email_outbox_keys
```

An explicit positive batch size may also be supplied:

```powershell
python manage.py verify_email_outbox_keys --batch-size 100
```

These commands are execution instructions for an appropriately authorised operational environment.

The verification command does not require previous encryption keys to be temporarily removed, disabled or destroyed.

The selected batch size must be appropriate to the target environment and approved operational procedure.

### 10.7 Eligible Record Selection

The verification command selects email outbox records containing non-empty payloads.

Record selection is not restricted to a particular email outbox lifecycle status.

Records containing empty payloads are excluded from verification.

The command does not perform an independent initial eligible-record count.

The examined-record count is derived from the records actually processed during the verification sweep.

This distinction must be considered when comparing verification results against preceding dry-run or rotation execution results.

### 10.8 Bounded Batch Retrieval

The verification command retrieves eligible records in bounded batches ordered by primary key.

Each batch retrieves only the following database fields:

- Record primary key.
- Encrypted payload.

Subsequent batches are retrieved using primary key values greater than the last identifier from the preceding batch.

The batch-size argument controls the maximum number of records retrieved per verification batch.

The command does not retrieve complete email outbox model instances for verification processing.

Bounded batch retrieval limits the number of encrypted payloads retrieved at one time.

It does not independently establish a fixed memory consumption limit because individual encrypted payload sizes may vary.

### 10.9 Cryptographic Verification Mechanism

For each examined payload, the command invokes:

`is_encrypted_with_primary_key()`

The function constructs an encryption instance using only the configured primary Fernet encryption key.

It attempts to authenticate and decrypt the encrypted payload through the byte-oriented decryption mechanism.

If the payload can be successfully authenticated and decrypted using the primary encryption key, the function returns `True`.

If the cryptographic operation raises `InvalidToken`, the function returns `False`.

A successful result increments the verified-record count.

An unsuccessful result increments the failed-record count.

The verification operation does not require fallback decryption using previous encryption keys.

### 10.10 Independence from Application-Level Payload Validation

The primary-key verification mechanism operates on decrypted bytes.

It does not require:

- UTF-8 decoding of the decrypted plaintext.
- JSON deserialisation.
- Dictionary reconstruction.
- Email payload schema validation.
- Application-level semantic validation.
- Email delivery execution.

A cryptographically valid payload may therefore satisfy primary-key verification even if its decrypted contents would not satisfy application-level payload requirements.

Successful verification establishes cryptographic authentication and decryptability using the configured primary key.

It does not establish that the decrypted payload is suitable for application processing or email delivery.

The verification operation also does not establish the validity or expiry of application-level verification tokens contained within encrypted payloads.

### 10.11 Read-Only Database Behaviour

The verification command performs database retrieval operations without intentionally modifying stored records.

The command does not perform:

- Payload re-encryption.
- Payload replacement.
- Payload deletion.
- Email outbox lifecycle transitions.
- Worker ownership changes.
- Attempt counter updates.
- Scheduling updates.
- Failure metadata updates.
- Provider metadata updates.
- Record timestamp updates.

The command does not request record-level locks through `select_for_update()`.

The verification command must not be treated as a corrective or recovery operation.

A failed verification result does not cause the affected payload to be automatically rotated, repaired or deleted.

### 10.12 Verification Failure Continuation

When an individual payload fails primary-key verification, the command increments the failed-record count and continues examining subsequent eligible records.

The verification command does not terminate immediately on an ordinary individual `InvalidToken` verification failure.

This behaviour allows the command to establish the number of cryptographic verification failures encountered during the completed sweep.

A verification failure may indicate that:

- The payload remains encrypted using a previous encryption key.
- The payload was encrypted using an unknown encryption key.
- The configured primary encryption key is not the intended replacement key.
- The encrypted token is malformed.
- The encrypted token is corrupted.
- The encrypted token has been modified.

The verification result does not independently distinguish between these possible causes.

A failed payload must not automatically be classified as corrupted solely because primary-key verification failed.

### 10.13 Bounded Failure Reporting

The verification command retains the identifiers of the first 20 records that fail primary-key verification.

Additional failed records continue to contribute to the total failed-record count.

After the verification sweep completes, the command reports the retained failed record identifiers.

Where more than 20 records fail verification, the command also reports the number of additional failed record identifiers omitted from the output.

The reporting limit does not restrict the number of records examined or the number of failures counted.

Displayed failed record identifiers must not be interpreted as a complete list when additional failed identifiers have been omitted.

The reporting limit is fixed within the current implementation and is not exposed as a command-line argument.

Operational records containing failed record identifiers must be handled according to applicable confidentiality and access requirements.

### 10.14 Verification Summary

Following a completed verification sweep, the command reports a summary using the following format:

```text
Verification summary: examined=N, verified=V, failed=F.
```

The reported values represent:

- `N`: Total number of payloads examined.
- `V`: Number of examined payloads successfully authenticated and decrypted using the configured primary key.
- `F`: Number of examined payloads that failed primary-key verification.

The examined-record count is calculated as the sum of the verified-record count and failed-record count.

Accordingly:

`examined = verified + failed`

The reported examined-record count represents the records processed during that execution.

It does not independently establish that every eligible record existing at a particular database-wide point in time was examined.

### 10.15 Successful Verification Output

A successful verification sweep may produce the following illustrative output:

```text
Verification summary: examined=1000, verified=1000, failed=0.
Email outbox primary-key verification passed.
```

These values are illustrative and do not represent an actual production verification result.

Successful command completion requires that no examined payload fails primary-key verification.

The responsible operator must also confirm the command exit status and assess the reported examined-record count against operational expectations.

Successful command completion does not independently establish that the intended database or intended replacement primary encryption key was selected.

### 10.16 Failed Verification Output

A completed verification sweep containing failures reports the verification summary and failed record identifiers.

Where applicable, it also reports the number of additional failed record identifiers omitted from the output.

If one or more examined payloads fail verification, the command raises `CommandError` with the following message:

```text
Email outbox primary-key verification failed.
```

Any non-zero failed-record count prevents successful verification acceptance.

A completed verification sweep with failures must not be accepted solely because most examined payloads were successfully verified.

The responsible operator must follow the approved failure handling and recovery procedure.

### 10.17 Empty Dataset Verification

If no eligible non-empty payloads exist, the verification command may successfully report:

```text
Verification summary: examined=0, verified=0, failed=0.
Email outbox primary-key verification passed.
```

Primary-key configuration validation is performed before this result is reported.

An empty verification result establishes that no eligible payloads were examined and that no individual payload verification failures occurred.

It does not establish:

- That the intended database was selected.
- That the intended replacement primary encryption key was selected.
- That historical backups contain no encrypted payloads.
- That previous encryption keys are no longer required.
- That future application processes cannot produce deprecated-key payloads.
- That a non-empty encrypted payload was successfully authenticated and decrypted.

Unexpected empty verification results must be investigated before operational acceptance is granted.

### 10.18 Unexpected Operational Exceptions

The verification mechanism treats ordinary `InvalidToken` failures as individual unsuccessful verification results.

Unexpected operational exceptions are not converted into ordinary cryptographic verification failures.

Such exceptions may include:

- Database connectivity failures.
- Database query failures.
- Unexpected configuration failures.
- Unexpected payload processing exceptions.
- Application or infrastructure failures.

An unexpected operational exception may terminate verification before the normal summary is produced.

Partial verification progress must not be interpreted as successful completion.

The responsible operator must record the permitted non-sensitive failure information, assess the cause and follow the approved recovery procedure.

Because verification is read-only, command failure does not itself require reversal of verification-related payload updates.

However, previously completed rotation updates remain subject to the applicable rotation recovery requirements.

### 10.19 Verification Scope and Concurrency Limitations

The verification command uses keyset pagination without establishing a consistent database-wide snapshot.

Records may be created, modified, cleared or deleted during the verification sweep unless appropriate operational safeguards prevent these changes.

A newly inserted record may have a primary key that sorts before the current pagination position.

A previously verified record may subsequently be modified.

A payload retrieved for verification may also change in the database after retrieval.

Consequently, successful verification establishes cryptographic success for the payload values actually examined.

It does not independently guarantee that every stored payload remains encrypted using the primary key after verification completes.

The writer coordination and controlled verification scope requirements defined in Section 6 remain mandatory.

Where the operational acceptance criteria require a stable dataset, relevant payload mutations must be suspended or otherwise reliably controlled.

### 10.20 Verification Re-Execution

The verification command may be re-executed without intentionally modifying stored email outbox records.

Each execution begins a new verification sweep.

The command does not resume from a persisted verification checkpoint.

Before repeating verification following an unsuccessful execution, the responsible operator must:

1. Assess the cause of the preceding failure.
2. Confirm the target environment and database.
3. Confirm the intended primary encryption key.
4. Confirm that required previous encryption keys remain securely available.
5. Confirm that writer coordination safeguards remain effective.
6. Complete any separately authorised corrective or recovery operations.
7. Obtain the required re-execution authorisation.

Repeated verification must not be used as a substitute for investigating unresolved cryptographic or operational failures.

### 10.21 Verification Operational Evidence

The responsible operator must record:

- The approved change reference.
- The target environment.
- The approved application version.
- The verification execution start and completion times.
- The responsible operator.
- The command arguments used.
- The preceding rotation execution outcome.
- The examined-record count.
- The verified-record count.
- The failed-record count.
- Permitted failed record identifiers.
- The omitted failure count, where applicable.
- The command exit status.
- Any unexpected operational exception.
- Confirmation of the applicable writer coordination safeguards.
- The resulting operational acceptance decision.

Actual encryption keys, encrypted payload contents and decrypted payload contents must not be included in operational evidence.

Operational evidence must be stored and retained according to applicable security, confidentiality and audit requirements.

### 10.22 Independent Verification Acceptance Criteria

Successful independent verification acceptance requires:

- Confirmation of the intended target environment and database.
- Confirmation of the intended replacement primary encryption key.
- Successful primary-key configuration validation.
- Completion of the verification sweep without an unexpected operational exception.
- A successful command exit status.
- A failed-record count of zero.
- Equality between the examined-record count and verified-record count.
- Assessment of the examined-record count against operational expectations.
- Resolution or approved assessment of unexpected empty verification results.
- Confirmation that the required writer coordination safeguards remained effective.
- Confirmation that the verification scope was appropriately controlled.
- Confirmation that required previous encryption keys remain securely available.
- Completion of the required operational evidence.
- Independent review and operational acceptance authorisation.

Successful command execution is necessary but is not independently sufficient for operational acceptance.

### 10.23 Relationship to Rotation Execution

The independent verification command does not depend on the preceding rotation command's reported successfully rotated count.

Payloads already encrypted using the replacement primary encryption key may be skipped during rotation but successfully examined during verification.

Consequently, the verified-record count may exceed the successfully rotated count.

The preceding dry-run count, successfully rotated count and examined-record count must be interpreted according to their distinct processing semantics.

Unexpected differences between these counts must be assessed against the operational dataset, documented skip conditions and applicable concurrency safeguards.

The responsible operator must not assume that equality between these counts independently establishes successful rotation or verification.

### 10.24 Relationship to Previous-Key Retirement

Successful independent primary-key verification does not authorise immediate removal or destruction of previous encryption keys.

The verification command examines eligible payloads retrieved from the selected application database during its execution.

It does not independently assess encryption key dependencies associated with:

- Historical database backups.
- Database snapshots.
- Point-in-time recovery mechanisms.
- Archived encrypted records.
- Disaster recovery environments.
- Replicated or exported datasets.
- External systems.
- Other application encryption dependencies.
- Future restoration operations.

Previous encryption keys must remain securely available until the applicable dependency assessment, recovery validation and retirement authorisation requirements have been satisfied.

Removal from active application configuration and permanent destruction of encryption key material are separate operational decisions.

### 10.25 Verification Implementation Limitations

The independent verification management command does not independently provide:

- Verification of intended encryption key identity.
- Validation of previous encryption key configuration.
- Database-wide snapshot consistency.
- Application-wide writer coordination.
- Prevention of subsequent deprecated-key writes.
- Application-level decrypted payload validation.
- Automatic correction of failed payloads.
- Complete failed-record identifier reporting beyond the configured reporting limit.
- Persistent verification progress checkpoints.
- Historical encryption key dependency assessment.
- Automatic previous-key removal or destruction.

These limitations must be addressed through the applicable operational safeguards, recovery procedures, dependency assessments and authorisation requirements.

Independent primary-key verification constitutes a mandatory cryptographic acceptance control within the encryption key rotation procedure.

It must not be interpreted as a complete production readiness assessment or automatic previous-key retirement authorisation.

## 11. Failure Handling, Rollback and Operational Recovery

Encryption key rotation failures must be managed through controlled operational procedures that preserve encrypted data availability, confidentiality and integrity.

The rotation management command does not provide database-wide atomicity, automatic configuration rollback or automated operational recovery.

A failed or interrupted rotation may leave stored email outbox payloads encrypted using a mixture of the replacement primary encryption key and retained previous encryption keys.

All encryption keys required to recover the resulting database state must remain securely available.

### 11.1 Failure Handling Objectives

The objectives of the failure handling and operational recovery procedure are to:

- Prevent further uncontrolled database mutations.
- Preserve access to existing encrypted payloads.
- Prevent premature removal or destruction of required encryption keys.
- Establish the nature and extent of the failure.
- Determine the current database and application state.
- Preserve relevant operational evidence.
- Select an appropriate recovery strategy.
- Restore a controlled and validated operational state.
- Prevent recurrence of the identified failure.
- Obtain appropriate recovery and operational acceptance authorisation.

Recovery activities must not unnecessarily expose encryption key material or sensitive payload contents.

### 11.2 General Failure Response

When an unexpected rotation or verification failure occurs, the responsible operator must:

1. Stop progression to subsequent operational acceptance stages.
2. Suspend previous-key retirement activities.
3. Preserve all encryption keys required by the current and historical database states.
4. Maintain or re-establish the applicable writer coordination safeguards.
5. Record the command outcome and permitted non-sensitive diagnostic information.
6. Confirm the identity of the affected environment and database.
7. Assess whether database mutations occurred before the failure.
8. Determine whether the failure is cryptographic, configuration-related, application-related or infrastructure-related.
9. Escalate the failure to the appropriate operational authority.
10. Obtain authorisation before undertaking corrective or recovery operations.

Where the rotation command continues processing after individual `InvalidToken` failures, the resulting completed sweep must still be treated as unsuccessful.

A success-formatted rotation summary does not override a subsequent command failure.

### 11.3 Failure Classification

Failures may be classified into the following operational categories:

| Category | Illustrative failure |
|---|---|
| Configuration failure | Missing or malformed encryption key configuration. |
| Key dependency failure | A required historical encryption key is unavailable. |
| Cryptographic failure | An encrypted token cannot be authenticated or decrypted. |
| Database failure | Database connectivity, locking or transaction failure. |
| Execution interruption | Unexpected process termination or operator interruption. |
| Verification failure | One or more examined payloads fail primary-key verification. |
| Coordination failure | An application process continues using deprecated encryption configuration. |
| Scope failure | Unexpected database identity, record population or verification coverage. |
| Security incident | Suspected encryption key compromise or unauthorised payload modification. |

The initial classification may be revised as additional evidence becomes available.

An individual exception does not necessarily establish the underlying cause of a failure.

### 11.4 Missing Primary Encryption Key

A missing primary encryption key prevents successful encryption configuration validation.

The rotation and independent verification commands reject missing primary-key configuration before examining eligible database records.

When this failure occurs, the responsible operator must:

- Confirm the intended environment.
- Confirm the approved primary-key identity.
- Assess the secret provisioning mechanism.
- Confirm whether the intended key has been securely provisioned.
- Assess application configuration loading and adoption.
- Restore the approved configuration through an authorised procedure.
- Repeat the applicable configuration validation.

A missing primary encryption key must not be addressed by automatically generating an unrelated replacement key.

Generating a new key does not restore access to payloads encrypted using an unavailable key.

### 11.5 Invalid Encryption Key Configuration

The rotation command validates both the primary and configured previous encryption keys.

The independent verification command validates only the primary encryption key through its primary-only cryptographic mechanism.

When invalid encryption configuration is detected, the responsible operator must assess:

- The approved configuration format.
- The intended encryption key identities.
- The integrity of the secret provisioning process.
- Previous-key configuration parsing.
- Configuration distribution and adoption.
- Possible accidental modification or truncation of key material.

Actual encryption key values must not be included in diagnostic records.

Invalid configuration must be corrected using approved key material rather than arbitrary replacement values.

Successful independent primary-key verification does not establish that invalid previous-key configuration has been corrected.

### 11.6 Missing Historical Encryption Key

A structurally valid encryption configuration may omit an encryption key required by an existing stored payload.

The rotation command cannot independently determine whether every historically required encryption key has been retained.

Where a missing historical encryption key is suspected, the responsible operator must:

1. Preserve the affected encrypted payloads.
2. Review the approved encryption key inventory.
3. Review historical rotation and retirement records.
4. Assess secure key storage and recovery mechanisms.
5. Identify the potentially required historical key material.
6. Obtain authorisation to restore the required key to the appropriate configuration.
7. Validate the resulting configuration.
8. Reassess the affected payloads through an approved diagnostic or recovery procedure.

Historical encryption keys must not be reconstructed through unauthorised guessing or brute-force attempts.

If required encryption key material cannot be recovered, the failure must be escalated for formal assessment of data availability and recovery implications.

### 11.7 InvalidToken During Rotation

An `InvalidToken` exception indicates that the relevant encrypted token could not be successfully authenticated or decrypted during the attempted cryptographic operation.

Possible causes include:

- An unavailable historical encryption key.
- Incorrect encryption configuration.
- Malformed encrypted token data.
- Corrupted encrypted token data.
- Unauthorised modification of encrypted token data.

The exception does not independently distinguish between these causes.

The rotation command preserves the affected record's existing payload when its rotation transaction fails.

Depending on the selected execution mode, the command either continues processing subsequent records or aborts immediately.

The responsible operator must not automatically classify an affected payload as corrupted solely because an `InvalidToken` exception occurred.

Affected payloads must not be deleted, cleared, replaced or marked as successfully processed merely to obtain a successful rotation or verification outcome.

Any corrective modification must be separately authorised and consistent with the email outbox lifecycle requirements.

### 11.8 Independent Verification Failure

A failed independent primary-key verification result indicates that one or more examined payloads could not be authenticated and decrypted using the configured primary encryption key.

The responsible operator must withhold successful rotation acceptance.

The failure investigation must assess:

- Whether the intended replacement primary key is configured.
- Whether the preceding rotation execution completed successfully.
- Whether any payloads were skipped or remained unprocessed.
- Whether application processes retained deprecated encryption configuration.
- Whether relevant payload mutations occurred during or after rotation.
- Whether the verification scope was appropriately controlled.
- Whether malformed or corrupted encrypted tokens are present.
- Whether required previous encryption keys remain available.

A payload may fail primary-key verification while remaining decryptable using a retained previous encryption key.

Consequently, primary-key verification failure does not independently establish permanent data loss.

Any corrective rotation or diagnostic procedure must be separately authorised.

Independent verification must be repeated after the applicable corrective operations have completed.

### 11.9 Partial Rotation State

The rotation management command processes individual records within separate atomic transactions.

Under ordinary standalone execution, successful record transactions commit independently.

If rotation fails or is interrupted after one or more successful record transactions, the database may contain:

- Payloads encrypted using the replacement primary key.
- Payloads encrypted using the former primary key.
- Payloads encrypted using retained historical keys.
- Payloads that could not be successfully rotated.

This mixed encryption state must be considered during operational recovery.

The responsible operator must not assume that a failed rotation command leaves the database unchanged.

All encryption keys required by the resulting database state must remain securely available.

Previous-key removal or destruction is prohibited while unresolved dependencies remain.

### 11.10 Interrupted Rotation Execution

Rotation execution may be interrupted by:

- Unexpected application process termination.
- Operator interruption.
- Infrastructure failure.
- Database connectivity failure.
- Resource exhaustion.
- Other unexpected operational conditions.

An interrupted execution may not produce the normal end-of-sweep rotation summary.

The absence of a final summary does not establish that no database updates occurred.

Following interruption, the responsible operator must:

1. Confirm that the interrupted command is no longer executing.
2. Assess whether any associated database transactions remain active.
3. Assess the current database state.
4. Confirm that all required encryption keys remain available.
5. Identify and address the cause of interruption.
6. Re-establish the required operational safeguards.
7. Obtain authorisation for the selected recovery procedure.

The rotation command does not maintain a persistent progress checkpoint.

Controlled re-execution begins a new candidate processing sweep.

### 11.11 Database and Infrastructure Failures

Unexpected database or infrastructure exceptions may terminate rotation or verification execution.

Such failures are not treated as ordinary individual cryptographic failures.

The responsible operator must assess:

- Database availability.
- Database connectivity.
- Database transaction state.
- Locking and contention conditions.
- Application process health.
- Infrastructure resource availability.
- Relevant database and application diagnostics.
- The possibility of partially completed rotation.

Previously committed record transactions must not be assumed to have been reversed.

Where the outcome of a database transaction is uncertain, the actual database state must be established through an approved inspection or recovery procedure.

The responsible operator must not rely exclusively on incomplete command output to determine the resulting database state.

### 11.12 Stale Application Configuration

An application process may retain encryption configuration loaded before the replacement primary encryption key was introduced.

Such a process may continue creating payloads encrypted using the former primary key.

Where stale configuration is detected or suspected, the responsible operator must:

- Prevent further uncontrolled payload writes.
- Identify affected application processes.
- Assess the period during which stale configuration was active.
- Assess the potential impact on stored payloads.
- Apply the approved encryption configuration.
- Validate configuration adoption across affected processes.
- Re-establish the applicable writer coordination safeguards.
- Obtain authorisation for corrective rotation and independent verification.

Successful verification performed before the discovery of uncontrolled deprecated-key writes must not be treated as sufficient evidence of the current database state.

The affected verification scope must be reassessed.

### 11.13 Unexpected Empty Dataset or Record Counts

Unexpected dry-run, rotation or verification counts may indicate an operational scope problem.

Possible explanations include:

- Selection of an unintended database.
- Selection of an unintended environment.
- Concurrent record creation or deletion.
- Concurrent payload clearing or replacement.
- Incorrect assumptions about the expected dataset.
- Previously completed rotation activity.

Unexpected results must be investigated before operational acceptance is granted.

The responsible operator must interpret each reported count according to the command's documented processing semantics.

Differences between eligible, rotated and verified record counts do not independently establish failure.

However, unexplained differences must not be ignored.

### 11.14 Recovery Strategy Selection

Recovery strategies may include:

- Forward recovery.
- Configuration rollback.
- Database restoration.
- Escalation for specialist security or data recovery assessment.

The appropriate strategy must be selected according to:

- The identified failure.
- The current database state.
- The availability of required encryption keys.
- The extent of committed database mutations.
- Application availability requirements.
- Data integrity and confidentiality requirements.
- Backup and recovery capabilities.
- The potential impact on unrelated application data.
- Applicable security incident requirements.

Recovery strategy selection requires appropriate operational authorisation.

The implemented management commands do not automatically select or execute a recovery strategy.

### 11.15 Forward Recovery

Forward recovery seeks to resolve the identified failure and complete the intended rotation using the replacement primary encryption key.

Where the database remains intact, required encryption keys remain available and the failure can be safely resolved, forward recovery should generally be preferred over unnecessary database restoration.

A forward recovery procedure may involve:

1. Identifying the cause of the failure.
2. Restoring required encryption key availability.
3. Correcting approved encryption configuration.
4. Resolving application or infrastructure failures.
5. Re-establishing writer coordination safeguards.
6. Confirming the intended replacement primary key.
7. Performing an authorised pre-rotation dry run.
8. Re-executing the rotation management command.
9. Performing independent primary-key verification.
10. Assessing the resulting operational state.
11. Obtaining independent recovery acceptance.

The rotation command's primary-key detection mechanism supports forward recovery by skipping payloads that already use the configured primary key.

Forward recovery does not independently guarantee that every failed payload can be recovered.

Unresolved cryptographic failures require further investigation and escalation.

### 11.16 Configuration Rollback

Configuration rollback restores an earlier approved application encryption configuration or establishes an approved recovery configuration.

Configuration rollback does not reverse previously committed database updates.

Once payloads have been encrypted or rotated using the replacement primary encryption key, removing access to that key may render those payloads undecryptable.

Using the symbolic key identifiers defined in Section 7, a recovery configuration may restore Key A as the primary key while retaining Key B and all other required historical keys for decryption.

| Configuration setting | Symbolic recovery value |
|---|---|
| `EMAIL_OUTBOX_FERNET_KEY` | Key A |
| `EMAIL_OUTBOX_OLD_FERNET_KEYS` | Key B, Key H |

This configuration is illustrative and must not be interpreted as an automatically authorised rollback procedure.

Before configuration rollback is authorised, the responsible operator must assess:

- Whether any payloads depend on the replacement key.
- Whether the former primary key remains suitable for use.
- Whether either key is suspected of compromise.
- Whether all required historical keys remain available.
- Whether relevant application processes can safely adopt the recovery configuration.
- Whether rollback would introduce further deprecated-key writes.
- Whether the resulting application state satisfies operational security requirements.

Configuration rollback must be coordinated across affected application processes.

### 11.17 Configuration Rollback Limitations

Restoring the former primary encryption key does not automatically restore all payloads to their previous encrypted representation.

Payloads already rotated using the replacement primary key may remain encrypted using that key.

The resulting application configuration may therefore require both the former and replacement primary keys.

A rotation command executed after configuration rollback uses whichever key is currently configured as the primary encryption key.

Such execution may re-encrypt payloads using the restored former primary key.

This constitutes a new database-mutating operation and requires separate authorisation.

The responsible operator must not execute rotation after configuration rollback without confirming the intended recovery objective and encryption key identity.

### 11.18 Verification Following Configuration Rollback

The independent verification command evaluates payloads against the primary key configured at the time of execution.

If the former primary key has been restored, the verification command evaluates payloads against that former primary key.

Payloads encrypted using the replacement key may consequently fail primary-key verification even though they remain decryptable through the approved recovery configuration.

The responsible operator must interpret verification results according to the actual recovery objective.

Successful verification against a restored former primary key must not be recorded as successful completion of the original rotation to the replacement primary key.

Where a temporary mixed-key recovery state is authorised, its acceptance criteria must be explicitly defined and must not be confused with final rotation acceptance.

### 11.19 Database Restoration

Database restoration may be required where the identified failure cannot be safely resolved through configuration correction or forward recovery.

Database restoration must be performed only through an approved and validated recovery procedure.

Before restoration is authorised, the responsible operator must assess:

- The selected backup or recovery point.
- Backup integrity and recoverability.
- Encryption key dependencies associated with the recovery point.
- The availability of required historical encryption keys.
- The potential loss of committed application transactions.
- The impact on unrelated application data.
- The impact on email outbox lifecycle state.
- The impact on external email delivery operations.
- Applicable recovery time and recovery point requirements.
- Required application and infrastructure coordination.

Database restoration may reverse application transactions unrelated to encryption key rotation.

It must not be treated as a routine response to an individual cryptographic failure.

### 11.20 External Side Effects and Restored Outbox State

Restoring a historical database state does not reverse external operations that occurred after the selected recovery point.

In a future integrated email outbox deployment, such external operations may include email delivery requests accepted by an external email provider.

Restoration may reintroduce records whose corresponding email delivery operations have already occurred.

The recovery procedure must therefore assess:

- Potential duplicate email delivery.
- Provider acceptance and delivery records.
- Email outbox idempotency behaviour.
- Restored worker ownership and processing state.
- Restored retry and scheduling information.
- Restored verification and password reset state.
- External operations that cannot be reversed through database restoration.

The existence of model fields for idempotency, worker ownership and provider metadata does not independently establish that restoration-related duplicate delivery safeguards have been implemented.

These recovery requirements must be revisited and validated when application-level producers and email outbox workers are implemented.

### 11.21 Controlled Rotation Re-Execution

Rotation re-execution must be undertaken only after the preceding failure or interruption has been appropriately assessed.

Before re-execution, the responsible operator must confirm:

- The intended target environment and database.
- The intended primary encryption key.
- Availability of all required previous encryption keys.
- Resolution or approved assessment of the preceding failure.
- Effectiveness of the required writer coordination safeguards.
- Availability of required recovery capabilities.
- Approval of the intended command arguments.
- Explicit authorisation to re-execute the rotation.

The rotation command begins a new processing sweep and skips payloads already encrypted using the configured primary key.

Re-execution does not resume from a persisted progress checkpoint.

Repeated rotation attempts must not be used to conceal or bypass unresolved cryptographic failures.

### 11.22 Recovery Verification

Following corrective or recovery operations, the resulting application and database state must be independently assessed.

Where the recovery objective remains successful rotation to the replacement primary encryption key, the responsible operator must perform independent primary-key verification using that intended replacement key.

The verification acceptance criteria defined in Section 10 must be satisfied.

Where an alternative temporary recovery state has been authorised, its specific acceptance criteria must be documented and independently reviewed.

Successful recovery verification does not independently establish:

- Production readiness.
- Resolution of every historical encryption key dependency.
- Successful restoration of unrelated application functionality.
- Authorisation to destroy previous encryption keys.

The applicable application-level and infrastructure-level recovery checks must also be completed.

### 11.23 Suspected Encryption Key Compromise

Suspected encryption key compromise must be treated as a security incident rather than an ordinary maintenance failure.

The responsible operator must escalate the matter through the approved security incident response procedure.

The incident assessment must consider:

- The affected encryption key identities.
- Potential exposure of encrypted payloads.
- Potential unauthorised decryption.
- Potential unauthorised creation or modification of encrypted tokens.
- Historical backup and archive exposure.
- The need for emergency configuration changes.
- The need for additional application-level security measures.
- Applicable incident reporting and notification requirements.

Routine configuration rollback must not restore a suspected compromised key as the primary encryption key without explicit security incident authorisation.

Any continued availability of compromised key material for controlled recovery must be subject to approved security restrictions.

Encryption key rotation does not reverse previous disclosure of decrypted information.

Successful cryptographic verification does not independently establish that no unauthorised disclosure or modification occurred before rotation.

### 11.24 Recovery Operational Evidence

The operational recovery record must include:

- The approved change or incident reference.
- The affected environment.
- The application version.
- The failure detection date and time.
- The responsible operator.
- The affected operational stage.
- The observed failure classification.
- The permitted non-sensitive diagnostic information.
- The known or assessed database mutation state.
- The selected recovery strategy.
- The rationale for recovery strategy selection.
- The required recovery authorisations.
- The corrective actions undertaken.
- Any rotation or verification re-execution results.
- Any remaining operational limitations.
- The independent recovery review outcome.
- The final operational decision.

Actual encryption key values, encrypted payload contents and decrypted payload contents must not be included in operational evidence.

### 11.25 Recovery Acceptance Criteria

Operational recovery may be accepted only when:

- The failure has been investigated and appropriately classified.
- The underlying cause has been resolved or formally assessed.
- The resulting database and application state has been established.
- Required encryption keys remain securely available.
- The approved recovery objective has been achieved.
- Applicable configuration validation has completed successfully.
- Applicable rotation and verification acceptance criteria have been satisfied.
- Relevant application and infrastructure checks have completed successfully.
- Writer coordination safeguards have been restored or validated.
- Remaining risks and limitations have been documented.
- Required operational evidence has been completed.
- Independent recovery review has been performed.
- Operational recovery acceptance has been explicitly authorised.

Application resumption and previous-key retirement remain subject to their separate authorisation requirements.

### 11.26 Current Recovery Implementation Limitations

The current transactional email outbox implementation does not independently provide:

- Automated recovery strategy selection.
- Automatic configuration rollback.
- Database-wide rotation rollback.
- Automated database restoration.
- Automatic recovery of missing encryption key material.
- Automatic repair of malformed encrypted payloads.
- Persistent rotation or verification progress checkpoints.
- Automated application-wide writer suspension and resumption.
- Validated restoration-related duplicate delivery prevention.
- Automated security incident response.
- Automatic previous-key retirement.

The procedures described in this section establish proposed operational recovery requirements.

They must be validated against the intended deployment architecture, database infrastructure, secret management mechanisms and future transactional email outbox integration services before production rotation is authorised.

## 12. Backup, Historical Data and Encryption Key Dependencies

Successful encryption key rotation and independent primary-key verification do not independently establish that previous encryption keys are no longer required.

Historical database states may contain encrypted email outbox payloads that remain dependent on encryption keys previously used by the application.

Backup management, historical data retention and encryption key lifecycle management must therefore be coordinated.

### 12.1 Backup and Historical Dependency Objectives

The objectives of historical encryption key dependency management are to:

- Preserve the recoverability of retained encrypted data.
- Identify historical dependencies on previous encryption keys.
- Prevent premature destruction of required encryption key material.
- Maintain consistency between backup retention and encryption key retention requirements.
- Establish appropriate historical key access controls.
- Support controlled disaster recovery.
- Maintain auditable encryption key lifecycle decisions.

Encryption key retirement decisions must consider both current application data and retained historical data.

### 12.2 Current Implementation Boundaries

The implemented email outbox rotation and verification management commands operate on eligible records retrieved from the selected application database.

The commands do not independently inspect:

- Historical database backups.
- Database snapshots.
- Archived database records.
- Database transaction log archives.
- Point-in-time recovery mechanisms.
- Exported datasets.
- Disaster recovery environments.
- External backup storage systems.
- Historical application environments.
- Encryption key inventories.

Successful command execution does not establish the absence of historical encryption key dependencies.

The intended production backup infrastructure, secret management infrastructure and historical key recovery mechanisms require separate implementation assessment and operational validation.

### 12.3 Pre-Rotation Backup Requirements

Before database-mutating rotation is authorised, the responsible operator must confirm that an appropriate recovery capability exists.

The approved backup or recovery mechanism must provide sufficient recoverability for the intended operational change.

The pre-rotation assessment must consider:

- The identity of the protected database.
- The selected backup or recovery point.
- The consistency of the protected database state.
- Backup completion status.
- Backup integrity.
- Backup storage security.
- Backup access restrictions.
- Applicable retention requirements.
- Required encryption key dependencies.
- Recovery time requirements.
- Recovery point requirements.
- The availability of an approved restoration procedure.

Successful backup creation alone does not establish successful recoverability.

Backup restoration and encryption key recovery capabilities must be validated through an approved procedure.

### 12.4 Backup Consistency and Operational Coordination

The backup mechanism must establish an appropriately recoverable database state.

The required consistency guarantees depend on the selected database platform, backup technology and deployment architecture.

Backup creation must be coordinated with the applicable operational safeguards.

The responsible operator must assess whether concurrent application transactions, payload mutations or external operations affect the selected recovery point.

The email outbox rotation management command does not create or validate database backups.

The existence of a pre-rotation backup must be established independently of rotation command execution.

### 12.5 Historical Encryption Key Dependencies

A retained historical database state may contain email outbox payloads encrypted using:

- The former primary encryption key.
- Earlier historical encryption keys.
- The replacement primary encryption key.
- A combination of multiple encryption keys.

The required encryption key set depends on the actual encrypted payloads contained within the historical dataset.

The date on which a backup was created does not independently establish its complete encryption key dependencies.

Historical datasets created during a configuration transition, interrupted rotation or partially completed rotation may depend on multiple encryption keys.

### 12.6 Relationship Between Live Rotation and Historical Backups

The rotation management command modifies eligible encrypted payloads within the selected application database.

It does not automatically modify previously created backups or historical database snapshots.

Using the symbolic encryption key identifiers defined in Section 7:

- A historical backup may contain payloads encrypted using Key A.
- The live database may subsequently be rotated to Key B.
- Independent verification may establish that examined live payloads are decryptable using Key B.
- The historical backup may continue to require Key A.

Successful live database verification does not remove the historical backup's dependency on Key A.

Previous encryption keys must remain recoverable while applicable historical dependencies remain unresolved.

### 12.7 Backups Created During Rotation

Backups or recovery points created during an active rotation procedure may contain a mixed encryption state.

Such historical states may contain payloads encrypted using both the replacement primary key and previous encryption keys.

The rotation command's per-record transaction model permits successful records to commit independently.

Consequently, a recoverable database state captured during rotation may represent only partially completed rotation.

The backup dependency assessment must account for all encryption keys potentially required by that historical state.

Backup creation during rotation must be coordinated according to the approved backup and recovery architecture.

### 12.8 Historical Data Inventory

Before previous-key retirement is considered, the responsible operational authority must establish an inventory of relevant retained historical datasets.

The inventory should consider:

- Full database backups.
- Incremental backups.
- Differential backups.
- Database snapshots.
- Archived transaction logs.
- Point-in-time recovery chains.
- Database replicas.
- Disaster recovery databases.
- Database exports.
- Archived application records.
- Historical testing or staging datasets.
- Other authorised copies of encrypted application data.

The existence and applicability of each dataset category must be established against the actual deployment architecture.

The inventory must not assume that every listed backup or historical storage mechanism has already been implemented.

### 12.9 Encryption Key Dependency Register

An encryption key dependency register should associate retained encrypted datasets with their known or potentially required encryption key identities.

The register should include:

| Register field | Purpose |
|---|---|
| Dataset reference | Identify the retained dataset or recovery point. |
| Environment | Identify the originating application environment. |
| Creation date | Establish the historical context of the dataset. |
| Retention status | Establish whether the dataset remains subject to retention. |
| Required key references | Identify known encryption key dependencies. |
| Dependency assessment status | Record whether dependencies have been validated. |
| Recovery validation status | Record whether recoverability has been established. |
| Responsible authority | Identify ownership of the dependency assessment. |
| Retirement eligibility | Record whether associated key retirement may be considered. |

The register must use approved non-secret encryption key identifiers.

Actual encryption key material must not be recorded in the dependency register.

Unknown or unresolved dependencies must be explicitly recorded.

### 12.10 Encryption Key Identity and Dependency Assessment

Historical dependency assessment must use approved encryption key identities rather than assumptions based solely on configuration names.

The current email outbox encrypted payload representation does not provide an explicit application-managed encryption key identifier alongside each encrypted payload.

The implemented management commands do not produce a historical encryption key dependency inventory.

Dependency assessment may therefore require:

- Historical configuration records.
- Approved secret version references.
- Previous rotation records.
- Backup creation records.
- Controlled recovery exercises.
- Authorised cryptographic assessment of historical encrypted datasets.

The selected dependency assessment mechanism must be validated before production key retirement is authorised.

Successful primary-key verification of the live database must not be substituted for historical dependency assessment.

### 12.11 Backup Encryption and Payload Encryption

Database backup encryption and application-level email outbox payload encryption represent separate encryption controls.

A database backup may be encrypted using infrastructure-managed backup encryption keys while also containing email outbox payloads encrypted using application-managed Fernet keys.

Successful recovery of the backup encryption layer does not independently establish that the restored email outbox payloads are decryptable.

Recovery may require access to:

- Infrastructure-level backup encryption keys.
- Application-level email outbox encryption keys.
- Other applicable application or infrastructure encryption dependencies.

The responsible operational authority must assess these encryption layers separately.

### 12.12 Historical Encryption Key Retention

Previous encryption keys required by retained historical datasets must remain securely recoverable.

Historical key retention must be governed by an approved encryption key management policy.

The retention mechanism must address:

- Secure storage.
- Restricted access.
- Key identity tracking.
- Recovery authorisation.
- Protection against unauthorised modification.
- Protection against accidental deletion.
- Availability during disaster recovery.
- Applicable retention obligations.
- Eventual authorised destruction.

Historical key retention does not necessarily require continued inclusion of every retained key in active application configuration.

Removal from active configuration and permanent destruction must be treated as separate operational decisions.

### 12.13 Secure Separation of Backups and Encryption Keys

Encrypted database backups and their corresponding application encryption keys must be protected through appropriately separated security controls.

Actual encryption key material must not be embedded in ordinary backup metadata, operational documentation or unrestricted backup manifests.

The backup and key management architecture must balance:

- Confidentiality of retained encrypted data.
- Availability of required recovery key material.
- Separation of operational responsibilities.
- Restricted access to historical encryption keys.
- Protection against simultaneous loss of encrypted data and required keys.
- Protection against unauthorised access to both encrypted data and corresponding keys.

The intended production storage and access control mechanisms require separate validation.

### 12.14 Historical Key Recovery

Recovery of a historical encryption key must occur through an approved secret recovery procedure.

The responsible key custodian must confirm:

- The identity of the requested key.
- The associated recovery requirement.
- The requesting authority.
- The applicable access authorisation.
- The intended recovery environment.
- The permitted duration and scope of key access.
- The required audit evidence.

Historical key material must not be exposed through ordinary application logs, terminal transcripts, operational tickets or documentation.

Temporary access to historical encryption keys must be withdrawn when the authorised recovery activity concludes, subject to applicable recovery requirements.

### 12.15 Historical Database Restoration

Restoration of a historical database state must include an assessment of the encryption keys required by the restored encrypted payloads.

Before restored application processes are permitted to operate, the responsible operator must confirm:

- The restored database identity.
- The selected historical recovery point.
- The required application encryption key configuration.
- Availability of required historical encryption keys.
- Compatibility of the restored application and database state.
- Relevant writer coordination safeguards.
- Applicable email outbox lifecycle and processing safeguards.
- The risk of repeated external operations.

The restored environment must not automatically assume that the current live primary encryption key is sufficient to decrypt historical payloads.

### 12.16 Controlled Recovery Environment

Historical restoration and dependency assessment should be performed within an appropriately controlled recovery environment wherever practicable.

The recovery environment must provide suitable isolation from unintended production operations.

The responsible operational authority must assess:

- Network access.
- Database access.
- Secret access.
- Application process execution.
- Email provider connectivity.
- External service connectivity.
- Access to sensitive restored data.
- Recovery environment disposal requirements.

Future email outbox producers and workers must remain appropriately controlled during historical restoration exercises.

Recovery testing must not unintentionally trigger real email delivery or other external application operations.

### 12.17 Recovery Validation

Historical backup recovery validation must establish more than successful database restoration.

Where applicable, the validation procedure must assess:

- Successful restoration of the selected database state.
- Availability of required encryption keys.
- Successful configuration of the approved recovery key set.
- Cryptographic accessibility of relevant restored encrypted payloads.
- Compatibility with the intended application recovery procedure.
- Appropriate handling of restored email outbox lifecycle state.
- Prevention of unintended external side effects.

The independent primary-key verification command may support a recovery assessment where the intended recovery objective requires all examined payloads to use a particular primary key.

However, the command does not establish general MultiFernet decryptability for a historical dataset containing multiple encryption key dependencies.

Additional approved recovery validation procedures may therefore be required.

### 12.18 Backup Retention and Encryption Key Retention Alignment

Backup retention requirements and encryption key retention requirements must be assessed together.

A previous encryption key must not be permanently destroyed solely because its associated live database rotation has completed.

The retirement assessment must establish whether any retained historical dataset continues to require that key.

The responsible operational authority must consider:

- Backup retention periods.
- Historical recovery requirements.
- Applicable organisational policies.
- Legal and regulatory retention obligations.
- Contractual retention requirements.
- Security incident requirements.
- Legal holds and investigation requirements.
- Backup replication and archival arrangements.

No fixed historical encryption key retention period is established by the current application implementation.

The applicable retention periods must be determined through approved operational and organisational policy.

### 12.19 Historical Dataset Expiry and Disposal

When a historical dataset reaches the end of its authorised retention period, its disposal must follow the applicable data retention and disposal procedure.

Dataset expiry does not independently establish that all copies of the dataset have been removed.

The disposal assessment must consider relevant replicas, archives, snapshots, recovery chains and other retained copies.

The associated encryption key dependency register must be updated following confirmed disposal.

A previous encryption key may become eligible for permanent destruction only when all applicable dependencies have been resolved and the required destruction authorisation has been obtained.

### 12.20 Post-Rotation Backup Assessment

Following successful rotation and independent primary-key verification, the responsible operational authority should assess whether an additional validated recovery point is required.

A post-rotation backup may reduce future recovery dependence on earlier encryption keys.

However, creation of a post-rotation backup does not automatically eliminate dependencies associated with retained pre-rotation backups.

The post-rotation backup must be assessed against the same applicable consistency, security, integrity and recoverability requirements.

Historical dependency records must remain accurate following the creation of additional recovery points.

### 12.21 Backup and Dependency Operational Evidence

The operational evidence should include:

- The approved change reference.
- The protected environment and database.
- The selected recovery point.
- Backup creation and validation status.
- Relevant historical dataset references.
- Approved non-secret encryption key identifiers.
- Known encryption key dependencies.
- Unresolved encryption key dependencies.
- Applicable retention requirements.
- Historical key recovery validation results.
- Database restoration validation results, where applicable.
- Outstanding recovery limitations.
- The responsible operational authorities.
- Independent dependency assessment outcomes.

Actual encryption key values and sensitive payload contents must not be included in operational evidence.

### 12.22 Backup and Dependency Acceptance Criteria

Historical dependency assessment may be accepted only when:

- Relevant retained historical datasets have been identified.
- Known encryption key dependencies have been documented.
- Unknown dependencies have been explicitly assessed.
- Required encryption keys remain securely recoverable.
- Applicable backup and recovery requirements have been established.
- Required restoration and key recovery validation has been completed.
- Backup and key retention requirements have been aligned.
- Remaining limitations have been documented.
- Independent review has been completed.
- The applicable operational acceptance has been authorised.

Unresolved historical dependencies must prevent permanent destruction of potentially required encryption key material.

### 12.23 Current Backup and Dependency Management Limitations

The current email outbox encryption key rotation implementation does not independently provide:

- Automated database backup creation.
- Automated backup integrity validation.
- Automated historical dataset discovery.
- Explicit per-payload application-managed key identifiers.
- Automated historical encryption key dependency tracking.
- Automated historical key recovery.
- Automated database restoration.
- Automated backup retention enforcement.
- Automated encryption key retention enforcement.
- Automated historical dataset disposal.

These capabilities must be addressed through the intended infrastructure, secret management mechanisms and approved operational procedures.

Production encryption key retirement must not be authorised solely on the basis of successful rotation and independent verification command execution.

## 13. Previous Encryption Key Retirement and Destruction

Previous encryption key retirement must be performed as a controlled and separately authorised encryption key lifecycle operation.

Successful rotation and independent primary-key verification establish important prerequisites for retirement consideration but do not independently authorise removal or destruction of previous encryption keys.

### 13.1 Encryption Key Retirement Objectives

The objectives of previous encryption key retirement are to:

- Reduce unnecessary active encryption key exposure.
- Prevent continued use of deprecated keys for new encryption operations.
- Preserve access to retained encrypted data.
- Maintain historical recovery capabilities.
- Prevent accidental cryptographic data loss.
- Satisfy applicable retention requirements.
- Establish auditable key lifecycle decisions.
- Ensure permanent key destruction occurs only after appropriate authorisation.

Retirement must balance encryption key exposure reduction against the continuing availability requirements of encrypted data.

### 13.2 Encryption Key Lifecycle States

For operational documentation purposes, encryption keys may be classified into the following lifecycle states:

| State | Description |
|---|---|
| Provisioned | Securely generated and stored but not yet selected as the active primary key. |
| Primary | Configured for current encryption operations. |
| Previous active | Retained in active configuration for fallback decryption. |
| Archived | Removed from active configuration but securely retained for authorised historical recovery. |
| Destruction eligible | Assessed as no longer required, subject to final destruction authorisation. |
| Destroyed | Permanently disposed of through an approved destruction mechanism. |
| Compromised or restricted | Subject to additional security incident controls. |

These states represent proposed operational lifecycle classifications.

The current application does not implement an automated encryption key lifecycle state machine.

### 13.3 Retirement Decision Separation

Previous encryption key retirement consists of distinct operational decisions:

1. Discontinue use of the key for new encryption operations.
2. Remove the key from active fallback decryption configuration when appropriate.
3. Retain the key securely for authorised historical recovery where required.
4. Permanently destroy the key when all applicable dependencies and retention obligations have been resolved.

These decisions may occur at different times.

A key removed from active application configuration may remain subject to historical retention requirements.

### 13.4 Retirement Candidate Identification

Before a previous encryption key is considered for retirement, the responsible operational authority must establish:

- The approved non-secret key identity.
- The environments in which the key has been used.
- The key's current lifecycle classification.
- Whether the key remains present in active configuration.
- Known live application dependencies.
- Known historical dataset dependencies.
- Other potential application or infrastructure dependencies.
- Applicable retention requirements.
- Any security incident restrictions.

The retirement assessment must apply to the identified key rather than indiscriminately removing all configured previous encryption keys.

### 13.5 Live Database Retirement Prerequisites

Before removal of a previous encryption key from active configuration is considered, the responsible operator must confirm that:

- The intended replacement primary key has been securely provisioned.
- The approved configuration transition has completed.
- Relevant application processes have adopted the intended primary key.
- The rotation management command has completed successfully.
- Independent primary-key verification has completed successfully.
- The verification scope was appropriately controlled.
- The verification failed-record count was zero.
- Unexpected verification results have been resolved.
- No unresolved deprecated-key writes remain.
- Applicable operational recovery requirements have been satisfied.

Successful live database verification establishes cryptographic success for the payloads actually examined.

The applicable concurrency and scope safeguards remain necessary to support the retirement decision.

### 13.6 Other Active Encryption Key Dependencies

The retirement assessment must consider whether the candidate key remains required by other active systems or application functions.

Potential dependencies may include:

- Other application environments.
- Replicated databases.
- Disaster recovery services.
- External integrations.
- Other encrypted application data.
- Operational recovery processes.
- Authorised historical data access mechanisms.

The existence of such dependencies must be assessed rather than assumed.

The email outbox verification command does not independently determine whether the same encryption key is used elsewhere.

### 13.7 Removal from Active Configuration

A previous encryption key may be considered for removal from active fallback configuration when:

- The live database retirement prerequisites have been satisfied.
- Relevant active application dependencies have been resolved.
- Required historical recovery capabilities remain available.
- The candidate key remains securely retained where historical dependencies exist.
- The proposed configuration change has been reviewed.
- Application configuration adoption safeguards are available.
- Removal has been separately authorised.

Removal from active configuration must not automatically delete the corresponding key material from secure storage.

The key custodian must confirm the required historical retention arrangements before the configuration change proceeds.

### 13.8 Illustrative Active Configuration Transition

Using the symbolic key identifiers defined in Section 7, the transitional rotation configuration may contain:

| Configuration setting | Transitional value |
|---|---|
| `EMAIL_OUTBOX_FERNET_KEY` | Key B |
| `EMAIL_OUTBOX_OLD_FERNET_KEYS` | Key A, Key H |

Following an approved active dependency assessment, Key A may become eligible for removal from active fallback configuration.

The resulting configuration may contain:

| Configuration setting | Illustrative value |
|---|---|
| `EMAIL_OUTBOX_FERNET_KEY` | Key B |
| `EMAIL_OUTBOX_OLD_FERNET_KEYS` | Key H |

Key A may remain securely archived if required by historical backups or recovery procedures.

Key H represents other retained historical keys whose active configuration requirements must be assessed separately.

These symbolic configurations are illustrative and do not constitute authorisation to modify an actual deployment configuration.

### 13.9 Active Configuration Removal Procedure

Following explicit authorisation, the responsible operator must:

1. Confirm the intended target environment.
2. Confirm the candidate key identity.
3. Confirm the intended primary encryption key.
4. Confirm that required historical key material remains securely recoverable.
5. Re-establish the applicable configuration transition safeguards.
6. Apply the approved fallback configuration change.
7. Coordinate configuration adoption across affected application processes.
8. Validate the resulting encryption configuration.
9. Perform the required post-change operational checks.
10. Perform independent primary-key verification.
11. Complete the required operational evidence.
12. Obtain independent acceptance of the resulting configuration.

The applicable application resumption requirements must be satisfied before suspended processes are permitted to resume normal operation.

### 13.10 Post-Removal Configuration Validation

After removal of a previous key from active configuration, the resulting application configuration must be validated.

The validation must assess:

- The intended primary encryption key.
- The remaining approved fallback keys.
- Configuration adoption across affected processes.
- Application startup requirements.
- Relevant application functionality.
- Applicable encryption and decryption operations.
- Writer coordination safeguards.
- Continued availability of required historical recovery keys.

The independent primary-key verification command validates the primary key and examined payloads.

It does not independently validate the remaining fallback key configuration.

Separate validation of the complete approved encryption configuration is therefore required.

### 13.11 Post-Removal Independent Verification

Following an authorised removal from active configuration, independent primary-key verification must be performed against the intended application database.

The verification acceptance criteria defined in Section 10 remain applicable.

Successful post-removal verification establishes that the examined payloads can be authenticated and decrypted using the configured primary encryption key.

It does not establish that every other application dependency or historical recovery requirement has been satisfied.

Previous-key destruction must remain subject to separate dependency assessment and authorisation.

### 13.12 Failure Following Active Configuration Removal

If an unexpected application, configuration or cryptographic failure occurs following previous-key removal, the responsible operator must:

- Stop progression to permanent key destruction.
- Maintain or re-establish operational safeguards.
- Assess the affected application and database state.
- Confirm the candidate key remains securely recoverable.
- Investigate the identified failure.
- Determine whether an unresolved dependency exists.
- Obtain authorisation for the appropriate corrective procedure.
- Revalidate the resulting operational state.

Where appropriate, an archived key may be restored to active fallback configuration through an approved recovery procedure.

Restoration of a suspected compromised key must remain subject to applicable security incident restrictions.

### 13.13 Secure Archival Retention

Previous encryption keys removed from active configuration may remain securely archived for historical recovery purposes.

Archived encryption keys must be subject to appropriate:

- Storage security.
- Access restrictions.
- Key identity tracking.
- Retention controls.
- Recovery authorisation.
- Audit requirements.
- Availability safeguards.
- Protection against accidental destruction.

Archived encryption keys must not be routinely exposed to application processes that do not require them.

Historical key recovery must follow the approved recovery procedures defined in Section 12.

### 13.14 Periodic Archived Key Review

Archived encryption key retention should be periodically reviewed.

The review must assess:

- Continuing historical dataset dependencies.
- Applicable retention requirements.
- Recovery validation status.
- Archived key availability.
- Security restrictions.
- Unresolved dependency assessments.
- Eligibility for permanent destruction.

The review frequency must be determined through the approved operational encryption key management policy.

The current application does not implement an automated archived key review mechanism.

### 13.15 Permanent Key Destruction Prerequisites

Permanent encryption key destruction may be considered only when:

- The candidate key identity has been positively established.
- The candidate key is no longer required for new encryption operations.
- All relevant active encryption key dependencies have been resolved.
- All relevant historical encryption key dependencies have been resolved.
- Applicable backup retention requirements have been satisfied.
- Applicable historical recovery obligations have been satisfied.
- Other application and infrastructure dependencies have been assessed.
- Applicable legal, regulatory and organisational retention requirements have been satisfied.
- No applicable retention hold prevents permanent destruction.
- The consequences of irreversible encryption key loss have been assessed.
- The proposed destruction mechanism has been reviewed and validated.
- Independent review has been completed.
- Permanent encryption key destruction has been explicitly authorised.

The absence of an encryption key from the active application configuration does not establish that the key is eligible for permanent destruction.

Unresolved or uncertain encryption key dependencies shall prevent permanent destruction until they have been appropriately investigated and resolved.

### 13.16 Irreversible Consequences of Encryption Key Destruction

Permanent encryption key destruction is an irreversible operational activity when no recoverable copy of the encryption key remains.

Encrypted information that depends exclusively on a permanently destroyed encryption key may become permanently inaccessible.

The potential consequences include:

- Loss of access to historical encrypted email outbox payloads.
- Inability to recover encrypted information from retained database backups.
- Inability to restore historical application states requiring the destroyed key.
- Failure to satisfy applicable recovery obligations.
- Loss of access to encrypted information maintained by other dependent systems.
- Operational, legal or regulatory consequences arising from unrecoverable information.

Successful live database verification does not eliminate these potential consequences.

Before permanent destruction is authorised, the responsible authorities shall assess the consequences of key loss against all identified active and historical dependencies.

Permanent destruction shall not be treated as an ordinary configuration change or as an automatically reversible activity.

### 13.17 Approved Encryption Key Destruction Mechanisms

Permanent encryption key destruction shall be performed using an approved mechanism appropriate to the infrastructure and storage arrangements responsible for maintaining the encryption key.

The destruction procedure shall account for relevant recoverable copies, including where applicable:

- Active secret management systems.
- Archived encryption key storage.
- Replicated secret storage.
- Secret management recovery mechanisms.
- Exported or transferred encryption key material.
- Authorised emergency recovery copies.
- Retained secret versions.
- Other identified recoverable copies of the candidate key.

Removing an encryption key from the application configuration does not constitute permanent destruction.

Deleting a secret reference does not necessarily establish that the underlying encryption key material has been permanently destroyed.

The approved destruction mechanism shall account for applicable infrastructure retention, replication, recovery and delayed deletion behaviour.

The responsible key custodian shall establish the expected destruction outcome before execution.

Permanent destruction shall be performed only after the applicable prerequisites, independent review and explicit authorisation requirements have been satisfied.

The current application implementation does not provide an automated permanent encryption key destruction mechanism.

### 13.18 Permanent Key Destruction Confirmation

Following authorised permanent encryption key destruction, the responsible key custodian shall establish whether the approved destruction procedure achieved its intended outcome.

Destruction confirmation shall account for:

- The identity of the encryption key subjected to destruction.
- The approved destruction mechanism.
- The observed destruction outcome.
- Relevant secret storage and replication arrangements.
- Applicable delayed deletion or recovery periods.
- The disposition of identified recoverable key copies.
- Any unresolved condition affecting destruction confirmation.

Where the infrastructure provides a recoverable deletion period, permanent destruction shall not be recorded as completed until the applicable recovery capability has expired or has been permanently removed through an approved mechanism.

Where destruction cannot be conclusively established, the encryption key lifecycle status shall reflect the outstanding uncertainty.

The approved encryption key inventory and historical dependency register shall be updated to reflect the confirmed outcome.

Independent review shall establish whether the recorded evidence supports the claimed destruction status.

### 13.19 Retirement Following Suspected Encryption Key Compromise

Suspected or confirmed encryption key compromise shall be handled through the applicable security incident response procedures.

Routine encryption key retirement procedures shall not replace incident-specific containment, investigation and recovery requirements.

The responsible authorities shall assess:

- The identity of the affected encryption key.
- The potential extent of unauthorised access.
- The potential exposure of encrypted information.
- Relevant active and historical encryption key dependencies.
- The requirement for accelerated encryption key replacement.
- The requirement for access restriction or revocation.
- The requirement for secure evidence preservation.
- The consequences of premature encryption key destruction.
- Applicable incident reporting and escalation obligations.

Encryption key rotation does not reverse previous unauthorised disclosure of encryption key material or decrypted information.

The retention, restriction or destruction of compromised encryption key material shall be determined through an authorised incident response decision that accounts for security, investigation and recovery obligations.

Suspected compromise shall not independently justify uncontrolled destruction of encryption key material.

### 13.20 Encryption Key Retirement and Destruction Audit Evidence

Encryption key retirement and destruction activities shall produce sufficient operational evidence to support independent review and subsequent audit.

Applicable evidence shall include:

- The approved operational change reference.
- The identity of the candidate encryption key.
- The encryption key lifecycle state before the activity.
- The relevant active dependency assessment.
- The relevant historical dependency assessment.
- Applicable retention and recovery decisions.
- Independent primary-key verification results.
- Active configuration removal authorisation, where applicable.
- Post-removal configuration validation results.
- Post-removal independent verification results.
- Secure archival retention decisions.
- Permanent destruction authorisation, where applicable.
- The approved destruction mechanism.
- The observed destruction outcome.
- Any outstanding destruction confirmation requirements.
- Updated encryption key inventory records.
- Updated historical dependency records.
- Independent review and operational acceptance decisions.

Operational evidence shall distinguish between removal from active configuration, secure archival retention and confirmed permanent destruction.

Encryption key material, decrypted payload contents, credentials and other sensitive information shall not be included in ordinary operational audit records.

Evidence shall be retained and protected in accordance with the applicable organisational security, audit and retention requirements.

The general operational evidence and sign-off requirements are defined in Section 14.

### 13.21 Encryption Key Retirement and Destruction Acceptance Criteria

Encryption key retirement and permanent destruction shall be assessed against separate operational acceptance criteria.

Removal from active configuration may be accepted only when:

- The candidate encryption key identity has been established.
- Applicable live database rotation and verification requirements have been satisfied.
- Relevant active encryption key dependencies have been resolved.
- Required historical encryption key material remains securely recoverable.
- The resulting application configuration has been validated.
- Required post-removal independent verification has completed successfully.
- Applicable application functionality has been assessed.
- Operational evidence has been completed.
- Independent review and operational acceptance have been recorded.

Permanent encryption key destruction may be accepted only when:

- All applicable permanent destruction prerequisites have been satisfied.
- Permanent destruction has been explicitly authorised.
- The approved destruction mechanism has been executed.
- The intended destruction outcome has been established.
- No unresolved destruction confirmation requirements remain.
- The encryption key inventory has been updated.
- The historical dependency register has been updated.
- Required operational evidence has been completed.
- Independent destruction review and acceptance have been recorded.

Acceptance of active configuration removal shall not independently establish acceptance of permanent encryption key destruction.

### 13.22 Current Implementation Limitations

The current email outbox encryption key rotation implementation provides application-level encrypted payload rotation and independent primary-key verification capabilities.

It does not independently provide:

- Automated encryption key lifecycle management.
- Automated encryption key retirement decisions.
- Automated historical encryption key dependency discovery.
- Automated backup retention assessment.
- Automated secure archival key management.
- Automated infrastructure-level secret removal.
- Automated permanent encryption key destruction.
- Automated destruction confirmation.
- Automated operational authorisation or independent sign-off.

These responsibilities remain dependent on the approved infrastructure, security controls, operational procedures and responsible authorities.

The applicable mechanisms shall be established and validated before production encryption key retirement or destruction is authorised.

### 13.23 Final Encryption Key Retirement Principle

Encryption key rotation, removal from active configuration, secure archival retention and permanent encryption key destruction represent distinct encryption key lifecycle activities.

Successful rotation and independent primary-key verification establish evidence concerning the encrypted payloads examined within the applicable live database verification scope.

They do not independently establish the absence of historical encryption key dependencies.

Previous encryption keys shall remain securely recoverable for as long as legitimate active, historical, recovery or retention dependencies exist.

Permanent encryption key destruction shall occur only after all applicable dependencies, recovery obligations, retention requirements and authorisation requirements have been satisfied.

The objective of encryption key retirement is to reduce unnecessary exposure to previous encryption key material without compromising legitimate access to encrypted information or approved recovery capabilities.

## 14. Operational Audit Evidence and Sign-Off

Encryption key rotation must be conducted as an auditable and controlled operational change.

The operational record must establish the activities performed, the responsible authorities, the applicable security controls, the observed outcomes and the decisions made throughout the encryption key lifecycle.

Audit evidence must support accountability without unnecessarily exposing encryption key material or sensitive application data.

### 14.1 Audit Objectives

The objectives of operational audit evidence are to:

- Establish accountability for encryption key management activities.
- Demonstrate compliance with approved operational procedures.
- Establish traceability between operational authorisations and executed activities.
- Record configuration transition and adoption outcomes.
- Record rotation and independent verification outcomes.
- Document failures, interruptions and recovery activities.
- Establish historical encryption key dependency decisions.
- Support independent operational review.
- Support security incident investigation where applicable.
- Establish evidence of authorised key retirement and destruction.

### 14.2 Operational Change Reference

Each authorised encryption key rotation procedure must be associated with an approved operational change reference.

The change reference should identify:

- The purpose of the rotation.
- The affected environment.
- The affected application and database.
- The intended application version.
- The responsible operational authorities.
- The proposed execution period.
- The applicable operational prerequisites.
- The intended encryption key transition.
- The required acceptance criteria.
- The applicable recovery strategy.

The operational change reference must remain associated with subsequent rotation, verification, recovery and retirement evidence.

### 14.3 Encryption Key Identification

Operational evidence must identify encryption keys using approved non-secret references.

Such references may include:

- Secret management identifiers.
- Approved secret version identifiers.
- Internal encryption key inventory references.
- Other authorised non-secret key identifiers.

Actual Fernet encryption key values must not be included in operational documentation.

The symbolic key identifiers used throughout this runbook are illustrative and do not replace an approved production encryption key inventory.

### 14.4 Sensitive Information Exclusion

Operational audit evidence must not contain:

- Actual primary encryption key values.
- Actual previous encryption key values.
- Complete environment configuration dumps containing secrets.
- Encrypted email outbox payload contents.
- Decrypted email outbox payload contents.
- Password reset tokens.
- Email verification tokens.
- Application credentials.
- Database credentials.
- Secret management authentication credentials.
- Other unnecessary sensitive application information.

Failed record identifiers may be retained where operationally necessary and appropriately authorised.

Diagnostic information must be assessed before inclusion in operational records.

The existence of controlled command error messages does not eliminate the requirement to protect diagnostic output.

### 14.5 Pre-Rotation Evidence

Before database-mutating rotation is authorised, the operational record must establish:

- The approved change reference.
- The target environment and database identity.
- The approved application version.
- The applicable operational prerequisites.
- The responsible operator and key custodian.
- The intended primary and previous key identities.
- Secure key provisioning confirmation.
- Configuration transition confirmation.
- Application configuration adoption confirmation.
- Writer coordination safeguards.
- Backup and recovery readiness.
- Dry-run execution results.
- Resolution of unexpected dry-run results.
- Explicit rotation execution authorisation.

### 14.6 Rotation Execution Evidence

The rotation execution record must include:

- The execution start and completion times.
- The responsible operator.
- The approved command arguments.
- The selected batch size.
- The selected failure handling mode.
- The reported successfully rotated count, where available.
- The reported failure count, where applicable.
- Permitted failure identifiers.
- The command exit status.
- Any unexpected operational exception.
- Any execution interruption.
- Confirmation of applicable operational safeguards.
- The resulting rotation execution decision.

A success-formatted rotation summary must not be recorded as successful command completion without assessment of the final exit status and failure output.

### 14.7 Independent Verification Evidence

The independent verification record must include:

- The associated rotation execution reference.
- The target environment and database.
- The intended primary encryption key identity.
- The application version.
- The verification execution start and completion times.
- The responsible operator.
- The command arguments.
- The examined-record count.
- The verified-record count.
- The failed-record count.
- Permitted failed record identifiers.
- The omitted failure count, where applicable.
- The command exit status.
- Confirmation of the controlled verification scope.
- The independent verification acceptance decision.

The independent verification record must distinguish between successful command execution and authorised operational acceptance.

### 14.8 Failure and Recovery Evidence

Where failures or interruptions occur, the operational record must establish:

- The affected operational stage.
- The observed failure.
- The failure classification.
- The known or assessed database mutation state.
- The identified or suspected underlying cause.
- The selected recovery strategy.
- The rationale for the recovery decision.
- The required recovery authorisations.
- Corrective actions undertaken.
- Rotation or verification re-execution outcomes.
- Remaining risks and limitations.
- The independent recovery acceptance decision.

Incomplete command output must not be treated as definitive evidence of the resulting database state.

### 14.9 Backup and Historical Dependency Evidence

The operational record must establish:

- The applicable backup and recovery references.
- Backup creation and validation status.
- Relevant historical dataset dependencies.
- Required historical encryption key identities.
- Applicable retention requirements.
- Historical key recovery validation status.
- Restoration validation status, where applicable.
- Unresolved dependency assessments.
- The resulting historical key retention decision.

Successful live database verification must not be substituted for historical dependency evidence.

### 14.10 Previous-Key Retirement Evidence

Previous-key retirement evidence must distinguish between:

- Discontinuation of new encryption operations using the previous key.
- Removal from active fallback configuration.
- Secure archival retention.
- Eligibility for permanent destruction.
- Authorised destruction.
- Confirmed destruction completion.

Each applicable retirement stage must have an associated authorisation and operational outcome.

Permanent destruction evidence must identify the approved non-secret key reference and the applicable destruction confirmation mechanism.

### 14.11 Operational Evidence Protection

Operational evidence must be protected against unauthorised access, modification and deletion.

The applicable evidence management mechanism must provide appropriate:

- Access controls.
- Confidentiality protections.
- Integrity protections.
- Retention controls.
- Availability safeguards.
- Accountability mechanisms.
- Review and retrieval capabilities.

Operational evidence must be retained according to applicable organisational, legal, regulatory and contractual requirements.

The current application does not independently implement a dedicated encryption key rotation audit evidence repository.

### 14.12 Command Exit Status Assessment

The responsible operator must capture and assess the final management command exit status.

A successful exit status must be interpreted together with the command output and applicable operational acceptance criteria.

An unsuccessful exit status must prevent automatic progression to the next acceptance stage.

For PowerShell-based execution, the exit status of the preceding native command may be inspected using:

```powershell
$LASTEXITCODE
```

For example, an authorised operator may execute the verification command and immediately capture its exit status:

```powershell
python manage.py verify_email_outbox_keys --batch-size 100
$verificationExitCode = $LASTEXITCODE
```

These commands are illustrative operational instructions.

The exit status must be captured before another native command overwrites it.

The intended production execution environment must establish its own approved command execution and evidence collection procedure.

### 14.13 Independent Review Requirements

Independent review must assess whether the available operational evidence supports the proposed acceptance decision.

The reviewer must consider:

- Compliance with approved operational prerequisites.
- Correct identification of the target environment.
- Correct identification of the intended primary encryption key.
- Configuration transition and adoption evidence.
- Writer coordination safeguards.
- Rotation command outcomes.
- Independent verification outcomes.
- Unexpected results and recovery activities.
- Backup and historical dependency assessments.
- Remaining implementation limitations.
- Applicable retirement restrictions.

Independent review must not rely solely on an operator's assertion that rotation completed successfully.

### 14.14 Operational Sign-Off Stages

The following operational decisions require distinct authorisation:

| Sign-off stage | Required decision |
|---|---|
| Pre-rotation readiness | Authorise progression to the approved rotation procedure. |
| Rotation execution | Accept the management command execution outcome. |
| Independent verification | Accept the cryptographic verification outcome. |
| Operational recovery | Accept corrective or recovery activities, where applicable. |
| Application resumption | Authorise normal application operations following applicable safeguards. |
| Active key removal | Authorise removal of an identified previous key from active configuration. |
| Permanent key destruction | Authorise irreversible destruction of identified key material. |

These stages must not be automatically combined into a single undifferentiated approval.

### 14.15 Operational Sign-Off Record

The operational sign-off record should contain the following fields:

| Field | Recorded value |
|---|---|
| Change reference | To be completed. |
| Target environment | To be completed. |
| Database reference | To be completed. |
| Application version | To be completed. |
| Intended primary key reference | To be completed. |
| Responsible operator | To be completed. |
| Key custodian | To be completed. |
| Independent reviewer | To be completed. |
| Operational authority | To be completed. |
| Rotation execution outcome | To be completed. |
| Independent verification outcome | To be completed. |
| Recovery outcome | To be completed, where applicable. |
| Outstanding limitations | To be completed. |
| Authorised operational stage | To be completed. |
| Acceptance decision | To be completed. |
| Acceptance date and time | To be completed. |
| Additional conditions | To be completed. |

This template does not constitute completed operational evidence or actual production authorisation.

### 14.16 Operational Acceptance Decisions

An operational acceptance decision may be classified as:

- Accepted.
- Rejected.
- Deferred pending additional evidence.
- Restricted to an explicitly authorised temporary recovery state.

Any conditional or restricted acceptance must clearly identify its scope, limitations and outstanding requirements.

A temporary recovery acceptance must not be represented as successful completion of the intended encryption key rotation.

An acceptance decision must not override unresolved mandatory security or recovery prerequisites.

### 14.17 Operational Change Closure

An encryption key rotation change may be closed only when its approved operational objectives have been achieved or an alternative outcome has been formally authorised.

Change closure must establish:

- The final application and database state.
- The final rotation and verification outcomes.
- Any applicable recovery outcomes.
- The resulting application configuration.
- Outstanding historical key dependencies.
- Continuing encryption key retention requirements.
- Remaining operational limitations.
- Completed audit evidence.
- Required independent acceptance.

Closure of the rotation change does not automatically authorise permanent destruction of previous encryption keys.

Historical retention and retirement activities may remain separately open.

### 14.18 Current Audit and Sign-Off Limitations

The current implementation does not independently provide:

- Automated operational change management.
- Automated operator identity verification.
- Automated separation of operational responsibilities.
- Automated operational evidence collection.
- Automated evidence retention.
- Automated independent review.
- Automated operational acceptance decisions.
- Automated key retirement authorisation.
- Automated destruction authorisation.

The procedures described in this section establish proposed operational governance requirements.

The actual operational authorities, evidence storage mechanisms and approval workflows must be established before production rotation is authorised.

## 15. Known Limitations and Outstanding Improvements

The current encryption key rotation implementation provides application-level mechanisms for encrypted payload rotation and independent primary-key verification.

These mechanisms establish important technical capabilities but do not independently provide a complete production encryption key lifecycle management system.

This section records known implementation limitations, deferred maintenance findings and outstanding operational validation requirements.

### 15.1 Implemented Technical Capabilities

The current implementation provides:

- Fernet-based encrypted email outbox payload storage.
- MultiFernet configuration using a primary key and retained previous keys.
- Encryption configuration validation.
- Encrypted payload rotation using the configured primary key.
- Non-mutating rotation dry-run execution.
- Bounded keyset pagination.
- Individual record transaction processing.
- Record-level locking requests during rotation.
- Detection and preservation of payloads already encrypted using the primary key.
- Default continuation following individual `InvalidToken` failures.
- Optional fail-fast rotation execution.
- Bounded failure reporting.
- Independent primary-only cryptographic verification.
- Read-only verification of non-empty payloads.
- Verification independent of decrypted JSON deserialisation.
- Controlled rotation re-execution behaviour.

These capabilities have supporting implementation and automated test evidence.

They must not be interpreted as complete production deployment assurance.

### 15.2 Rotation and Verification Limitations

The implemented management commands do not independently provide:

- Database-wide rotation atomicity.
- Database-wide snapshot consistency.
- Application-wide writer coordination.
- Prevention of subsequent deprecated-key writes.
- Intended encryption key identity verification.
- Persistent rotation or verification progress checkpoints.
- Complete failed-record identifier reporting beyond the configured reporting limits.
- Application-level validation of decrypted payload contents.
- Automatic repair of malformed encrypted payloads.
- Automatic configuration rollback.
- Automatic historical dependency assessment.
- Automatic encryption key retirement.

These limitations must be addressed through the applicable operational procedures and future implementation requirements.

### 15.3 Application Integration Status

At the time of preparing this runbook, the transactional email outbox model, payload codec and encryption key management commands have been implemented.

The application-level email outbox producers and email outbox processing workers have not yet been integrated.

Existing email delivery functionality must not be assumed to use the transactional email outbox solely because the email outbox application and database model exist.

The following requirements must be revisited following producer and worker integration:

- Identification of all relevant payload writers.
- Identification of all relevant payload readers.
- Configuration adoption across application processes.
- Worker suspension and resumption.
- Concurrent payload mutation safeguards.
- Processing lease and ownership behaviour.
- External email delivery side-effect reconciliation.
- Restoration-related duplicate delivery prevention.
- Application-level recovery validation.

Production rotation readiness cannot be established before the relevant integration requirements have been implemented and validated.

### 15.4 Production Infrastructure Status

The intended production infrastructure requires separate assessment and validation.

Outstanding infrastructure considerations include:

- Production secret storage.
- Secure encryption key provisioning.
- Secure configuration distribution.
- Database locking behaviour.
- Backup creation and restoration.
- Historical encryption key recovery.
- Operational evidence storage.
- Access control mechanisms.
- Operational authorisation workflows.
- Key retirement and destruction mechanisms.

The existence of application-level encryption utilities does not establish that these production infrastructure capabilities are available.

### 15.5 Outstanding Improvement Register

The following register consolidates the maintenance findings and operational requirements identified during preparation of this runbook.

The reference identifiers are local documentation tracking references.

They do not represent confirmed repository issue numbers or completed implementation work.

| Reference | Outstanding improvement | Classification | Status |
|---|---|---|---|
| KR-001 | Establish secure production key provisioning that does not rely on unrestricted plaintext terminal output. | Operational security | Open |
| KR-002 | Correct the outdated encryption configuration setting reference in the encryption key generation docstring. | Documentation maintenance | Resolved |
| KR-003 | Establish and validate production secret management infrastructure. | Infrastructure | Open |
| KR-004 | Validate secure encryption configuration distribution and adoption. | Operational security | Open |
| KR-005 | Remove redundant email outbox encryption configuration assignments from Django settings. | Configuration maintenance | Resolved |
| KR-006 | Establish application-wide writer coordination following producer and worker integration. | Application integration | Open |
| KR-007 | Validate concurrency safeguards and controlled verification scope against the intended deployment database. | Operational validation | Open |
| KR-008 | Validate encryption configuration transition and rollback procedures. | Operational validation | Open |
| KR-009 | Correct the misleading comment describing the return type of `_get_fernet()` in the payload codec. | Documentation maintenance | Resolved |
| KR-010 | Validate operational failure handling and recovery procedures. | Operational validation | Open |
| KR-011 | Validate database restoration and external side-effect reconciliation following email outbox worker integration. | Application recovery | Open |
| KR-012 | Establish and validate production database backup and restoration procedures. | Infrastructure recovery | Open |
| KR-013 | Establish historical encryption key dependency tracking. | Key lifecycle management | Open |
| KR-014 | Establish secure archival encryption key retention and recovery procedures. | Key lifecycle management | Open |
| KR-015 | Establish and validate previous-key retirement and permanent destruction procedures. | Key lifecycle management | Open |

### 15.6 KR-001 — Secure Production Key Provisioning

The existing standalone key generation script, `create_email_outbox_key.py`, generates a Fernet encryption key and displays the generated key through standard output.

The script provides a key generation capability but must not be treated as an approved production secret provisioning mechanism without further assessment.

Production provisioning must establish appropriate controls for key generation, storage, access and distribution.

The selected provisioning mechanism must avoid unnecessary exposure of actual encryption key material.

### 15.7 KR-002 — Outdated Encryption Configuration Docstring

**Status: Resolved**

The outdated `EMAIL_OUTBOX_ENCRYPTION_KEY` configuration references in the `Encryption.generate_key()` docstring have been replaced with the canonical `EMAIL_OUTBOX_FERNET_KEY` setting.

All four outdated references have been corrected.

The change affects source-code documentation only and does not modify the encryption key generation mechanism.

Validation completed successfully through source-code review, the full 219-test regression suite and the Django system check.

### 15.8 KR-003 — Production Secret Management

The intended production secret management infrastructure must be selected and validated.

The implementation must establish appropriate controls for:

- Primary encryption key storage.
- Previous encryption key storage.
- Secret access authorisation.
- Secret version tracking.
- Historical key recovery.
- Secret retention.
- Secret disposal.
- Auditability.

The application-level encryption utilities do not independently provide these infrastructure capabilities.

### 15.9 KR-004 — Secure Configuration Distribution

The intended encryption configuration distribution mechanism must be validated across relevant application processes.

The validation must establish:

- Secure secret distribution.
- Correct environment targeting.
- Intended key identity.
- Configuration adoption.
- Prevention of uncontrolled mixed configuration states.
- Controlled recovery from configuration distribution failures.

The rotation and verification management commands do not independently validate configuration adoption across other application processes.

### 15.10 KR-005 — Redundant Configuration Assignments

**Status: Resolved**

The redundant email outbox encryption configuration assignments in `src/settings.py` have been removed.

The cleanup removed the duplicate primary-key assignment and both unused intermediate `old_keys` assignments.

The canonical primary-key configuration and the effective `parse_old_fernet_keys()` parsing mechanism have been preserved.

Validation confirmed that no references to the removed `old_keys` variable remain within `src/settings.py`.

The full 219-test regression suite and Django system check completed successfully.

### 15.11 KR-006 — Application-Wide Writer Coordination

The operational rotation procedure requires identification and coordination of all relevant encrypted payload writers.

At the time of preparing this runbook, the application-level email outbox producers and processing workers have not yet been integrated.

Writer coordination requirements must be revisited after integration.

The resulting implementation and operational procedure must establish reliable prevention of uncontrolled deprecated-key writes during rotation and verification.

### 15.12 KR-007 — Concurrency and Verification Scope

The rotation command requests record-level locking and uses individual record transactions.

The independent verification command uses bounded keyset pagination without establishing a database-wide snapshot.

These mechanisms do not independently establish application-wide concurrency safety.

The intended production database and application architecture must be assessed to validate:

- Record-level locking behaviour.
- Concurrent rotation behaviour.
- Concurrent payload mutation behaviour.
- Writer coordination safeguards.
- Verification scope control.
- Operational acceptance assumptions.

### 15.13 KR-008 — Configuration Transition and Rollback

The proposed encryption configuration transition and rollback procedures require deployment-level validation.

The validation must establish that relevant application processes can safely adopt the intended configuration while preserving access to required encrypted payloads.

Configuration rollback must account for payloads already encrypted using the replacement primary key.

Rollback procedures must not remove access to encryption keys required by the resulting database state.

### 15.14 KR-009 — Misleading MultiFernet Return-Type Comment

**Status: Resolved**

The misleading inline comment describing `_get_fernet()` as returning an `Encryption` instance has been corrected.

The revised comment accurately describes application payload validation before serialisation to bytes for MultiFernet encryption.

The payload validation and cryptographic implementation remain unchanged.

The full 219-test regression suite and Django system check completed successfully.

### 15.15 KR-010 — Operational Failure Recovery Validation

The failure handling and recovery procedures defined in Section 11 require controlled operational validation.

The validation should assess:

- Missing encryption key configuration.
- Invalid encryption key configuration.
- Unavailable historical keys.
- Individual cryptographic failures.
- Partial rotation.
- Interrupted rotation.
- Database and infrastructure failures.
- Independent verification failures.
- Controlled re-execution.
- Configuration rollback.
- Recovery acceptance.

Application-level automated tests provide supporting evidence for relevant command behaviour.

They do not independently establish the effectiveness of the complete operational recovery procedure.

### 15.16 KR-011 — Restoration and External Side-Effect Reconciliation

Database restoration may reintroduce historical email outbox records whose corresponding external email delivery operations have already occurred.

The future integrated application must establish appropriate restoration-related reconciliation and duplicate delivery safeguards.

These requirements must be revisited following implementation of email outbox producers and workers.

The existence of relevant model fields does not independently establish that restoration-related duplicate delivery prevention has been implemented.

### 15.17 KR-012 — Production Backup and Restoration

The intended production database backup and restoration mechanisms must be established and validated.

The validation must assess:

- Backup consistency.
- Backup integrity.
- Backup security.
- Recovery point selection.
- Restoration effectiveness.
- Required encryption key availability.
- Applicable recovery time requirements.
- Applicable recovery point requirements.
- Impact on unrelated application data.

Successful database backup creation must not be treated as sufficient recovery assurance.

### 15.18 KR-013 — Historical Encryption Key Dependency Tracking

A historical encryption key dependency tracking mechanism must be established.

The mechanism must associate relevant retained historical datasets with their known or potentially required encryption key identities.

Unknown dependencies must remain explicitly documented.

The dependency tracking mechanism must support evidence-based previous-key retirement decisions.

### 15.19 KR-014 — Archived Key Retention and Recovery

A secure archival encryption key retention mechanism must be established.

The mechanism must provide controlled access to historical encryption keys required for authorised recovery.

The applicable recovery procedures must be validated.

Archived key retention must be coordinated with historical dataset retention and applicable organisational requirements.

### 15.20 KR-015 — Key Retirement and Destruction

The previous-key retirement and permanent destruction procedures defined in Section 13 require implementation-specific operational validation.

The validation must establish:

- Active dependency assessment.
- Historical dependency assessment.
- Authorised active configuration removal.
- Secure archival retention.
- Destruction eligibility assessment.
- Permanent destruction authorisation.
- Destruction completion confirmation.
- Audit evidence requirements.

The actual destruction mechanism must be assessed against the selected secret management infrastructure.

### 15.21 Maintenance and Operational Requirement Separation

The following source-code documentation and configuration maintenance findings have been resolved:

- KR-002 — Outdated encryption configuration docstring.
- KR-005 — Redundant encryption configuration assignments.
- KR-009 — Misleading MultiFernet return-type comment.

All three corrections have been reviewed and validated through the full 219-test application regression suite and Django system check.

The remaining 12 infrastructure, application integration, security and operational validation requirements remain open.

Resolution of these maintenance findings does not independently establish production rotation readiness.

### 15.22 Improvement Register Maintenance

The outstanding improvement register must be maintained as implementation and operational capabilities evolve.

Each outstanding requirement should eventually have:

- An assigned responsible authority.
- An agreed implementation or validation scope.
- Applicable acceptance criteria.
- Supporting evidence.
- A recorded completion status.
- Independent review where required.

An improvement must not be marked complete solely because its proposed procedure has been documented.

The current register records requirements identified during runbook preparation and does not establish that implementation work has been scheduled.

### 15.23 Relationship to Production Readiness

The outstanding requirements identified in this section must be assessed against the production readiness gates defined in Section 16.

The resolution of the three maintenance findings does not remove the outstanding operational security, infrastructure and application integration requirements.

Mandatory infrastructure, application integration, recovery and security requirements must be satisfied before production rotation is authorised.

Completion of the operational runbook documentation milestone does not independently establish completion of the wider transactional email outbox implementation phase.

### 15.24 Isolated Key Rotation Lifecycle Rehearsal Evidence

An isolated application-level encryption key rotation rehearsal has been implemented in:

`email_outbox/tests/test_key_rotation_lifecycle.py`

The rehearsal uses Django's `TransactionTestCase`, temporary encryption configuration overrides, disposable Fernet encryption keys and synthetic email outbox records.

The following integration scenarios have been executed successfully:

| Test scenario | Result |
|---|---|
| Successful key rotation lifecycle | Passed |
| Partial rotation and forward recovery | Passed |
| Historical encryption key dependency and recovery | Passed |

The rehearsal provides supporting application-level evidence for:

- Transitional encryption configuration.
- Non-mutating dry-run execution.
- Rotation of payloads encrypted using retained previous keys.
- Preservation of already-rotated encrypted payloads.
- Independent primary-key verification.
- Controlled rotation re-execution.
- Preservation of committed progress following fail-fast termination.
- Forward recovery following restoration of a missing historical encryption key.
- Simulated removal of previous keys from active configuration.
- Retention of historical ciphertext dependencies.
- Temporary historical key access and subsequent withdrawal.

The validation results were:

- Targeted lifecycle integration suite: 3 tests passed in 2.821 seconds.
- Full application regression suite: 222 tests passed in 30.614 seconds.
- Django system check: no issues identified.

The historical recovery scenario uses an in-memory representation of historical ciphertext. It does not perform actual database backup restoration or infrastructure-level secret recovery.

The rehearsal does not establish production database concurrency guarantees, application-wide writer coordination, deployment configuration adoption, infrastructure recovery readiness or permanent key destruction readiness.

The outstanding operational requirements identified in the improvement register remain open.

No actual operational encryption keys were retired or destroyed during the rehearsal.

Successful completion of this application-level rehearsal does not constitute authorisation to execute production encryption key rotation.

## 16. Production Rotation Readiness Checklist

Production encryption key rotation must be authorised only after the applicable technical, infrastructure, application integration, operational recovery and governance requirements have been satisfied.

This checklist establishes the minimum readiness assessment required by the proposed operational procedure.

The checklist is an operational assessment template.

Unchecked items do not represent completed validation.

### 16.1 Implementation Assurance

- [ ] The approved application version has been identified.
- [ ] The encryption utility implementation has been reviewed.
- [ ] The email outbox payload codec implementation has been reviewed.
- [ ] The rotation management command implementation has been reviewed.
- [ ] The independent verification management command implementation has been reviewed.
- [ ] Relevant encryption utility tests have completed successfully against the approved application version.
- [ ] Relevant payload codec tests have completed successfully.
- [ ] Relevant configuration parser tests have completed successfully.
- [ ] Relevant rotation management command tests have completed successfully.
- [ ] Relevant verification management command tests have completed successfully.
- [ ] The applicable full application test suite has completed successfully.
- [ ] Identified implementation limitations have been assessed.
- [ ] Required maintenance findings have been resolved or formally assessed.

### 16.2 Production Infrastructure Readiness

- [ ] The intended production environment has been identified.
- [ ] The intended production database has been identified.
- [ ] Production database transaction behaviour has been validated.
- [ ] Production database locking behaviour has been validated.
- [ ] Database connectivity and operational capacity have been assessed.
- [ ] Appropriate secret management infrastructure is available.
- [ ] Secure key provisioning mechanisms have been validated.
- [ ] Secure configuration distribution mechanisms have been validated.
- [ ] Appropriate operational monitoring is available.
- [ ] Required operational access controls have been established.

### 16.3 Encryption Key Management Readiness

- [ ] The current primary encryption key identity has been established.
- [ ] The replacement primary encryption key has been securely generated.
- [ ] The replacement key identity has been established.
- [ ] The replacement key is distinct from the keys it is intended to replace.
- [ ] The replacement key has been securely stored.
- [ ] The former primary key remains securely available.
- [ ] All required historical keys remain securely available.
- [ ] The approved key inventory is accurate.
- [ ] Key recovery procedures have been validated.
- [ ] Encryption key access restrictions have been established.
- [ ] No unresolved key compromise concern prevents routine rotation.

### 16.4 Application Integration Readiness

- [ ] Relevant email outbox producers have been implemented and validated.
- [ ] Relevant email outbox processing workers have been implemented and validated.
- [ ] All relevant encrypted payload writers have been identified.
- [ ] All relevant encrypted payload readers have been identified.
- [ ] Relevant application processes have been inventoried.
- [ ] Configuration adoption requirements have been established.
- [ ] Writer suspension or coordination mechanisms have been validated.
- [ ] Worker suspension and resumption procedures have been validated.
- [ ] Concurrent payload mutation safeguards have been validated.
- [ ] Prevention of uncontrolled deprecated-key writes has been validated.
- [ ] Relevant application functionality has been assessed.

### 16.5 Backup and Recovery Readiness

- [ ] The approved backup or recovery mechanism is available.
- [ ] The required pre-rotation recovery point has been established.
- [ ] Backup integrity has been assessed.
- [ ] Backup restoration has been validated.
- [ ] Required backup encryption keys remain available.
- [ ] Required application encryption keys remain available.
- [ ] Historical encryption key recovery has been validated.
- [ ] Applicable recovery time requirements have been established.
- [ ] Applicable recovery point requirements have been established.
- [ ] Partial rotation recovery has been validated.
- [ ] Interrupted rotation recovery has been validated.
- [ ] Configuration rollback has been validated.
- [ ] Database restoration impacts have been assessed.
- [ ] External email delivery side-effect reconciliation has been validated.
- [ ] Restoration-related duplicate delivery safeguards have been validated.

### 16.6 Operational Governance Readiness

- [ ] The approved operational change reference exists.
- [ ] The responsible operator has been identified.
- [ ] The responsible key custodian has been identified.
- [ ] The responsible application and infrastructure authorities have been identified.
- [ ] The independent reviewer has been identified.
- [ ] The operational approval authority has been identified.
- [ ] Applicable separation of responsibilities has been established.
- [ ] The operational execution period has been approved.
- [ ] The approved failure handling strategy has been established.
- [ ] Operational stop conditions have been established.
- [ ] Security incident escalation procedures are available.
- [ ] Operational evidence collection requirements have been established.
- [ ] Sensitive information exclusion requirements have been established.

### 16.7 Configuration Transition Readiness

- [ ] The intended replacement primary key has been identified.
- [ ] The approved transitional fallback key configuration has been established.
- [ ] The complete transitional encryption configuration has been validated.
- [ ] Required historical keys remain available.
- [ ] Relevant application processes have adopted the intended configuration or remain appropriately suspended.
- [ ] Compatibility of affected payload readers has been established.
- [ ] Prevention of uncontrolled deprecated-key writes has been established.
- [ ] Configuration transition evidence has been recorded.
- [ ] Configuration transition acceptance has been authorised.

### 16.8 Pre-Rotation Dry-Run Acceptance

- [ ] The target environment and database have been reconfirmed.
- [ ] The approved dry-run command arguments have been reviewed.
- [ ] Dry-run execution has completed successfully.
- [ ] The eligible-record count has been recorded.
- [ ] The eligible-record count has been assessed against operational expectations.
- [ ] Unexpected empty dataset results have been investigated.
- [ ] Unexpected record counts have been assessed.
- [ ] The command exit status has been recorded.
- [ ] Writer coordination safeguards remain effective.
- [ ] Required recovery capabilities remain available.
- [ ] Database-mutating rotation has been explicitly authorised.

### 16.9 Rotation Execution Acceptance

- [ ] The intended primary encryption key has been reconfirmed.
- [ ] Required previous encryption keys remain available.
- [ ] The approved rotation command arguments have been used.
- [ ] The selected failure handling mode has been recorded.
- [ ] Rotation execution has completed.
- [ ] The successfully rotated count has been recorded, where reported.
- [ ] No unresolved `InvalidToken` failures remain.
- [ ] No unresolved operational exceptions remain.
- [ ] The command exit status indicates successful completion.
- [ ] Any interruption or partial rotation has been appropriately recovered.
- [ ] Writer coordination safeguards remained effective.
- [ ] Rotation execution evidence has been completed.
- [ ] Progression to independent verification has been authorised.

### 16.10 Independent Verification Acceptance

- [ ] The intended replacement primary encryption key has been reconfirmed.
- [ ] The target environment and database have been reconfirmed.
- [ ] The verification scope has been appropriately controlled.
- [ ] The approved verification command arguments have been used.
- [ ] Independent primary-key verification has completed successfully.
- [ ] The examined-record count has been recorded.
- [ ] The verified-record count has been recorded.
- [ ] The failed-record count is zero.
- [ ] The examined-record count equals the verified-record count.
- [ ] The examined-record count has been assessed against operational expectations.
- [ ] Unexpected empty verification results have been investigated.
- [ ] The command exit status indicates successful completion.
- [ ] Required previous encryption keys remain securely available.
- [ ] Independent verification evidence has been completed.
- [ ] Independent review has been completed.
- [ ] The rotation outcome has been operationally accepted.

### 16.11 Application Resumption Acceptance

- [ ] The required rotation and verification acceptance criteria have been satisfied.
- [ ] The resulting application configuration has been validated.
- [ ] Relevant application processes have adopted the intended configuration.
- [ ] Required encryption keys remain available.
- [ ] Relevant application functionality has been assessed.
- [ ] Worker processing state has been assessed.
- [ ] Applicable recovery requirements have been satisfied.
- [ ] No unresolved condition prevents safe application resumption.
- [ ] Application resumption has been explicitly authorised.
- [ ] Post-resumption monitoring requirements have been established.

### 16.12 Historical Dependency Readiness

- [ ] Relevant historical datasets have been identified.
- [ ] Known historical encryption key dependencies have been documented.
- [ ] Unknown dependencies have been assessed.
- [ ] Applicable backup retention requirements have been established.
- [ ] Applicable encryption key retention requirements have been established.
- [ ] Historical recovery obligations have been assessed.
- [ ] Required archived encryption keys remain securely recoverable.
- [ ] The historical dependency register has been updated.
- [ ] Independent dependency assessment has been completed.

### 16.13 Active Previous-Key Removal Readiness

- [ ] The candidate previous key identity has been established.
- [ ] Live database rotation acceptance has been completed.
- [ ] Independent primary-key verification has been accepted.
- [ ] Relevant active key dependencies have been resolved.
- [ ] Required historical key material remains securely recoverable.
- [ ] The proposed fallback configuration change has been reviewed.
- [ ] Configuration adoption safeguards are available.
- [ ] Active configuration removal has been separately authorised.
- [ ] The resulting configuration has been validated following removal.
- [ ] Required post-removal verification has completed successfully.
- [ ] Applicable application functionality has been assessed.
- [ ] Active configuration removal evidence has been completed.
- [ ] Independent removal acceptance has been authorised.

### 16.14 Permanent Key Destruction Readiness

- [ ] The candidate key identity has been positively established.
- [ ] The key is no longer required for new encryption operations.
- [ ] Active encryption key dependencies have been resolved.
- [ ] Historical encryption key dependencies have been resolved.
- [ ] Applicable recovery obligations have been satisfied.
- [ ] Applicable retention requirements have been satisfied.
- [ ] Other application and infrastructure dependencies have been assessed.
- [ ] Applicable legal and regulatory requirements have been assessed.
- [ ] No applicable retention hold prevents destruction.
- [ ] The consequences of irreversible key loss have been assessed.
- [ ] The approved destruction mechanism has been validated.
- [ ] Independent destruction review has been completed.
- [ ] Permanent destruction has been explicitly authorised.
- [ ] Destruction completion has been established.
- [ ] The encryption key inventory has been updated.
- [ ] The historical dependency register has been updated.
- [ ] Permanent destruction evidence has been completed.
- [ ] Independent destruction acceptance has been authorised.

### 16.15 Final Operational Change Closure

- [ ] The final application and database state has been established.
- [ ] Required rotation and verification acceptance has been completed.
- [ ] Applicable recovery activities have been accepted.
- [ ] Application resumption has been authorised, where applicable.
- [ ] Continuing historical encryption key dependencies have been documented.
- [ ] Remaining key retention requirements have been documented.
- [ ] Outstanding implementation limitations have been recorded.
- [ ] Operational evidence has been completed.
- [ ] Independent review has been completed.
- [ ] The final operational change decision has been recorded.
- [ ] Operational change closure has been authorised.

### 16.16 Readiness Gate Enforcement

The readiness checklist establishes separate operational acceptance gates throughout the encryption key rotation lifecycle.

Checklist items shall be assessed against the operational stage to which they apply.

The following requirements apply:

- Mandatory prerequisites shall be satisfied before progression to the corresponding operational stage.
- Outstanding mandatory prerequisites shall prevent authorisation of the affected operational activity.
- Checklist items shall not be marked as completed without supporting evidence.
- Activities belonging to subsequent operational stages shall not be prematurely marked as completed.
- Items considered not applicable shall have a documented justification and appropriate approval.
- Successful completion of one operational stage shall not automatically authorise subsequent operational stages.
- Unresolved security, recovery or operational concerns shall prevent progression where they affect the safety of the proposed activity.

The checklist supports operational decision-making but does not replace independent review, documented authorisation or environment-specific validation.

### 16.17 Current Production Rotation Readiness

At the current implementation stage, the email outbox encryption key rotation capability includes:

- Encryption configuration validation.
- Multiple-key decryption support.
- Controlled encrypted payload rotation.
- Dry-run eligibility assessment.
- Per-record transactional rotation.
- Independent primary-key verification.
- Bounded failure diagnostics.
- Automated implementation tests.
- Operational rotation and recovery documentation.

However, production rotation readiness has not yet been established.

Outstanding requirements include:

- Completion and validation of email outbox producer integration.
- Completion and validation of email outbox processing worker integration.
- Validation of production infrastructure and secret management arrangements.
- Validation of writer coordination and concurrency safeguards.
- Validation of configuration transition and rollback procedures.
- Validation of production backup and recovery capabilities.
- Establishment of historical encryption key dependency management.
- Establishment of operational governance and authorisation arrangements.
- Environment-specific operational rehearsal and acceptance.

The existence of implemented management commands, successful automated tests and an operational runbook does not independently establish production rotation readiness.

Production encryption key rotation shall remain unauthorised until the applicable readiness requirements have been satisfied and formally accepted.

### 16.18 Final Operational Safety Statement

Successful encryption key rotation does not independently establish successful primary-key verification.

Successful primary-key verification does not independently establish production operational readiness.

Successful verification of the current live database does not independently establish that previous encryption keys are no longer required.

Encryption key rotation, independent verification, application resumption, active previous-key removal and permanent key destruction are distinct operational activities requiring appropriate validation, evidence and authorisation.

Previous encryption keys shall remain securely available for as long as legitimate encryption, decryption, historical recovery or retention dependencies exist.

Permanent encryption key destruction shall not proceed while unresolved dependencies or recovery obligations remain.

This runbook shall be reviewed and validated against the completed application architecture, production infrastructure and approved operational procedures before production execution is authorised.
