# Verification Design

Patterns and principles for verifying the work of AI agents. Published at [verificationdesign.com](https://verificationdesign.com).

## The problem

Agentic systems fail in a recognizable way: the agent says done, and the work is not done. Asking the model to review its own output does not fix this; the review inherits the blind spots that produced the error. Reliable systems route verification through external, executable signals instead: tests, comparators, baselines, and judges that are themselves measured. The evidence behind that position, with citations, lives in [`verification_design.md`](verification_design.md).

## What is here

- [`verification_design.md`](verification_design.md): nine principles for verification design, presented as a curated position paper. Every empirical claim carries an inline citation and a matching row in the References table. New evidence is held in `research/synthesis.md` until folded by the maintainer.
- [`ai-design-patterns/`](ai-design-patterns/): a catalog of 20 pattern cards in three families (Context and State, Verification, Orchestration). Cards follow the canonical Problem, Forces, and Solution pattern form, with GoF's Intent and Related Patterns. Each card pairs a Pattern with an Antipattern, names the failure it controls, and states the observable signal it produces. Pattern code is Python, standard library only, and must execute.
- [`verificationdesign/`](verificationdesign/): the Astro site that publishes both. The site reads cards directly from the catalog; there is no second copy of the content.
- [`skills/`](skills/README.md): Agent Skills for verification design and audit.
- [`research/`](research/): the supply chain for the principles. Mechanical arXiv discovery, first-pass triage, and graded source reviews, in that order, before anything reaches the canonical doc.

## Try it

`verification-design` writes verification requirements and checks, and `verification-audit` checks an existing artifact against the principles, both using a pinned catalog snapshot so you can start without reading every card. The snapshot is pinned at each skills release, so it can trail the published catalog.

With Python 3.11 or later, clone the repository and copy the two skills into your Claude Code project.

```bash
git clone https://github.com/verificationdesign/verificationdesign.git
cd verificationdesign
mkdir -p /path/to/project/.claude/skills
cp -R skills/verification-design skills/verification-audit /path/to/project/.claude/skills/
```

In Claude Code, append a scope to either command.

- `/verification-design the local release script's completion check`
- `/verification-audit the local release script's completion check`

In Codex, copy the two skills into `.agents/skills/` instead, then use `$verification-design` or `$verification-audit` with the same scope.

Invocation is explicit-only by default. See the [skills README](skills/README.md) for hosts, configuration, and guarantees.

## The repo enforces its own rules

The thesis here is that "looks good" is not verification, so this project does not get to use "looks good" on itself.

- [`ai-design-patterns/constitution.json`](ai-design-patterns/constitution.json) defines the editorial rules: required card sections, a closed vocabulary for determinism claims, and a banned-words list for vague language.
- [`ai-design-patterns/scripts/lint_patterns.py`](ai-design-patterns/scripts/lint_patterns.py) fails any card that breaks those rules.
- [`ai-design-patterns/scripts/run_card_code.py`](ai-design-patterns/scripts/run_card_code.py) executes every card's Pattern code block under a bare Python 3.13 and fails unless a load-bearing assertion actually runs.
- [`research_tools/verify.py`](research_tools/verify.py), run as `python3 -m research_tools verify`, checks link liveness, citation and reference balance, provenance of every dated update, and that the synthesis holding area is append-only.
- CI runs all of the above and refuses to deploy the site on any failure. A deployed site is a passing site by construction.

## Running the checks

```
make check         # full repo verification + full site verification
make verify-local  # mechanical checks without network
```

The full runbook, including the research workflow and site verification loop, is in [`MAINTAINING.md`](MAINTAINING.md).

## License

Code is MIT. Written content (the principles, the cards, the research notes) is CC BY 4.0, attributed to "Verification Design (verificationdesign.com)". Code samples inside the pattern cards are CC0: paste them without attribution. Details in [`LICENSE-CONTENT.md`](LICENSE-CONTENT.md).
