# Agentic Second Brain

## Overview

Agentic Second Brain is a self-hosted, multi-agent knowledge
management system built with OpenClaw, Obsidian, Telegram and Python.

It combines conversational AI with a persistent Markdown knowledge
repository, allowing users to capture, organise and retrieve
practical information while maintaining control over their knowledge.

## Motivation

Throughout personal and professional development, valuable knowledge
is continuously acquired from books, courses, technical documentation,
software projects, professional experiences, social media, online
resources and conversations.

However, this information often becomes fragmented across different
platforms, documents and applications, making it difficult to retrieve
and reuse when needed.

Agentic Second Brain addresses this problem by providing a centralised
knowledge management system that reduces the friction between discovering
valuable information, preserving it and applying it to future projects
and decisions.

Its purpose is not to accumulate knowledge indiscriminately, but to
build a practical, evolving repository of selected information that
supports continuous learning, creativity and professional development.

## Methodological Foundations

The project is inspired by three complementary concepts:

- [Building a Second Brain](https://fortelabs.com/blog/basboverview/)
  by Tiago Forte: a methodology for personal knowledge management.
- [PARA](https://fortelabs.com/blog/para) by Tiago Forte:
  organising information into Projects, Areas, Resources and Archives.
- CODE by Tiago Forte: Capture, Organize, Distill and Express.

The architecture is also influenced by
[Andrej Karpathy's LLM Wiki pattern](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f),
which explores persistent knowledge repositories maintained by
language model agents.

Agentic Second Brain adapts these concepts through a human-controlled,
multi-agent workflow focused on practical knowledge management.

## Features

- Natural-language interaction through Telegram.
- Multimodal capture from text, images and references.
- Explicit, user-controlled Inbox processing.
- PARA-based knowledge organisation.
- Duplicate detection and note consolidation.
- Meaningful relationships between existing notes.
- Deterministic hierarchical index maintenance.
- Validated note storage and safe Inbox finalisation.
- Recoverable, explicitly requested note deletion.
- Explicit attachment retention and verified attachment relocation.
- Context-aware knowledge retrieval.
- Human approval for repository restructuring.
- Visual colour palettes and copyable external references.
- Persistent, editable Markdown notes.

## Architecture

Agentic Second Brain was developed as a specialised knowledge management
capability within an existing multi-agent system powered by OpenClaw.

The existing assistant acts as a general-purpose conversational interface
and orchestrator, handling multiple responsibilities through its own
skills and delegation to specialised agents when appropriate.

To integrate knowledge management without interfering with its existing
responsibilities, a dedicated agent was introduced:

- **Assistant:** the conversational entry point, responsible for
  interpreting user requests, delegating specialised operations and
  communicating their results.
- **Second Brain Agent:** a specialised agent responsible for capturing,
  organising and retrieving knowledge through dedicated skills and
  persistent instructions.

This repository focuses exclusively on the implementation of the Second
Brain Agent and its integration with the existing assistant. Other
capabilities of the broader agentic system are outside the scope of
this project.

For users starting with a new OpenClaw installation, this architecture
can also serve as the foundation of a personal multi-agent system,
with Second Brain as its first specialised capability. The primary
assistant can subsequently incorporate additional skills and agents
according to the owner's needs.

```mermaid
flowchart TD
    U[User] <-->|Natural language| T[Telegram]
    T <--> A[Assistant / Orchestrator]

    subgraph SB["Second Brain Agent"]
        C[Capture - Manage Inbox]
        O[Organise - Manage notes and index]
        R[Retrieve - Read only]
    end

    A <-->|Task delegation and results| SB
    SB <-->|Read / Write| V[(Markdown Vault)]
    U <-->|Browser via SSH tunnel| I["Obsidian Desktop - LinuxServer.io container"]
    I <-->|Read / Write| V
```

The architecture provides two complementary interaction mechanisms
over the same persistent knowledge repository:

- **Agentic interaction:** users delegate knowledge management operations
  through natural language, including information capture, organisation,
  consolidation and retrieval.
- **Direct interaction:** users can independently browse, verify, edit
  and manage their notes through Obsidian whenever necessary.

Obsidian runs on the VPS using the LinuxServer.io Docker image, which
provides browser access to the desktop application through an SSH tunnel.

The main advantage of this approach is that routine knowledge management
operations can be delegated to AI agents while preserving full user
control over the underlying information.

Knowledge remains accessible and editable independently of the agents,
conversational sessions and language models.

## Technology Stack

| Component                | Technology          |
| ------------------------ | ------------------- |
| Agent orchestration      | OpenClaw            |
| Language models          | OpenAI              |
| Conversational interface | Telegram            |
| Knowledge interface      | Obsidian            |
| Storage                  | Markdown            |
| Deterministic operations | Python 3.12+        |
| Dependency management    | uv and PyYAML       |
| Automated validation     | pytest and Ruff     |
| CI/CD                    | GitHub Actions, SSH |
| Infrastructure           | Docker and VPS      |
| Remote visual access     | SSH port forwarding |
| Knowledge methodology    | PARA and CODE       |

The model selection is configurable and is not part of the
knowledge storage format.

## Agent Design

### Assistant

The assistant interprets requests, delegates knowledge management
operations and communicates results and clarification questions.

It does not directly manage the knowledge vault.

The supplied assistant instructions are an integration fragment.
They extend the existing assistant without defining or replacing
its identity, role, or unrelated responsibilities.

### Second Brain

The specialised agent has three independent skills:

| Skill    | Responsibility                                                   |
| -------- | ---------------------------------------------------------------- |
| Capture  | Convert explicitly selected information into Inbox notes.        |
| Organise | Classify, consolidate, relate and discard notes; maintain the index.      |
| Retrieve | Search and apply stored information without modifying the vault. |

Persistent instructions define the agent's responsibilities,
operational boundaries and authorisation rules.

Formatting conventions are maintained separately from operational
procedures.

The skills delegate integrity-sensitive filesystem operations to
five deterministic Python scripts:

| Script                   | Responsibility                                 |
| ------------------------ | ---------------------------------------------- |
| `save_note.py`           | Validated note creation and content updates.   |
| `manage_attachment.py`   | Verified attachment storage and relocation.    |
| `discard_note.py`        | Recoverable removal of explicitly selected notes. |
| `finalise_inbox_note.py` | Verified removal of processed Inbox entries.   |
| `rebuild_index.py`       | Deterministic index generation and validation. |

The agent remains responsible for semantic decisions, classification,
consolidation, source associations, and verification of the information
transferred between notes.

## Knowledge Management

The repository follows Tiago Forte's PARA methodology:

- **Inbox:** information awaiting processing.
- **Projects:** information supporting defined objectives.
- **Areas:** ongoing responsibilities.
- **Resources:** reusable information and references.
- **Archives:** inactive information worth preserving.

A hierarchical index supports navigation, classification and
targeted retrieval.

The auxiliary directories `attachments/` and `trash/` are separate
from the PARA hierarchy. Their contents are not enumerated in the
index. Explicitly discarded notes remain recoverable in the trash;
permanent deletion and restoration are manual owner operations.

The directory structure is defined by the owner. The agent may
propose changes but requires explicit authorisation to apply them.

## Design Decisions

### Human-controlled knowledge management

Information is captured and processed only when explicitly requested.
Ordinary conversations and generated answers are not automatically
stored.

### Separation of responsibilities

Interaction, knowledge management and persistence are handled by
separate components.

### Selective context loading

Agents consult the relevant skills, conventions, index and notes
instead of loading the complete knowledge repository.

### File-based persistence

Knowledge is stored independently of conversational sessions and
model providers.

### Independent delegated operations

Delegated requests were verified to use independent sessions in
the reference deployment, reducing reliance on previous
conversational context.

### Instruction-driven workflows and deterministic operations

The system combines specialised agent instructions, skills,
configuration and knowledge organisation rules with deterministic
Python scripts.

The language model handles interpretation and knowledge-management
decisions. Scripts enforce predefined validation and integrity
requirements for sensitive filesystem operations.

## Usage Examples

### Capture

> Create a note with this colour palette for future web designs.

The agent extracts the colour values, preserves the source and
creates a structured note in the Inbox.

### Organise

> Process my Second Brain Inbox.

The agent classifies notes, consolidates duplicates, establishes
useful relationships and updates the index.

### Discard

> Delete the note about an old project idea.

The agent moves the selected note to the recoverable trash directory
and updates the index. Permanent deletion and restoration remain
manual owner operations.

### Retrieve

> Do I have a colour palette suitable for a dark sports website?

The agent retrieves relevant stored information and recommends
an appropriate reference.

### Clarification

When information does not fit an authorised destination, the agent
asks the owner for a decision instead of creating directories
autonomously.

## Functional Validation

The reference deployment was validated through manual,
end-to-end functional tests.

| Capability                             | Result |
| -------------------------------------- | ------ |
| Image-based capture                    | Passed |
| Note formatting                        | Passed |
| Hierarchical naming                    | Passed |
| Metadata preservation                  | Passed |
| PARA classification                    | Passed |
| Index maintenance                      | Passed |
| Visual design references               | Passed |
| Duplicate detection and consolidation  | Passed |
| Relationships between notes            | Passed |
| Retrieval from a new assistant session | Passed |
| Authorised structural changes          | Passed |
| Authenticated agent delegation         | Passed |
| Deterministic note capture             | Passed |
| Original source URL preservation       | Passed |
| Verified Inbox finalisation            | Passed |
| Recoverable discard and index update   | Passed |

The visual formatting of existing palette notes was also
successfully updated using revised formatting conventions.

These results combine initial functional tests and targeted
post-deployment validation of the deterministic workflows. They do not establish that every subsequent
change has been validated end to end or that the system has undergone
a comprehensive security audit.

### Automated Validation

The Python scripts have an automated pytest suite covering index
generation, note storage, attachment management, note discard, Inbox finalisation
and deployment receiver operations, including validation failures,
conflict handling and rollback.

From the repository root, with uv installed:

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest
bash -n scripts/deploy.sh
bash scripts/deploy.sh --check
```

Automated script tests do not replace functional validation of
agent behaviour, delegation, authentication, or deployment.

## Continuous Integration and Deployment

GitHub Actions provides continuous integration and an optional
deployment pipeline for the reference installation.

### Continuous Integration

The CI workflow runs automated tests, linting, formatting checks
and deployment package validation against Python 3.12 and 3.14
using uv and the committed dependency lockfile.

### Continuous Deployment

The CD workflow reuses CI and supports manual deployment and
opt-in automatic deployment on pushes to `main`.

Changes limited to `README.md` and `docs/` do not trigger automatic
deployment. Operational Markdown files, including agent instructions,
skills and conventions, remain eligible for deployment.

| Component            | Responsibility                                     |
| -------------------- | -------------------------------------------------- |
| `ci.yml`             | Automated quality checks.                          |
| `cd.yml`             | Deployment orchestration.                          |
| `deploy.sh`          | Package construction, validation and SSH transfer. |
| `deploy_receiver.py` | Production installation, backup and rollback.      |

The deployment pipeline implements restricted SSH access,
strict host key verification, an explicit file allowlist,
concurrency control, recovery backups and verification of
installed files.

The private vault, credentials, personal profiles and unrelated
agent configuration are excluded from deployment.

The receiver is installed separately on the VPS and contains
infrastructure-specific paths that must be adapted for other
installations.

See the [optional CI/CD setup](docs/setup.md#9-optional-cicd)
for configuration and deployment instructions.

## Repository Structure

```text
.github/
  workflows/
    ci.yml
    cd.yml
agents/
  assistant/
    AGENTS.md
  second-brain/
    AGENTS.md
    SOUL.md
    USER.example.md
    conventions/
    scripts/
      manage_attachment.py
      save_note.py
    skills/
      second-brain-capture/
      second-brain-organise/
        scripts/
          discard_note.py
          finalise_inbox_note.py
          rebuild_index.py
      second-brain-retrieve/
docs/
  setup.md
examples/
scripts/
  deploy.sh
  deploy_receiver.py
tests/
pyproject.toml
uv.lock
LICENSE
README.md
```

The public repository contains reusable agent instructions,
skills, formatting conventions, deterministic scripts, automated
tests and illustrative examples.

Personal notes, credentials, conversation histories and the
private operational vault are excluded.

## Getting Started

See the [setup guide](docs/setup.md) for deployment requirements,
agent configuration and vault initialisation.

See [examples](examples/) for illustrative knowledge organisation
and note formatting.

## Future Improvements

- Dedicated mobile interface.
- Additional knowledge management workflows driven by real needs.

## References

- [OpenClaw](https://openclaw.ai/)
- [Obsidian](https://obsidian.md/)
- [Agent Skills](https://agentskills.io/)
- [The PARA Method — Tiago Forte](https://fortelabs.com/blog/para)
- [LinuxServer.io Obsidian](https://docs.linuxserver.io/images/docker-obsidian/)

The project is inspired by the LLM Wiki pattern and adapted
to a human-controlled, file-based knowledge management workflow.

## License

This project's original instructions, skills, scripts, tests and
documentation are released under the [MIT License](LICENSE).

Third-party software retains its respective license.
