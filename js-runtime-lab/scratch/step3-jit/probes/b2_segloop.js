function f(n) {
  const limit = 2237;
  let count = 0;
  const SEG = 16384;
  for (let lo = limit + 1; lo <= n; lo += SEG) {
    const hi = Math.min(lo + SEG - 1, n);
    const size = hi - lo + 1;
    const seg = new Uint8Array(size);
    for (let i = 0; i < size; i++) seg[i] = 1;
    for (let i = 0; i < size; i++) count += seg[i];
  }
  return count;
}
f(5000000)
