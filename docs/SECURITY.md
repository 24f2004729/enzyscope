# EnzyScope — Security & Threat Model

## 1. Threat Model & Security Posture
EnzyScope is designed for local, on-premise execution in research laboratories and academic environments. The application processes potentially confidential biological sequences, proprietary engineered variants, and pre-publication screening datasets.

### Threat Scenarios Evaluated
1. **Malicious / Corrupt Tabular Uploads:**
   - *Risk:* Denial of service via giant files, parser crashes, or memory exhaustion.
   - *Mitigation:* Strict 15 MB file size limit enforced prior to loading; stream inspection; memory-safe parsing.
2. **Path Traversal & Arbitrary File Writes:**
   - *Risk:* Uploaded filenames containing `../` or `..\` attempting to overwrite system files.
   - *Mitigation:* Filename sanitization via `sanitize_filename` using regex whitelist; safe storage under isolated `data/uploads/` and `data/exports/`.
3. **CSV Formula Injection (DDE Execution):**
   - *Risk:* Cell strings starting with `=`, `+`, `-`, `@`, `\t`, or `\r` executing unauthorized spreadsheet commands when exported files are opened in Microsoft Excel or LibreOffice Calc.
   - *Mitigation:* Cell values starting with formula trigger characters are escaped with a leading single quote (`'`).
4. **SQL Injection:**
   - *Risk:* Arbitrary SQL execution through user input in search, filters, or candidate registration.
   - *Mitigation:* All database access utilizes SQLAlchemy ORM parameterized queries; raw string concatenation into SQL statements is prohibited.
5. **Arbitrary Code Execution & Deserialization:**
   - *Risk:* Untrusted pickle or Python serialized objects executing arbitrary commands.
   - *Mitigation:* No `pickle.load` or untrusted serialization mechanisms are employed. All configuration and persistence use pure JSON and Pydantic schemas.
6. **Information Disclosure in Logs:**
   - *Risk:* API keys, passwords, or confidential sequences leaked to terminal logs.
   - *Mitigation:* `RedactingFormatter` scrubs credential patterns (bearer tokens, API keys, passwords).

---

## 2. Deployment Boundaries & Limitations
- **Local Desktop / Server Mode:**
  The current implementation is configured for single-user local workstation or firewalled lab server use.
- **Not Ready for Direct Public Exposure:**
  EnzyScope in its current default deployment does not incorporate an enterprise multi-tenant authentication layer (OAuth2/SSO). It must not be exposed directly to the open internet without an authenticated reverse proxy (e.g., Nginx with TLS and HTTP Basic Auth / OAuth2-proxy).
- **Outbound Network Requests:**
  EnzyScope executes 100% locally. It makes zero unprompted outbound network calls or telemetry transmissions to third-party cloud services.
