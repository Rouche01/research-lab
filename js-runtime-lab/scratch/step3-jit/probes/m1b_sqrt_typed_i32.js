function f(n) {
  const limit = (Math.floor(Math.sqrt(n)) | 0) + 1;
  const a = new Uint8Array(limit + 1);
  a[0] = 1;
  return a.length;
}
f(100000)
