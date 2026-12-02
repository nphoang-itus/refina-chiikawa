import { execFileSync } from "node:child_process";
import { writeFile } from "node:fs/promises";
import { argv } from "node:process";
import { URL } from "node:url";
import openapiTS, { astToString } from "openapi-typescript";

const schema = execFileSync(
  "uv",
  [
    "run",
    "--locked",
    "python",
    "-c",
    "import json; from app.main import create_app; print(json.dumps(create_app().openapi()))",
  ],
  {
    cwd: new URL("../../backend/", import.meta.url),
    encoding: "utf8",
    stdio: ["ignore", "pipe", "inherit"],
  },
);

const outputPath =
  argv[2] ?? new URL("../src/api/schema.d.ts", import.meta.url);
await writeFile(outputPath, astToString(await openapiTS(JSON.parse(schema))));
