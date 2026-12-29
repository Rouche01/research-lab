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
sieveSeg(5000000);sieveSeg(5000000);sieveSeg(5000000);sieveSeg(5000000);sieveSeg(5000000);sieveSeg(5000000)
