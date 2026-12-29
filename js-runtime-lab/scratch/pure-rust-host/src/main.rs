//! Project C step 4 — the pure-Rust host with a JIT tier.
//!
//! Originally a bare `boa_engine` embed (step 0); now the engine is `cit-js`, a
//! Boa 0.22 wrapper with a multi-tier JIT (copy-and-patch Tier-1 + Cranelift
//! Tier-2). `console.log` is not registered here — `eval_string` returns the
//! result string directly.
//!
//! cit-js-friendly JS rules used by the kernels:
//!   - no TypedArray.fill() (loop init instead)
//!   - integer-typed array lengths (`| 0`)
//!   - arrays <= 16,384 elements (segmented sieve)
//!
//! Usage:
//!   pure-rust-host hello
//!   pure-rust-host fib 35
//!   pure-rust-host sieve 5000000        (single call — includes first-call JIT compile)
//!   pure-rust-host sieve-warm 5000000   (six calls — steady Tier-2 measured by difference)

use cit_js::{BoaJitConfig, BoaJitEngine};

const SIEVE_JS: &str = r#"
function sieveSeg(n) {
  const limit = (Math.sqrt(n) | 0) + 1;
  const small = new Uint8Array(limit + 1);
  for (let i = 0; i <= limit; i++) small[i] = 1;
  small[0] = 0;
  small[1] = 0;
  for (let p = 2; p * p <= limit; p++) {
    if (small[p]) {
      for (let j = p * p; j <= limit; j += p) small[j] = 0;
    }
  }
  let count = 0;
  for (let i = 2; i <= limit; i++) count += small[i];
  const SEG = 16384;
  for (let lo = limit + 1; lo <= n; lo += SEG) {
    const hi = Math.min(lo + SEG - 1, n);
    const size = hi - lo + 1;
    const seg = new Uint8Array(size);
    for (let i = 0; i < size; i++) seg[i] = 1;
    for (let p = 2; p <= limit; p++) {
      if (small[p]) {
        let start = Math.floor((lo + p - 1) / p) * p;
        if (start < p * p) start = p * p;
        for (let j = start; j <= hi; j += p) seg[j - lo] = 0;
      }
    }
    for (let i = 0; i < size; i++) count += seg[i];
  }
  return count;
}
"#;

fn kernel_script(kernel: &str, n: &str) -> String {
    match kernel {
        "hello" => "1 + 2".to_string(),
        "fib" => format!(
            "function fib(n) {{ return n < 2 ? n : fib(n - 1) + fib(n - 2); }}\nfib({n})"
        ),
        "sieve" => format!("{SIEVE_JS}sieveSeg({n})"),
        "sieve-warm" => format!(
            "{SIEVE_JS}sieveSeg({n});sieveSeg({n});sieveSeg({n});sieveSeg({n});sieveSeg({n});sieveSeg({n})"
        ),
        other => panic!("unknown kernel: {other}"),
    }
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let kernel = args.get(1).map(String::as_str).unwrap_or("hello");
    let default_n = if kernel.starts_with("sieve") { "5000000" } else { "35" };
    let n = args.get(2).map(String::as_str).unwrap_or(default_n);

    let mut engine = BoaJitEngine::with_config(
        BoaJitConfig::new()
            .with_tier1_threshold(1)
            .with_tier2_threshold(2),
    );

    let script = kernel_script(kernel, n);
    let out = engine.eval_string(&script).expect("eval kernel");
    println!("{out}");

    let s = engine.stats();
    eprintln!(
        "stats: compiled_functions={} native_calls={} tier1={} tier2={} fallbacks={}",
        s.compiled_functions,
        s.per_fn_native_calls,
        s.per_fn_tier1_calls,
        s.per_fn_tier2_calls,
        s.interpreter_fallbacks,
    );
}
