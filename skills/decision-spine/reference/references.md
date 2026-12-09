# Decision Spine — Reference Set

Sources behind each section. Attached at section level, not row level.

## Reference set

References are attached at **section level**, not row level. Row-level pointers
would be roughly ninety citations to maintain against editions that move; the
gain in precision does not pay for the maintenance.

All thirty-one entries below are ratified as of v0.10. No section carries a gap.
The count is of table rows; a few entries carry more than one document.

### Architecture and design

| Resource | Feeds | Use for |
|---|---|---|
| **C4 Model** (Simon Brown) | SA-1, SA-3, SA-4 | Context / container / component / code diagrams. Standard visual language across all three views. |
| **Domain-Driven Design** (Evans / Vernon) | SA-1.2 | Bounded contexts and context mapping. The source behind SA-1.2's vocabulary. |
| **Designing Data-Intensive Applications** (Kleppmann) | SA-2.1–2.3 | Storage paradigms, partitioning, replication, consistency models. Primary source for §2. |
| **Enterprise Integration Patterns** (Hohpe & Woolf) | SA-3 | Messaging, routing, transformation, DLQ, delivery semantics. Primary source for §3. |
| **Building Evolutionary Architectures** (Ford, Parsons, Kua) | SA-3.6–3.7, SA-9.1 | Contract evolution, fitness functions, lock-in as an architectural property. |
| **Twelve-Factor App** | SA-2, SA-3, SA-4, SA-6, SA-8 | Cloud-native application hygiene — config, state, backing services, disposability, parity. |

### Operations and reliability

| Resource | Feeds | Use for |
|---|---|---|
| **AWS & Azure Well-Architected** | SA-1, SA-2, SA-4, SA-5, SA-7 | Six-pillar sweep: operational excellence, security, reliability, performance, cost, sustainability. |
| **Google SRE Books** | SA-1, SA-6, SA-7, SA-8 | SLO/SLI/error budget mechanics, alerting, overload, cascading failure, release engineering. Primary source for §6. |
| **Release It!** (Nygard) | SA-3.9–3.11, SA-7.2 | Circuit breakers, bulkheads, backpressure, graceful degradation. The failure-pattern vocabulary. |
| **Accelerate** (Forsgren, Humble, Kim) | SA-8 | Delivery practice and the evidence for why the §8 rows matter. |
| **Team Topologies** (Skelton, Pais) | SA-1.11 | Ownership boundaries and Conway's-Law-aware team design. |
| **Cloud FinOps** (Storment & Fuller) | SA-1.10, SA-9.2 | Unit economics, cost attribution, egress cost modeling. |

### Security, authorization, and law

| Resource | Feeds | Use for |
|---|---|---|
| **NIST SP 800-207** | SA-5.2–5.3, SA-5.10 | Zero Trust: policy engine, PDP, PEP. |
| **NIST SP 800-37 · SP 800-53** | SA-5.9–5.10, SA-10.6 | Control allocation, inheritance, common-control providers, boundary definition. CM-2, CM-3 and SI-7 for a model's baseline configuration and its integrity. |
| **NIST SP 800-161r1** | SA-5.8, SA-5.14 | Cyber supply chain risk management. The source behind treating a package registry as a supplier rather than as infrastructure. |
| **SLSA** (Supply-chain Levels for Software Artifacts) | SA-5.8, SA-5.14, SA-8.8 | Build provenance and integrity levels. The vocabulary for what an attestation actually asserts. |
| **DoD CIO cATO memo (Feb 2022) · OSCAL spec** | SA-5.11, SA-5.13 | The precedent Tactical Authorization rests on, and the evidence format. |
| **NARA General Records Schedules** | SA-2.9, SA-9.4 | Retention and disposition. Legal obligation, not preference. |
| **Section 508 / WCAG 2.1 AA** | SA-5.12 | Accessibility conformance standard. |
| **OWASP Top 10 for LLM Applications** | SA-5.15, SA-5.16 | Prompt injection, insecure output handling, sensitive information disclosure. The catalogue of what a generalized tool surface and an unredacted prompt actually expose. |
| **NIST AI RMF** (AI 100-1) · **Generative AI Profile** (AI 600-1) | SA-5.15, SA-5.16 | Govern / map / measure / manage. The source behind putting a named human on inference egress rather than leaving it to engineering discretion. |
| **NIST SP 800-122** | SA-2.12, SA-5.16 | PII confidentiality, de-identification, and what "removed" has to mean to count. |
| **ITAR** (22 CFR 120–130) · **EAR** (15 CFR 730–774) | SA-10.9, SA-11.12 | What makes design data export-controlled technical data, and why a drawing or a neutral export carries a marking and a distribution statement. |

### Systems engineering and configuration management

| Resource | Feeds | Use for |
|---|---|---|
| **EIA-649C** (SAE, Configuration Management Standard) | SA-10.6–10.7, SA-11.3–11.4, SA-11.8–11.9, SA-11.11 | The four configuration-management functions: identification, change control, status accounting, audit. The source behind a baseline and a change record being two different things. |
| **DoDI 5000.97** (Digital Engineering) | SA-10 | Digital models as the authoritative source of truth across the life cycle. The policy behind SA-10.1 and SA-10.2 being asked at all. |
| **ISO/IEC/IEEE 15288** | SA-10.8 | System life cycle processes. Verification as its own technical process, and the method vocabulary SA-10.8 answers in. |
| **OMG SysML v2** · **Systems Modeling API and Services** | SA-10.3–10.5 | The language, its textual notation, short names as stable identifiers, and the standard API for moving a model between tools. |
| **ISO 10303-242** (STEP AP242) | SA-11.5 | The neutral exchange format for managed 3D design data, product structure and product manufacturing information. The default answer when a design must leave its authoring tool. |
| **ASME Y14.100** · **Y14.35** · **Y14.41** | SA-11.3–11.5 | Engineering drawing practice and part identification, how a drawing's revision is recorded, and the digital product definition a model-based drawing follows. |
| **MIL-STD-31000** (Technical Data Packages) | SA-11.1, SA-11.12 | What a technical data package contains and how it is marked. The vocabulary for what a design-file baseline delivers. |
| **SAE AS9102** (First Article Inspection) | SA-11.11 | Checking a built item against its design record, and what the report names. One answer to SA-11.11. |
