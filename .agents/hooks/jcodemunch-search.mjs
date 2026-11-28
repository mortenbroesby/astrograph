import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

// Avoid starting Python for builds, edits, and other non-search commands.
// Upstream owns the index checks and the decision to deny a search.
const searchCommand =
  /^\s*\(?\s*(?:[A-Za-z_]\w*=(?:"[^"]*"|'[^']*'|\S*)\s+)*(?:command\s+)?(?:rg|grep|egrep|fgrep|ag|ack|find)\b/;

function applyUpstreamDecision(command, cwd) {
  const result = spawnSync("jcodemunch-mcp", ["hook-pretooluse"], {
    cwd,
    input: JSON.stringify({ tool_name: "Bash", cwd, tool_input: { command } }),
    encoding: "utf8",
    env: {
      ...process.env,
      JCODEMUNCH_ENFORCE: process.env.JCODEMUNCH_ENFORCE ?? "strict",
    },
    timeout: 15000,
  });
  if (result.status !== 0) {
    throw (
      result.error ??
      new Error("JCodeMunch hook failed with exit code " + result.status)
    );
  }
  process.stdout.write(result.stdout);
}

try {
  const { cwd = process.cwd(), tool_input: input = {} } = JSON.parse(
    readFileSync(0, "utf8"),
  );
  const command = input.command ?? input.cmd;
  if (typeof command === "string" && searchCommand.test(command)) {
    applyUpstreamDecision(command, resolve(cwd, input.workdir ?? "."));
  }
} catch (error) {
  process.stderr.write(error.message + "\n");
  process.exitCode = 1;
}
