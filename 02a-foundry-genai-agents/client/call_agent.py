"""
Call the `computing-historian` agent in a Microsoft Foundry project.

Setup:
    pip install "azure-ai-projects>=2.1.0" azure-identity
    az login
    export FOUNDRY_PROJECT_ENDPOINT="https://<your-resource>.services.ai.azure.com/api/projects/<your-project>"

Usage:
    python call_agent.py "Tell me about the Altair 8800"

Auth note: project connections do not support key-based auth. DefaultAzureCredential
resolves an Entra ID identity -- managed identity when running in Azure, `az login`
credentials when running locally.
"""

import os
import sys

from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient

AGENT_NAME = "computing-historian"
AGENT_VERSION = "1"


def main() -> int:
    endpoint = os.environ.get("FOUNDRY_PROJECT_ENDPOINT")
    if not endpoint:
        print("Set FOUNDRY_PROJECT_ENDPOINT first.", file=sys.stderr)
        return 1

    prompt = " ".join(sys.argv[1:]) or "Tell me what you can help with."

    project_client = AIProjectClient(
        endpoint=endpoint,
        credential=DefaultAzureCredential(),
    )
    openai_client = project_client.get_openai_client()

    response = openai_client.responses.create(
        input=[{"role": "user", "content": prompt}],
        extra_body={
            "agent_reference": {
                "name": AGENT_NAME,
                "version": AGENT_VERSION,
                "type": "agent_reference",
            }
        },
    )

    print(response.output_text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
