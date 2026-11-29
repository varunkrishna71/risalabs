# Phase 1 & 2: Complete Audit, Visual Reference Analysis & Redesign Plan

## 1. Visual Design Reference Analysis (`https://risa-growth-center-inky.vercel.app/`)
*(Inspected via live HTTP fetch of the HTML entry and full CSS/bundle tokens; headless Chrome remote render could not capture a live screenshot in this sandboxed shell, and Chrome DevTools MCP was unavailable in this session.)*

Extracted design system tokens from the reference application:
- **Background:** Warm Ivory / Alabaster Cream (`#FAF7F0`)
- **Card Surface:** Pure White (`#FFFFFF`) with crisp `1px solid #ECE4D2` warm parchment borders and `12px` (`rounded-xl`) corners
- **Secondary / Nested Surface:** `#FAF7F0` with `#ECE4D2` dividers and `#E3CF9C` champagne accent borders
- **Primary Accent:** Warm Antique Gold / Bronze (`#A87B1F`, hover `#8C6516`) replacing all cold blue/navy styling
- **Ink Hierarchy:** `#111827` (headings/values), `#374151` (body), `#6B7280` (uppercase tracked micro-labels), `#8C6516` (bronze highlights)
- **Semantic Status Tones:** Emerald (`#047857` / `#ecfdf5`), Amber (`#b45309` / `#fffbeb`), Rose (`#be123c` / `#fff1f2`)
- **Layout Architecture:** Clean white sticky topbar (`bg-white/95 border-b border-[#ECE4D2]`), `max-w-[1620px]` 12-column responsive workspace (`8 cols` main content + `4 cols` sticky AI Copilot card), generous `p-5` card padding, and clean tabular typography.

## 2. Phase 1 Inventory & Prioritized Bug List

| ID | Area | Issue / Classification | Root Cause | Planned Fix |
|---|---|---|---|---|
| **B-01** | UI Theme | Blue-heavy navy/blue palette (`#0f172a`, `#2563eb`, `#f1f5f9`) | Initial build used generic slate/blue tokens | Replace entire CSS theme with Warm Alabaster & Antique Gold design system (`#FAF7F0`, `#FFFFFF`, `#ECE4D2`, `#A87B1F`, `#8C6516`) |
| **B-02** | AI Frontend | Missing loading spinner, double-submit prevention, error/retry UI, and Clear Chat | `sendAiMessage()` lacked loading state, `disabled` guard, and `try/catch` retry | Add animated typing/loading indicator, disable send/chips in-flight, error banner with Retry button, and Clear Session button |
| **B-03** | AI Backend | Multi-campaign comparison queries only rendered 1 campaign (`matched_live[0]` / `matched_hist[0]`) | Branching checked `if matched_live:` and always indexed `[0]` | Add dedicated side-by-side comparison formatter when `len(matched) >= 2` for both live & 2025 campaigns |
| **B-04** | AI Backend | Bare numbers like `25000` (without `Rs` or `k`) missed by `_extract_money_inr` | Regex required `Rs`/`₹`/`k`/`lakh` prefix/suffix | Support bare integers `>= 1000` in what-if / budget-shift contexts while avoiding ID collisions |
| **B-05** | AI Backend | Invalid `GEMINI_API_KEY` errors silently swallowed | `_try_gemini_synthesis` caught all exceptions and returned `None` | Return structured status + warning badge so user sees exact Gemini auth/API failure while keeping deterministic grounding |
| **B-06** | Backend API | Missing numeric/enum/date validation (negative budgets, invalid cutoff date -> 500 error) | No input validation on `PATCH`/`POST` bodies or `cutoff_date` | Add strict validation returning HTTP `400` with descriptive messages |
| **B-07** | Frontend UX | Silent `api()` failures (no `try/catch`), no toast notifications, no saving states | Handlers awaited `api()` directly without feedback or error handling | Wrap all handlers in centralized `runAction()` with loading states & toast feedback |
| **B-08** | Interactivity | Tables lack search, channel/signal filters, column sorting, inline notes/title editing, CSV export, and delete campaign confirm | Initial tables were minimal static renders | Add live search, dropdown filters, sortable headers, CSV export, campaign notes & delete, full task editing |
| **B-09** | Charts | SVG charts only had basic `<title>` on 1 chart; blue bars | Static SVG elements without hover inspection | Restyle all charts in `#A87B1F` / `#8C6516` / `#059669` / `#be123c` with interactive hover tooltips & legends |
| **B-10** | Responsive | Narrow screens (`768px`, `375px`) need cleaner nav, table scrolling, focus rings, reduced-motion | Desktop-first CSS rules | Add `@media` rules for `1280px`, `768px`, `375px`, `:focus-visible`, and `prefers-reduced-motion` |

## 3. Five Workstreams
- **Workstream A (UI/UX Redesign):** Rewrite `app/static/styles.css` & `app/static/index.html` using the `#FAF7F0` / `#FFFFFF` / `#ECE4D2` / `#A87B1F` design system across all 5 tabs, modals, tables, KPI cards, and AI Copilot card.
- **Workstream B (Interactivity):** Add search, multi-filter, column sorting, CSV export, interactive SVG hover tooltips, toast notifications, full campaign & task editing + deletion, and scenario controls.
- **Workstream C (AI Repair & Hardening):** Fix multi-campaign comparison, bare rupee parsing, Gemini error transparency, loading/retry/idle/empty/clear-chat UI states, and add `/api/ai/clear` endpoint.
- **Workstream D (Bug Fixing & Validation):** Harden `app/main.py` input validation, `cutoff_date` validation, and `app/static/app.js` error boundaries.
- **Workstream E (Testing & Verification):** Expand `tests/test_growth_center.py` and run live server + responsive browser layout checks (`1440px`, `1280px`, `768px`, `375px`) and visual inspection.
