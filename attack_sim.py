
import math
import random


# Calculate the probability that an attacker catches up
def catch_up_probability(q: float, z: int) -> float:
    p = 1 - q

    # If the attacker has at least 50% of the mining power
    if q >= p:
        return 1.0

    # Calculate the attacker's expected progress
    lam = z * q / p
    total = 1.0

    # Apply Nakamoto's probability formula
    for k in range(z + 1):
        poisson = math.exp(-lam) * lam ** k / math.factorial(k)
        total -= poisson * (1 - (q / p) ** (z - k))

    return total


# Simulate many attacks to estimate the probability
def monte_carlo(q: float, z: int, trials: int = 50_000, seed: int = 7,
                give_up_deficit: int = 40):
    rng = random.Random(seed)
    wins = 0

    for _ in range(trials):
        honest = attacker = 0

        # The honest network finds z blocks
        while honest < z:
            if rng.random() < q:
                attacker += 1
            else:
                honest += 1

        # Calculate how far the attacker is behind
        deficit = z - attacker

        # Continue the competition until the attacker catches up
        # or reaches the simulation's give-up limit
        while 0 < deficit < give_up_deficit:
            deficit += -1 if rng.random() < q else 1

        if deficit <= 0:
            wins += 1

    return wins / trials


# Find how many confirmations are needed for risk below 1%
def confirmations_needed(q: float, risk: float = 0.01) -> int:
    z = 0

    while catch_up_probability(q, z) >= risk:
        z += 1

    return z


# Main program
if __name__ == "__main__":
    print(f"{'q':>5} {'z':>3} {'formula':>10} {'simulation':>11}")

    # Compare formula and simulation for 10% and 30% attackers
    for q in (0.10, 0.30):
        for z in (0, 1, 2, 3, 4, 5, 6):
            f = catch_up_probability(q, z)
            s = monte_carlo(q, z)
            print(f"{q:>5.2f} {z:>3} {f:>10.4f} {s:>11.4f}")

    # Calculate confirmations needed for risk below 1%
    print("\nConfirmations needed for risk below 1 %:")

    for q in (0.05, 0.10, 0.20, 0.30, 0.40):
        print(f" attacker with {int(q * 100):>2}% of hash power -> "
              f"{confirmations_needed(q)} confirmations")

    print(" attacker with 51% of hash power ->",
          catch_up_probability(0.51, 100), "(certain, whatever z)")
