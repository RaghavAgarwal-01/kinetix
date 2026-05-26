# kinetix/cli.py
import click
import yaml
import json
import requests

API_BASE = "http://localhost:8000"

@click.group()
def main():
    """Kinetix — Distributed ML Pipeline Orchestrator"""
    pass

@main.command()
@click.argument("pipeline_file", type=click.Path(exists=True))
def run(pipeline_file):
    """Submit a pipeline from a YAML file."""
    with open(pipeline_file) as f:
        config = yaml.safe_load(f)

    pipeline_name = config["name"]
    payloads = {
        task["name"]: task.get("payload", {})
        for task in config["tasks"]
    }

    click.echo(f"Submitting pipeline '{pipeline_name}'...")

    resp = requests.post(f"{API_BASE}/pipelines/run", json={
        "pipeline": pipeline_name,
        "payloads": payloads
    })

    if resp.status_code != 200:
        click.secho(f"Error: {resp.text}", fg="red")
        return

    data = resp.json()
    click.secho(f"Run started!", fg="green")
    click.echo(f"  run_id   : {data['run_id']}")
    click.echo(f"  pipeline : {data['pipeline']}")
    click.echo(f"  status   : {data['status']}")

@main.command()
@click.argument("run_id")
def status(run_id):
    """Check the status of a pipeline run."""
    resp = requests.get(f"{API_BASE}/runs/{run_id}")

    if resp.status_code == 404:
        click.secho(f"Run '{run_id}' not found.", fg="red")
        return

    data = resp.json()
    click.echo(f"\nRun: {data['run_id']}")
    click.echo(f"{'Task':<20} {'Status'}")
    click.echo("─" * 35)

    for task, s in data["tasks"].items():
        color = "green" if s == "SUCCESS" else "red" if s == "FAILED" else "yellow"
        click.secho(f"{task:<20} {s}", fg=color)

@main.command()
def pipelines():
    """List all registered pipelines."""
    resp = requests.get(f"{API_BASE}/pipelines")
    data = resp.json()
    click.echo("\nRegistered pipelines:")
    for name in data["pipelines"]:
        click.echo(f"  • {name}")

@main.command()
@click.argument("run_id")
@click.argument("task_name")
def result(run_id, task_name):
    """Get the result of a specific task in a run."""
    resp = requests.get(f"{API_BASE}/runs/{run_id}/result/{task_name}")

    if resp.status_code == 404:
        click.secho("Task or run not found.", fg="red")
        return

    data = resp.json()
    click.echo(f"\nTask   : {data['task']}")
    click.echo(f"Status : {data['status']}")
    click.echo(f"Result : {json.dumps(data['result'], indent=2)}")
@main.command()
@click.argument("prompt")
@click.option("--save", default=None, help="Save generated YAML to this path")
def generate(prompt, save):
    """Generate a pipeline from a natural language description."""
    click.echo(f"Generating pipeline for: '{prompt}'")

    resp = requests.post(f"{API_BASE}/pipelines/generate", json={"prompt": prompt})

    if resp.status_code != 200:
        click.secho(f"Error: {resp.text}", fg="red")
        return

    data = resp.json()
    click.secho(f"\nGenerated pipeline: '{data['pipeline_name']}'", fg="green")
    click.echo("\n" + data["yaml"])

    if save:
        with open(save, "w") as f:
            f.write(data["yaml"])
        click.secho(f"Saved to {save}", fg="cyan")