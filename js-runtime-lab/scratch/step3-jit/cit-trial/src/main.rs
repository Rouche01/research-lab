use cit_js::{BoaJitConfig, BoaJitEngine};

fn kernel_script(kernel: &str, n: &str) -> String {
    match kernel {
        "hello" => "1 + 2".to_string(),
        "fib" => format!(
            "function fib(n) {{ return n < 2 ? n : fib(n - 1) + fib(n - 2); }}\nfib({n})"
        ),
        "sieve" | "sieve2" => {
            let init = if kernel == "sieve2" {
                "for (let i = 0; i <= n; i++) sieve[i] = 1;"
            } else {
                "sieve.fill(1);"
            };
            format!(
                r#"function sieveCount(n) {{
  const sieve = new Uint8Array(n + 1);
  {init}
  sieve[0] = 0;
  sieve[1] = 0;
  for (let i = 2; i * i <= n; i++) {{
    if (sieve[i]) {{
      for (let j = i * i; j <= n; j += i) sieve[j] = 0;
    }}
  }}
  let count = 0;
  for (let i = 2; i <= n; i++) count += sieve[i];
  return count;
}}
sieveCount({n})"#
            )
        }
        "sieve3" => format!(
            r#"function sieveSeg(n) {{
  const limit = Math.floor(Math.sqrt(n)) + 1;
  const small = new Uint8Array(limit + 1);
  for (let i = 0; i <= limit; i++) small[i] = 1;
  small[0] = 0;
  small[1] = 0;
  for (let p = 2; p * p <= limit; p++) {{
    if (small[p]) {{
      for (let j = p * p; j <= limit; j += p) small[j] = 0;
    }}
  }}
  let count = 0;
  for (let i = 2; i <= limit; i++) count += small[i];
  const SEG = 16384;
  for (let lo = limit + 1; lo <= n; lo += SEG) {{
    const hi = Math.min(lo + SEG - 1, n);
    const size = hi - lo + 1;
    const seg = new Uint8Array(size);
    for (let i = 0; i < size; i++) seg[i] = 1;
    for (let p = 2; p <= limit; p++) {{
      if (small[p]) {{
        let start = Math.floor((lo + p - 1) / p) * p;
        if (start < p * p) start = p * p;
        for (let j = start; j <= hi; j += p) seg[j - lo] = 0;
      }}
    }}
    for (let i = 0; i < size; i++) count += seg[i];
  }}
  return count;
}}
sieveSeg({n})"#
        ),
        other => panic!("unknown kernel: {other}"),
    }
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let kernel = args.get(1).map(String::as_str).unwrap_or("hello");

    let script = if kernel == "runfile" {
        let path = args.get(2).expect("usage: cit-trial runfile <path.js>");
        std::fs::read_to_string(path).expect("read script")
    } else {
        let default_n = if kernel.starts_with("sieve") { "5000000" } else { "35" };
        let n = args.get(2).map(String::as_str).unwrap_or(default_n);
        kernel_script(kernel, n)
    };

    let mut engine = BoaJitEngine::with_config(
        BoaJitConfig::new()
            .with_tier1_threshold(1)
            .with_tier2_threshold(2),
    );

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
