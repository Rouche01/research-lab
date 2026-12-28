// Step 5 — intentional deopt: hot numeric calls, then one string arg.
//
// Two phases, same loop:
//   phase 1: add(number, number) for N iterations  (warm, optimized)
//   phase 2: mode "numeric" -> same loop again
//            mode "deopt"   -> one add("x", 1) first, then same loop again
// Times the loops with performance.now (excludes process startup).

const mode = process.argv[2] === "deopt" ? "deopt" : "numeric";
const N = Number(process.argv[3] || 20_000_000);

function add(a, b) {
  return a + b;
}

function run(n) {
  let s = 0;
  for (let i = 0; i < n; i++) s = add(s, i);
  return s;
}

// Let V8 tier up before timing.
run(2_000_000);

const t0 = performance.now();
const r1 = run(N);
const t1 = performance.now();

let deoptNs = 0;
if (mode === "deopt") {
  const d0 = performance.now();
  const mixed = add("x", 1); // string arg breaks the number-only feedback
  deoptNs = (performance.now() - d0) * 1e6;
  if (typeof mixed !== "string") throw new Error("unexpected add result");
}

const t2 = performance.now();
const r2 = run(N);
const t3 = performance.now();

console.log(
  JSON.stringify({
    mode,
    N,
    phase1_ms: +(t1 - t0).toFixed(2),
    phase2_ms: +(t3 - t2).toFixed(2),
    deopt_call_ms: +(deoptNs / 1e6).toFixed(4),
    phase2_over_phase1: +((t3 - t2) / (t1 - t0)).toFixed(2),
    sum: String(r1) === String(r2),
  })
);
