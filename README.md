<div align="center">

<img src="./assets/hero-banner.svg?v=3" alt="Sarthak Kapadne — Backend, Applied AI, and Open-Source Engineer" width="100%" />

<br /><br />

<a href="https://github.com/Sarthakkapadne">
  <img src="https://img.shields.io/badge/GITHUB-Sarthakkapadne-161B22?style=flat-square&logo=github&logoColor=F0F6FC&labelColor=0D1117" alt="GitHub" />
</a>
<a href="https://www.linkedin.com/in/sarthak-kapadne">
  <img src="https://img.shields.io/badge/LINKEDIN-sarthak--kapadne-161B22?style=flat-square&logo=linkedin&logoColor=38BDF8&labelColor=0D1117" alt="LinkedIn" />
</a>
<a href="mailto:sarthakkapadne6086@gmail.com">
  <img src="https://img.shields.io/badge/EMAIL-sarthakkapadne6086%40gmail.com-161B22?style=flat-square&logo=gmail&logoColor=3FB950&labelColor=0D1117" alt="Email" />
</a>
<img src="https://img.shields.io/badge/BASE-Pune%2C%20India-161B22?style=flat-square&labelColor=0D1117&color=D29922" alt="Location: Pune, India" />

</div>

<br />

> **About me:** I'm **Sarthak Kapadne**, a 3rd-year B.E. **AI & Data Science** student at ADYPSOE, Pune (`2028`) and an **open-source contributor to ELIXIR On-Cloud**. I focus on **backend systems, reliability, applied AI guardrails, and developer tooling** — moving fast without cutting corners on testing or failure handling. Outside code, I served as Operations Lead at **AWS Cloud Club ADYPSOE**, won **1st Place at Kurukshetra '26 (National Hackathon)**, and love turning messy real-world workflows into predictable software.

<br />

<img src="./assets/section-oss.svg" alt="Merged Open-Source Pull Requests" width="100%" />

| Ecosystem | Pull Request | Summary | Merged |
| :--- | :--- | :--- | :---: |
| **OpenTelemetry** | [`ecosystem-explorer#1671`](https://github.com/open-telemetry/opentelemetry-ecosystem-explorer/pull/1671) | Cancel pending Python searches when clearing filters | Dec 24, 2026 |
| **OpenTelemetry** | [`ecosystem-explorer#1670`](https://github.com/open-telemetry/opentelemetry-ecosystem-explorer/pull/1670) | Localize Java agent instrumentation card labels & latest version markers | Dec 24, 2026 |
| **OpenTelemetry** | [`ecosystem-explorer#1662`](https://github.com/open-telemetry/opentelemetry-ecosystem-explorer/pull/1662) | Improve Collector pipeline count contrast on light cards | Dec 23, 2026 |
| **OpenTelemetry** | [`ecosystem-explorer#1661`](https://github.com/open-telemetry/opentelemetry-ecosystem-explorer/pull/1661) | Use visible pipeline stage text as the accessible link name | Dec 23, 2026 |
| **OpenTelemetry** | [`ecosystem-explorer#1658`](https://github.com/open-telemetry/opentelemetry-ecosystem-explorer/pull/1658) | Remove nested `<main>` landmark on Collector V1 detail page | Dec 22, 2026 |
| **ELIXIR On-Cloud** | [`foca#858`](https://github.com/elixir-cloud-aai/foca/pull/858) | Bound process-wide DNS resolver threads to prevent leak on timeouts | Dec 17, 2026 |
| **Apache** | [`opendal#9777`](https://github.com/apache/opendal/pull/9777) | Translate Rustdoc references in generated Python, Java & .NET `ServiceConfig` docs | Dec 12, 2026 |
| **GA4GH** | [`ga4gh-sdk#242`](https://github.com/ga4gh/ga4gh-sdk/pull/242) | Upgrade PyO3 bindings to `0.30.1` *(with `@pavelnikonorov`)* | Nov 14, 2026 |

<br />

<img src="./assets/section-projects.svg" alt="Featured Public Projects" width="100%" />

| Repository | Stack | Engineering Highlight |
| :--- | :--- | :--- |
| **[`briefready`](https://github.com/Sarthakkapadne/briefready)** | `Next.js 15` `TS` `Zod` `Bun` | Evidence-locked brief builder — PII masking, prompt-injection quarantine, verbatim quote lock, skeptic rule & 28 golden eval cases |
| **[`LexPort`](https://github.com/Sarthakkapadne/CODE_APEX_KURUKSHETRA)** | `FastAPI` `Next.js` `Chrome Ext` | **Winner — National Hackathon #1 (Kurukshetra '26):** Cross-border compliance engine with deterministic US/UK/EU/CA/JP rules & SHA-256 hash chain |
| **[`DownLinkOS2`](https://github.com/Sarthakkapadne/DownLinkOS2)** | `FastAPI` `OR-Tools` `Three.js` | ORBITOPS satellite downlink scheduler — CP-SAT `AddNoOverlap` exclusivity, ±270° cable-wrap checks & 5-invariant validator |
| **[`rest-graphql-api-test-framework`](https://github.com/Sarthakkapadne/rest-graphql-api-test-framework)** | `Python` `Pytest` `GraphQL` | 77 parameterized REST & GraphQL contract tests, JSON Schema checks, Jira P1–P4 severity plugin & GitHub Actions CI |
| **[`saucedemo-playwright-selenium-e2e`](https://github.com/Sarthakkapadne/saucedemo-playwright-selenium-e2e)** | `Python` `Playwright` `Selenium` | Dual-engine E2E automation suite using Page Object Model (POM), Allure reports & GitHub Actions CI |
| **[`RubiksCubeScanner-Solver`](https://github.com/Sarthakkapadne/RubiksCubeScanner-Solver)** | `Python` `OpenCV` `NumPy` | Real-time webcam face scanner with state validation and Kociemba solver |

<br />

<img src="./assets/section-systems.svg" alt="Production and Private Systems" width="100%" />

<details open>
<summary><b>1. QuickSell — Distributed WhatsApp Quote Engine</b> <code>private</code></summary>

<br />

<img src="./assets/arch-quicksell.svg?v=1" alt="QuickSell Architecture Diagram" width="100%" />

<br /><br />

- **Problem:** Travel agents manually built multi-tier hotel & cab quotes inside WhatsApp chats, taking hours per lead and frequently mispricing or losing track of requests.
- **Why it matters:** Slow replies drop active buyers; duplicate webhooks or rapid double-taps corrupt multi-step conversations; uncached LLM lookups inflate latency and API cost.
- **Solution & Architecture:**
  - **19-state finite state machine** persisted in **Upstash Redis** behind a **provider-agnostic BSP adapter** (`Twilio` ↔ `Meta WhatsApp Cloud API`).
  - **Atomic `SET NX` webhook deduplication** (fail-open on Redis network error) + **per-user distributed mutex locks** to serialize concurrent messages.
  - **Canonical symmetric cache keys** (7-day TTL) so bidirectional routes share one cached distance estimate, plus **serverless Redis PDF caching** (2-hr TTL) for cross-container delivery without paid object storage.
  - **Pure-function 4×N pricing matrix** enforcing a strict completeness invariant — never emits silent partial quotes when any tier/destination is missing.
- **Tech:** `Next.js 14` · `TypeScript` · `Upstash Redis` · `PostgreSQL` · `React-PDF` · `Twilio / Meta Cloud API` · `Gemini API`

</details>

<details open>
<summary><b>2. PI Holidays — Live Travel CRM & Operations Platform</b> <code>live · private repo</code></summary>

<br />

<img src="./assets/arch-piholidays.svg?v=1" alt="PI Holidays Architecture Diagram" width="100%" />

<br /><br />

- **Problem:** A growing travel agency ran bookings across spreadsheets and legacy MySQL queries that broke under scale, while staff risked overwriting manual price edits during bulk re-imports.
- **Why it matters:** Production downtime halts active bookings; external geocoding or LLM rate limits stall itinerary generation; destructive imports corrupt revenue records.
- **Solution & Architecture:**
  - Built a **70-route Express 5 CRM & booking backend** powered by a **zero-rewrite MySQL → PostgreSQL adapter shim** (parameter translation, pooled connections, and automatic `RETURNING id` handling).
  - **Idempotent bulk Excel ingestion** using `ON CONFLICT` upserts so re-uploads update records safely without duplicating or losing manual state.
  - **DB-backed geocoding cache with retry backoff** to cut redundant Nominatim API calls + a **3-tier Gemini model fallback cascade** for automatic failover on `429` / `503` upstream limits.
  - **Soft-delete recycle bin with hourly background purge**, **Firebase Admin ID-token verification**, and **Cloudinary** media offloading.
- **Tech:** `Node.js` · `Express 5` · `PostgreSQL` · `Firebase Admin` · `Cloudinary` · `Gemini API` · `Multer / XLSX`

</details>

<details>
<summary><b>3. Additional Private Builds — SecureMailScope &amp; BioAttend</b></summary>

<br />

- **SecureMailScope** *(SIH26159 · `Python` `React` `PCAP`)* — Cryptographic security posture assessment for SMTP/IMAP/POP3 with packet-capture parsing, STARTTLS state machine tracking, and NIST SP 800-52 Rev2 baseline checks.
- **BioAttend** *(`FastAPI` `Python` `OpenCV` `Docker`)* — Containerized facial-recognition attendance & security service deployed with cloud API + web scanner/dashboard interfaces.

</details>

<br />

<img src="./assets/section-stack.svg" alt="Tech Stack" width="100%" />

<div align="center">

![Python](https://img.shields.io/badge/Python-161B22?style=flat-square&logo=python&logoColor=38BDF8&labelColor=0D1117)
![TypeScript](https://img.shields.io/badge/TypeScript-161B22?style=flat-square&logo=typescript&logoColor=38BDF8&labelColor=0D1117)
![JavaScript](https://img.shields.io/badge/JavaScript-161B22?style=flat-square&logo=javascript&logoColor=D29922&labelColor=0D1117)
![Rust](https://img.shields.io/badge/Rust-161B22?style=flat-square&logo=rust&logoColor=F0F6FC&labelColor=0D1117)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-161B22?style=flat-square&logo=postgresql&logoColor=38BDF8&labelColor=0D1117)
![Redis](https://img.shields.io/badge/Redis-161B22?style=flat-square&logo=redis&logoColor=3FB950&labelColor=0D1117)
![FastAPI](https://img.shields.io/badge/FastAPI-161B22?style=flat-square&logo=fastapi&logoColor=3FB950&labelColor=0D1117)
![Node.js](https://img.shields.io/badge/Node.js-161B22?style=flat-square&logo=node.js&logoColor=3FB950&labelColor=0D1117)
![Next.js](https://img.shields.io/badge/Next.js-161B22?style=flat-square&logo=next.js&logoColor=F0F6FC&labelColor=0D1117)
![React](https://img.shields.io/badge/React-161B22?style=flat-square&logo=react&logoColor=38BDF8&labelColor=0D1117)
![Docker](https://img.shields.io/badge/Docker-161B22?style=flat-square&logo=docker&logoColor=38BDF8&labelColor=0D1117)
![Playwright](https://img.shields.io/badge/Playwright-161B22?style=flat-square&logo=playwright&logoColor=3FB950&labelColor=0D1117)
![Pytest](https://img.shields.io/badge/Pytest-161B22?style=flat-square&logo=pytest&logoColor=38BDF8&labelColor=0D1117)

</div>

<br />

<div align="center">
  <img src="./assets/contributions.svg?v=6" alt="2026 GitHub Contributions & Active Days" width="100%" />
  <br />
  <img src="./assets/space-shooter.gif?v=1" alt="GitHub Space Shooter Contributions Animation" width="100%" />
</div>

<br />

<img src="./assets/footer-bar.svg" alt="EOF — Open to 2027 Internships" width="100%" />
