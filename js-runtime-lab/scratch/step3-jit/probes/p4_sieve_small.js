function p4(n) {
  const s = new Uint8Array(n + 1);
  for (let i = 0; i <= n; i++) s[i] = 1;
  s[0] = 0; s[1] = 0;
  for (let p = 2; p * p <= n; p++) {
    if (s[p]) for (let j = p * p; j <= n; j += p) s[j] = 0;
  }
  let c = 0;
  for (let i = 2; i <= n; i++) c += s[i];
  return c;
}
p4(1000)
