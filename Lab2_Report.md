# Lab 2 — Consensus and Peer-to-Peer
## Results, explanations and checkpoint answers

**Environment:** Windows 11, PowerShell 5.1, Python 3.13.1  
**Folder:** `blockchain-lab2`  
**Requirements:** Python 3.9+ and the standard library only.

This report follows the six parts of the lab. The outputs below are the results obtained when running the scripts. Small differences in random simulations or hash prefixes can occur on other runs.

---

## Part A — Merkle trees and proofs (`merkle.py`)

### What this part does
A Merkle tree combines transaction hashes until only one hash remains: the **Merkle root**. The root represents all transactions in the block. If one transaction changes, the root changes.

A Merkle proof contains the sibling hashes needed to verify one transaction. This allows a light client to verify a transaction without downloading every transaction.

### Output

```text
Merkle root (first 8 hex): 72759f0e
Root after tampering      : afb04dd3

Proof for tx 1 has 2 hashes:
 sibling 66ed59eb on the left
 sibling 21112913 on the right
Valid proof          : True
Proof for fake tx    : False

Root of 3 transactions   : 69ee05b4
n =       4 transactions -> proof length = 2 hashes
n =    1000 transactions -> proof length = 10 hashes
n =    4096 transactions -> proof length = 12 hashes
n =  100000 transactions -> proof length = 17 hashes
```

### Explanation of the results
- The original Merkle root is `72759f0e`.
- After changing a transaction, the root becomes `afb04dd3`. This shows that tampering is detectable.
- The proof for transaction 1 contains two sibling hashes: one on the left and one on the right.
- `Valid proof: True` means the original transaction matches the Merkle root.
- `Proof for fake tx: False` means the changed transaction does not match the original root.
- With three transactions, the last transaction is duplicated to make pairs, following the lab's rule.
- A proof for 100,000 transactions needs only 17 hashes. Proof size grows logarithmically, not linearly.

### Checkpoint answers
1. **Do the roots match the chapter example?** Yes. The root is `72759f0e`.
2. **Why exactly two hashes for transaction 1?** There are four leaves. Two sibling levels are needed to reach the root.
3. **Why only 17 hashes for 100,000 transactions?** The proof length is `ceil(log2(100000)) = 17`.
4. **What must a light client receive?** The Merkle root from the block header and the Merkle proof for the transaction.

---

## Part B — Proof of Work and difficulty adjustment (`pow_difficulty.py`)

### What this part does
Proof of Work (PoW) asks miners to find a nonce that makes the block hash lower than a target. Mining tries many nonce values; verification checks the resulting hash once.

The second part simulates difficulty adjustment. The network changes the work required per block to keep the average block time near 10 minutes when hash power changes.

### Output

```text
PART 1 - mining effort
 bits   expected   attempts  time (s)
    8        256        710     0.001   verified=True
   12       4096       4813     0.007   verified=True
   16      65536       8326     0.014   verified=True
   18     262144     149238     0.251   verified=True

PART 2 - difficulty adjustment (window = 2016 blocks)
window  hash rate  work/block  avg block time (min)
     0        100        1000                  9.99
     1        100        1001                 10.00
     2        200        1001                  4.94
     3        200        2028                 10.19
     4        200        1991                  9.96
     5         50        1999                 39.81
     6         50         502                  9.92
     7         50         506                 10.08
```

### Explanation of the results
**Part 1 — Mining effort**
- `verified=True` for every difficulty means the nonce found by the miner satisfies the target.
- The expected column is the theoretical average number of attempts. Mining is random, so the actual attempts do not have to equal that average.
- For 18 bits, this run needed 149,238 attempts. Verification needs only one hash calculation, so it is much cheaper than mining.

**Part 2 — Difficulty adjustment**
- At hash rate 100, block time stays close to 10 minutes.
- At window 2, hash rate doubles to 200. Blocks become faster: 4.94 minutes.
- At window 3, the work per block increases and the average returns to 10.19 minutes.
- At window 5, hash rate falls to 50. Blocks become slower: 39.81 minutes.
- At window 6, work per block decreases and block time returns to 9.92 minutes.
- Adjustment happens after a 2,016-block window, not immediately.

### Checkpoint answers
1. **Are attempts close to the expected values? Why not exactly?** They are not required to match. The expected value is an average; mining is a random process.
2. **What is the mining-to-verification effort for 18 bits?** In this run, mining performed 149,238 hash attempts while verification performed one hash calculation. The theoretical expected mining effort is 262,144 attempts, so the expected ratio is about 262,144 to 1.
3. **Why does block time recover one window later?** Difficulty is adjusted only after the 2,016-block window, using the previous window's timing.
4. **What if hash power falls by 90%?** Block time can rise from about 10 to about 100 minutes until the next adjustment. A small chain could become very slow or nearly stall.

---

## Part C — Propagation delay and stale blocks (`fork_sim.py`)

### What this part does
This simulation has 10 miners. When one miner finds a block, the other miners receive it after a network delay. During that delay, another miner may find a competing block. The losing block is called a **stale block**.

### Output

```text
delay (s)  mined  main chain  stale  stale %  theory %
        0   3000        3000      0    0.00%     0.00%
        1   3000        2992      8    0.27%     0.17%
        5   3000        2978     22    0.73%     0.83%
       10   3000        2947     53    1.77%     1.65%
       30   3000        2879    121    4.03%     4.88%
       60   3000        2751    249    8.30%     9.52%
      120   3000        2528    472   15.73%    18.13%
```

### Explanation of the results
- With zero delay, all 3,000 mined blocks are on the main chain and there are no stale blocks.
- As delay increases, the stale percentage generally increases.
- At 10 seconds, 1.77% of blocks are stale.
- At 120 seconds, 15.73% are stale.
- The measured percentage is close to the theoretical estimate, but the values do not have to be identical because the simulation is stochastic.

### Discussion / checkpoint answers
1. **Where do forks come from if delay is zero?** With zero delay in this simulation, miners learn about a block immediately, so no competing fork appears. With real propagation delay, miners can temporarily work on different tips.
2. **What if blocks arrive every second but propagation takes five seconds?** Many blocks could become stale. The network would waste a large amount of mining work.
3. **Why can large, well-connected miners have an advantage?** They may receive new blocks sooner and can switch to the winning chain earlier.
4. **Does miner count affect stale rate?** The important factor is the ratio between propagation delay and average block interval. In this simulator, each miner's rate is adjusted according to the total miner count, keeping the aggregate rate the same. Therefore, changing the number of miners alone should not greatly change the theoretical stale rate, although an individual simulation can vary.

---

## Part D — Double-spend probability (`attack_sim.py`)

### What this part does
This part estimates the chance that an attacker can catch up with the honest chain after a transaction receives `z` confirmations.

- `q` is the attacker's share of total hash power.
- `z` is the number of confirmations.
- The formula is compared with a Monte Carlo simulation.

### Output

```text
    q   z    formula  simulation
 0.10   0     1.0000      1.0000
 0.10   1     0.2046      0.2013
 0.10   2     0.0510      0.0557
 0.10   3     0.0132      0.0166
 0.10   4     0.0035      0.0054
 0.10   5     0.0009      0.0016
 0.10   6     0.0002      0.0005
 0.30   0     1.0000      1.0000
 0.30   1     0.6277      0.6021
 0.30   2     0.4457      0.4310
 0.30   3     0.3246      0.3272
 0.30   4     0.2391      0.2529
 0.30   5     0.1774      0.2009
 0.30   6     0.1321      0.1565

Confirmations needed for risk below 1 %:
 attacker with  5% of hash power -> 3 confirmations
 attacker with 10% of hash power -> 4 confirmations
 attacker with 20% of hash power -> 7 confirmations
 attacker with 30% of hash power -> 16 confirmations
 attacker with 40% of hash power -> 58 confirmations
 attacker with 51% of hash power -> 1.0 (certain, whatever z)
```

### Explanation of the results
- For a 10% attacker, the probability drops from 20.46% at one confirmation to 0.02% at six confirmations according to the formula.
- A 30% attacker has a much higher chance of catching up. Even at six confirmations, the formula gives 13.21%.
- The simulation is generally close to the formula, but some values differ because it uses random trials.
- The confirmations needed increase quickly as the attacker's share approaches 50%.
- At 51%, the model gives probability 1: the attacker has at least as much hash power as the honest network and is expected to catch up eventually.

### Checkpoint answers
1. **Why do formula and simulation differ? Why do repeated runs differ?** The formula uses a Poisson approximation, while the simulation follows a random process. The lab notes that the simulation can be slightly higher for larger `q` and `z`. Different random seeds produce different results; more trials reduce random noise.
2. **Who is more dangerous: 5% or 40%? How many confirmations?** The 40% attacker is more dangerous. For risk below 1%, the output requires 58 confirmations for 40%, compared with 3 for 5%.
3. **Why does the required number grow quickly near 50%?** The honest network has less of a hash-power advantage, so the attacker can catch up more easily.
4. **Why is the probability 1 at 51%, and what does it mean for small PoW chains?** The attacker has more hash power than the honest network. In this model, catching up is certain eventually. Small chains can be vulnerable if an attacker can obtain a large share of their mining power.

---

## Part E — Proof of Stake and slashing (`pos_sim.py`)

### What this part does
In Proof of Stake (PoS), validators lock stake. The chance of being selected to propose a block is proportional to the validator's stake.

Slashing punishes a validator that signs two conflicting blocks at the same height. This behaviour is called **equivocation**.

### Output

```text
PART 1 - proposer selection weighted by stake
 validator  stake %  blocks %
     Alice    50.0%    50.19%
       Bob    30.0%    29.92%
     Carol    15.0%    15.02%
      Dave     5.0%     4.87%

PART 2 - slashing
  Alice: vote for blockA at height 10 recorded
  Bob: vote for blockA at height 10 recorded
  Eve: vote for blockA at height 10 recorded
  Eve: EQUIVOCATION at height 10 (blockA vs blockB) -> slashed 16.0, ejected
  Eve: ignored (already ejected)
 stakes after: {'Alice': 32, 'Bob': 32, 'Eve': 16.0}
     ejected         : ['Eve']
```

### Explanation of the results
**Part 1 — Proposer selection**
- Alice has 50% of the stake and proposed 50.19% of blocks.
- Bob has 30% and proposed 29.92%.
- Carol has 15% and proposed 15.02%.
- Dave has 5% and proposed 4.87%.
- The small differences are normal random variation. The results are close to each validator's stake percentage.

**Part 2 — Slashing**
- Eve first votes for `blockA` at height 10.
- She then votes for a conflicting block, `blockB`, at the same height.
- The program detects equivocation, removes half of Eve's 32 stake (16), and ejects her.
- Her later vote is ignored because she has already been ejected.
- The 50% penalty is a simplified classroom rule, not the full Ethereum penalty design.

### Checkpoint answers
1. **Why is voting on every fork profitable without slashing?** A validator could support multiple competing forks to increase its chance of receiving a reward, without risking its stake. Slashing makes this costly by taking stake away and ejecting the validator when conflicting votes are detected.
2. **Is Alice's 50% share fair? What is the criticism?** The selection is proportional to stake, as designed. However, validators with more stake get more chances to propose blocks and may earn more rewards. This can lead to a “rich get richer” effect.
3. **What resource is spent in PoW and PoS, and what is lost if an attack is detected?** PoW requires computing power and electricity. PoS requires locked stake. In PoS, a detected misbehaving validator can lose part of its stake and be ejected. In PoW, the attacker spends mining resources; this lab does not implement a specific PoW slashing penalty.

---

## Part F — Three peer-to-peer nodes (`node.py` and `run_demo.py`)

### What this part does
Three independent Python processes run as nodes on localhost. They communicate using HTTP and JSON. They gossip transactions and blocks, mine blocks, temporarily split into different chains, and then resolve the fork.

### Output

```text
1) Gossip: send a transaction to node 1 only
 after gossip                               heights=[0, 0, 0]     tips=['0567c32b', '0567c32b', '0567c32b']   mempools=[1, 1, 1]
2) Node 2 mines a block; everybody accepts it
 after block 1                              heights=[1, 1, 1]     tips=['0000d438', '0000d438', '0000d438']   mempools=[0, 0, 0]
3) Network partition: nodes can no longer talk to each other
 during partition (a FORK)                  heights=[2, 1, 3]     tips=['000054ba', '0000d438', '00003110']   mempools=[0, 0, 0]
4) Partition heals: nodes 1 and 2 adopt the longest valid chain
 after resolution                           heights=[3, 3, 3]     tips=['00003110', '00003110', '00003110']   mempools=[1, 0, 0]
     (node 1's stale block disappeared; its transaction returned to the mempool)
5) Attack: submit a block with a forged transaction to node 1
     node 1 answers: {'result': 'rejected'}
```

### Explanation of the results
1. **Gossip:** A transaction is sent only to node 1, but it appears in all three mempools. Node 1 broadcasts it to its peers.
2. **Mining:** Node 2 mines a block. All nodes accept it, so all have height 1 and the same tip. The transaction is now included in the block, so the mempools are empty.
3. **Network partition:** Nodes cannot communicate. Node 1 mines one block, while node 3 mines two blocks. Their chains differ: heights are `[2, 1, 3]`.
4. **Resolution:** After communication returns, nodes 1 and 2 adopt node 3's longer valid chain. All nodes now have height 3 and the same tip. Node 1's transaction was in its discarded block, so it returns to node 1's mempool.
5. **Forged block:** Node 1 rejects the submitted block because its supplied hash does not match the hash calculated from the block data (and it does not satisfy the required Proof of Work).

### Fork diagram — Part F, step 3

```text
                         Shared chain before partition
                                  Genesis
                                     |
                                  Block 1
                                /         \
                 Node 1's branch           Node 3's branch
                    Block 2A                 Block 2B
                                               |
                                            Block 3B

Node 2 remains at Block 1 during the partition.

Heights during partition:
  Node 1 = 2       Node 2 = 1       Node 3 = 3

After the network reconnects, nodes 1 and 2 adopt Node 3's
longer valid branch. Block 2A becomes stale.
```

### Checkpoint answers
1. **How did nodes 2 and 3 receive the transaction? What prevents endless gossip?** Node 1's `broadcast()` method sends it to peers. The known-transaction check in `add_transaction()` refuses duplicates, preventing repeated relaying.
2. **Which fork loses, and why do nodes 1 and 2 switch?** Node 1's branch containing Block 2A loses. Node 3 has the longer valid chain, so nodes 1 and 2 adopt it.
3. **Why does node 1 have one transaction in its mempool after resolution?** The transaction was included only in node 1's stale block. When that block is discarded, the transaction is returned to the mempool.
4. **Which validation rejects the forged block? Could re-mining make it valid?** `valid_block()` checks that the supplied hash equals `block_hash(block)` and that the hash starts with the required number of zeroes. Re-mining could satisfy the hash and Proof of Work checks, but this prototype still does not check transaction signatures or account balances.
5. **What is missing compared with real nodes?** The prototype does not implement signatures, balances, difficulty adjustment, peer discovery, DoS protection, persistence, TLS, or the most-work rule. It uses the longest valid chain as a simplified rule.

### Attacker discussion
To rewrite this three-node chain, an attacker would need to create an alternative valid chain that the nodes accept and that is longer than their current chain under this prototype's simplified rule. The attacker would need to produce blocks linked to the correct previous hashes and solve the required Proof of Work. However, this toy network has only three local nodes and does not check transaction signatures or balances, so it is not a secure real blockchain. A real network uses stronger transaction validation, digital signatures, peer-to-peer protections, persistent storage and a chain-selection rule based on cumulative work rather than simply the number of blocks. The attacker's practical difficulty also depends on the amount of honest network hash power and the confirmations already received.

---

## Conclusion

The six parts demonstrate the main ideas of blockchain consensus:

- **Merkle trees** make transaction verification efficient and help detect tampering.
- **Proof of Work** makes block creation costly and difficulty adjustment helps stabilize block time.
- **Propagation delay** can create temporary forks and stale blocks.
- **Confirmations** reduce the probability of a successful double-spend, especially when the attacker has little hash power.
- **Proof of Stake** selects proposers according to stake and uses slashing to punish conflicting votes.
- **Peer-to-peer nodes** share transactions and blocks and resolve temporary forks by selecting a valid chain.

## Bonus challenge status

**Not attempted yet.** The lab requires at least one challenge attempt for the bonus deliverable. The six-node ring network (Challenge 5) is a possible next step: connect six nodes so each knows only its two neighbours, then measure transaction propagation time and the number of messages. This section is left honest rather than claiming an experiment that has not been run.
