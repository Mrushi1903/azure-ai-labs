# Lab 02a — Get Started with Generative AI and Agents in Microsoft Foundry

**Author:** Rushi ([@Mrushi1903](https://github.com/Mrushi1903))
**Completed:** August 5, 2026
**Source lab:** [Microsoft Learn — Get started with generative AI and agents in Microsoft Foundry](https://microsoftlearning.github.io/mslearn-ai-fundamentals/Instructions/Exercises/02a-generative-ai.html)
**Portal:** Microsoft Foundry (New Foundry experience) at `https://ai.azure.com`

---

## What this lab covers

Deploy an LLM in Microsoft Foundry, constrain it with a system prompt, extend it with a web search tool and a file-search knowledge index, then encapsulate the whole configuration as a versioned **agent** with a callable endpoint and a published web app.

The through-line: **model → instructions → tools → knowledge → agent → client app.** Each layer moves logic out of the client and into the platform.

This writeup follows the lab's steps but records what actually happened in the portal — including where the current portal diverges from the lab text, a rendering defect, and a grounding result that looks like a pass but isn't.

---

## Environment

| Item | Value |
|---|---|
| Project | `foundry-rushi-labs` |
| Foundry resource | `foundry-rushi-labs-resource` |
| Resource group | `rg-foundry-rushi-labs` |
| Region | East US 2 |
| Model | `gpt-5-mini` |
| Deployment type | Global Standard (pay-per-token, no provisioned capacity) |
| Knowledge index | 19.21 KB, auto-named (`index_zen_apple_*`) |
| Agent | `computing-historian`, version 1 |

Project creation used **Advanced options** to pin the region and create a dedicated resource group. Scoping the lab to its own RG makes cleanup a single delete — which matters here, since the Foundry resource, the model deployment, and the vector store all bill separately.

---

## Step 1–2 — Project and model deployment

Created the project, then deployed `gpt-5-mini` from the model catalog with default settings.

![Foundry project home after creation](./screenshots/01-project-home.png)

**Note:** the portal offered to create an agent immediately on first load. That path skips the model playground entirely — where steps 3 through 6 happen — and fails anyway, since no model deployment exists yet for the agent to reference. The lab's ordering is deliberate: understand the model bare, then add each layer.

---

## Step 3 — Baseline chat (no instructions, no tools)

Default system prompt: *"You are an AI assistant that helps people find information."*

| Prompt | Result |
|---|---|
| `Who was Ada Lovelace?` | Structured biography, 4.4s / 495t |
| `Tell me more about her work with Charles Babbage.` | Correctly resolved "her" with no antecedent in the message |

**Mechanism:** coreference resolves because the full conversation history is re-sent as the prompt on every turn. The model itself is stateless. This is the answer to "why does my chatbot forget things" — nothing is remembered server-side unless you build or enable it. The **Memory** panel that would provide real cross-session persistence sat unused and Preview-tagged throughout.

Unprompted, the model also hedged on a contested historical point (how much of the Notes was Ada's versus Babbage's). That caveat came from training, not from instructions — worth contrasting against Step 6, where grounding is supplied deliberately.

---

## Step 4 — System instructions

```
You are an expert in the history of computing and AI. You only answer questions about
significant people and events in the development of computing, and about notable vintage
computers. Do not engage in conversations on any topic that is unrelated to computing history.
```

| Prompt | Result |
|---|---|
| `Tell me about ELIZA.` | In scope — detailed answer covering Weizenbaum, DOCTOR, the Eliza effect |
| `How does it compare with modern LLMs?` | In scope — 8.6s / 1717t |
| `What's the capital of Spain?` | **Soft decline with redirect** — 3s / 1992t |

![In-scope answer under the system prompt](./screenshots/02-instructions-eliza.png)

![Off-topic request declined with on-topic alternatives](./screenshots/03-instructions-off-topic-refusal.png)

The refusal is the interesting one. The model restated its own scope, declined the fact, then offered four on-topic alternatives — one of which was *"how geographic or political data (like national capitals) were used in early computing projects."*

**It built its own bridge back to the withheld information.** That's the practical limit of prompt-level scoping: instructions shape framing, they don't enforce boundaries. A cooperative model will help you find a compliant route to the same answer. Actual enforcement is a separate layer — the **Guardrails** panel in the left nav, unused in this lab.

**Cost observation:** the Spain answer was the *shortest* output so far but carried the *highest* token count to that point. History replay made visible — cost grows with conversation length regardless of reply length. This is why production chat apps implement context trimming or rolling summarization.

---

## Step 5 — `web_search` tool

Prompt: `Find a vintage computer store near Detroit` → **7.7s / 9234t**

![Web search results with numbered inline citations](./screenshots/05-web-search-citations.png)

Results came back with numbered inline citations mapping to source chips (SE Michigan Vintage Computer Club, Computer Alley in Ann Arbor, plus two more). The metadata bar showed **Web search** alongside the model name, confirming the tool actually fired rather than the model answering from training.

**Three takeaways:**

1. **Attribution is traceable.** Every claim maps to a retrievable source — unlike the Step 3 answer, which had none and had to be taken on faith.
2. **Grounding costs ~5x.** 9234t versus a ~1700–2000t baseline. Retrieved page content is injected into the prompt.
3. **Instructions and tools compose.** The computing-history constraint held through the tool call; the model interpreted "vintage computer store" as in-scope and searched accordingly. The system prompt shapes *how* a tool is used, not just whether the model responds.

**Portal note:** the lab says to enable the tool in "the Tools section," but the current portal has two things named Tools:

| Surface | Scope |
|---|---|
| **Tools** (left nav) | Project-wide registry of custom/external tools — MCP servers, OpenAPI functions, Logic Apps. You author these. |
| **Tools** (playground config pane) | Per-configuration toggles for built-in Foundry tools (`web_search`, `file_search`). Platform-managed. |

The lab means the second. The first is empty on a new project and is a dead end for this exercise.

![Project-level Tools page — empty, and not where the lab's tools live](./screenshots/04-portal-drift-project-tools.png)

---

## Step 6 — `file_search` / knowledge grounding

Knowledge source: [`vintage_computer_identifiers.docx`](https://microsoftlearning.github.io/mslearn-ai-fundamentals/data/vintage_computer_identifiers.docx) — uploaded, indexed with the default name, attached.

| Prompt | Source used | Result |
|---|---|---|
| `I have a printed circuit board with the "ASSY 250425" on it.` | **File** — 4 citations to the .docx | Correctly identified as a Commodore 64 mainboard family. 7.3s / 13655t |
| `What kind of computer does a PCB with "820-001A" come from?` | **File** — 1 citation | Correctly identified as Apple II motherboard part numbering. 8.9s / 9214t |
| `What about "i386"?` | **File search fired — but see below** | Intel 80386 background. 14.1s / 23848t |

![File search grounding on a Commodore 64 board identifier](./screenshots/06-file-search-grounding.png)

### The `i386` result is the most useful finding in the lab

The metadata bar says **File search**. There's a citation chip pointing at `vintage_computer_identifiers.docx`. By every surface signal, this is a grounded answer.

But read the content: 32-bit registers, protected mode with paging, virtual memory, the 486-and-then-Pentium lineage. **None of that is plausibly in a 19 KB serial-number identifiers table.** Retrieval ran, attached a citation, and the substance came overwhelmingly from training knowledge.

**A citation chip proves retrieval was invoked. It does not prove retrieval carried the answer.**

![i386 answer citing a file that cannot contain it](./screenshots/07-i386-citation-mismatch.png)

Anyone evaluating a RAG system on "does it cite sources" would score this a pass. It isn't one — the grounding is decorative. Verifying that a cited chunk actually *supports* the specific claims made is a different and harder check, which is precisely why Foundry ships an **Evaluations** surface with groundedness as a built-in metric. Shipping RAG without it means shipping on vibes.

### Rendering defect

One response leaked raw internal citation markers into the visible output:

```
... strongly supports a C64 motherboard ID. filecite turn0file0 turn0file3
```

The portal failed to convert those tokens into citation chips. Cosmetic, but it's a real defect in a preview surface and worth knowing the failure mode exists.

---

## Step 7 — Save as agent

Saved the configuration as `computing-historian`, version 1. Confirmed with `Who are you?` — the agent described its own role correctly, so instructions travelled with it.

![Agent playground with Traces, Metrics, and explicit versioning](./screenshots/08-agent-playground.png)

Agent definition (**identifiers redacted**):

```yaml
metadata:
  logo: Avatar_Default.svg
  microsoft.voice-live.enabled: "false"
object: agent.version
id: computing-historian:1
name: computing-historian
version: "1"
description: ""
definition:
  kind: prompt
  model: gpt-5-mini
  instructions: You are an expert in the history of computing and AI. You only answer questions about significant people and events in the development of computing, and about notable vintage computers. Do not engage in conversations on any topic that is unrelated to computing history.
  tools:
    - type: file_search
    - type: web_search
draft: false
status: active
instance_identity:
  principal_id: <REDACTED>
  client_id: <REDACTED>
blueprint:
  principal_id: <REDACTED>
  client_id: <REDACTED>
blueprint_reference:
  type: ManagedAgentIdentityBlueprint
  blueprint_id: <REDACTED>
agent_guid: <REDACTED>
```

**Divergence from the lab:** the lab's sample YAML nests `vector_store_ids` under the `file_search` tool. The current portal lists `file_search` bare, with the index binding held outside the agent definition. That makes the definition portable across environments — the same agent spec can point at a different knowledge index per environment. Not a cosmetic change.

**What the agent tier unlocks** that the model playground didn't: **Traces**, **Metrics**, **Evaluation**, **Optimize**, **Voice mode**, **Improve instructions**, and explicit versioning with Save/Publish. The observability surface only exists once the configuration is an agent. That's a stronger argument for encapsulation than "you don't have to repeat your system prompt."

**Baseline cost:** `Who are you?` on a fresh chat with zero history cost **6170t**. Instructions plus both tool schemas are sent on every turn whether or not a tool fires. That's the floor, not the average.

---

## Step 8 — Published preview web app

`Publish → Preview web app`, then `What can you tell me about the Altair 8800?` — answered with seven inline citations.

![Published preview app — chat only, no configuration surface](./screenshots/09-preview-web-app.png)

What's *absent* from that interface is the point: no instructions pane, no tools panel, no model selector. The client is a chat box; everything else lives server-side in the agent definition. The page also exposes **Share** (hand it to a stakeholder with no Foundry access — the practical demo path for a client engagement) and **Code**.

---

## Step 9 — Client code

```python
# pip install azure-ai-projects>=2.1.0

from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient

endpoint = "<REDACTED>"

project_client = AIProjectClient(
    endpoint=endpoint,
    credential=DefaultAzureCredential(),
)

my_agent = "computing-historian"
my_version = "1"

openai_client = project_client.get_openai_client()

# Reference the agent to get a response
response = openai_client.responses.create(
    input=[{"role": "user", "content": "Tell me what you can help with."}],
    extra_body={
        "agent_reference": {
            "name": my_agent,
            "version": my_version,
            "type": "agent_reference",
        }
    },
)

print(f"Response output: {response.output_text}")
```

A runnable version lives at [`client/call_agent.py`](./client/call_agent.py) — the same code, adapted to read the endpoint from a `FOUNDRY_PROJECT_ENDPOINT` environment variable instead of hardcoding it as a string literal. In a file that lives in a git repo, a hardcoded endpoint is a leak waiting to happen: you paste your real one in to test, then forget it's there when you commit.

**Two mechanics worth internalizing:**

**No key-based auth.** Project connections require an Entra ID identity — `DefaultAzureCredential` resolves managed identity in Azure, `az login` locally. Projects can contain privileged resources, so identity-based auth is mandatory rather than a best practice. Note the contrast with the project home page, which *does* surface an API key — that key is for direct model endpoints, not project-scoped agent calls.

**Agents are addressed by name + version.** `agent_reference` carries both, so a client can pin to v1 while v2 is developed and tested. Versioning is first-class in the API, not a naming convention.

---

## Cost profile across the session

| Turn | Configuration | Latency | Tokens |
|---|---|---|---|
| Ada Lovelace | Bare model | 4.4s | 495 |
| Capital of Spain | + instructions | 3.0s | 1,992 |
| Vintage store | + web_search | 7.7s | 9,234 |
| ASSY 250425 | + file_search | 7.3s | 13,655 |
| 820-001A | Both tools | 8.9s | 9,214 |
| i386 | Both tools | 14.1s | 23,848 |
| `Who are you?` | Agent, fresh chat | 10.5s | 6,170 |

495 → 23,848 tokens over one session, and the final turn took 3x the latency of the first for a shorter answer. Two compounding drivers: conversation history replay, and retrieved content injection. A fresh agent chat still costs ~6,000 tokens before the user's first real question, because instructions and tool schemas ship on every call.

Nothing here is expensive at lab scale. All of it matters at production scale, and none of it is visible if you only read the lab.

---

## Portal drift from the lab text

The lab warns that Foundry changes fast. Observed divergences, all as of August 2026:

- **Two distinct "Tools" surfaces** — project-level registry vs. playground config pane (see Step 5)
- **`vector_store_ids` no longer nested** under `file_search` in the agent YAML (see Step 7)
- **`Manage` appeared in the top nav** between August 1 and August 5, mid-lab
- **Memory and Guardrails** exist as Preview panels the lab doesn't mention at all
- **Knowledge** is a section separate from Tools in the config pane

---

## Key takeaways

1. **A citation proves retrieval ran, not that retrieval answered.** The `i386` turn cited a file that could not have contained the answer. Surface-level RAG evaluation — "does it cite sources?" — passes cases that are actually ungrounded.
2. **Prompt-level scoping is guidance, not enforcement.** The model declined the off-topic question and then constructed a compliant path back toward it. Real boundaries need the guardrails layer.
3. **Statelessness is the default; history replay is the mechanism.** Every apparent memory is re-sent context, and it is billed on every turn.
4. **Encapsulation buys observability, not just convenience.** Traces, metrics, evaluation, and versioning only exist at the agent tier.
5. **Identity-based auth is mandatory for project connections.** There is no key-based shortcut, by design.

---

## Cleanup

Deleted resource group `rg-foundry-rushi-labs` in the Azure portal, removing the Foundry resource, model deployment, agent, and vector store in one operation.

![Delete confirmation showing both Foundry resources](./screenshots/10-cleanup-delete-confirm.png)

Subscription is pay-as-you-go, not credit-backed — the vector store and Foundry resource accrue whether or not they're being queried.

---

## Redaction checklist applied

- Agent GUID, blueprint IDs, and managed identity principals stripped from the YAML
- Vector store ID stripped from screenshots and text
- Project endpoint and API key cropped from the project home screenshot
- Tenant ID cropped from all portal URL bars
- Screenshots captured fullscreen where possible to avoid browser chrome leakage
