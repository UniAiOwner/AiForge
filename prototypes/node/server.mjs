import { mkdir, readFile, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { McpServer } from "@modelcontextprotocol/server";
import { StdioServerTransport } from "@modelcontextprotocol/server/stdio";
import * as z from "zod/v4";

const server = new McpServer({
  name: "aiforge-m0-node-probe",
  version: "0.1.0",
});

server.registerTool(
  "aiforge_m0_node_probe",
  {
    description:
      "M0-only diagnostic: write and read a small marker under the Antigravity-provided PLUGIN_DATA directory. No workspace access.",
    inputSchema: z.object({
      message: z.string().trim().min(1).max(200),
    }),
  },
  async ({ message }) => {
    const dataRoot = process.env.PLUGIN_DATA;
    if (!dataRoot) {
      throw new Error("PLUGIN_DATA is not available; refusing to write elsewhere.");
    }

    const probeDir = join(dataRoot, "m0-probe");
    const markerPath = join(probeDir, "node-probe.json");
    const record = {
      runtime: "node",
      serverVersion: "0.1.0",
      message,
      writtenAt: new Date().toISOString(),
    };

    await mkdir(probeDir, { recursive: true });
    await writeFile(markerPath, JSON.stringify(record, null, 2), {
      encoding: "utf8",
      mode: 0o600,
    });
    const persisted = JSON.parse(await readFile(markerPath, "utf8"));

    return {
      content: [
        {
          type: "text",
          text: JSON.stringify({
            status: "ok",
            runtime: process.version,
            dataRootAvailable: true,
            markerRelativePath: "m0-probe/node-probe.json",
            persisted,
          }),
        },
      ],
    };
  },
);

const transport = new StdioServerTransport();
await server.connect(transport);
