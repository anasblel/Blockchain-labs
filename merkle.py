
import hashlib


# Hash function: converts data into a SHA-256 hash
def h(data: bytes) -> bytes:
    return hashlib.sha256(data).digest()


# Convert a transaction (string) into a hash
def leaf_hash(tx: str) -> bytes:
    return h(tx.encode("utf-8"))


# Build all levels of the Merkle Tree
def build_levels(transactions):
    # First level: hash every transaction
    level = [leaf_hash(t) for t in transactions]
    levels = [level]

    # Continue until only one hash remains (the root)
    while len(level) > 1:

        # If the number of hashes is odd, duplicate the last one
        if len(level) % 2 == 1:
            level = level + [level[-1]]

        # Combine every two hashes and hash their concatenation
        level = [
            h(level[i] + level[i + 1])
            for i in range(0, len(level), 2)
        ]

        # Save the new level
        levels.append(level)

    return levels


# Return the final Merkle Root
def merkle_root(transactions):
    # Handle an empty transaction list
    if not transactions:
        return h(b"").hex()

    # The last level contains the Merkle Root
    return build_levels(transactions)[-1][0].hex()


# Generate a proof that a transaction belongs to the tree
def merkle_proof(transactions, index):
    levels = build_levels(transactions)
    proof = []

    # Go through every level except the root
    for level in levels[:-1]:

        # Duplicate the last hash if the level has an odd size
        if len(level) % 2 == 1:
            level = level + [level[-1]]

        # Find the sibling (neighbor) of the current hash
        sibling_index = index ^ 1

        # Determine whether the sibling is on the left or right
        side = "left" if sibling_index < index else "right"

        # Save the sibling hash and its position
        proof.append((level[sibling_index].hex(), side))

        # Move to the parent index in the next level
        index //= 2

    return proof


# Verify a transaction using its Merkle proof
def verify_proof(transaction, proof, root_hex):

    # Start with the transaction's hash
    current = leaf_hash(transaction)

    # Rebuild the path from the transaction to the root
    for sibling_hex, side in proof:
        sibling = bytes.fromhex(sibling_hex)

        # Respect the sibling's position when combining hashes
        if side == "left":
            current = h(sibling + current)
        else:
            current = h(current + sibling)

    # The proof is valid if the calculated root matches
    return current.hex() == root_hex


# Main program
if __name__ == "__main__":

    # Example transactions
    txs = [
        "Alice pays Bob 5",
        "Bob pays Carol 2",
        "Carol pays Dave 1",
        "Dave pays Erin 3"
    ]

    # Calculate and display the Merkle Root
    root = merkle_root(txs)
    print("Merkle root (first 8 hex):", root[:8])

    # Modify one transaction to test data integrity
    tampered = txs.copy()
    tampered[1] = "Bob pays Carol 20"

    print("Root after tampering      :", merkle_root(tampered)[:8])

    # Generate a proof for the transaction at index 1
    proof = merkle_proof(txs, 1)

    print("\nProof for tx 1 has", len(proof), "hashes:")

    # Display the sibling hashes and their positions
    for sibling, side in proof:
        print(" sibling", sibling[:8], "on the", side)

    # Verify the original and modified transactions
    print("Valid proof          :", verify_proof(txs[1], proof, root))
    print("Proof for fake tx    :", verify_proof("Bob pays Carol 20", proof, root))

    # Test a tree containing an odd number of transactions
    print("\nRoot of 3 transactions   :", merkle_root(txs[:3])[:8])

    # Test proof size with different numbers of transactions
    for n in (4, 1000, 4096, 100000):
        many = [f"tx{i}" for i in range(n)]
        proof = merkle_proof(many, n // 2)
        print(f"n = {n:>7} transactions -> proof length = {len(proof)} hashes")
