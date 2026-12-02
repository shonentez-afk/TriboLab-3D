# P2 — решение по подготовке распространения и подписи (01.12.2026)

## R1 update: exact source archives technically verified

[Actions 46933524099](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46933524099) PASS, [metadata](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46933524099/artifacts/15635071132) independently SHA/CRC checked. All five official crate archives match R1 lock/installed notices; actual linkage, build modifications, recipient access, legal and public redistribution remain OPEN. See [R1 review](P2_R1_SOURCE_RELEASE_REVIEW_RU.md). Earlier plan below historical.

## R1 — независимое уточнение 03.12.2026

[Дополнительная запись P2 R1](P2_R1_SOURCE_RELEASE_REVIEW_RU.md): все 433 notice records подтверждены на точной native diagnostic R1; пять MPL компонентов по-прежнему требуют scope/recipient review. Отдельный metadata-only gate точных registry archives добавлен, CI pending. Не считать наличие источника юридической приёмкой. Старые кандидаты ниже исторические.


Engineering decision, **not legal clearance**. Baseline code `ef8bcd384838685671ae1a1600da157db4b3e722`, [CI](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46600074135), [native diagnostics](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46600074135/artifacts/15463447910), [candidate](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46600074135/artifacts/15464221175). Candidate is unsigned, internal acceptance only. Do not grant public rights, choose a project license, or purchase a signing certificate on behalf of the owner.

## 1. Scope and observed gap
245 indexed package components, 433 installed indexed notice/provenance files, 0 missing texts; actual installed file inventory and lock-graph evidence are separate. The index's source_availability_review_required field contains only selectors (recovered notice). Independently reviewing declared_license against the *same* Cargo.lock revealed **five** MPL-2.0 candidates, not just selectors. This field is not a complete obligations register. Do not treat all as proved linked: cssparser-macros may be build-time; check actual linkage, generated material and shipped scope before excluding. Conservatively review all five. No runtime patch or change to accepted installer bytes in this docs-only pass.

## 2. Exact-version MPL source availability checklist
[Mozilla MPL 2.0 §§3.1–3.4](https://www.mozilla.org/en-US/MPL/2.0/) and [FAQ Q6/Q8/Q10](https://www.mozilla.org/en-US/MPL/2.0/FAQ/): where covered executable code is distributed outside the organization, corresponding covered source must be obtainable under MPL and recipients must be informed. This does not automatically require licensing the entire separate application under MPL. Actual covered files, modifications, notices and recipient access must be checked; legal owner approves scope. The following SHA-256 values were extracted from the downloaded native diagnostics Cargo.lock, not claimed as independently downloaded source bytes:

| Crate | Version | Cargo.lock archive SHA-256 |
|---|---|---|
| cssparser | 0.38.0 | `11119743ad110e8c1bdccd930d7f5c30c99e5fc76a7b63ec9807e84eef0c5f59` |
| cssparser-macros | 0.7.1 | `d045de693cb712d0b22c6a64be5b953f67b3ce00ab5ad3dd5d8b441886ab8e1a` |
| dtoa-short | 0.3.5 | `cd1511a7b6a56299bd043a9c167a6d2bfb37bf84a6dfceaba651168adfb43c87` |
| option-ext | 0.2.0 | `04744f49eae99ab78e0d5c0b603ab218f515ea8cfe5a456d7629ad883a3b6e7d` |
| selectors | 0.41.0 | `8322aebea94a6cc288ff884e8a49bdbceef60206c400c6c46d22e62fc4fd91a6` |

For each row archive URL is https://static.crates.io/crates/NAME/NAME-VERSION.crate. Proposed next engineering gate: fetch exact archives from official distribution, hash before extraction, verify Cargo.toml identity and notices, inspect .cargo_vcs_info.json if present, check local patches/build changes, keep exact source with license/attribution, prepare source manifest and user-facing source-access instructions (durable access for intended recipients; not ephemeral CI-only link). If exclusions from delivered scope, document evidence. Check user-facing installer/package instructions and independently test receipt of source. Use private review storage until release decision. Do not publish archives or assert obligations fulfilled in this pass. Build evidence tooling must distinguish original_notice_collected from complete obligations; extend source_availability_review_required beyond recovered-only entries before public gate, with regression test for MPL declarations independent of text recovery.

## 3. Remaining distribution decisions (owner/legal + engineering)
| Subject | Evidence now | Required closure |
|---|---|---|
| Application IP / license | Git repository and original G1 work, no authorization to choose a license | Owner determines rights, intended audience, EULA/license, trademark/data rights. No public release before documented approval |
| MIT/BSD/Apache/Unicode/dual-license graph | Original notices and package metadata | Choose applicable offered licenses explicitly, preserve copyrights/license/NOTICE; review AND vs OR and patent/NOTICE obligations; map actual binary and shipped source |
| PyInstaller 6.16.0 / Python | Packaged original COPYING, PSF and wheel notices; declared PyInstaller special exception | Review exact [PyInstaller license](https://pyinstaller.org/en/stable/license.html), exception applies to generated programs under its conditions, not every dependency. Inventory native DLL/PYD/wheel vendored libraries, CPython and MS redistributables; exact versions and their own notices/terms |
| Microsoft WebView2 Evergreen | [Microsoft deployment guidance](https://learn.microsoft.com/en-us/microsoft-edge/webview2/concepts/distribution) explicitly describes offline standalone installer; installed CI runtime and driver tested | Record exact **embedded** x64 installer version/bytes/signature and applicable Microsoft terms from [official download](https://developer.microsoft.com/en-us/microsoft-edge/webview2/); shared installed CI runtime version not evidence of embedded version. Approve redistribution terms and test on no-runtime isolated VM; define update policy for offline installations |
| NSIS and plug-ins | Verified pinned nsis_tauri_utils 0.6.1 ZIP + 3 DLL hashes in nsis-plugin.json | Inventory actual NSIS version, compression module and every incorporated plugin, source terms, notices and obligation review. [NSIS upstream license](https://nsis.sourceforge.io/License) distinguishes compression modules; plugin verification alone is not rights review |
| Font embedding | fsType guard, allowed normal/bold and native PDF E2E | Review actual font vendor terms and embed subset scope, no standalone redistribution. [Microsoft font FAQ](https://learn.microsoft.com/en-us/typography/fonts/font-faq). Do not rely solely on fsType |
| OEM / handbook / CAD / scientific materials | Exact reference cards, original illustrative models, source citations; no automatic equivalence | Review rights for concrete copied excerpts/data/graphics and redistribution scope, replace non-cleared materials with references or own authorized data; do not copy source PDFs/CAD into installer by default |
| Source/build SBOM and legal decision | 506 lock graph prior audit, 245 package notices, 81 installed binaries | Close native/static/transitive scope incl installer payload, exact-version evidence + decisions per item and a signed-off approval record. No inferred clearance from zero text gaps |

## 4. Authenticode — recommended release sequence, not executed
[Microsoft SignTool guidance](https://learn.microsoft.com/en-us/windows/win32/seccrypto/using-signtool-to-sign-a-file), [Tauri Windows signing](https://v2.tauri.app/distribute/sign/windows/). Owner chooses a trusted code-signing certificate/managed signing service appropriate for publisher and target geography; no self-signed certificate workaround for public distribution. Enterprise-only approval/trust policy is a separate authorized decision, not a security bypass. Never send private key/password in chat, repository, logs or artifact.

1. Agree legal publisher name, authorized signer, protected key in hardware/managed signing service, access restricted to reviewed release workflow; sign only authorized release SHA. Record certificate subject/thumbprint, chain, timestamp policy. No credentials in repo.
2. Build from pinned sources and locks; sign final own executable bytes (host, worker, generated own executable libraries as applicable); do not replace original vendor signatures. In Tauri/NSIS ensure the UNK→NSS marker transformation happens before signing final embedded host; confirm with exact CLI behavior, preserve verification of final signed payload. If patching invalidates an existing signature, fail, not normalize away difference. Capture final signed inputs, sign outer setup after packaging, RFC 3161 trusted timestamp with SHA-256 digest.
3. Example only for a protected cert store and approved timestamp endpoint: `signtool sign /sha1 <approved-thumbprint> /fd SHA256 /tr <approved-RFC3161-URL> /td SHA256 <final-file>`; verify `signtool verify /pa /all /v <file>` plus Get-AuthenticodeSignature, signer, chain/timestamp and hashes. Explicit expected signer; never accept arbitrary valid signer. Offline verification may need trust/revocation context, record separately.
4. New signed candidate **new artifact/EXE SHA**. Re-run exact installed-file comparison against actual final signed bytes (incl final embedded patched host), source/native/installer and graceful-exit tests; check third-party manifests/embedded runtime, signing chain and hashes; repeat clean offline Windows, target AMD/Office acceptance as needed. Signing changes bytes; no reuse of prior unsigned SHA or PASS. Signing does not guarantee SmartScreen reputation or that Windows policy permits execution.
5. Release only after rights/acceptance owner approval. Until then keep branch/internal candidate, no public release/main merge. Signing execution BLOCKED: no authorized certificate/key/service available in this environment.

## 5. Acceptance decision
- Physical acceptance remains blocked on equipment/VM/Office; document actual evidence or blocker. 
- Keep exact NKE table 9.4 blocked until original p.151–154 and fig.9.3 visual review, no SKF card changes.
- P2 OPEN; no P3/L2/CFD implementation until mandatory P2 checks closed. Scientific plan remains intact.
