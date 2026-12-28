import sys

n = int(sys.argv[1]) if len(sys.argv) > 1 else 5_000_000
sieve = bytearray(b"\x01") * (n + 1)
sieve[0] = 0
sieve[1] = 0
limit = int(n ** 0.5)
for i in range(2, limit + 1):
    if sieve[i]:
        for j in range(i * i, n + 1, i):
            sieve[j] = 0
print(sum(sieve))
