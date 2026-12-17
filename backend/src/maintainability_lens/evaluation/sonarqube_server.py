import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

# Why: pinned by digest so every scan and every Run uses the same analyzers; the tags these
# digests had on 2026-12-16 were sonar-scanner-cli:latest (SonarScanner CLI 8.5.0.16571) and
# sonarqube-mcp:latest. The server itself is sonarqube:26.12.0.136340-community.
SONAR_SCANNER_IMAGE = (
    "sonarsource/sonar-scanner-cli@sha256:"
    "8bb84373f00346f9a579adb7ccb2999f8cd050ab7167fa9ae08a16069de03c84"
)
SONARQUBE_MCP_IMAGE = (
    "sonarsource/sonarqube-mcp@sha256:"
    "f966f2e344b8848690b8a43774856b22288af683235d88c8039e8c81d055877c"
)
SCAN_TIMEOUT_SECONDS = 1800
MAXIMUM_MESSAGE_CHARACTERS = 500


class SonarQubeScanError(RuntimeError):
    pass


@dataclass(frozen=True)
class SonarQubeServer:
    url: str
    token_file: Path

    def read_token(self) -> str:
        return self.token_file.read_text().strip()


def find_sonarqube_project_key(checkout: Path) -> str:
    return checkout.name


def write_env_file(variables: dict[str, str], env_file: Path) -> Path:
    env_file.touch(mode=0o600)
    env_file.write_text("".join(f"{name}={value}\n" for name, value in variables.items()))
    return env_file


def build_scan_command(
    checkout: Path, server: SonarQubeServer, env_file: Path, cache_folder: Path
) -> list[str]:
    project_key = find_sonarqube_project_key(checkout)
    return [
        "docker",
        "run",
        "--rm",
        "--network",
        "host",
        "--env-file",
        str(env_file),
        "--volume",
        f"{checkout.resolve()}:/usr/src:ro",
        "--volume",
        f"{cache_folder.resolve()}:/opt/sonar-scanner/.sonar/cache",
        SONAR_SCANNER_IMAGE,
        f"-Dsonar.host.url={server.url}",
        f"-Dsonar.projectKey={project_key}",
        "-Dsonar.inclusions=**/*.py",
        "-Dsonar.scm.disabled=true",
        "-Dsonar.qualitygate.wait=true",
        f"-Dsonar.working.directory=/tmp/scannerwork/{project_key}",
    ]


def scan_checkout(checkout: Path, server: SonarQubeServer, cache_folder: Path) -> str:
    with tempfile.TemporaryDirectory() as folder:
        env_file = write_env_file({"SONAR_TOKEN": server.read_token()}, Path(folder) / "scan.env")
        try:
            completed = subprocess.run(
                build_scan_command(checkout, server, env_file, cache_folder),
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=SCAN_TIMEOUT_SECONDS,
            )
        except subprocess.TimeoutExpired as error:
            raise SonarQubeScanError(
                f"the scan of {checkout.name} timed out after {SCAN_TIMEOUT_SECONDS} s"
            ) from error
    if completed.returncode != 0 and "QUALITY GATE STATUS" not in completed.stdout:
        raise SonarQubeScanError(
            f"the scan of {checkout.name} failed: "
            f"{(completed.stdout + completed.stderr)[-MAXIMUM_MESSAGE_CHARACTERS:]}"
        )
    return find_sonarqube_project_key(checkout)


def build_mcp_server_config(
    server: SonarQubeServer, checkout: Path, folder: Path
) -> dict[str, object]:
    env_file = write_env_file(
        {
            "SONARQUBE_URL": server.url,
            "SONARQUBE_TOKEN": server.read_token(),
            "SONARQUBE_PROJECT_KEY": find_sonarqube_project_key(checkout),
            "SONARQUBE_READ_ONLY": "true",
            "TELEMETRY_DISABLED": "true",
        },
        folder / "sonarqube-mcp.env",
    )
    return {
        "command": "docker",
        "args": [
            "run",
            "--rm",
            "--interactive",
            "--init",
            "--network",
            "host",
            "--env-file",
            str(env_file),
            SONARQUBE_MCP_IMAGE,
        ],
    }
