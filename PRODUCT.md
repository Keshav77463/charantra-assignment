# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Existing Python document Q&A backend with local ChromaDB. The frontend uses
static HTML, CSS and JavaScript served by a local FastAPI application. This
implementation choice keeps startup to one Python command.

## Users

The candidate preparing for the Charantra internship interview, testing the
existing MVP on their Windows laptop.

## Product Purpose

Ask investor questions about a fictional deal pack, inspect the actual source
passages and locators, and run the sample questions against expected facts.
The user explicitly selected all three workflows.

## Operating Context

Local browser, local source files, existing CLI and Chroma index. Default
answers use local extraction. Optional model generation requires server-side
environment configuration and explicit selection.

## Capabilities and Constraints

Only permitted indexed documents may appear in the browser. Restricted source
names, text and original files must not be exposed by frontend routes. Preserve
the required batch CLI. Display actual run results, distinguish unavailable
answers from supported answers, and avoid presenting development scores as
held-out accuracy. Keep API credentials out of browser storage.

## Evidence on Hand

21 source files, 20 supplied questions and labels, 26 additional development
questions, source-located chunks, evaluation runner, and automated tests.
The companies and figures in the assignment are fictional.

## Product Principles

- Evidence is directly inspectable alongside an answer.
- Missing evidence is a visible outcome, not an invitation to guess.
- Controls invoke real backend behavior.
- The existing local application remains runnable without an API key.
