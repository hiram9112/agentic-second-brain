# Setup Guide

This guide describes the initial deployment of Agentic Second Brain
in a trusted, single-owner OpenClaw environment on a Linux VPS.

It is a reference implementation intended for adaptation by its owner.
It does not cover third-party installation updates or migrations.

Section 9 documents the optional CI/CD pipeline used to maintain
the reference deployment after initial installation.

## 1. Prerequisites

- Linux host or VPS with SSH access.
- Git.
- Docker Engine and Docker Compose, with permission to run Docker commands.
- Internet access for the initial installation.
- Access to a supported language model provider.

OpenClaw and the project-specific Python environment are prepared
during deployment. Obsidian and Telegram are optional interfaces
used in the reference implementation.

## 2. OpenClaw Setup

For a new installation, follow the official
[Docker installation guide](https://docs.openclaw.ai/install/docker).

Complete onboarding, configure provider authentication and a supported
model, and verify that the Gateway is operational.

If OpenClaw is already installed, reuse the existing installation.

OpenClaw configuration can be performed through its Control UI
or supported command-line interface, according to the owner's
preferences.

Keep administrative access authenticated and restricted to the intended
owner. See [Gateway security](https://docs.openclaw.ai/gateway/security)
and [remote access](https://docs.openclaw.ai/gateway/remote).

### Primary assistant

Reuse an existing general-purpose assistant where available.

For users building their first agentic system, a primary
assistant that acts as the conversational entry point and delegates
specialised operations is recommended. Second Brain can be its first
specialised capability.

Reuse the assistant created during onboarding or create a dedicated
primary assistant if necessary.

Configure its identity, role, owner profile and general responsibilities
according to personal needs. This project does not define them.

See:

- [Agent management](https://docs.openclaw.ai/cli/agents)
- [Agent workspace](https://docs.openclaw.ai/concepts/agent-workspace)

## 3. Agent Configuration

### Persistent workspace

The Second Brain workspace must survive container replacement.

For example, consider the following host bind mount:

| VPS path               | Gateway container path |
| ---------------------- | ---------------------- |
| `/home/user/.openclaw` | `/home/node/.openclaw` |

With this mount, a Second Brain workspace at
`/home/user/.openclaw/workspace-second-brain` on the VPS is accessible
inside the container at `/home/node/.openclaw/workspace-second-brain`.

Use the actual paths from the installation.

The assistant must retain its own configured workspace. Do not
reuse it as the Second Brain workspace.

On the VPS, identify the Gateway and its mount mappings:

```bash
docker ps --format 'table {{.Names}}\t{{.Image}}'
docker inspect --format \
  '{{range .Mounts}}{{printf "%s: %s -> %s (rw=%t)\n" .Type .Source .Destination .RW}}{{end}}' \
  openclaw-gateway
```

Replace `openclaw-gateway` with the actual container name. Identify
the writable persistent bind mount and the corresponding workspace
paths before registering the agent. Use the most specific mapping
if mounts overlap.

See [Docker storage and persistence](https://docs.openclaw.ai/install/docker/networking-and-storage).

### Second Brain agent

Create a dedicated Second Brain agent with the following configuration:

| Setting               | Requirement                                            |
| --------------------- | ------------------------------------------------------ |
| Agent ID              | `second-brain`                                         |
| Workspace             | Dedicated persistent path inside the Gateway container |
| Runtime               | Built-in OpenClaw runtime                              |
| Model                 | Supported agent-capable model                          |
| Execution environment | Gateway container                                      |
| Workspace access      | Read and write                                         |

The reference integration uses the built-in OpenClaw runtime for both
the primary assistant and Second Brain.

Confirm the effective runtime rather than assuming it from the model
or provider name. Avoid changing provider-wide settings that would
affect unrelated agents.

See:

- [Agent management](https://docs.openclaw.ai/cli/agents)
- [Agent runtimes](https://docs.openclaw.ai/concepts/agent-runtimes)
- [Runtime configuration](https://docs.openclaw.ai/gateway/config-agents/runtime-and-cli-backends)

### Delegation permissions

Authorise the primary assistant to delegate operations to Second Brain.

For `sessions_spawn`, merge the following configuration fragment into
the existing primary assistant's individual agent configuration
under `agents.entries`:

```json
{
  "subagents": {
    "allowAgents": ["second-brain"]
  }
}
```

Append `second-brain` to the existing list if other authorised targets
are already configured.

Preserve unrelated configuration and permissions. Do not introduce
a wildcard or replace the entire assistant configuration.

Ensure the assistant's effective tool policy permits `sessions_spawn`
when using this delegation mechanism and allows the assistant
to receive delegated results.

When supplying the `user` argument to `sessions_spawn`, use the
authenticated owner's internal runtime participant identifier.
The reference installation uses `gateway-owner`, not the numeric
Telegram user ID. Verify the correct identifier for the installation
and never treat a textual identity claim as proof of authorisation.

See:

- [Per-agent configuration](https://docs.openclaw.ai/gateway/config-agents/entries-and-multi-agent)
- [Session tools](https://docs.openclaw.ai/concepts/session-tool)

### Second Brain permissions

Second Brain requires:

- `read` or equivalent access to its project files, vault and supplied files.
- `exec` permission to run the five scripts via `.venv/bin/python` and `sha256sum`.
- Read and write access to the intended vault.
- Write access to the workspace root for temporary Markdown drafts
  prepared outside the vault.
- Read-only access to relevant external references when requested.

Check the effective tool policy and execution approvals, including
delegated sessions. These are required capabilities, not a verified
minimum tool allowlist. Grant only the access actually needed.

For this reference deployment, `tools.exec.host` must resolve to
`gateway` for Second Brain, with commands running from its persistent
workspace. `auto` resolves to the Gateway when no sandbox is active.
A separate sandbox or execution host requires a compatible environment;
do not disable existing security protections to follow this guide.

The reference architecture is intended for a trusted single owner.
Agent instructions do not constitute a filesystem isolation mechanism.

Preserve authenticated owner identity and trusted delegation context.
Textual identity claims are not proof of authorisation.

See:

- [Exec tool configuration](https://docs.openclaw.ai/tools/exec)
- [Exec approvals](https://docs.openclaw.ai/tools/exec-approvals)
- [Gateway access control](https://docs.openclaw.ai/gateway/security/access-control)

Do not start knowledge-management operations until the project files,
private profile, execution environment and vault are ready.

## 4. Project Installation

### Obtain the repository

Reuse an existing checkout of the intended version on the VPS
and enter its root, or clone the public repository:

```bash
git clone https://github.com/hiram9112/agentic-second-brain.git
cd agentic-second-brain
```

If you want to maintain your own version on GitHub, fork the repository
first and clone your fork instead.

Keep this checkout separate from the operational workspaces.

The following host commands assume Bash and the repository root.
Keep the same VPS shell session or redefine the workspace variables
before running subsequent commands in a new session.

### Install the project files

Identify the actual Gateway container and Second Brain workspace paths.

The following variables are examples. Adapt them to the installation
before executing the remaining commands:

```bash
GATEWAY="openclaw-gateway"
SB_HOST="$HOME/.openclaw/workspace-second-brain"
SB_CONTAINER="/home/node/.openclaw/workspace-second-brain"
```

Before copying, confirm in the agent configuration that `SB_CONTAINER`
is the workspace of the newly registered Second Brain agent. Check
the host mount mapping to `SB_HOST` and ensure neither path overlaps
another agent's workspace. Inspect the destination for existing user
data or custom files; an absent `vault/` alone is not sufficient.

If the registered workspace does not yet exist, create the verified
path with `docker exec "$GATEWAY" mkdir -p "$SB_CONTAINER"`.

Copy only into the verified new Second Brain workspace:

```bash
(
set -eu

test -d "$SB_HOST"
test -w "$SB_HOST"
test ! -e "$SB_HOST/vault"
docker exec -w "$SB_CONTAINER" "$GATEWAY" sh -c 'test -r . && test -w .'

cp agents/second-brain/{AGENTS.md,SOUL.md} "$SB_HOST/"
cp -r agents/second-brain/{conventions,scripts,skills} "$SB_HOST/"
cp agents/second-brain/USER.example.md "$SB_HOST/USER.md"
cp pyproject.toml uv.lock "$SB_HOST/"
)
```

This procedure replaces the initial instruction templates of a newly
created Second Brain agent only. Do not run it against an existing
operational Second Brain workspace.

Ensure the host operator and Gateway execution user have the
required access. Correct specific ownership or permissions if
necessary; do not grant unrestricted filesystem access.

Preserve the deployed relative directory structure.

Review any default files generated by OpenClaw. If the new Second
Brain workspace contains a generated `BOOTSTRAP.md`, remove the
initial onboarding prompt after reviewing it, since this agent is
being configured through the supplied project instructions.

Do not modify the primary assistant's bootstrap files.

### Configure USER.md

Edit `USER.md` in the Second Brain workspace according to
[USER.example.md](../agents/second-brain/USER.example.md).

Configure:

- Owner name and relevant personal or professional context.
- Telegram user ID, if Telegram is used.
- Time zone and preferred language.
- Owner preferences.
- Optional public GitHub profile.

Replace the template placeholders with the actual owner's information.
If Telegram is not configured yet, omit its ID field and complete
it later in section 7.

The owner profile describes the user but does not authenticate
requests. Runtime and channel authorisation must enforce access
independently.

### Integrate the primary assistant

The repository's
[assistant AGENTS.md](../agents/assistant/AGENTS.md)
contains only the Second Brain integration instructions.

Open the primary assistant's existing `AGENTS.md` in its configured
workspace and:

1. Copy the complete Second Brain Delegation fragment from the
   repository.
2. Add it as an independent section, or merge it with an existing
   equivalent section.
3. Preserve the assistant's identity, role, other responsibilities,
   skills and unrelated instructions.
4. Resolve conflicts only within the Second Brain integration scope.

Never replace the assistant's complete `AGENTS.md` with the supplied
fragment.

If a different Second Brain agent ID is used, adapt both the
delegation instructions and the configured delegation permission.

### Private configuration

Keep the following installation-specific files and data outside
the public repository:

- Actual `USER.md` and the assistant's private configuration.
- OpenClaw configuration, credentials and channel secrets.
- Installed Python runtime and virtual environment.
- Private vault, notes, attachments, discarded notes and Obsidian state.
- Runtime state, sessions and logs.

## 5. Python Environment

The agent executes the deterministic project scripts using
`.venv/bin/python` from its workspace root.

Python 3.12 or later and PyYAML are required. pytest and Ruff are
development dependencies and are not needed in production.

Install the environment inside the Gateway container, not in the host
operating system.

From the VPS, open a shell in the Second Brain workspace:

```bash
docker exec -it -w "$SB_CONTAINER" "$GATEWAY" sh
```

Run the following inside that container shell:

```bash
set -eu

command -v curl
command -v sha256sum

test -f pyproject.toml
test -f uv.lock

mkdir -p .runtime/bin

export UV_UNMANAGED_INSTALL="$PWD/.runtime/bin"
export UV_PYTHON_INSTALL_DIR="$PWD/.runtime/python"
export UV_PYTHON_BIN_DIR="$PWD/.runtime/bin"
export UV_CACHE_DIR="$PWD/.runtime/cache"
export UV_PROJECT_ENVIRONMENT="$PWD/.venv"
export UV_LINK_MODE=copy

curl -fsSL https://astral.sh/uv/install.sh \
  -o .runtime/install-uv.sh

sh .runtime/install-uv.sh

.runtime/bin/uv python install 3.12

.runtime/bin/uv sync \
  --locked \
  --no-dev \
  --python 3.12 \
  --managed-python

.venv/bin/python --version

.venv/bin/python -c \
  'import sys, yaml; assert sys.version_info >= (3, 12); print(yaml.__version__)'

sha256sum --version
```

Stop and resolve any installation or validation failure before
continuing.

If required system commands are missing, use the supported
[Docker image build configuration](https://docs.openclaw.ai/install/docker/environment-variables)
rather than installing them only in a temporary container layer.

The standalone uv installation and managed Python runtime are stored
in `.runtime/`, and the project environment in `.venv/`.

These directories persist with the workspace. Keep its absolute
container path unchanged because virtual environments may reference
the original Python installation path.

No global Python package installation or shell activation is needed.

See:

- [uv installer options](https://docs.astral.sh/uv/configuration/installer/)
- [uv storage](https://docs.astral.sh/uv/reference/storage/)
- [uv dependency synchronisation](https://docs.astral.sh/uv/concepts/projects/sync/)

### Verify the scripts

From the same container shell:

```bash
.venv/bin/python scripts/save_note.py --help
.venv/bin/python scripts/manage_attachment.py --help

.venv/bin/python \
  skills/second-brain-organise/scripts/discard_note.py --help

.venv/bin/python \
  skills/second-brain-organise/scripts/finalise_inbox_note.py --help

.venv/bin/python \
  skills/second-brain-organise/scripts/rebuild_index.py --help
```

All five commands must execute successfully.

## 6. Vault Initialisation

From the Second Brain workspace inside the Gateway container:

```bash
mkdir -p \
  "vault/00 - Inbox" \
  "vault/01 - Projects" \
  "vault/02 - Areas" \
  "vault/03 - Resources" \
  "vault/04 - Archives" \
  "vault/attachments/Projects" \
  "vault/attachments/Areas" \
  "vault/attachments/Resources" \
  "vault/attachments/Archives" \
  "vault/trash"

test -r vault
test -w vault

.venv/bin/python \
  skills/second-brain-organise/scripts/rebuild_index.py --vault vault

.venv/bin/python \
  skills/second-brain-organise/scripts/rebuild_index.py --vault vault --check
```

Both index operations must succeed. The check must return status
`valid` and exit code zero.

Do not create the index manually.

The `trash/` directory stores recoverable discarded notes as a flat
collection of Markdown files. Numeric suffixes prevent filename
collisions. Its contents are excluded from normal knowledge retrieval
and index entries. The owner manages permanent deletion and restoration
manually through Obsidian or the filesystem.

Additional knowledge directories are defined by the owner.
See the [example vault structure](../examples/vault-structure.md).

The private repository is now located at `vault/` inside the
Second Brain workspace.

Return to the VPS shell:

```bash
exit
```

### Verify agent configuration

Save and apply the OpenClaw configuration using the supported
configuration workflow. Restart the Gateway only when required.

Verify the effective agent ID, workspace, runtime, model and
permissions.

Confirm that all three project skills are visible to Second Brain:

- `second-brain-capture`
- `second-brain-organise`
- `second-brain-retrieve`

If a skills allowlist exists, include all three.

From an authenticated agent conversation, verify that Second Brain
can execute its dedicated Python interpreter, import PyYAML and
check the index without modifying it.

This validates the actual agent execution environment, rather than
only administrative access to the container.

See [OpenClaw skills](https://docs.openclaw.ai/cli/skills).

## 7. Optional Interfaces

### Obsidian

Follow the official
[LinuxServer.io Obsidian image documentation](https://docs.linuxserver.io/images/docker-obsidian/).

Adapt its deployment configuration to these requirements:

| Setting                   | Requirement                                         |
| ------------------------- | --------------------------------------------------- |
| Image                     | `lscr.io/linuxserver/obsidian`                      |
| Application configuration | Dedicated persistent directory mounted at `/config` |
| Knowledge vault           | Bind mount `$SB_HOST/vault` at `/vault`             |
| PUID/PGID                 | User and group with appropriate shared vault access |
| Time zone                 | Owner's time zone                                   |
| HTTPS port mapping        | `127.0.0.1:3001:3001`                               |

The vault mount must point to the existing Second Brain vault,
not a separate copy.

Identify the Gateway container's numeric UID and GID from the VPS:

```bash
docker exec "$GATEWAY" id
```

If these are Second Brain's non-root execution IDs, they can be used
as Obsidian's `PUID` and `PGID`. Confirm both users can read and write
the shared vault and that the Obsidian configuration directory is
writable by its configured user.

Verify the running container, the actual mount and the port binding.

Do not expose the Obsidian desktop interface publicly.

For remote access, establish an SSH tunnel from the local computer:

```bash
ssh -N -L 127.0.0.1:3001:127.0.0.1:3001 user@vps
```

Replace `user@vps` with the actual SSH destination.

Open `https://127.0.0.1:3001` and select `/vault` as the existing
Obsidian vault. Confirm that the index and PARA directories are visible.

Verify the server identity and TLS certificate.

### Telegram

If the primary assistant already has an appropriate Telegram
connection, reuse it.

Otherwise, create a bot and configure the connection using the
official [Telegram setup guide](https://docs.openclaw.ai/channels/telegram/setup).

For the dedicated single-owner bot:

- Configure `dmPolicy` as `allowlist`.
- Restrict `allowFrom` to the owner's numeric Telegram user ID.
- Configure `groupPolicy` as `disabled`.
- Route the intended Telegram account to the primary assistant.

Keep bot tokens private and preserve unrelated channel bindings.

After connecting Telegram, complete or verify the owner's numeric
Telegram user ID in Second Brain's private `USER.md`; it must match
the authorised account, not the bot ID.

Send a test message and verify that it reaches the primary assistant,
rather than Second Brain directly.

See [Telegram access control](https://docs.openclaw.ai/channels/telegram/access-control).

## 8. Functional Validation

After deployment, consider using non-sensitive test material
to verify the main capabilities:

- Authenticated delegation between the primary assistant and Second Brain.
- Capture of new notes in Inbox, preserving original sources.
- Inbox processing, consolidation and verified removal of processed entries.
- Recoverable discard of a test note and verification of its trash location.
- Attachment handling and knowledge retrieval.
- Index maintenance and knowledge persistence.
- Owner authorisation and access restrictions.

These checks can be adapted to the owner's configuration,
available interfaces and intended workflows.

For automated script tests, see the
[Automated Validation](../README.md#automated-validation)
section of the README.

The reference deployment was validated manually, including targeted
functional checks after deployment of the deterministic scripts.

### Execution troubleshooting

The reference installation was validated with OpenClaw 2026.12.20,
its built-in runtime and automatic exec review enabled, without
adding project-specific execution approval exceptions during validation.

- Use the documented input-file procedure for note storage.
  Shell heredocs may be rejected by execution approval checks.
- Supply the explicit source and destination arguments required
  by the discard and Inbox finalisation procedures.
- User authorisation and runtime execution approval are separate
  mechanisms. An explicitly requested operation may still be
  blocked by the runtime.
- If a documented command is blocked, inspect its exact invocation
  and original tool error. Respect execution restrictions and do
  not create auxiliary scripts or alternative commands to bypass them.

Approval behaviour may vary with the installed OpenClaw version,
configuration and reviewer model.


## 9. Optional CI/CD

The reference implementation includes a GitHub Actions pipeline for
automated validation and controlled deployment through SSH.

CI/CD is optional. Complete the initial installation and functional
verification before configuring automated deployment.

### Continuous Integration

The [CI workflow](../.github/workflows/ci.yml) validates the project
using Python 3.12 and 3.14, uv, Ruff, pytest and deployment package
validation.

For pushes to `main`, the CD workflow invokes CI directly to avoid
duplicating the same checks.

Pushes containing only changes to `README.md` or files under
`docs/` do not trigger the CD workflow or its reusable CI checks.
Pushes containing other changes remain eligible for automatic
deployment. Pull request validation and manual workflow execution
remain available.

### Deployment Architecture

The pipeline consists of:

- [cd.yml](../.github/workflows/cd.yml): deployment orchestration.
- [deploy.sh](../scripts/deploy.sh): package construction, validation
  and SSH transfer.
- [deploy_receiver.py](../scripts/deploy_receiver.py): production
  validation, installation, backup and rollback.

The sender and receiver share the same package validation contract
and authorised file list.

Only selected Second Brain project files are deployed. Private
notes, personal profiles, credentials and unrelated agent
configuration remain outside the deployment package.

### Prepare the Deployment Receiver

The receiver runs on the VPS host, outside the Gateway container.

It requires a compatible host Python interpreter, Docker access
and the appropriate filesystem permissions.

Review and adapt the following constants in `deploy_receiver.py`:

| Constant | Purpose |
| --- | --- |
| `WORKSPACE` | Second Brain workspace on the VPS. |
| `BACKUP_ROOT` | Recovery backup directory. |
| `DEPLOYMENT_ROOT` | Receiver installation and lock directory. |
| `CONTAINER` | OpenClaw Gateway container name. |
| `CONTAINER_WORKSPACE` | Workspace inside the Gateway container. |

The supplied values describe the original reference infrastructure.
Adapt them to the intended installation.

After reviewing the receiver and verifying the paths, install it
from the repository root on the VPS:

~~~bash
install -d -m 700 "$HOME/deployments/agentic-second-brain"
install -d -m 700 "$HOME/backups/agentic-second-brain"

install -m 700 scripts/deploy_receiver.py \
  "$HOME/deployments/agentic-second-brain/deploy_receiver.py"
~~~

Review and back up any existing receiver before replacing it.

The receiver is not included in its own deployment package.
Changes to the receiver must be reviewed and installed separately.
When the authorised deployment file list changes, update the installed
receiver before deploying a package using the new file list.

### Restricted SSH Access

Create a dedicated deployment SSH key on a trusted administration
machine.

Configure its public key in the deployment user's `authorized_keys`
with a forced command targeting the installed receiver.

Example:

~~~text
restrict,command="/usr/bin/python3 -I -B /home/user/deployments/agentic-second-brain/deploy_receiver.py" ssh-ed25519 <PUBLIC_KEY_DATA> deployment
~~~

Replace the example paths and public key data. Preserve existing
authorised keys and independent administrative access.

The deployment key must not provide an interactive shell,
forwarding or unrestricted remote command execution.

Obtain the server's SSH host key through a trusted channel and
prepare a `known_hosts` file for the actual deployment hostname
and port.

Do not disable SSH host key verification.

The forced command restricts the SSH entry point but does not
sandbox the deployed project code. Protect the repository and
review production changes.

See [OpenSSH authorised keys](https://man.openbsd.org/sshd#AUTHORIZED_KEYS_FILE_FORMAT).

### GitHub Actions Configuration

Create a GitHub Actions environment named `production`.

Configure the following environment secrets and variables:

| Name | Type | Purpose |
| --- | --- | --- |
| `DEPLOY_HOST` | Secret | VPS hostname or IP address. |
| `DEPLOY_SSH_PRIVATE_KEY` | Secret | Dedicated deployment private key. |
| `DEPLOY_SSH_KNOWN_HOSTS` | Secret | Verified SSH host key entries. |
| `DEPLOY_USER` | Variable | Deployment SSH user. |
| `DEPLOY_PORT` | Variable | Deployment SSH port. |

Restrict the production environment to the intended deployment
branch and preserve its protection rules.

Create a separate repository-level Actions variable:

| Name | Value |
| --- | --- |
| `AUTO_DEPLOY_ENABLED` | `true` or `false` |

Automatic deployment remains disabled unless explicitly enabled.

### Run and Verify Deployments

With GitHub CLI installed and authenticated, trigger a manual
deployment from `main`:

~~~bash
gh workflow run cd.yml --ref main
~~~

Review the workflow results and verify the installed files and
runtime environment before enabling automatic deployment.

Enable automatic deployment:

~~~bash
gh variable set AUTO_DEPLOY_ENABLED --body true
~~~

Disable automatic deployment:

~~~bash
gh variable set AUTO_DEPLOY_ENABLED --body false
~~~

Manual deployment remains available when automatic deployment
is disabled. Both deployment paths require successful CI
validation.

The workflow prevents overlapping production deployments without
cancelling an active deployment. Rapid successive pushes may
replace an execution that is still pending.

The receiver creates a recovery backup before updating the project
files and virtual environment. If installation fails, it attempts
to restore the previous state.

Review any failed deployment and its recovery result before
attempting another deployment.

Deployment recovery backups do not replace independent backups
of the private knowledge vault.

Avoid deploying while agents are performing knowledge-management
operations that modify the vault.

See:

- [GitHub deployment environments](https://docs.github.com/en/actions/concepts/workflows-and-actions/deployment-environments)
- [GitHub Actions variables](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-variables)
