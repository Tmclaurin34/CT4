// Runs Clicktide's real Square reader against the Square SANDBOX.
// The only change is the host: every connect.squareup.com call is sent to connect.squareupsandbox.com.
// The sandbox key comes from ~/.square_sandbox_token and is never printed.
import { readFileSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { squareOrders, defaultOpts } from "./square_reader.ts";

const token = readFileSync(homedir() + "/.square_sandbox_token", "utf8").trim();
const realFetch = globalThis.fetch;
globalThis.fetch = ((url: string, init?: RequestInit) =>
  realFetch(String(url).replace("https://connect.squareup.com/", "https://connect.squareupsandbox.com/"), init)) as typeof fetch;

const opts = defaultOpts();
const since = new Date(Date.now() - 2 * 86400000).toISOString();
const orders = await squareOrders({ access_token: token, platform: "square" }, since, opts);
writeFileSync(process.argv[2], JSON.stringify({ orders, stats: opts.stats }, null, 1));
console.log(`Clicktide's Square reader: ${opts.stats.raw} completed orders read, ${orders.length} tied to a customer, ${opts.stats.anonymous} anonymous`);
