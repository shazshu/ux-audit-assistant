![UX Audit Assistant: a booking form drawn in dots, with four major problems in orange and three minor ones in yellow](assets/banner.png)

# UX Audit Assistant

A skill for **Claude** and **ChatGPT** that audits an interface against Nielsen's 10 usability heuristics and hands you a PDF report. Give it a screenshot, a Figma export or a URL.

**[Download for Claude](https://github.com/shazshu/ux-audit-assistant/releases/latest/download/ux-audit-assistant.zip)** · **[Download for ChatGPT](https://github.com/shazshu/ux-audit-assistant/releases/latest/download/ux-audit-assistant-chatgpt-plugin.zip)**

[See a sample PDF](examples/skyhopper-audit.pdf) · [Install steps](#install) · [Read the instructions it follows](ux-audit-assistant/SKILL.md)

## What you get

![Pages from a sample PDF report](assets/report-preview.png)

- A cover with the reviewed screens, the verdict and a count of issues at each severity
- A result for all 10 heuristics, including "Not assessable" when the screen can't show it
- Each issue with its evidence, consequence, severity from 1 to 4, and a specific fix
- An accessibility review of what is visible
- Fixes in priority order, and what to test next with real users

## Why trust the findings

- **Evidence first.** Each issue is labelled *Observed* or *Inferred* and names what is on the screen.
- **No guessing.** Anything a static image can't show, such as error recovery or keyboard access, is listed for testing and gets no severity rating.
- **No padding.** The Skill is told to leave out matters of taste and to say so when an interface is strong.
- **No false compliance claims.** It never says a design passes WCAG.

## Install

The same skill works in both. It follows the open [Agent Skills](https://agentskills.io) format.

### Claude on the web or desktop

1. Download [`ux-audit-assistant.zip`](https://github.com/shazshu/ux-audit-assistant/releases/latest/download/ux-audit-assistant.zip). Don't unzip it.
2. In Claude, open **Settings > Capabilities** and turn on code execution and file creation. The PDF needs it.
3. Open [claude.ai/plugins](https://claude.ai/plugins), choose **Add > Upload plugin**, and select the ZIP. If your sidebar says **Customize**, go to **Customize > Skills** and choose **Upload skill**.
4. Make sure the Skill is turned on.

On Team and Enterprise plans, an owner may need to allow uploads first.

### Claude Code

Unzip the Skill into your skills folder:

```bash
unzip ux-audit-assistant.zip -d ~/.claude/skills/
pip install reportlab
```

Then start Claude Code and type `/ux-audit-assistant`.

### ChatGPT

1. Download [`ux-audit-assistant-chatgpt-plugin.zip`](https://github.com/shazshu/ux-audit-assistant/releases/latest/download/ux-audit-assistant-chatgpt-plugin.zip). Don't unzip it.
2. Open **Plugins** in the sidebar, add a new plugin and choose the ZIP.
3. Select **Add plugin**, then start a new chat.
4. Type `@` and pick **UX Audit Assistant**, then attach your screen.

If you're on the **Skills** tab and choose **Upload from your computer**, use [`ux-audit-assistant.zip`](https://github.com/shazshu/ux-audit-assistant/releases/latest/download/ux-audit-assistant.zip) instead. What you can upload depends on your plan and workspace settings.

### Codex

```bash
mkdir -p ~/.agents/skills
unzip ux-audit-assistant.zip -d ~/.agents/skills/
pip install reportlab
```

Restart Codex, then type `$ux-audit-assistant`.

## Use it

Attach a screen and send:

```text
Use UX Audit Assistant to audit this screen.
```

You'll get a better audit if you say who the screen is for and what they're trying to do:

```text
Use UX Audit Assistant on these 3 screens. They're the checkout for a
grocery app, mostly used on phones by first-time customers.
```

## Try the test screens

These screens are fictional and were made for this project.

| Screen | What a good audit should do |
|---|---|
| [Booking form](examples/test-screens/1-booking-form.png) | Catch the vague error, pre-ticked extras, faint refund terms and risky "Clear form" button |
| [Library form](examples/test-screens/2-library-form.png) | Say it is strong and list only minor issues |
| [Checkout flow](examples/test-screens/3-checkout-flow.png) | Notice that delivery changes from free to £3.95, and that weekly renewal is first stated at payment |
| [Cropped table](examples/test-screens/4-cropped-table.png) | Flag status shown only by colour, and give a provisional verdict |

## Limits

- It is an expert-style review, not a replacement for testing with real users.
- Results can vary between runs, and between Claude and ChatGPT. Check each finding against your screen before acting on it.
- A URL audit depends on whether the assistant can see the rendered page. A screenshot is more reliable.
- The PDF may not show some scripts, such as Chinese, Japanese or Arabic. The Skill warns you when that happens.

## What's inside

```text
ux-audit-assistant/
├── SKILL.md               the audit method, severity scale and report format
├── scripts/make_pdf.py    turns the finished audit into a designed PDF
└── fonts/                 Stack Sans and JetBrains Mono, so the PDF looks the same everywhere
```

The script makes no network requests.

## Contribute

Found an invented issue, a missed problem or an odd severity rating? [Open an issue](https://github.com/shazshu/ux-audit-assistant/issues) with the screenshot and the audit. Remove any private data first.

## Credits and licence

Made by [Shahzil Akhtar](https://github.com/shazshu).

The method is based on Jakob Nielsen's [10 usability heuristics](https://www.nngroup.com/articles/ten-usability-heuristics/) and [severity ratings](https://www.nngroup.com/articles/how-to-rate-the-severity-of-usability-problems/). This is an independent project, not affiliated with or endorsed by Nielsen Norman Group, Anthropic or OpenAI.

Released under the [MIT License](LICENSE). The bundled Stack Sans and JetBrains Mono fonts use the SIL Open Font License ([Stack Sans](ux-audit-assistant/fonts/OFL-StackSans.txt), [JetBrains Mono](ux-audit-assistant/fonts/OFL-JetBrainsMono.txt)).

To match your own brand, change the colours under "Design tokens" at the top of `make_pdf.py`.
