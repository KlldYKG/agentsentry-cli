usage: agentsentry-cli [-h] [--version] COMMAND ...

Local security auditor for AI coding tool configs (Claude Code, Codex, Cursor,
MCP) and suspected secrets. Offline, report-only.

positional arguments:
  COMMAND
    scan      scan a directory for AI-config risks and suspected secrets
    explain   show a rule's risk, official evidence, applicable versions,
              negative-sample boundaries and remediation (P0-1)

options:
  -h, --help  show this help message and exit
  --version   show program's version number and exit
usage: agentsentry-cli scan [-h] [--format {terminal,json,sarif}]
                            [--output OUTPUT] [--baseline BASELINE]
                            [--update-baseline]
                            [--fail-on {none,low,medium,high,critical}]
                            [--max-file-bytes MAX_FILE_BYTES] [--list-rules]
                            [path]

positional arguments:
  path                  directory to scan

options:
  -h, --help            show this help message and exit
  --format {terminal,json,sarif}
                        report format: terminal / json / sarif (default:
                        terminal)
  --output OUTPUT       write the report to a file instead of stdout
  --baseline BASELINE   suppress findings whose fingerprint matches the given
                        baseline file
  --update-baseline     write the current findings to the baseline file given
                        by --baseline
  --fail-on {none,low,medium,high,critical}
                        lowest severity that triggers exit code 1 (default:
                        high)
  --max-file-bytes MAX_FILE_BYTES
                        skip files larger than this size in bytes (default:
                        1048576)
  --list-rules          list registered detector rules and exit (read-only
                        helper)
