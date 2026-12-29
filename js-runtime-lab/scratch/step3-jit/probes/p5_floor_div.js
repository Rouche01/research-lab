function p5(n) {
  let c = 0;
  for (let lo = 2; lo <= n; lo += 1000) {
    for (let p = 2; p <= 100; p++) {
      let start = Math.floor((lo + p - 1) / p) * p;
      c += start;
    }
  }
  return c;
}
p5(10000)
