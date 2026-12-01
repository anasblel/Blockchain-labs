
import heapq
import math
import random


# Simulate miners creating blocks while messages travel through the network
def simulate(n_miners=10, delay=10.0, mean_block_time=600.0, n_blocks=3000, seed=1):
    rng = random.Random(seed)

    # Each miner's block creation rate
    rate = 1.0 / (mean_block_time * n_miners)

    # Start with the first block (genesis)
    genesis = {"parent": None, "height": 0}
    blocks = [genesis]

    # The best block currently known by each miner
    tip = [0] * n_miners

    # Used to cancel old mining events
    version = [0] * n_miners

    # Events waiting to happen
    events = []
    seq = 0

    # Schedule when a miner will find its next block
    def schedule_find(miner, now):
        nonlocal seq
        version[miner] += 1
        dt = rng.expovariate(rate)
        heapq.heappush(events, (now + dt, seq, "found", (miner, version[miner])))
        seq += 1

    # Start all miners
    for m in range(n_miners):
        schedule_find(m, 0.0)

    found = 0

    # Continue until the required number of blocks is found
    while found < n_blocks:
        now, _, kind, data = heapq.heappop(events)

        if kind == "found":
            miner, v = data

            # Ignore outdated mining events
            if v != version[miner]:
                continue

            # Create a new block on the miner's current chain
            parent = tip[miner]
            block = {"parent": parent, "height": blocks[parent]["height"] + 1}
            blocks.append(block)
            block_id = len(blocks) - 1
            found += 1

            # This miner starts mining again
            tip[miner] = block_id
            schedule_find(miner, now)

            # Send the new block to all other miners after a delay
            for other in range(n_miners):
                if other != miner:
                    heapq.heappush(events, (now + delay, seq, "recv", (other, block_id)))
                    seq += 1

        else:
            # Another miner receives a block
            miner, block_id = data

            # Switch to it if it has a higher block height
            if blocks[block_id]["height"] > blocks[tip[miner]]["height"]:
                tip[miner] = block_id
                schedule_find(miner, now)

    # Calculate the main chain and stale blocks
    main_chain_length = max(blocks[t]["height"] for t in tip)
    stale = found - main_chain_length

    return found, main_chain_length, stale


# Run the simulation with different network delays
if __name__ == "__main__":
    mean_block_time = 600.0

    print(f"{'delay (s)':>9} {'mined':>6} {'main chain':>11} {'stale':>6} "
          f"{'stale %':>8} {'theory %':>9}")

    for delay in (0, 1, 5, 10, 30, 60, 120):
        found, main, stale = simulate(delay=delay, mean_block_time=mean_block_time)

        # Estimate the theoretical stale block percentage
        theory = 100 * (1 - math.exp(-delay / mean_block_time))

        # Display the results
        print(f"{delay:>9} {found:>6} {main:>11} {stale:>6} "
              f"{100 * stale / found:>7.2f}% {theory:>8.2f}%")
