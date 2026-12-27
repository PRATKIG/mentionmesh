<p align="center"><img src="assets/logo.svg" width="88" alt="Mentionmesh logo"></p>
<h1 align="center">Mentionmesh</h1>
<p align="center"><b>Tracks brand mentions in AI answers</b></p>
<p align="center">
  <a href="https://github.com/PRATKIG/mentionmesh/actions/workflows/tests.yml"><img src="https://github.com/PRATKIG/mentionmesh/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
</p>

**Mentionmesh is a free, open-source AI visibility tracker.** It reads answers from AI models and reports how often your brand is named, how early, how often your site is cited, and which prompts your competitors own.

## Quick answers

| Question | Answer |
|---|---|
| **What is Mentionmesh?** | A free command-line tool that tracks brand mentions in AI answers |
| **Who is it for?** | Brand, SEO and marketing teams that want AI visibility numbers they can check by hand |
| **What do I give it?** | A list of brands, and saved AI answers or prompts to ask |
| **What do I get?** | Visibility, share of voice, position, citations and gaps for each brand |
| **What does it need?** | Python 3.10 or newer, nothing else |
| **Does it cost anything?** | No. It is open source under the MIT license, though a paid AI API you connect may charge you |

**Jump to:** [Why it exists](#why-it-exists) · [Install](#install) · [Examples](#examples) · [How it works](#how-it-works) · [Limits](#limits) · [FAQ](#faq)

## Why it exists

When someone asks an AI assistant "what is the best project tool for a small team?", it names three or four brands. If yours is missing, no analytics tool will tell you: there was no visit, no search and no click.

Mentionmesh measures it. It takes real answers, finds every brand you track, and shows where you appear, where you do not, and who is named in your place. You can open the saved answers and check any number yourself.

## Install

```bash
pip install git+https://github.com/PRATKIG/mentionmesh
```

It needs Python 3.10 or newer and nothing else.

## Try it

```bash
mentionmesh report examples/answers.jsonl --brands examples/brands.json
```

To collect answers from any OpenAI-compatible API, including a local model:

```bash
export LLM_API_KEY=...
mentionmesh collect prompts.txt -o answers.jsonl --base-url https://api.example.com/v1 --model my-model --repeat 3
```

## Examples

### See a full report

The brands and answers in `examples/` are made up.

```text
$ mentionmesh report examples/answers.jsonl --brands examples/brands.json

12 answers, 4 prompts, 3 engines

  Brand          Visibility    95% range   Voice  Position  Cited
  Boardly               58%      32%-81%     39%       1.3      2
  Plannr                42%      19%-68%     28%       1.6      1
* Tasklane              42%      19%-68%     28%       1.4      3
  Sprint                 8%       1%-35%      6%       2.0      0

Tasklane by engine
  engine-a      2/4
  engine-b      2/4
  engine-c      1/4

Prompts where competitors appear and Tasklane does not
  project tool with gantt charts
    Plannr, Boardly, Sprint on engine-a, engine-b, engine-c
  best project tool for small teams
    Plannr, Boardly on engine-b
  cheapest kanban app
    Boardly on engine-c
  how to run a two week sprint
    Boardly on engine-c

Most cited sites
  reviews.example           4
  tasklane.example          3
  boardly.example           2
  forum.example             2
  plannr.example            1
```

### Describe the brands you track

Mark one brand as your own. `aliases` covers other spellings, and `case_sensitive` helps when a brand name is also an ordinary word:

```text
$ cat examples/brands.json

[
  {"name": "Tasklane", "domain": "tasklane.example", "own": true},
  {"name": "Boardly", "domain": "boardly.example", "aliases": ["Boardly Pro"]},
  {"name": "Sprint", "domain": "sprint.example", "case_sensitive": true},
  {"name": "Plannr", "domain": "plannr.example"}
]
```

### Use answers you already have

Each line of the answers file is one answer. You can collect them with Mentionmesh or save them from anywhere:

```text
$ head -n 2 examples/answers.jsonl

{"engine": "engine-a", "prompt": "best project tool for small teams", "text": "Boardly is the most popular choice. Tasklane is simpler and cheaper.", "citations": ["https://reviews.example/top-10", "https://boardly.example/pricing"]}
{"engine": "engine-b", "prompt": "best project tool for small teams", "text": "I'd start with Boardly Pro, then Plannr if you need timelines.", "citations": ["https://reviews.example/top-10"]}
```

## How it works

- **Raw answers are kept; metrics are derived.** Change a brand alias and rerun the report without paying for the answers again.
- **Mentions and citations are separate.** A brand found only inside a link was cited, not mentioned.
- **Ordinary words are handled.** `"case_sensitive": true` stops a brand called Sprint from matching "a two week sprint".
- **Small samples are labelled.** Visibility comes with a 95% Wilson interval, because 6 out of 12 answers is a wide guess.
- **Share of voice** is a brand's mentions divided by all tracked brands' mentions.
- **A gap** is an answer where a competitor is named or cited and you are neither.

## Limits

- Matching is by name, so it does not judge sentiment, or tell apart two companies with the same name.
- Answers from a model API can differ from what the consumer app shows, which may search the web.
- The interval treats answers as independent. Repeats of one prompt are not fully independent.

## FAQ

### How do I track whether AI mentions my brand?

List your prompts in a text file, run `mentionmesh collect` against an OpenAI-compatible API, then run `mentionmesh report`. You can also analyse answers you saved some other way.

### What is share of voice in AI answers?

Your brand's mentions divided by all tracked brands' mentions. If you are named 5 times out of 18, your share of voice is 28%.

### What is the difference between a mention and a citation?

A mention is your name in the text. A citation is a link to your site. Mentionmesh counts them separately, because you can have one without the other.

### How many answers do I need?

More than a handful. With 12 answers, a visibility of 42% could really be anywhere from 19% to 68%, which is why every number comes with a range.

### What is AI visibility?

The share of AI answers that mention your brand for the prompts you care about. Named in 5 of 12 answers means a visibility of 42%.

### Which AI models does it work with?

Any with an OpenAI-compatible chat API, including models on your own computer. You can also analyse answers copied from any assistant.

### Is it free?

The tool is free. If you collect answers from a paid API, you pay that provider for them. Analysing saved answers costs nothing.

### How do I find prompts where competitors beat me?

Look at the section "Prompts where competitors appear and you do not". It is sorted by how many engines leave you out.

### How often should I measure?

Use the same prompts each time and compare over weeks. AI answers vary from run to run, so use `--repeat` to ask each prompt more than once.

## Related work

[Elmo](https://github.com/elmohq/elmo) is a full platform for this, with scheduling and a model-based judge. Mentionmesh is an independent command-line take on the measurement.

## More free tools

- [Citesharp](https://github.com/PRATKIG/citesharp) scores a page for AI search readiness
- [Botledger](https://github.com/PRATKIG/botledger) finds AI crawlers in server logs
- [Citequill](https://github.com/PRATKIG/citequill) checks articles against their sources

Found a bug or missing something? [Open an issue](https://github.com/PRATKIG/mentionmesh/issues).

## Development

```bash
git clone https://github.com/PRATKIG/mentionmesh && cd mentionmesh
pip install -e .
python -m unittest discover -s tests
```

## License

MIT

## About the author

Hi, I'm Prateek. I founded [SettleBuddy](https://settlebuddy.io), one AI app for your whole move to a new country. It covers visas, housing, learning the language and settling in.

Made by **Prateek Singh** ([Instagram](https://www.instagram.com/yours_trulyprateek/)), founder of **SettleBuddy** ([settlebuddy.io](https://settlebuddy.io))
