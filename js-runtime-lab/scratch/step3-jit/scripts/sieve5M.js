function sieveCount(n) {
  const s = new Uint8Array(n + 1);
  s.fill(1); s[0] = 0; s[1] = 0;
  for (let i = 2; i * i <= n; i++) {
    if (s[i]) for (let j = i * i; j <= n; j += i) s[j] = 0;
  }
  let c = 0;
  for (let i = 2; i <= n; i++) c += s[i];
  return c;
}
console.log(sieveCount(5000000));