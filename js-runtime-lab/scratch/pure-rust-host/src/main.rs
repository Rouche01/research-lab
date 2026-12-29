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

use std::cell::RefCell;
use std::path::{Path, PathBuf};
use std::rc::Rc;
use std::time::{Duration, Instant};

use boa_engine::builtins::promise::PromiseState;
use boa_engine::module::SimpleModuleLoader;
use boa_engine::{
    js_string, object::builtins::JsFunction, object::ObjectInitializer, property::Attribute, Context,
    JsNativeError, JsResult, JsString, JsValue, Module, NativeFunction, Source,
};
use cit_js::{BoaJitConfig, BoaJitEngine};

/// A pending timer: JS callback + the moment it is due.
struct Timer {
    due: Instant,
    callback: JsFunction,
}

thread_local! {
    static TIMERS: RefCell<Vec<Timer>> = const { RefCell::new(Vec::new()) };
}

/// Rust-backed `setTimeout(callback, ms)` — queues a JS function to run later.
fn js_set_timeout(_this: &JsValue, args: &[JsValue], context: &mut Context) -> JsResult<JsValue> {
    let Some(cb_val) = args.first() else {
        return Err(JsNativeError::typ()
            .with_message("setTimeout(fn, ms): missing callback")
            .into());
    };
    let Some(callback) = cb_val.as_function() else {
        return Err(JsNativeError::typ()
            .with_message("setTimeout(fn, ms): first argument is not a function")
            .into());
    };
    let ms = match args.get(1) {
        Some(v) => {
            let n = v.to_number(context)?;
            if n.is_finite() && n > 0.0 {
                n as u64
            } else {
                0
            }
        }
        None => 0,
    };
    TIMERS.with(|q| {
        q.borrow_mut().push(Timer {
            due: Instant::now() + Duration::from_millis(ms),
            callback,
        });
    });
    Ok(JsValue::undefined())
}

/// The host event loop: drain microtasks, then run due timers in time order until none remain.
fn run_event_loop(engine: &mut BoaJitEngine) {
    loop {
        engine.context_mut().run_jobs().expect("run jobs");

        let next = TIMERS.with(|q| {
            let mut q = q.borrow_mut();
            if q.is_empty() {
                return None;
            }
            q.sort_by_key(|t| t.due);
            let timer = q.remove(0);
            let wait = timer.due.saturating_duration_since(Instant::now());
            Some((wait, timer))
        });

        let Some((wait, timer)) = next else { break };
        if !wait.is_zero() {
            std::thread::sleep(wait);
        }
        timer
            .callback
            .call(&JsValue::undefined(), &[], engine.context_mut())
            .expect("timer callback");
    }
}

/// Rust-backed `console.log`: converts each JS argument to text and prints it.
fn js_log(_this: &JsValue, args: &[JsValue], context: &mut Context) -> JsResult<JsValue> {
    let mut parts = Vec::with_capacity(args.len());
    for arg in args {
        parts.push(arg.to_string(context)?.to_std_string_escaped());
    }
    println!("{}", parts.join(" "));
    Ok(JsValue::undefined())
}

/// Rust-backed `readFile(path)` — sync filesystem read, returns the file as a JS string.
fn js_read_file(_this: &JsValue, args: &[JsValue], context: &mut Context) -> JsResult<JsValue> {
    let Some(arg) = args.first() else {
        return Err(JsNativeError::typ()
            .with_message("readFile(path): missing path")
            .into());
    };
    let path = arg.to_string(context)?.to_std_string_escaped();
    match std::fs::read_to_string(&path) {
        Ok(contents) => Ok(JsString::from(contents).into()),
        Err(e) => Err(JsNativeError::typ()
            .with_message(format!("readFile({path}): {e}"))
            .into()),
    }
}

/// Install the host-provided globals on the engine's global object.
fn install_host_globals(engine: &mut BoaJitEngine) {
    let ctx = engine.context_mut();
    let console = ObjectInitializer::new(ctx)
        .function(NativeFunction::from_fn_ptr(js_log), js_string!("log"), 0)
        .build();
    ctx.register_global_property(js_string!("console"), console, Attribute::all())
        .expect("register console");
    ctx.register_global_builtin_callable(
        js_string!("setTimeout"),
        2,
        NativeFunction::from_fn_ptr(js_set_timeout),
    )
    .expect("register setTimeout");
    ctx.register_global_builtin_callable(
        js_string!("readFile"),
        1,
        NativeFunction::from_fn_ptr(js_read_file),
    )
    .expect("register readFile");
}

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
        "hello" => "console.log('hello')".to_string(),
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

/// Parse, link and evaluate an ES module from a file path (imports resolve relative to cwd).
fn run_module(engine: &mut BoaJitEngine, path: &str) {
    let pathbuf = PathBuf::from(path);
    let source = Source::from_filepath(&pathbuf).expect("read module file");
    let module = Module::parse(source, None, engine.context_mut()).expect("parse module");
    let promise = module.load_link_evaluate(engine.context_mut());
    engine.context_mut().run_jobs().expect("run jobs");
    match promise.state() {
        PromiseState::Fulfilled(_) => {}
        PromiseState::Rejected(err) => panic!("module evaluation rejected: {err:?}"),
        PromiseState::Pending => eprintln!("module evaluation still pending"),
    }
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let kernel = args.get(1).map(String::as_str).unwrap_or("hello");

    let loader = Rc::new(SimpleModuleLoader::new(Path::new(".")).expect("module loader"));
    let ctx = Context::builder()
        .module_loader(loader)
        .build()
        .expect("build context");
    let mut engine = BoaJitEngine::from_context(
        ctx,
        BoaJitConfig::new()
            .with_tier1_threshold(1)
            .with_tier2_threshold(2),
    );
    install_host_globals(&mut engine);

    if kernel == "module" {
        let path = args.get(2).expect("usage: pure-rust-host module <file.mjs>");
        run_module(&mut engine, path);
        run_event_loop(&mut engine);
        return;
    }

    let script = if kernel == "eval" {
        args.get(2)
            .expect("usage: pure-rust-host eval '<js>'")
            .clone()
    } else {
        let default_n = if kernel.starts_with("sieve") { "5000000" } else { "35" };
        let n = args.get(2).map(String::as_str).unwrap_or(default_n);
        kernel_script(kernel, n)
    };
    let out = engine.eval_string(&script).expect("eval kernel");
    if out != "undefined" {
        println!("{out}");
    }

    let s = engine.stats();
    eprintln!(
        "stats: compiled_functions={} native_calls={} tier1={} tier2={} fallbacks={}",
        s.compiled_functions,
        s.per_fn_native_calls,
        s.per_fn_tier1_calls,
        s.per_fn_tier2_calls,
        s.interpreter_fallbacks,
    );

    run_event_loop(&mut engine);
}
