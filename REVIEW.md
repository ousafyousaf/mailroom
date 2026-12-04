# What a reviewer checks in Mailroom

Every rule here comes from AGENTS.md. Cite the rule by its heading when you comment.

## 1. Rules no test can catch (check these first)

These are about *how* the work was done or *who* decided, so the tests pass either way. Only a reviewer can see them.

- **The human's answers stay.** "I decide the test cases and their answers. Never change an expected answer to make a test pass." Look in the diff for a changed number or string inside an `assert`. If one changed, the description must say the human decided it.
- **Tests first.** "Show them failing, then write the code." The pull request should show (or link) the red run before the green one. A test added in the same commit as its code, with no red run shown, is a finding.
- **Show the full error first.** "When something breaks, show me the full error before changing anything." A fix for a crash must quote the real error.
- **Evidence, not claims.** "A pull request shows its evidence." The description must paste the real output of pytest, pyright and mailroom check, not "tests pass".
- **One module per job.** Does new code sit in the module whose job it is? (Only `commands.py` prints. A search can find `print(`, but "one job" needs judgement.)
- **Use uv for everything.** No `pip install`, and no `requirements.txt`.
- **Every change goes on a branch and arrives as a pull request.**
- **Never a real person's address.** Only `@example.com`, and `@resend.dev` for practice sends, in data, tests and docs.
- **Mailroom sends with httpx, not the resend SDK.**

## 2. Rules the checks already enforce (confirm they ran)

The `checks` workflow must be green. A reviewer only confirms these and does not re-test them:

- pytest passes. pyright is clean, and every function has type hints (no `Any`, no `type: ignore`).
- `mailroom check` passes on every issue (subject ≤ 50, preview ≤ 90 and not repeating the subject, `{{first_name}}`, exactly one link, footer).
- Length counts what `len()` counts.
- Never retry a 4xx. Retry only what can succeed later, and every send has an idempotency key.
- Sending works only against localhost.

## 3. Risk

Changes to `src/mailroom/mailer.py` (sending) or `src/mailroom/subscribers.py` (who gets the email) can email the wrong people. Read those lines twice.
