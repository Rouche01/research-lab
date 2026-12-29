function p2(n) {
  let s = 0;
  for (let k = 0; k < 5; k++) {
    const a = new Uint8Array(100);
    for (let i = 0; i < 100; i++) a[i] = 1;
    for (let i = 0; i < 100; i++) s += a[i];
  }
  return s;
}
p2(5)
