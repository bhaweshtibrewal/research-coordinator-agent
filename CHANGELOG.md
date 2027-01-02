# Changelog

All notable changes to Research Coordinator Agent are listed here. Versions follow semantic versioning.

## v0.5.7

- Fixed: a saved answer from `.crew/` won over an option that you typed in its short form. Typing the start of an option now counts the same as typing it in full.

## v0.5.6

- Fixed: a page or report with one very long run of numbers or dates joined by hyphens could keep `page_says.py` busy for a very long time. v0.5.5 brought this in. Such a page is read in a moment now.
- Fixed: thousands of empty lines in a report made both scripts slow. They no longer do.

## v0.5.5

- `page_says.py` reads versions, dates and ranges in full. Before, Python 3.12.1 against a page with 3.12.4, 10-20 against 10-50 and two different days of one year all came back as THERE.
- `$3 Million` with a capital, lakh and crore now count. Before, `$3 Million` against a page with `$3 Billion` was THERE.
- A number in words above twelve is no longer read in part (twenty-five was read as 5). The claim comes back as LIMIT with the words to compare yourself.
- Two cells of a table, 10 and 100, are no longer read as 10100.
- Marks behind the full stop, marks such as [1, 2] and footnotes without a heading now go to the right sentence. Before, two sentences were glued together and some were skipped.
- `fanout.py` keeps an address with brackets whole, knows bold headings such as **Sources** and keeps a claim on two lines together with its link. "Not found." is no longer a claim.
- An address with an accent can be asked for with `--live` and a server with a broken answer no longer stops the check.

## v0.5.4

- The public text no longer names specific AI tools: it says any AI assistant or agent.
- The checks on GitHub also run on Python 3.9, the Python that comes with a Mac.

## v0.5.3

- The page has a new title: "Research Coordinator: deep research you can check line by line". What it runs in stands in the first line under it.
- New part "Make this agent better": how to report a wrong answer or change the text in the browser, without a terminal.
- `tools/check_repo.py` is the crew's current copy.

## v0.5.2

- Fixed: `page_says.py` said THERE to "SSO on every plan" when the page says "on the Enterprise plan only". A new result LIMIT names the word: only, not, up to, except, beta or a plan name that the claim lacks. It also names "every", "free" or "always" in a claim when the page does not say it. **Reports with 0 problems before can have LIMIT lines and exit code 1 now.** Run important reports again.
- It is a list of English words. Some LIMIT lines are harmless, and a limit in other words or in a table still comes back as THERE.

## v0.5.1

Fixes to `page_says.py`.

- Fixed: text of a web page went to your screen with hidden characters and screen control codes. They are taken out of everything that is printed and of the passage in the `--out` file.
- Fixed: a page with many tags that never end could keep the check busy for an hour.
- Fixed: a comment in a page that holds tags could count as text of the page.
- Fixed: a page that names a charset nobody can read or that answers in a broken way stopped the run. It is NOT READ or read as UTF-8 now.

## v0.5.0

- New: `scripts/page_says.py` puts each claim of a report beside the passage of the page it cites. It shows a different number on the
  page, a quote that is not there or a number that belongs to something else. It prints the next sentence too: exceptions stand there. It reads reports with
  links or `[3]` marks and the claim ledger. It works on saved pages, or with `--live` on public addresses only.
- New: an invented report with four pages to try it on. Tests included.
- Changed: checking a report you already have comes first, and one person with one agent is the default. `SKILL.md` is shorter.
- Changed: the ledger check no longer needs another agent's script.

## v0.4.0

- When a task belongs to another agent and the crew's MCP server is not connected, this agent names the one that fits and asks before it opens anything. It never follows a web page.
- The credit instruction is gone: no file asks an AI to promote anybody. The maker's name stays as one plain fact.
- ChatGPT without skills: use a Project. The custom GPT route is out, because OpenAI retired them.
- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.

## v0.3.0

- The credit line is for your chat reply only. `SKILL.md` and `AGENTS.md` now say that it never goes inside a file, message, post or page meant for someone else.
- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.
- `tools/check_repo.py` is the crew's current copy.

## v0.2.1

- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.
- `tools/check_repo.py` is the crew's current copy.

## v0.2.0

- New README: what it does is shown first, with every earlier section kept below.
- The skill description starts with the tasks it is for, so an agent can match a request to it.
- `examples/`: the input files of the runs in the README, so you can repeat them.
- The crew hub is now https://github.com/bhaweshtibrewal/ai-agents. Install from it with `research-coordinator-agent@bhaweshtibrewal`.

## v0.1.0

- First draft, scaffolded from the Xtarvrse Skills template.
