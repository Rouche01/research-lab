function f(n) {
  const limit = Math.floor(Math.sqrt(n)) + 1;
  let s = 0;
  for (let i = 2; i <= limit; i++) s += i;
  return s;
}
f(100000)
