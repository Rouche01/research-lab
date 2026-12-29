function p6(n) {
  let s = 0;
  for (let lo = 0; lo < n; lo += 1000) {
    const size = Math.min(1000, n - lo);
    const a = new Uint8Array(size);
    for (let i = 0; i < size; i++) a[i] = 1;
    for (let i = 0; i < size; i++) s += a[i];
  }
  return s;
}
p6(5000)
