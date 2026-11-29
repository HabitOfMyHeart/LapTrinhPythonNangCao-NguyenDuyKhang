import click

from ..extensions import db
from ..models import AiChunk
from .indexing import index_resources


def register_ai_cli(app):
    @app.cli.group("ai")
    def ai():
        """Index approved resources; never prints API keys."""

    @ai.command("index-resources")
    def index():
        click.echo(index_resources())

    @ai.command("rebuild")
    def rebuild():
        click.echo(index_resources(rebuild=True))

    @ai.command("status")
    def status():
        click.echo(
            {
                "provider": app.config["LLM_PROVIDER"],
                "router": app.config["OPENROUTER_MODEL"],
                "key_configured": bool(app.config["OPENROUTER_API_KEY"]),
                "chunks": db.session.scalar(db.select(db.func.count(AiChunk.id))),
            }
        )
