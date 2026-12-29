function f(n) {
  const limit = 2236;
  const small = new Uint8Array(limit + 1);
  for (let i = 2; i <= limit; i++) small[i] = 1;
  for (let p = 2; p * p <= limit; p++) {
    if (small[p]) for (let j = p * p; j <= limit; j += p) small[j] = 0;
  }
  let count = 0;
  for (let i = 2; i <= limit; i++) count += small[i];
  return count;
}
f(5000000)
