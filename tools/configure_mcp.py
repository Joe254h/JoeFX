"""Write machine-specific MCP configuration examples under private .runtime.

No global configuration, secrets, network requests or host settings are changed.
"""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
folder = root / '.runtime' / 'mcp'
folder.mkdir(parents=True, exist_ok=True)
command = Path(sys.executable).as_posix()
entry = (root / 'integrations' / 'mcp' / 'serve.py').as_posix()
config = {'mcpServers': {'joefx_research': {'command': command, 'args': [entry]}}}
(folder / 'mcp.json').write_text(json.dumps(config, indent=2) + '\n', encoding='utf-8')
(folder / 'codex.toml').write_text(
    '[mcp_servers.joefx_research]\ncommand = ' + json.dumps(command) +
    '\nargs = [' + json.dumps(entry) + ']\n', encoding='utf-8')
print(f'Configuration examples written to {folder}. See docs/TOOLING.md to connect a host.')
