# kinetix/llm.py
import os
import yaml
from groq import Groq
import json
from dotenv import load_dotenv
load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

SYSTEM_PROMPT = """
You are a pipeline configuration generator for Kinetix, a distributed ML pipeline orchestrator.

Given a user's description of a machine learning workflow, generate a valid Kinetix pipeline in YAML format.

CRITICAL: You MUST use these exact task names, spelled exactly as shown:
- load_data
- preprocess
- train
- evaluate

Do NOT invent new task names. Do NOT add suffixes like _task, _model, _data.
Only use tasks from the list above that are relevant to the user's request.

Output ONLY valid YAML. No prose, no markdown code fences, no explanation.

Schema:
name: <pipeline_name_in_snake_case>
tasks:
  - name: <exact task name from list above>
    dependencies: [<list of task names this depends on, empty list if none>]
    payload:
      <key>: <value>

Payload reference:
- load_data requires: file (string, e.g. "data.csv")
- preprocess requires: rows (integer, e.g. 1000)
- train requires: clean_rows (integer, e.g. 900)
- evaluate requires: accuracy (float, e.g. 0.85)

Rules:
1. Only use task names from the exact list above
2. Dependencies must form a valid DAG — no cycles
3. Pipeline name should be snake_case and descriptive
4. Payload values should be sensible defaults if not specified
"""
VALID_TASKS = {"load_data", "preprocess", "train", "evaluate"}
def generate_pipeline(prompt: str) -> dict:
    """
    Takes a natural language description, returns a parsed pipeline config dict.
    Raises ValueError if the LLM output isn't valid YAML or doesn't match schema.
    """
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",    
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user",   "content": prompt}
        ],
        temperature=0.2            
    )

    raw = response.choices[0].message.content.strip()

    if raw.startswith("```"):
        raw = "\n".join(raw.split("\n")[1:])   # remove first line (```yaml)
    if raw.endswith("```"):
        raw = "\n".join(raw.split("\n")[:-1])  # remove last line

    # Parse and validate
    try:
        config = yaml.safe_load(raw)
    except yaml.YAMLError as e:
        raise ValueError(f"LLM returned invalid YAML: {e}\n\nRaw output:\n{raw}")
    for task in config["tasks"]:
        if task["name"] not in VALID_TASKS:
            raise ValueError(
                f"LLM generated unknown task '{task['name']}'. "
                f"Valid tasks: {VALID_TASKS}"
            )
    # Basic schema validation
    if "name" not in config:
        raise ValueError("Generated pipeline missing 'name' field")
    if "tasks" not in config or not isinstance(config["tasks"], list):
        raise ValueError("Generated pipeline missing 'tasks' list")

    return config
def analyze_and_strategize(data_summary: dict) -> dict:
    """
    Given a dataset summary, LLM decides the ML strategy.
    Returns a strategy dict.
    """
    prompt = f"""
You are an expert ML engineer. Analyze this dataset summary and decide the best ML strategy.

Dataset summary:
{json.dumps(data_summary, indent=2)}

Respond with ONLY a JSON object, no prose, no markdown fences:
{{
  "target": "<column name to predict>",
  "problem": "<classification or regression>",
  "drop": ["<columns to drop — IDs, names, free text, leaky columns>"],
  "encode": ["<categorical columns to label encode>"],
  "scale": ["<numeric columns that need standard scaling>"],
  "reasoning": "<one sentence explaining your decisions>"
}}

Rules:
1. target must be one of the column names
2. problem is classification if target has low cardinality (<20 unique values) or is boolean/string, regression if continuous numeric
3. drop columns that are IDs, names, free text, or would cause data leakage
4. encode columns with dtype object/string that aren't being dropped
5. scale numeric columns with large value ranges (age, fare, income etc)
"""

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.1  # very low — we need deterministic structured output
    )

    raw = response.choices[0].message.content.strip()

    # Strip fences if present
    if raw.startswith("```"):
        raw = "\n".join(raw.split("\n")[1:])
    if raw.endswith("```"):
        raw = "\n".join(raw.split("\n")[:-1])

    try:
        strategy = json.loads(raw)
    except json.JSONDecodeError as e:
        raise ValueError(f"LLM returned invalid JSON: {e}\nRaw: {raw}")

    return strategy