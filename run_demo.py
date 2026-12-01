
import json
import subprocess
import sys
import time
from urllib import request as urlrequest

# Use ports 5001, 5002 and 5003
BASE = int(sys.argv[1]) if len(sys.argv) > 1 else 5001
PORTS = [BASE, BASE + 1, BASE + 2]


# Build a node URL
def url(port):
    return f"http://127.0.0.1:{port}"


# Send an HTTP request to a node
def call(port, path, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None

    req = urlrequest.Request(
        url(port) + path,
        data=data,
        headers={"Content-Type": "application/json"} if data else {},
        method="POST" if data is not None else "GET"
    )

    with urlrequest.urlopen(req, timeout=10) as response:
        return json.loads(response.read())


# Wait until a condition becomes true
def wait_for(condition, timeout=10.0):
    end = time.time() + timeout

    while time.time() < end:
        if condition():
            return True
        time.sleep(0.1)

    return False


# Get the current blockchain height of each node
def heights():
    return [call(p, "/chain")["length"] - 1 for p in PORTS]


# Get the last block hash of each node
def tips():
    return [
        call(p, "/chain")["chain"][-1]["hash"][:8]
        for p in PORTS
    ]


# Get the number of pending transactions
def mempool_sizes():
    return [
        len(call(p, "/mempool")["mempool"])
        for p in PORTS
    ]


# Connect every node to the other two nodes
def connect():
    for p in PORTS:
        call(p, "/peers", {
            "peers": [url(q) for q in PORTS if q != p],
            "replace": True
        })


# Disconnect all nodes
def disconnect():
    for p in PORTS:
        call(p, "/peers", {"peers": [], "replace": True})


# Display the state of all three nodes
def report(title):
    print(
        f" {title:<42} heights={heights()}     "
        f"tips={tips()}   mempools={mempool_sizes()}"
    )


# Check whether a node is running
def _alive(port):
    try:
        call(port, "/peers")
        return True
    except Exception:
        return False


# Run the complete demonstration
def main():

    # Start three independent node processes
    processes = [
        subprocess.Popen(
            [sys.executable, "node.py", str(p)],
            stdout=subprocess.DEVNULL
        )
        for p in PORTS
    ]

    try:
        assert wait_for(
            lambda: all(_alive(p) for p in PORTS)
        ), "nodes did not start"

        connect()

        # Step 1: Test transaction gossip
        print("1) Gossip: send a transaction to node 1 only")

        call(PORTS[0], "/transactions", {
            "sender": "Alice",
            "receiver": "Bob",
            "amount": 5
        })

        wait_for(lambda: mempool_sizes() == [1, 1, 1])
        report("after gossip")

        # Step 2: Node 2 mines a block
        print("2) Node 2 mines a block; everybody accepts it")

        call(PORTS[1], "/mine", {})

        wait_for(
            lambda: heights() == [1, 1, 1]
            and len(set(tips())) == 1
        )

        report("after block 1")

        # Step 3: Disconnect nodes and create a fork
        print("3) Network partition: nodes can no longer talk to each other")

        disconnect()

        call(PORTS[0], "/transactions", {
            "sender": "Bob",
            "receiver": "Carol",
            "amount": 2
        })

        call(PORTS[0], "/mine", {})  # Node 1 mines alone
        call(PORTS[2], "/mine", {})  # Node 3 mines alone
        call(PORTS[2], "/mine", {})  # Node 3 mines another block

        report("during partition (a FORK)")

        # Step 4: Reconnect and resolve the fork
        print("4) Partition heals: nodes 1 and 2 adopt the longest valid chain")

        connect()

        for p in PORTS[:2]:
            call(p, "/resolve")

        wait_for(lambda: len(set(tips())) == 1)

        report("after resolution")

        print(
            "     (node 1's stale block disappeared; "
            "its transaction returned to the mempool)"
        )

        # Step 5: Submit a block with a forged transaction
        print("5) Attack: submit a block with a forged transaction to node 1")

        tip = call(PORTS[0], "/chain")["chain"][-1]

        block = {
            "index": tip["index"] + 1,
            "timestamp": time.time(),
            "transactions": [{
                "id": "x",
                "sender": "Eve",
                "receiver": "Eve",
                "amount": 1000
            }],
            "previous_hash": tip["hash"],
            "nonce": 0,
            "hash": "0" * 64  # Fake hash
        }

        result = call(PORTS[0], "/blocks", block)

        print("     node 1 answers:", result)

    finally:
        # Stop all three node processes
        for process in processes:
            process.terminate()

        for process in processes:
            process.wait()


if __name__ == "__main__":
    main()
