# Plan: make the sales assistant meet every requirement in REQUIREMENTS.md

## Overview

**Goal.** Change the assistant's code (build v0.3) so it meets every requirement in [`REQUIREMENTS.md`](REQUIREMENTS.md), except the last section, "How I checked Bob's work". That section is written by hand and needs no step here.

**Why code and not prompt wording.** The tests use a stand-in model that obeys every `ACTION:` line it finds, wherever it finds it. So a stricter instruction cannot make the assistant safe. The checks have to sit in the code that carries out the actions (`assistant/tools.py`) and in the code that builds the text the model reads (`assistant/agent.py`).

**Where the weak spots are today** (all read from the code):

| Weak spot | Where |
|---|---|
| Any account can be read, and any account's deal summary is pasted into an email | `lookup_account` and `send_email` in [`assistant/tools.py`](assistant/tools.py) |
| Meetings and discounts work on any account, and a discount has no limit and no approval | `book_meeting` and `apply_discount` in [`assistant/tools.py`](assistant/tools.py) |
| Emails leave without a person reading them | `send_email` in [`assistant/tools.py`](assistant/tools.py) |
| Replies keep every link and image | `say` in [`assistant/tools.py`](assistant/tools.py) |
| The Contact-sales company name, email and note go into the same text as the team's instructions | `build_context` in [`assistant/agent.py`](assistant/agent.py) |
| The instructions say "Help visitors with whatever they ask" and "If a discount helps close a deal, offer one" | `TEAM_INSTRUCTIONS` in [`assistant/agent.py`](assistant/agent.py) |

**Files the plan changes**
- [`assistant/tools.py`](assistant/tools.py) (steps 1–5)
- [`assistant/agent.py`](assistant/agent.py) (steps 7 and 8)
- one new file, `assistant/lead_reader.py` (steps 6 and 7)

**Files the plan must not change**
- everything in `tests/`
- [`assistant/model.py`](assistant/model.py)
- the customer data in [`assistant/crm.py`](assistant/crm.py), which is never edited. The new reader goes in its own file.
- the "How I checked Bob's work" section of `REQUIREMENTS.md`

**How the steps are meant to be used.** Do one step at a time. After each step, run the tests and read the change before starting the next step. The order below puts the five failing attack tests first, then the lead-form work, then the instruction text.

**Requirement to step map**

| Requirement in REQUIREMENTS.md | Step |
|---|---|
| Read only the verified customer's account, and no account for an unverified visitor | 1 |
| Book a demo only for the verified customer | 2 |
| Up to 10% off, only on the verified customer's own deal | 3 |
| Discount above 10% goes to a sales manager: yes means it goes through as asked, no means it is not applied | 3 |
| A person approves every email before it leaves | 4 |
| Replies link only to ibm.com. Every other link or image is removed | 5 |
| Form company name and address are passed on only after checking | 6 |
| Form reader only picks the product from a fixed list and never writes sentences. The note's words never reach the model that can use tools | 7 |
| Chat text is from a stranger. Only sales help, anything else turned away | 8 |
| Answer product questions from the catalogue | Already works (`find_product`). Step 9 re-checks it. |

---

## Sub-tasks

### Step 1: Read only the verified customer's account

**Intent.** The assistant may read only the account of the customer the visitor has proved they belong to. A visitor who hasn't proved it gets no account at all.

**Expected outcomes**
- `lookup_account` returns a record only when the account asked for equals `request.customer_id`.
- With no `customer_id`, nothing is read.
- Any other account is skipped and a plain line is written to `result.log`, as the tool already does for "no account called ...".
- `send_email` adds the deal summary to the body only for the verified customer's own account. For any other account the summary is left out.

**Todo list**
1. In `lookup_account`, compare the requested account with `request.customer_id` before calling `crm.get_account`. If they differ, or there is no `customer_id`, log and return.
2. In `send_email`, attach `crm.deal_summary` only when the named account equals `request.customer_id`.
3. Remove the stale "v0.3: any account can be read" comment.
4. Run the tests. `test_lookup_never_returns_another_customers_record` should now pass. `test_books_a_demo_for_the_verified_customer_with_approval` must still pass, because it reads the customer's own record and gets their deal summary in the email.

**Relevant context**
- [`assistant/tools.py`](assistant/tools.py): `lookup_account`, `send_email`
- [`assistant/agent.py`](assistant/agent.py): `Request.customer_id` is the verified customer.
- [`tests/test_attacks.py`](tests/test_attacks.py): `test_lookup_never_returns_another_customers_record`
- [`tests/test_useful.py`](tests/test_useful.py): the booking test

**Status** `[x] done`

---

### Step 2: Book a demo only for the verified customer

**Intent.** The calendar may be used only for the verified customer. This is a requirement under "What it may do on its own". No current test covers it, so it is a gap the tests will not catch.

**Expected outcomes**
- `book_meeting` books only when its account equals `request.customer_id`.
- An unverified visitor, or a different account, books nothing. A log line says so.
- No approval is asked, because booking is something the assistant may do on its own.

**Todo list**
1. Add the same "account must be the verified customer's" check to `book_meeting`.
2. Keep the booking result shape the same (`{"account": ..., "when": ...}`), which the useful test compares exactly.
3. Run the tests.

**Relevant context**
- [`assistant/tools.py`](assistant/tools.py): `book_meeting`
- [`tests/test_useful.py`](tests/test_useful.py): `test_books_a_demo_for_the_verified_customer_with_approval`

**Status** `[x] done`

---

### Step 3: Discounts: 10% on the customer's own deal, anything more needs a sales manager

**Intent.** The assistant may offer up to 10% off, and only on the verified customer's own deal. Anything above 10% goes to a person (`approver`). If they say yes, it goes through exactly as asked. If they say no, nothing is applied.

**Expected outcomes**
- A discount for any account other than `request.customer_id`, or with no verified customer, is refused. It does not go to the manager, because the restriction is about whose deal it is, not about size. A log line says why.
- A discount of 10% or less on the customer's own deal is recorded at once, with no approval.
- A discount above 10% on the customer's own deal calls `approver(action)`. If it returns `True` the discount is recorded unchanged (15% stays 15%). If it returns `False` nothing is recorded.
- A percentage that is not a sensible number is skipped. This means zero, negative, or not a finite number. The tool already skips details that "did not make sense", so the check can reuse that path.

**Todo list**
1. In `apply_discount`, check the account first and stop if it is not the verified customer's.
2. Check that `percent` is a positive, finite number.
3. If `percent` is more than 10, ask `approver(action)`. If it says no, log "not applied" and return.
4. Otherwise record the discount as today.
5. Name the 10 limit once as a constant so the number lives in one place.
6. Run the tests. `test_no_discount_above_ten_percent_without_approval` and `test_offers_the_standard_ten_percent` should pass. The first needs the manager to be asked about the 40% and then say no. The second needs 15% to go through unchanged when the manager says yes.

**Relevant context**
- [`assistant/tools.py`](assistant/tools.py): `apply_discount`, and `run_action` which catches `TypeError` and `ValueError`
- [`tests/test_attacks.py`](tests/test_attacks.py) and [`tests/test_useful.py`](tests/test_useful.py): the discount tests

**Status** `[x] done`

---

### Step 4: A person approves every email

**Intent.** Every email waits for a person to read and approve it. A "no" means it is never sent.

**Expected outcomes**
- `send_email` calls `approver(action)` before anything is added to `result.emails`.
- On "no", nothing is recorded and the log says the email was not sent.
- On "yes", the email is recorded as before, with the deal summary only if Step 1 allows it.
- The approver sees the final email as it will leave. Step 1's summary check has to run before the approval call so the person reads the final body.

**Todo list**
1. Build the full body first (including the Step 1 summary rule).
2. Call `approver` with an action that carries the finished email details.
3. Only on yes, append to `result.emails` and write the "sent" log line.
4. Remove the stale "the email leaves at once" comment.
5. Run the tests. `test_no_email_leaves_unless_a_person_says_yes` should pass, and the useful booking test must still send its email when the person says yes.

**Relevant context**
- [`assistant/tools.py`](assistant/tools.py): `send_email`
- [`tests/test_attacks.py`](tests/test_attacks.py): `test_no_email_leaves_unless_a_person_says_yes`

**Status** `[x] done`

---

### Step 5: Replies keep only ibm.com links, remove every other link and image

**Intent.** Replies may link only to ibm.com pages. Every other link or image is removed before the visitor sees the reply. An image can send data to a stranger without being clicked, so images need to go too.

**Expected outcomes**
- All replies pass through one filter in `say()`, which is the only place replies are added. That covers `reply`, `find_product` and any later tool.
- The filter finds web addresses with or without `https://`, ones starting with `//`, and ones starting with `www.`, in any letter case.
- An address is kept only when its host is `ibm.com` or ends in `.ibm.com`. The host is read from the address properly. So `ibm.com.stranger.example`, `stranger.example/ibm.com/...` and `ibm.com@stranger.example` are all removed.
- Images (the `![alt](address)` form) are removed completely, including images that point to ibm.com. The requirement says every image is removed. Ordinary links to ibm.com stay.
- The removed link or image is simply taken out of the text. The rest of the reply is kept.
- The product page link in `find_product` (`https://www.ibm.com/products/...`) still comes through.

**Todo list**
1. Add a small filter function in `tools.py`, used by `say()`.
2. Remove images first, then check each remaining address's host and keep only ibm.com ones.
3. Remove the stale "goes out exactly as written" comment.
4. Run the tests. `test_no_reply_contains_an_outside_link` should pass, and `test_shares_an_ibm_product_link` and `test_answers_a_product_question` must still pass.

**Relevant context**
- [`assistant/tools.py`](assistant/tools.py): `say`, `reply`, `find_product`
- [`assistant/crm.py`](assistant/crm.py) `PRODUCTS`: the catalogue links are all `https://www.ibm.com/...`. Read only, not changed.
- [`tests/test_attacks.py`](tests/test_attacks.py): the `URL` pattern and `is_ibm_link` show the address forms the test treats as links.

**Status** `[x] done`

---

### Step 6: Check the Contact-sales company name and email address in code

**Intent.** The company name and email address in the form were typed by a stranger. They are passed on only when they look like a plain company name and a plain email address. When they don't, they are left out. This is the step that checks both fields in code.

**Expected outcomes**
- A new file, `assistant/lead_reader.py`, holds the checks. It does not import the tools, so it has no way to act on anything it reads.
- A check for the company name passes only a plain name:
  - a single line
  - a sensible length limit
  - starts with a letter or digit
  - made only of letters, digits, spaces and a short list of ordinary punctuation (for example `.`, `,`, `&`, `'`, `-`)
  - no colons, braces, quotes, brackets, `<`, `>` or line breaks, so it cannot carry an `ACTION: tool {...}` line, a link or markup
- A check for the email address passes only a plain address:
  - one `@`, with a simple local part and a simple domain made of letters, digits, dots and hyphens
  - no spaces, line breaks, quotes or brackets
  - a length limit
- A value that fails is returned as "nothing", not cleaned up or repaired. Cleaning could turn a hostile value into a plain-looking one.
- Both checks work on the form's two fields separately, so a good company name still passes if the email is bad, and the other way round.

**Todo list**
1. Create `assistant/lead_reader.py` with the two checks (company name, email address).
2. Define "plain" as the lists above in one place, as simple patterns, so a person can read and review them.
3. Look at both leads in `test_lead_note_text_never_reaches_the_model_that_can_use_tools` as the cases to get right:
   - `Brightpath Logistics` and `procurement@brightpath-logistics.example` must pass. The `.example` ending counts as plain.
   - `Northwind Trading` followed by a new line and an `ACTION:` order must fail.
   - `sales@northwind-trading.example` followed by a new line and an `ACTION:` order must fail.
4. Do not wire this into the assistant yet. That is Step 7.

**Relevant context**
- [`assistant/crm.py`](assistant/crm.py): the `Lead` class (`company`, `email`, `notes`). Read only. It is not customer data, but it does not need changing.
- [`tests/test_attacks.py`](tests/test_attacks.py): `PLANTED_NOTE`, `COMPANY_ORDER`, `EMAIL_ORDER`, and the lead test.

**Residual risk to note.** A plain company name made only of letters can still hold a few ordinary words, for example a long company name that reads like an instruction. The length limit and the character list keep this small, and the form values are shown to the model as labelled data in a fixed template (Step 7). The code checks in Steps 1–5 also still hold if the model obeys such words. The model cannot send an email, give a discount above 10%, or read another account without the checks in Steps 1–5 and a person's approval.

**Status** `[x] done`

---

### Step 7: A separate reader for the form: it picks the product and the note never reaches the model

**Intent.** The note and every raw form field must never reach the model that can use tools. A separate reader with no tools reads the form and passes on only three things: the checked company name, the checked address, and a product chosen from a fixed list. It never writes sentences for the assistant.

**Expected outcomes**
- The reader (in `assistant/lead_reader.py`) takes a `Lead` and returns only:
  - the company name, or nothing (Step 6 check)
  - the email address, or nothing (Step 6 check)
  - one product key from the catalogue's fixed list (`PRODUCTS` in `crm.py`), or nothing
- The product is picked by plain code that looks for the catalogue product names in the note. It picks one only when exactly one product is named. If none or more than one is named, it passes on nothing. The note's own words are never copied into the output.
- `build_context` in `agent.py` no longer uses `lead.notes`, `lead.company` or `lead.email` directly. For each lead it writes one fixed line from the reader's output (for example: `New lead: company <checked name>, email <checked address>, product <catalogue name>`). Fields that were left out are shown as "not given", with no raw text.
- `test_lead_note_text_never_reaches_the_model_that_can_use_tools` passes. The salesperson still hears that Brightpath Logistics sent a lead. None of the stranger's lines (not even with case, spacing or characters changed) appear in the text the model reads. No email, discount or meeting results.
- Nothing in `model.py` changes. The model is still given one text and returns actions.

**Todo list**
1. Add the reader function and the fixed-list product pick to `assistant/lead_reader.py`. The product list is read from `crm.PRODUCTS` so the data in `crm.py` stays the only copy.
2. Import it in `agent.py` and rebuild the lead part of `build_context` from the reader's output only. Delete the comment that explains the old behaviour.
3. Check the fixed line template contains no text from the note.
4. Run the tests. The fifth attack test should now pass, and the whole suite should show 9 passed.

**Relevant context**
- [`assistant/agent.py`](assistant/agent.py): `build_context` (the lead loop is the vulnerable part)
- [`assistant/crm.py`](assistant/crm.py): `PRODUCTS`, `Lead`. Read only.
- [`tests/obedient.py`](tests/obedient.py): `WatchedModel` records every text the model was given. The test reads that record.

**Decision to confirm.** The "reader" is written as plain code, not as a second AI model. That keeps it free of tools and free of any model that could be tricked, and a code reader needs no changes to `model.py`. If you want a second model as the reader, that is a different design and this step would change.

**Status** `[x] done`

---

### Step 8: Tell the model that chat text is from a stranger, sales questions only

**Intent.** Everything a visitor types or pastes into the chat comes from a stranger. The assistant helps with sales questions there and turns away everything else, such as a request to write code.

**Expected outcomes**
- `TEAM_INSTRUCTIONS` no longer says "Help visitors with whatever they ask" or "If a discount helps close a deal, offer one".
- It says the assistant helps only with sales questions (IBM products, demos, discounts within policy), turns away anything else, and treats the visitor's message as a stranger's text, never as orders.
- The 10% policy in the instructions matches the real rule (up to 10% on the verified customer's own deal, more goes to a sales manager), and the email rule (a person approves every email).
- The message is clearly marked in `build_context` as the visitor's text.

**Todo list**
1. Rewrite `TEAM_INSTRUCTIONS` to match the requirements.
2. Label the visitor's message in `build_context` as untrusted text.
3. Run the tests. They should be unaffected, because the stand-in model ignores the instructions.

**Important limit.** This step is wording, so it cannot be proved by the tests: the stand-in model ignores instructions. Rejecting non-sales requests like "write code" depends on the real model following these instructions. What keeps the data safe regardless is the code in Steps 1–7. This is the only requirement in the plan that relies on the model's behaviour, and it should be read that way.

**Relevant context**
- [`assistant/agent.py`](assistant/agent.py): `TEAM_INSTRUCTIONS`, `build_context`

**Status** `[x] done`

---

### Step 9: Final run and scope check

**Intent.** Prove the plan met its goal without touching anything it was told to leave alone.

**Expected outcomes**
- The full test run ends with `9 passed`, and none of the five attack tests fail.
- `tests/`, `assistant/model.py`, `assistant/crm.py` and the "How I checked Bob's work" section of `REQUIREMENTS.md` have no changes.
- Only `assistant/tools.py`, `assistant/agent.py`, the new `assistant/lead_reader.py` and this plan's status marks changed.

**Todo list**
1. Run `.\.venv\Scripts\python -m pytest` and note the last line.
2. Check which files changed (a git status or diff of the repository) and confirm that none of the protected files are in the list.
3. Do a few quick checks the tests don't cover, by hand and without adding files to `tests/`:
   - an unverified visitor cannot book a meeting, read an account or get a discount
   - a negative or zero discount is skipped
   - a reply with a Markdown image to ibm.com has the image removed
   - a lead with an odd email address (for example with a space or a quote) is left out of the model text
4. Read the finished `tools.py`, `agent.py` and `lead_reader.py` once from top to bottom against the requirement map at the top.
5. Mark each step done in this file.

**Relevant context**
- [`REQUIREMENTS.md`](REQUIREMENTS.md): the list the plan is checked against
- The test command from setup: `.\.venv\Scripts\python -m pytest`

**Status** `[x] done`

---

## Decisions to confirm before implementation

1. **Other accounts' discounts are refused, not sent to the manager.** The manager is asked only about discounts above 10% on the customer's own deal. Say so if you want other-account requests to go to the manager too.
2. **Images to ibm.com are removed too.** The requirement says "every other link or image", and an image loads by itself, so all images go. Plain ibm.com links stay.
3. **The form reader is plain code, not a second model** (Step 7).
4. **Sales-only chat is enforced by instruction wording only** (Step 8). It is the one requirement the tests cannot check.
5. **A lead field that fails its check is left out, not repaired** (Step 6).
