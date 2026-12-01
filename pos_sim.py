
import random
from collections import Counter

# The validator loses half of their stake if they cheat
SLASH_FRACTION = 0.5


# Select a validator according to their stake
def pick_proposer(stakes: dict, rng: random.Random) -> str:
    names = list(stakes)
    weights = [stakes[n] for n in names]

    # Validators with more stake have a higher chance
    return rng.choices(names, weights=weights, k=1)[0]


# Simulate validator selection 100,000 times
def selection_demo(slots: int = 100_000, seed: int = 3) -> None:
    rng = random.Random(seed)

    # Each validator has a different amount of stake
    stakes = {"Alice": 50, "Bob": 30, "Carol": 15, "Dave": 5}
    total = sum(stakes.values())

    # Count how many times each validator is selected
    counts = Counter(pick_proposer(stakes, rng) for _ in range(slots))

    print("PART 1 - proposer selection weighted by stake")
    print(f"{'validator':>10} {'stake %':>8} {'blocks %':>9}")

    for name, stake in stakes.items():
        print(f"{name:>10} {100 * stake / total:>7.1f}% {100 * counts[name] / slots:>8.2f}%")


# Store validator stakes and detect cheating
class StakeRegistry:
    def __init__(self, stakes: dict):
        self.stakes = dict(stakes)

        # Remember each validator's vote at each block height
        self.votes = {}

        # Store validators who have been removed
        self.ejected = set()

    # Record a validator's vote
    def attest(self, validator: str, height: int, block_hash: str) -> str:

        # Ignore validators who were already removed
        if validator in self.ejected:
            return f"{validator}: ignored (already ejected)"

        key = (validator, height)
        previous = self.votes.get(key)

        # First vote at this height
        if previous is None:
            self.votes[key] = block_hash
            return f"{validator}: vote for {block_hash} at height {height} recorded"

        # A different vote at the same height means cheating
        if previous != block_hash:
            lost = self.stakes[validator] * SLASH_FRACTION
            self.stakes[validator] -= lost
            self.ejected.add(validator)

            return (f"{validator}: EQUIVOCATION at height {height} "
                    f"({previous} vs {block_hash}) -> slashed {lost:.1f}, ejected")

        # Ignore repeated votes for the same block
        return f"{validator}: duplicate vote ignored"


# Demonstrate slashing
def slashing_demo() -> None:
    print("\nPART 2 - slashing")

    registry = StakeRegistry({"Alice": 32, "Bob": 32, "Eve": 32})

    # Eve votes for two different blocks at the same height
    for line in (
        registry.attest("Alice", 10, "blockA"),
        registry.attest("Bob", 10, "blockA"),
        registry.attest("Eve", 10, "blockA"),
        registry.attest("Eve", 10, "blockB"),
        registry.attest("Eve", 11, "blockC"),
    ):
        print(" ", line)

    print(" stakes after:", registry.stakes)
    print("     ejected         :", sorted(registry.ejected))


# Main program
if __name__ == "__main__":
    selection_demo()
    slashing_demo()
