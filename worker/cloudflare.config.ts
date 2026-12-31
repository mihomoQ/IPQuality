import { bindings, defineConfig } from "cf/config";
import * as entrypoint from "./src/index.ts" with { type: "cf-worker" };

export default defineConfig({
  worker: {
    name: "ipquality-counter",
    entrypoint,
    compatibilityDate: "2026-12-31",
    domains: ["hits.aa.jp.eu.org"],
    workersDev: false,
    previewUrls: false,
    env: {
      DB: bindings.d1({
        name: "ipquality-counter",
        id: "c9d5035c-cbf9-4bd0-a353-e1f255bcae5a",
      }),
      LIMIT: bindings.rateLimit({
        namespace: "731021",
        simple: {
          limit: 60,
          period: 60,
        },
      }),
    },
    observability: {
      enabled: true,
      redactQueryString: true,
      logs: {
        enabled: true,
        invocationLogs: false,
        headSamplingRate: 0.05,
      },
      traces: {
        enabled: true,
        headSamplingRate: 0.05,
      },
    },
  },
});
