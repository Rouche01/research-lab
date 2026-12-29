function f(n) {
  const limit = Math.floor(Math.sqrt(n)) + 1;
  const small = new Uint8Array(limit + 1);
  for (let i = 0; i <= limit; i++) small[i] = 1;
  small[0] = 0; small[1] = 0;
  for (let p = 2; p * p <= limit; p++) {
    if (small[p]) {
      for (let j = p * p; j <= limit; j += p) small[j] = 0;
    }
  }
  let count = 0;
  for (let i = 2; i <= limit; i++) count += small[i];
  return count;
}
f(5000000)
