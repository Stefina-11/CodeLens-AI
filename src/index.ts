import { spawn } from "child_process";
import * as path from "path";

function runPythonAnalyze(filePath: string): Promise<any> {
  const cliPath = path.join(__dirname, "..", "codelens_ai", "cli.py");
  return new Promise((resolve, reject) => {
    const proc = spawn("python", [cliPath, filePath], { cwd: process.cwd() });
    let stdout = "";
    let stderr = "";
    proc.stdout.on("data", (d) => (stdout += d));
    proc.stderr.on("data", (d) => (stderr += d));
    proc.on("close", (code) => {
      if (code !== 0) return reject(new Error(stderr || `python exited ${code}`));
      try {
        resolve(JSON.parse(stdout));
      } catch (e) {
        reject(e);
      }
    });
  });
}

async function main() {
  const args = process.argv.slice(2);
  if (args[0] !== "analyze" || !args[1]) {
    console.log("Usage: node dist/index.js analyze <path-to-file>");
    process.exit(1);
  }
  const filePath = args[1];
  try {
    const res = await runPythonAnalyze(filePath);
    console.log("Analysis summary:");
    console.log(JSON.stringify(res, null, 2));
  } catch (e: any) {
    console.error("Analysis failed:", e.message || e);
    process.exit(1);
  }
}

if (require.main === module) {
  main();
}
