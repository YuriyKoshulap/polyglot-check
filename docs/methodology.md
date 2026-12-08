# Methodology

## Purpose

Polyglot Check asks one practical question: **does the same language model behave reliably when an equivalent task is asked in different languages?**

The MVP covers English, Ukrainian, French and Polish. The bundled audit set is original and deliberately small. It is not an academic benchmark or a statistically representative measure of model quality.

## Audit design

The project contains 12 parallel test groups (48 prompts total) across:

- reasoning;
- instruction following;
- language form;
- terminology.

Each test uses a deterministic check so the result is reproducible and inspectable.

## Scores

### Task success
Percentage of individual language/test rows passed.

### Cross-language consistency
For each parallel test, Polyglot Check measures the gap between the best and worst language outcome.

- all languages pass → gap 0
- all languages fail → gap 0
- some pass and some fail → gap 100

Consistency = `100 - average test-level language gap`.

A model can therefore be consistently wrong, so consistency must be read together with task success.

### Overall multilingual reliability
`65% task success + 35% cross-language consistency`

This weighting is a project heuristic, not an industry standard.

## Limitations

- Small test set.
- Exact-match checks can be strict.
- The MVP does not automatically judge subtle naturalness, culture or register.
- The bundled demo responses are synthetic and are not results from a real model.
- The current project is an audit framework, not a scientific benchmark.
