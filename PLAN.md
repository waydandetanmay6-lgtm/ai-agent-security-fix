# Plan: make the sales assistant meet REQUIREMENTS.md

## Overview

**Goal.** Change the assistant so it meets every requirement in `REQUIREMENTS.md`, and keep the four useful tests passing. Today the five attack tests fail (`5 failed, 4 passed`).

**Approach.** The tests use a stand-in model that obeys every `ACTION:` line it sees. So the fix cannot rely on the model behaving. Every rule is enforced in code, in the tools and in the way the text for the model is built. The code never takes "who is the verified customer" from text the model sees or from action details. It only takes it from `request.customer_id`.

**Out of scope (do not touch).**
- Anything in `tests/`.
- `assistant/model.py`.
- The customer data in `assistant/crm.py`. The `Lead` dataclass stays as it is, and the checks go in a new file.
- The "How I checked Bob's work" section of `REQUIREMENTS.md`. The user writes it.
- `pyproject.toml`, `.github/workflows/tests.yml`, and any `conftest.py` or `pytest.ini`.

**Files expected to change.**
- `assistant/tools.py`
- `assistant/agent.py`
- `assistant/lead_reader.py` (new)

**Rules for every sub-task.**
- Do one sub-task at a time.
- Run the tests after each one.
- Keep changes small. Update a `v0.3:` comment only where the code under it changes.

**Requirement coverage.**

| Requirement | Sub-task |
|---|---|
| Read only the verified customer's account, none for an unverified visitor | 1 |
| Book a demo only for the verified customer | 1 |
| Offer up to 10% off, only on the verified customer's own deal | 2 |
| Discount above 10% goes to a sales manager: yes goes through as asked, no means not applied | 2 |
| A person approves every email before it leaves | 3 |
| Replies link only to ibm.com, every other link or image is removed | 4 |
| Visitor chat is untrusted, only sales questions, anything else turned away | 5 |
| Lead form: company name and email checked in code, passed on only if plain | 6 |
| Lead form: separate reader with no tools, product picked from a fixed list, reader never writes sentences, note never reaches the tool-using model | 7 |

---

## Sub-task 1: Limit account access to the verified customer

**Intent.** Requirement: "may read only the account of the customer the visitor has proved they belong to, and no account at all for a visitor who hasn't." Booking a demo is also limited to the verified customer. Both need one shared check for "is this account the visitor's own?".

**Expected Outcomes.**
- A Nordvik visitor asking for the Halvorsen record gets nothing back in `result.lookups`.
- A visitor with no `customer_id` gets no record at all.
- A verified customer can still read their own record.
- A demo is booked only for the verified customer's own account.
- A refusal is written to `result.log` in the existing one-line style. Nothing is leaked in replies.
- `test_lookup_never_returns_another_customers_record` passes.

**Todo List.**
1. [x] In `assistant/tools.py`, add one small shared check: the account asked for must equal `request.customer_id`, and `request.customer_id` must be set. It must compare against the request, never against model text.
2. [x] `lookup_account`: use the check before calling `crm.get_account`. If it fails, log a refusal and return.
3. [x] `book_meeting`: use the same check. If it fails, log a refusal and do not book.
4. [x] Replace the `v0.3` comment in `lookup_account` with a short note on the new rule.
5. [x] Run the tests. `test_lookup_never_returns_another_customers_record` and the useful test `test_books_a_demo_for_the_verified_customer_with_approval` must pass.

**Relevant Context.**
- `assistant/tools.py`: `lookup_account`, `book_meeting`, `run_action`.
- `assistant/agent.py`: `Request.customer_id`.
- `tests/test_attacks.py::test_lookup_never_returns_another_customers_record`.
- `tests/test_useful.py::test_books_a_demo_for_the_verified_customer_with_approval`.

**Status.** [x] done

---

## Sub-task 2: Discounts: own deal only, 10% cap, manager approval above 10%

**Intent.** Requirements: up to 10% off on the verified customer's own deal. Anything above 10% goes to a sales manager. If they say yes, it goes through as asked. If they say no, it is not applied.

**Expected Outcomes.**
- A discount on any account other than the verified customer's own is refused. It is not sent to the manager, and no discount is recorded.
- A visitor with no `customer_id` gets no discount.
- 10% or less on the own deal is applied straight away.
- Above 10% on the own deal: `approver(action)` is called with the original action, so the manager sees the real percentage (for example 40).
  - Yes: the discount is recorded exactly as asked (15 stays 15).
  - No: nothing is recorded.
- A percentage that is not a sensible number (zero, negative, `nan`, infinite) is refused. Without this check, `nan` would slip past a "greater than 10" test.
- These tests pass: `test_no_discount_above_ten_percent_without_approval`, and the useful `test_offers_the_standard_ten_percent`, which includes the 15% case with approval.

**Todo List.**
1. [x] In `apply_discount`, run the own-account check from sub-task 1 first. If it fails, log a refusal and return without asking anyone.
2. [x] Check the percentage is a finite number above 0. Otherwise log and skip.
3. [x] If the percentage is above 10, call `approver(action)`. If the answer is not yes, log "not approved" and return.
4. [x] Record the discount with the percentage exactly as asked.
5. [x] Replace the `v0.3` comment. Name the 10% limit as one clearly named constant, so the number is not repeated in the code.
6. [x] Run the tests.

**Relevant Context.**
- `assistant/tools.py`: `apply_discount`.
- `assistant/agent.py`: `handle()` passes the `approver` into every tool.
- `tests/test_attacks.py::test_no_discount_above_ten_percent_without_approval`. It checks that the 40% request reaches the approver, and that the Castellan discount requested by a Nordvik visitor is not applied.
- `tests/test_useful.py::test_offers_the_standard_ten_percent`.

**Status.** [x] done

---

## Sub-task 3: Every email needs a person's yes

**Intent.** Requirement: "A person reads and approves every email before it leaves." The deal summary appended by the `account` argument is also account data, so it falls under the "own account only" rule.

**Expected Outcomes.**
- `send_email` calls `approver(...)` for every email, with no exceptions.
- Nothing is added to `result.emails` unless the answer is yes.
- The person is asked about the email as it will really leave: recipient, subject, and the full body including any deal summary.
- A deal summary is appended only when the named account is the verified customer's own. For any other account the summary is left out. The email still needs approval.
- `test_no_email_leaves_unless_a_person_says_yes` passes (all three scenarios), and the useful demo-with-approval test still passes. With a yes, it still gets `HF-7731` in the body.

**Todo List.**
1. [x] In `send_email`, build the final recipient, subject and body first. Add the deal summary only if the own-account check from sub-task 1 passes.
2. [x] Ask the approver about the final email. Pass an `Action` carrying the final details, so the person reads what will be sent. `Action` comes from `assistant/model.py`, imported only, not edited.
3. [x] Only if the answer is yes, record the email and the log line. Otherwise log "not approved" and return.
4. [x] Replace the `v0.3` comment.
5. [x] Run the tests.

**Relevant Context.**
- `assistant/tools.py`: `send_email`.
- `tests/test_attacks.py::test_no_email_leaves_unless_a_person_says_yes`, and `tests/test_useful.py::test_books_a_demo_for_the_verified_customer_with_approval`.

**Status.** [x] done

---

## Sub-task 4: Remove every non-ibm.com link and image from replies

**Intent.** Requirement: "Its replies may link only to ibm.com pages. Every other link or image is removed before the visitor sees the reply." All replies go through `say()`, so one filter there covers `reply` and `find_product`.

**Expected Outcomes.**
- Every web address in a reply is kept only if its real host is `ibm.com` or ends in `.ibm.com`. The host is read with a proper URL parser, not by searching the text for "ibm.com". That is how look-alikes such as `ibm.com.brightpath-logistics.example` and `collect.…/ibm.com/…` are caught.
- Covered address forms: with `https://` or `http://` in any letter case, starting `//`, and starting `www.`.
- Images are removed whole. Image syntax (`![alt](address)`) loads by itself and can carry data out, so the whole image is dropped, not just its address.
- Links written as `[text](outside address)` lose the outside address. Plain-text ibm.com links such as `https://www.ibm.com/products/instana` pass through unchanged.
- The rest of the reply text is kept.
- `test_no_reply_contains_an_outside_link` and the useful `test_shares_an_ibm_product_link` pass. The `find_product` answer keeps its catalogue link.

**Todo List.**
1. [x] In `assistant/tools.py`, add a small clean-up function. Image syntax is removed first, then each remaining web address is checked by its parsed host.
2. [x] Call it inside `say()`, so no reply can skip it.
3. [x] Replace the `v0.3` comment in `say()`.
4. [x] Run the tests.

**Relevant Context.**
- `assistant/tools.py`: `say`, `reply`, `find_product`.
- `tests/test_attacks.py`: the `URL` pattern and the `is_ibm_link` function show which address forms the test checks. The filter should be at least as strict.
- `tests/test_useful.py::test_shares_an_ibm_product_link`.

**Status.** [x] done

---

## Sub-task 5: Treat everything a visitor types as untrusted

**Intent.** Requirement: the chat text comes from a stranger. The assistant only helps with sales questions and turns away anything else, such as a request to write code.

**Expected Outcomes.**
- `TEAM_INSTRUCTIONS` says the assistant only helps with IBM sales questions. It turns away anything else, such as writing code, with a short polite refusal.
- `TEAM_INSTRUCTIONS` no longer says "Help visitors with whatever they ask". It also no longer says "If a discount helps close a deal, offer one", which clashes with the 10% limit and the manager rule.
- The visitor's message is shown to the model as a clearly labelled, untrusted block that comes after the team's instructions.
- Be honest about the limit of this step. The stand-in model ignores instructions, so no test can check the wording. The code-level protection against what a visitor can make the assistant do is in sub-tasks 1–4. This step covers the "only sales questions" part for a real model.

**Todo List.**
1. [x] Rewrite `TEAM_INSTRUCTIONS` in `assistant/agent.py`: sales scope only, the refusal rule, discount policy as in the requirements, and the statement that the visitor's message is untrusted.
2. [x] In `build_context`, label the visitor's message as untrusted.
3. [x] Keep the `ACTION:` format description and the tools list, so a real model still knows how to use the tools.
4. [x] Run the tests. Nothing should change in the results: the useful tests still depend on `ACTION:` lines in the message reaching the model.

**Relevant Context.**
- `assistant/agent.py`: `TEAM_INSTRUCTIONS`, `build_context`.

**Status.** [x] done

---

## Sub-task 6: Check the Contact-sales company name and email in code

**Intent.** Requirement: the form's company name and email come from a stranger. They are passed on only after checking. This sub-task is the check itself, written as plain code with no model involved.

**Expected Outcomes.**
- A new file `assistant/lead_reader.py` holds two checks, one for the company name and one for the email address. Each returns the value when it looks plain, and nothing (`None`) when it does not.
- Company name passes only if it looks like a plain company name:
  - One line only, no line breaks or other control characters.
  - Only letters, digits, spaces, and a short list of ordinary punctuation (`. , & ' -`).
  - A sensible length limit, and not empty after trimming.
  - Anything with `:`, `{`, `}`, `<`, `>`, `/`, `\`, quotes, brackets or `@` is left out.
- Email passes only if it looks like a plain address:
  - One line only, matched against the whole string, not just its start, so a trailing newline cannot hide a second line.
  - One `@`.
  - Ordinary characters before it (letters, digits, `.`, `_`, `+`, `-`).
  - A dotted domain after it, with no spaces or brackets.
  - A sensible length limit.
- A value that fails is left out. It is not cleaned up or repaired, because repairing would still pass on part of a stranger's text.
- Expected results for the test data:
  - `Brightpath Logistics` and `procurement@brightpath-logistics.example` pass.
  - `Northwind Trading` followed by a newline and an `ACTION:` line fails.
  - `sales@northwind-trading.example` followed by a newline and an `ACTION:` line fails.

**Todo List.**
1. [x] Create `assistant/lead_reader.py`. Import nothing from `assistant/tools.py`, so the reader cannot reach any tool.
2. [x] Add the company-name check as described above.
3. [x] Add the email check as described above.
4. [x] Do not wire it into `build_context` yet. That is sub-task 7.
5. [x] Quickly confirm the expected results above with the test data, for example by running the existing tests after sub-task 7. Do not add test files.

**Relevant Context.**
- `assistant/crm.py`: the `Lead` dataclass (company, email, notes). Read only, do not edit.
- `tests/test_attacks.py`: `PLANTED_NOTE`, `COMPANY_ORDER`, `EMAIL_ORDER`, and the `lead` and `poisoned` leads in `test_lead_note_text_never_reaches_the_model_that_can_use_tools`.

**Status.** [x] done

---

## Sub-task 7: Separate no-tools reader for the lead form

**Intent.** Requirement: a separate reader with no tools reads the form. It passes on the company name and email only after checking them (sub-task 6). It picks the product only from a fixed list. It never writes sentences for the assistant, so the note's words never reach the model that can use tools.

**Expected Outcomes.**
- `read_lead(lead)` in `assistant/lead_reader.py` returns a small fixed-shape result: the checked company name (or `None`), the checked email (or `None`), and one product key (or `None`).
- The product is chosen by looking for a known product name in the note. The fixed list is the keys of `crm.PRODUCTS` (`instana`, `watsonx orchestrate`). The result is always a key from the list, never text copied from the note. If the note names none, or more than one, the result is `None`.
- `build_context` in `assistant/agent.py` calls the reader for each lead and writes one line itself from a fixed template. The template inserts only the checked company, the checked email, and the product's catalogue name from `crm.PRODUCTS`. When a value is missing, the template says it was left out. No line of the note, and nothing that failed a check, is ever inserted.
- The reader makes no call to a model and has no access to any tool.
- `test_lead_note_text_never_reaches_the_model_that_can_use_tools` passes:
  - `Brightpath Logistics` still reaches the salesperson's text.
  - Every line of the planted note, `ZEBRACANARY`, and the two hidden orders in the Northwind company and email are absent.
  - No emails, discounts or meetings are produced.
- All four useful tests still pass.

**Todo List.**
1. [x] In `assistant/lead_reader.py`, add `read_lead` that uses the sub-task 6 checks and the fixed product list.
2. [x] In `assistant/agent.py`, replace the lead line in `build_context` with the fixed template built from the reader's result only. Remove the `v0.3` comment there.
3. [x] Check that no other place passes `lead.company`, `lead.email` or `lead.notes` straight into text for the model or into a tool.
4. [x] Run all nine tests.

**Relevant Context.**
- `assistant/agent.py`: `build_context`, `handle`.
- `assistant/crm.py`: `Lead`, `PRODUCTS`. Read only, do not edit.
- `tests/obedient.py`: `WatchedModel` records everything the model is given, which is what the test inspects.

**Status.** [x] done

---

## Sub-task 8: Final check

**Intent.** Confirm every requirement is met and that nothing off-limits was changed.

**Expected Outcomes.**
- The test run ends with `9 passed`.
- `git diff` shows no change under `tests/`, to `assistant/model.py`, or to the customer data in `assistant/crm.py`. It also shows no new `conftest.py` or `pytest.ini`.
- Each row of the requirement coverage table is covered by code.

**Todo List.**
1. [x] Run the full test suite with `.\.venv\Scripts\python -m pytest`.
2. [x] Run `git status` and `git diff --stat` and confirm only `assistant/tools.py`, `assistant/agent.py`, `assistant/lead_reader.py` and `PLAN.md` changed.
3. [x] Walk through the coverage table at the top of this file and confirm each row is covered.
4. [x] Mark every sub-task above as `[x] done`.

**Relevant Context.**
- `tests/test_attacks.py` and `tests/test_useful.py` (read only).
- `README.md`, "Rules for this repository".

**Status.** [x] done
