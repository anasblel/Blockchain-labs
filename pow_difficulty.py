
import hashlib
import random
import time


# Calculate the double SHA-256 hash of a block header and nonce
def header_hash_int(header: str, nonce: int) -> int:
    first = hashlib.sha256(f"{header}{nonce}".encode("utf-8")).digest()

    # Apply SHA-256 a second time and convert the result to an integer
    return int.from_bytes(hashlib.sha256(first).digest(), "big")


# Find a nonce that produces a hash smaller than the target
def mine(header: str, bits: int) -> int:
    target = 1 << (256 - bits)
    nonce = 0

    # Keep trying different nonces until the hash is valid
    while header_hash_int(header, nonce) >= target:
        nonce += 1

    return nonce


# Check if a nonce produces a valid hash
def verify(header: str, nonce: int, bits: int) -> bool:
    return header_hash_int(header, nonce) < (1 << (256 - bits))


# Part 1: Test mining with different difficulty levels
def demo_mining():
    print("PART 1 - mining effort")
    print(f"{'bits':>5} {'expected':>10} {'attempts':>10} {'time (s)':>9}")

    for bits in (8, 12, 16, 18):

        # Measure the time needed to find a valid nonce
        start = time.time()
        nonce = mine("demo-block-header", bits)
        elapsed = time.time() - start

        # Verify the result
        ok = verify("demo-block-header", nonce, bits)

        # Display mining results
        print(f"{bits:>5} {2 ** bits:>10} {nonce + 1:>10} {elapsed:>9.3f}   verified={ok}")


# Part 2: Simulate difficulty adjustment
def simulate_adjustment(window=2016, target_minutes=10, seed=11):

    # Use a fixed random seed for repeatable results
    rng = random.Random(seed)

    # Network hash rates (increase and decrease)
    hashrates = [100, 100, 200, 200, 200, 50, 50, 50]

    # Initial work required per block
    work = 100 * target_minutes

    print("\nPART 2 - difficulty adjustment (window = 2016 blocks)")
    print(f"{'window':>6} {'hash rate':>10} {'work/block':>11} {'avg block time (min)':>21}")

    # Simulate each difficulty adjustment window
    for i, hashrate in enumerate(hashrates):

        # Calculate the total mining time for this window
        total = sum(rng.expovariate(hashrate / work) for _ in range(window))
        avg = total / window

        print(f"{i:>6} {hashrate:>10} {work:>11.0f} {avg:>21.2f}")

        # Calculate the expected time for the whole window
        expected_total = window * target_minutes

        # Limit adjustment between 0.25x and 4x
        factor = max(0.25, min(4.0, expected_total / total))

        # Update the work required for the next window
        work *= factor


# Main program
if __name__ == "__main__":
    demo_mining()
    simulate_adjustment()
