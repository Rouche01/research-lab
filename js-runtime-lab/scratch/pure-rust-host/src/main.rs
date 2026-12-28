//! Project C step 0 — the Boa spike.
//!
//! A minimal Rust host around the pure-Rust Boa JS engine:
//!   - `console.log` exposed as a NativeFunction
//!   - run the lab's two kernels (`fib`, `sieve`) in Boa
//!   - `hello` mode for startup comparisons
//!
//! Usage:
//!   pure-rust-host hello
//!   pure-rust-host fib 35
//!   pure-rust-host sieve 5000000

use boa_engine::{
    js_string, object::ObjectInitializer, property::Attribute, Context, JsResult, JsValue,
    NativeFunction, Source,
};

fn js_log(_this: &JsValue, args: &[JsValue], context: &mut Context) -> JsResult<JsValue> {
    let mut parts = Vec::with_capacity(args.len());
    for arg in args {
        parts.push(arg.to_string(context)?.to_std_string_escaped());
    }
    println!("{}", parts.join(" "));
    Ok(JsValue::undefined())
}

fn build_context() -> Context {
    let mut context = Context::default();
    let console = ObjectInitializer::new(&mut context)
        .function(NativeFunction::from_fn_ptr(js_log), js_string!("log"), 0)
        .build();
    context
        .register_global_property(js_string!("console"), console, Attribute::all())
        .expect("register console");
    context
}

fn kernel_source(kernel: &str, n: &str) -> String {
    match kernel {
        "fib" => format!(
            "function fib(n) {{ return n < 2 ? n : fib(n - 1) + fib(n - 2); }}\nfib({n})"
        ),
        "sieve" => format!(
            r#"(() => {{
  const n = {n};
  const sieve = new Uint8Array(n + 1);
  sieve.fill(1);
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
}})()"#
        ),
        "hello" => "console.log('hello')".to_string(),
        other => panic!("unknown kernel: {other}"),
    }
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let kernel = args.get(1).map(String::as_str).unwrap_or("hello");
    let default_n = if kernel == "sieve" { "5000000" } else { "35" };
    let n = args.get(2).map(String::as_str).unwrap_or(default_n);

    let mut context = build_context();
    if kernel == "hello" {
        let hello = kernel_source("hello", n);
        context
            .eval(Source::from_bytes(hello.as_str()))
            .expect("eval hello");
        return;
    }

    let script = kernel_source(kernel, n);
    let value = context
        .eval(Source::from_bytes(script.as_str()))
        .expect("eval kernel");
    println!(
        "{}",
        value
            .to_string(&mut context)
            .expect("stringify")
            .to_std_string_escaped()
    );
}
