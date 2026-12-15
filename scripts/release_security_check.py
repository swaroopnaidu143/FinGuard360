from pathlib import Path
import re
import subprocess

result = subprocess.run(
    [
        "git", "ls-files",
        "--cached", "--others",
        "--exclude-standard", "-z"
    ],
    capture_output=True,
    check=True
)

files = sorted(set(
    p for p in result.stdout.decode("utf-8").split("\0")
    if p
))

patterns = {
    "Private key": re.compile(
        r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"
    ),
    "GitHub token": re.compile(
        r"gh[pousr]_[A-Za-z0-9]{30,}"
    ),
    "OpenAI-style key": re.compile(
        r"sk-[A-Za-z0-9_-]{30,}"
    ),
    "AWS access key": re.compile(
        r"AKIA[A-Z0-9]{16}"
    ),
    "JWT token": re.compile(
        r"eyJ[A-Za-z0-9_-]{10,}\."
        r"[A-Za-z0-9_-]{10,}\."
        r"[A-Za-z0-9_-]{10,}"
    ),
}

findings = []

for name in files:
    path = Path(name)

    if not path.is_file():
        continue

    if path.name in {".env", ".env.docker"}:
        findings.append((name, "Environment secrets"))
        continue

    if path.stat().st_size > 95 * 1024 * 1024:
        findings.append((name, "Oversized file"))
        continue

    if path.suffix.lower() not in {
        ".py", ".ts", ".tsx", ".js", ".jsx",
        ".json", ".yaml", ".yml", ".md", ".txt",
        ".ini", ".conf", ".sql", ".ps1"
    }:
        continue

    content = path.read_text(
        encoding="utf-8",
        errors="replace"
    )

    for label, pattern in patterns.items():
        if pattern.search(content):
            findings.append((name, label))

if findings:
    print("Release review required:")

    for name, reason in findings:
        print(f"  {name}: {reason}")

    raise SystemExit(1)

print(f"Scanned {len(files)} publishable files.")
print("Basic secret and file-size checks passed.")