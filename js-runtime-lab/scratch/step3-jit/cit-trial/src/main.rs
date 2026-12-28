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
