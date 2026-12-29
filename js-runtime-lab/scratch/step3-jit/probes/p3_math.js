function p3(n) {
  let s = 0;
  for (let i = 1; i <= n; i++) s += Math.floor(Math.sqrt(i)) + Math.min(i, 10);
  return s;
}
p3(100)
