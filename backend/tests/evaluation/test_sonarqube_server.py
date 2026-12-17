from pathlib import Path

from maintainability_lens.evaluation.sonarqube_server import (
    SonarQubeServer,
    build_mcp_server_config,
    build_scan_command,
)


def test_a_scan_reads_the_checkout_read_only_and_keys_the_project_by_its_folder(
    tmp_path: Path,
) -> None:
    checkout = tmp_path / "httpx-7cff5f79bc78-P19"
    server = SonarQubeServer("http://127.0.0.1:9100", tmp_path / "token")

    command = build_scan_command(checkout, server, tmp_path / "scan.env", tmp_path / "cache")

    assert f"{checkout}:/usr/src:ro" in command
    assert "-Dsonar.projectKey=httpx-7cff5f79bc78-P19" in command
    assert "-Dsonar.host.url=http://127.0.0.1:9100" in command
    assert not any(argument.startswith("-Dsonar.token") for argument in command)


def test_the_mcp_server_gets_the_token_and_project_from_a_private_env_file(
    tmp_path: Path,
) -> None:
    token_file = tmp_path / "token"
    token_file.write_text("squ_secret\n")
    server = SonarQubeServer("http://127.0.0.1:9100", token_file)

    config = build_mcp_server_config(server, tmp_path / "rich-3a109ccdffe5-P02", tmp_path)

    arguments = [str(argument) for argument in config["args"]]  # type: ignore[attr-defined]
    env_file = Path(arguments[arguments.index("--env-file") + 1])
    assert "squ_secret" not in " ".join(arguments)
    assert env_file.stat().st_mode & 0o077 == 0
    assert env_file.read_text().splitlines() == [
        "SONARQUBE_URL=http://127.0.0.1:9100",
        "SONARQUBE_TOKEN=squ_secret",
        "SONARQUBE_PROJECT_KEY=rich-3a109ccdffe5-P02",
        "SONARQUBE_READ_ONLY=true",
        "TELEMETRY_DISABLED=true",
    ]
