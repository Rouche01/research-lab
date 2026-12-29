function p1(n) {
  const a = new Uint8Array(n);
  for (let i = 0; i < n; i++) a[i] = 1;
  let s = 0;
  for (let i = 0; i < n; i++) s += a[i];
  return s;
}
p1(1000)
